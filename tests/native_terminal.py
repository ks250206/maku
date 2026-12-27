"""Check that the Rust adapter passes keys and restores terminal state."""
from pathlib import Path
import termios

import pexpect

root = Path(__file__).resolve().parents[1]
# Hold startup until the test has sampled the untouched terminal.
child = pexpect.spawn("/bin/sh", ["-c", 'read ready && exec "$@"', "adapter",
                      str(root / "terminal/target/debug/maku-terminal"), str(root / "examples/viewer")],
                      encoding="utf-8", timeout=90)
original = termios.tcgetattr(child.child_fd)
try:
    child.sendline("start")
    child.expect_exact("試料 A")
    child.send("\x1b[B")
    child.expect_exact("\x1b[2;1H>")
    child.send("q")
    child.expect(pexpect.EOF)
    assert termios.tcgetattr(child.child_fd) == original
finally:
    child.close()
assert child.exitstatus == 0
