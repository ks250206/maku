"""POSIX input adapter for maku. Defaults to the viewer project."""
import argparse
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
            if len(key) == 2 and char == b"[":
                continue
            if 64 <= char[0] <= 126:
                break
        mouse = re.fullmatch(rb"\x1b\[<(\d+);(\d+);(\d+)M", key)
        if mouse:
            button, x, y = map(int, mouse.groups())
            return f"mouse {x-1} {y-1} {button}"
        if key == b"\x1b[200~":
            data = bytearray()
            while len(data) < 65536 and select.select([fd], [], [], 0.5)[0]:
                char = os.read(fd, 1)
                if not char:
                    break
                data.extend(char)
                if data.endswith(b"\x1b[201~"):
                    value = data[:-6].decode("utf-8", "replace")
                    return "paste " + value.replace("\n", " ").replace("\r", " ")
            return None
    if key in KEYS:
        return "key " + KEYS[key]
    if key[0] < 32:
        return None
    length = 1 if key[0] < 128 else 2 if key[0] < 224 else 3 if key[0] < 240 else 4
    while len(key) < length and select.select([fd], [], [], 0.1)[0]:
        char = os.read(fd, 1)
        if not char:
            break
        key += char
    return "key " + key.decode("utf-8", "replace")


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
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupt)
    proc = subprocess.Popen(["shiki", "run", "--", "--ansi"], stdin=subprocess.PIPE)

    def send(event):
        proc.stdin.write((event + "\n").encode())
        proc.stdin.flush()

    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l\033[?1000h\033[?1006h\033[?2004h", end="", flush=True)
        last = None
        interval = max(0.02, args.tick_ms / 1000)
        deadline = time.monotonic() + interval
        while proc.poll() is None:
            size = os.get_terminal_size()
            if size != last:
                send(f"size {size.columns} {size.lines}")
                last = size
            if args.tick_ms > 0 and time.monotonic() >= deadline:
                send("tick")
                deadline = time.monotonic() + interval
            if select.select([fd], [], [], min(0.1, interval))[0]:
                event = read_event(fd)
                if event == "quit":
                    break
                if event:
                    send(event)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        try:
            proc.stdin.close()
            proc.wait(timeout=3)
        except (subprocess.TimeoutExpired, BrokenPipeError):
            proc.kill()
            proc.wait()
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, saved)
            print("\033[?2004l\033[?1006l\033[?1000l\033[?25h\033[?1049l", end="", flush=True)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(run())
