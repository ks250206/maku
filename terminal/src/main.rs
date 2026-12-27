//! Portable terminal front end for the maku line event protocol.
use crossterm::{
    cursor::{Hide, Show},
    event::{
        self, DisableBracketedPaste, DisableMouseCapture, EnableBracketedPaste, EnableMouseCapture,
        Event, KeyCode, KeyEventKind, KeyModifiers, MouseButton, MouseEventKind,
    },
    execute,
    terminal::{self, EnterAlternateScreen, LeaveAlternateScreen},
};
use std::{
    env,
    io::{self, IsTerminal, Write},
    process::{Command, ExitCode, Stdio},
    time::{Duration, Instant},
};

struct Session;
impl Drop for Session {
    fn drop(&mut self) {
        let _ = execute!(io::stdout(), DisableMouseCapture);
        let _ = execute!(io::stdout(), DisableBracketedPaste);
        let _ = execute!(io::stdout(), Show, LeaveAlternateScreen);
        let _ = terminal::disable_raw_mode();
    }
}
fn translate(event: Event) -> Option<String> {
    match event {
        Event::Key(k) if k.kind != KeyEventKind::Release => {
            let key = match k.code {
                KeyCode::Char('c') if k.modifiers.contains(KeyModifiers::CONTROL) => {
                    return Some("quit".into())
                }
                KeyCode::Char(c) if k.modifiers.contains(KeyModifiers::CONTROL) => {
                    format!("ctrl-{c}")
                }
                KeyCode::Char(c) => c.to_string(),
                KeyCode::Esc => "escape".into(),
                KeyCode::BackTab => "shift-tab".into(),
                KeyCode::F(n) => format!("f{n}"),
                other => format!("{other:?}").to_lowercase(),
            };
            Some(format!("key {key}"))
        }
        Event::Resize(w, h) => Some(format!("size {w} {h}")),
        Event::Paste(s) if s.len() < 65536 => Some(format!(
            "paste {}",
            s.replace("\r\n", " ").replace(['\r', '\n'], " ")
        )),
        Event::Mouse(m) => {
            let b = match m.kind {
                MouseEventKind::Down(MouseButton::Left) => 0,
                MouseEventKind::Down(MouseButton::Middle) => 1,
                MouseEventKind::Down(MouseButton::Right) => 2,
                MouseEventKind::ScrollUp => 64,
                MouseEventKind::ScrollDown => 65,
                _ => return None,
            };
            Some(format!("mouse {} {} {b}", m.column, m.row))
        }
        _ => None,
    }
}

fn main() -> io::Result<ExitCode> {
    let mut command = Command::new("shiki");
    command
        .arg("run")
        .current_dir(env::args_os().nth(1).unwrap_or_else(|| ".".into()));
    if !io::stdin().is_terminal() || !io::stdout().is_terminal() {
        return Ok(if command.status()?.success() {
            ExitCode::SUCCESS
        } else {
            ExitCode::FAILURE
        });
    }
    terminal::enable_raw_mode()?;
    let _session = Session;
    execute!(io::stdout(), EnterAlternateScreen, Hide, EnableMouseCapture)?;
    // Legacy Windows consoles still support keys and mouse events.
    if let Err(error) = execute!(io::stdout(), EnableBracketedPaste) {
        if error.kind() != io::ErrorKind::Unsupported {
            return Err(error);
        }
    }
    let mut child = command
        .args(["--", "--ansi"])
        .stdin(Stdio::piped())
        .spawn()?;
    let result = (|| -> io::Result<ExitCode> {
        let mut input = child.stdin.take().unwrap();
        let (w, h) = terminal::size()?;
        writeln!(input, "size {w} {h}")?;
        let mut last = Instant::now();
        loop {
            if let Some(status) = child.try_wait()? {
                return Ok(if status.success() {
                    ExitCode::SUCCESS
                } else {
                    ExitCode::FAILURE
                });
            }
            if event::poll(Duration::from_millis(50))? {
                if let Some(line) = translate(event::read()?) {
                    if line == "quit" {
                        return Ok(ExitCode::SUCCESS);
                    }
                    writeln!(input, "{line}")?;
                }
            }
            if last.elapsed() >= Duration::from_millis(250) {
                writeln!(input, "tick")?;
                last = Instant::now();
            }
        }
    })();
    let _ = child.kill();
    let _ = child.wait();
    result
}

#[test]
fn paste_is_one_event() {
    assert_eq!(
        translate(Event::Paste("a\r\nquit".into())).unwrap(),
        "paste a quit"
    );
    assert!(translate(Event::Paste("a".repeat(65536))).is_none());
    assert_eq!(
        translate(Event::Key(KeyCode::Down.into())).unwrap(),
        "key down"
    );
}
