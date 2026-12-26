"""POSIX input adapter for maku. Defaults to the viewer project."""
import argparse
import array
import fcntl
from contextlib import suppress
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import termios
import time
import tty

KEYS = {
    b"\x1b[A": "up", b"\x1b[B": "down", b"\x1b[C": "right", b"\x1b[D": "left",
    b"\x1b[H": "home", b"\x1b[F": "end", b"\x1b[3~": "delete", b"\x1b[Z": "shift-tab",
    b"\x7f": "backspace", b"\x08": "backspace", b"\t": "tab", b"\r": "enter",
    b"\n": "enter", b"\x1b": "escape",
}


for code, name in zip(b"ABCDHFPQRS", ("up", "down", "right", "left", "home", "end",
                                       "f1", "f2", "f3", "f4")):
    KEYS[b"\x1bO" + bytes([code])] = name


def read_paste(fd):
    end = b"\x1b[201~"
    data = bytearray()
    # Remain in paste mode even across pauses. Never interpret the tail as keys.
    discard = False
    while True:
        char = os.read(fd, 1)
        if not char:
            return None
        data.extend(char)
        if data.endswith(end):
            if discard or len(data) - len(end) >= 65536:
                return None
            value = data[:-len(end)].decode("utf-8", "replace")
            return "paste " + value.replace("\n", " ").replace("\r", " ")
        if discard or len(data) >= 65536 + len(end):
            discard = True
            del data[:-len(end)]


def input_pending(pipe):
    # Avoid a timer backlog while Shiki compiles or the renderer is busy.
    # User input and resizes are never discarded.
    count = array.array("i", [0])
    try:
        fcntl.ioctl(pipe.fileno(), termios.FIONREAD, count)
    except (AttributeError, OSError):
        return False
    return count[0] > 0


def interrupt(*_):
    raise KeyboardInterrupt


def read_event(fd):
    key = os.read(fd, 1)
    if key in (b"", b"\x04"):
        return "quit"
    if key == b"\x1b":
        while len(key) < 40 and select.select([fd], [], [], 0.04)[0]:
            char = os.read(fd, 1)
            if not char:
                break
            key += char
            if len(key) == 2 and char in (b"[", b"O"):
                continue
            if 64 <= char[0] <= 126:
                break
        mouse = re.fullmatch(rb"\x1b\[<(\d+);(\d+);(\d+)M", key)
        if mouse:
            button, x, y = map(int, mouse.groups())
            return f"mouse {x-1} {y-1} {button}"
        if key == b"\x1b[200~":
            return read_paste(fd)
    if key in KEYS:
        return "key " + KEYS[key]
    if key[0] < 32:
        return None
    lead = key[0]
    if lead >= 128 and not 0xc2 <= lead <= 0xf4:
        return None
    length = 1 if lead < 128 else 2 if lead < 224 else 3 if lead < 240 else 4
    while len(key) < length:
        if not select.select([fd], [], [], 0.1)[0]:
            return None
        char = os.read(fd, 1)
        if not char or not 0x80 <= char[0] <= 0xbf:
            return None
        key += char
    try:
        return "key " + key.decode("utf-8")
    except UnicodeDecodeError:
        return None


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", nargs="?", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--tick-ms", type=int, default=0)
    args = parser.parse_args()
    os.chdir(args.project)
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.getenv("TERM", "dumb") == "dumb":
        os.execlp("shiki", "shiki", "run")
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    proc = None
    last = None
    closing = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGTSTP)

    def enter():
        tty.setcbreak(fd, termios.TCSANOW)
        print("\033[?1049h\033[?25l\033[?1000h\033[?1006h\033[?2004h", end="", flush=True)

    def leave():
        with suppress(termios.error, OSError):
            termios.tcsetattr(fd, termios.TCSANOW, saved)
        with suppress(OSError):
            print("\033[?2004l\033[?1006l\033[?1000l\033[?25h\033[?1049l", end="", flush=True)

    def suspend(*_):
        nonlocal last
        if proc and proc.poll() is None:
            proc.send_signal(signal.SIGSTOP)
        leave()
        os.kill(os.getpid(), signal.SIGSTOP)
        # Execution resumes here on SIGCONT.
        enter()
        last = None
        if proc:
            proc.send_signal(signal.SIGCONT)

    def send(event):
        proc.stdin.write((event + "\n").encode())
        proc.stdin.flush()

    try:
        for sig in closing:
            signal.signal(sig, suspend if sig == signal.SIGTSTP else interrupt)
        enter()
        proc = subprocess.Popen(["shiki", "run", "--", "--ansi"], stdin=subprocess.PIPE)
        interval = max(0.02, args.tick_ms / 1000)
        deadline = time.monotonic() + interval
        while proc.poll() is None:
            size = os.get_terminal_size()
            if size != last:
                send(f"size {size.columns} {size.lines}")
                last = size
            if args.tick_ms > 0 and time.monotonic() >= deadline:
                if not input_pending(proc.stdin):
                    send("tick")
                deadline = time.monotonic() + interval
            timeout = min(0.25, max(0, deadline - time.monotonic())) if args.tick_ms > 0 else 0.25
            if select.select([fd], [], [], timeout)[0]:
                event = read_event(fd)
                if event == "quit":
                    break
                if event:
                    send(event)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        signal.pthread_sigmask(signal.SIG_BLOCK, closing)
        try:
            if proc is not None:
                try:
                    with suppress(OSError):
                        proc.stdin.close()
                    proc.wait(timeout=3)
                except BaseException:
                    proc.kill()
                    proc.wait()
        finally:
            leave()
    return proc.returncode if proc else 130


if __name__ == "__main__":
    sys.exit(run())
