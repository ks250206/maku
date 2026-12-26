"""POSIX integration test. Run with shiki on PATH and pexpect installed."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import termios

import pexpect

adapter = Path(__file__).resolve().parents[1] / "examples/viewer/terminal.py"
env = {**os.environ, "TERM": "xterm", "NO_COLOR": "1"}
plain = subprocess.run([sys.executable, adapter], env=env, input="down\nq\n",
                       capture_output=True, text=True, check=True)
assert "\x1b" not in plain.stdout and "> 試料 B" in plain.stdout

for mode in ("quit", "interrupt", "resize"):
    p = pexpect.spawn(sys.executable, [str(adapter)], env=env, encoding="utf-8", timeout=15)
    before = termios.tcgetattr(p.child_fd)
    try:
        p.expect_exact("試料 A")
        assert "\x1b[0;" not in p.before
        p.send("\x1b[B")
        p.expect_exact("\x1b[2;1H>")
        if mode == "resize":
            p.setwinsize(2, 24)
            p.expect_exact("\x1b[2J")
        if mode == "interrupt":
            p.kill(signal.SIGINT)
        else:
            p.send("q")
        p.expect_exact("\x1b[?25h\x1b[?1049l")
        p.expect(pexpect.EOF)
        assert termios.tcgetattr(p.child_fd) == before
    finally:
        p.close()
    assert p.exitstatus == 0
    print(mode, "OK")

if Path("/dev/full").exists():
    with open("/dev/full", "wb") as sink:
        result = subprocess.run(["shiki", "run"], cwd=adapter.parent, input=b"q\n",
                                stdout=sink, stderr=subprocess.PIPE)
        assert result.returncode != 0 and b"os error 28" in result.stderr
    print("write failure OK")

form = adapter.parents[1] / "form"
p = pexpect.spawn(sys.executable, [str(adapter), str(form), "--tick-ms", "300"],
                  env=env, encoding="utf-8", timeout=15)
try:
    p.expect_exact("名前")
    p.send("山")
    p.expect_exact("山")
    p.send("\x1b[200~田\x1b[201~")
    p.expect_exact("田")
    p.send("\x1b[<0;1;3M")
    p.expect_exact("[x] 通知")
    p.send("\t\r")
    p.expect_exact("確認済み")
    p.expect_exact("山田")
    p.send("\x1b")
    p.expect(pexpect.EOF)
finally:
    p.close()
assert p.exitstatus == 0
print("form input and command OK")
