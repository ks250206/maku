"""POSIX single-key adapter for the Shiki line protocol."""
import os
import select
import signal
import subprocess
import sys
import termios
import tty
from pathlib import Path


def interrupt(*_):
    raise KeyboardInterrupt


def run():
    os.chdir(Path(__file__).resolve().parent)
    if not (sys.stdin.isatty() and sys.stdout.isatty()) or os.getenv("TERM", "dumb") == "dumb":
        os.execlp("shiki", "shiki", "run")
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    for sig in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupt)
    proc = subprocess.Popen(["shiki", "run", "--", "--ansi"], stdin=subprocess.PIPE)
    try:
        tty.setcbreak(fd)
        print("\033[?1049h\033[?25l", end="", flush=True)
        last = None
        while proc.poll() is None:
            size = os.get_terminal_size()
            if size != last:
                proc.stdin.write(f"size {size.columns} {min(size.lines, 3)}\n".encode())
                proc.stdin.flush()
                last = size
            if not select.select([fd], [], [], 0.1)[0]:
                continue
            key = os.read(fd, 1)
            if key == b"\x1b":
                for _ in range(2):
                    if select.select([fd], [], [], 0.05)[0]:
                        key += os.read(fd, 1)
            if key in (b"q", b"\x04", b""):
                break
            if key in (b"j", b"k", b"\x1b[A", b"\x1b[B"):
                proc.stdin.write(key + b"\n")
                proc.stdin.flush()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        try:
            proc.stdin.close()
            proc.wait(timeout=2)
        except (subprocess.TimeoutExpired, BrokenPipeError):
            proc.kill()
            proc.wait()
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, saved)
            print("\033[?25h\033[?1049l", end="", flush=True)
    return proc.returncode


if __name__ == "__main__":
    sys.exit(run())
