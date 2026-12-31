---
title: 導入と最初のアプリ
description: Maku をプロジェクトに追加し、viewer・plain・form の 3 つのサンプルを通して基本構造を学びます。
---

Maku（幕）は、**状態の更新**と**画面の描画**を分離して設計された Shiki 用ターミナル UI（TUI）ライブラリです。端末の入出力をランナーに閉じ込めることで、同じアプリケーションコードを端末上でも、標準ストリーム経由でも、端末なしのテスト環境でも動かせます。

## 動作環境とインストール

Maku `0.2.0` は **Shiki 0.14.0**（Linux Interpreter）で動作確認されています。`shiki` CLI に `PATH` を通した状態で利用してください。

利用側のプロジェクトに追加するには `shiki add` を使うか、`shiki.toml` に依存関係を記述します。

```sh
shiki add maku --path ../maku
```

`shiki.toml` では次のように宣言します。

```toml
[package]
name = "my_tui"
version = "0.1.0"
edition = "2026"

[dependencies]
maku = { path = "../maku" }
```

Maku リポジトリ自体を検証する場合は、リポジトリ直下で `shiki test` を実行します。

```sh
shiki fmt --check
shiki check
shiki test
```

:::note[実行ターゲットについて]
端末判定や標準入出力を扱うランナー（`run`、`run_with`、`run_effects`、`run_plain`）は Shiki の Interpreter で実行してください。また、単キー入力やマウス・サイズ変更をリアルタイムに受け取るには Python 3 の POSIX アダプターを使います。
:::

## 最初のアプリ：`examples/viewer`

もっとも簡単な構成は、Maku 標準の表モデル `Model` と `run` を使うサンプルです。

```shiki
import maku
import std.cli

async fn main() -> Result[Unit, String] effects { Async, Console } {
  let rows = [["試料 A", "2.1 V"], ["試料 B", "3.5 V"], ["試料 C", "4.2 V"]]
  let args = await cli.args()?
  await maku.run(maku.Model { rows, w: 32, h: 3, .. }, args.contains("--ansi"))
}
```

`examples/viewer` でそのまま実行できます。

```sh
cd examples/viewer
shiki run
```

`shiki run` 単体では行入力モードで動作します。`j` / `k` や `down` / `up` を入力して Enter を押すと選択行が移動し、`q`（または `quit`）で終了します。

### POSIX アダプターで対話操作する

矢印キーの単キー入力、日本語入力、ブラケット貼り付け、マウスクリック・ホイール、端末リサイズ、タイマーを使う場合は同梱の Python 標準ライブラリ製アダプター `examples/viewer/terminal.py` を経由して起動します。

```sh
# examples/viewer を起動（引数省略時の既定）
python3 examples/viewer/terminal.py
```

アダプターが行う役割は次のとおりです。

1. `tty.setcbreak` で端末を cbreak モードにし、代替画面（`\033[?1049h`）、カーソル非表示（`\033[?25l`）、マウス報告（SGR 1006）、ブラケット貼り付け（2004）を有効化します。
2. 子プロセスとして `shiki run -- --ansi` を起動し、単キーやエスケープ列を `key up`、`paste ...`、`mouse x y button`、`size w h`、`tick`、`quit` の行イベントに変換して標準入力へ送ります。
3. 正常終了、`SIGINT` / `SIGTERM` / `SIGHUP`、および `SIGTSTP`（Ctrl+Z による一時停止と `SIGCONT` での復帰）時に端末設定と代替画面を確実に復元します。
4. 標準入力・標準出力が TTY でない場合や `TERM=dumb` の場合は、自動的に `shiki run` へフォールバックし、制御文字なしのプレーン出力へ切り替えます。

色出力を無効にしたい場合は環境変数 `NO_COLOR=1` を指定します。

```sh
NO_COLOR=1 python3 examples/viewer/terminal.py
```

## パイプ・非端末向け：`examples/plain`

CI ログや標準ストリームのパイプ処理など、色やカーソル制御を一切出さず完全なテキストフレームだけを流したい場合は `run_plain` を使います。`std.cli` の端末判定を使わず、任意の `Reader` / `Writer` に対して動作します。

```shiki
import maku
import std.io

async fn main() -> Result[Unit, String] effects { Async, Console } {
  let m = maku.Model { rows: [["試料 A"], ["試料 B"]], w: 16, h: 2, .. }
  let r = await io.stdin()?
  let w = await io.stdout()?
  let _ = await maku.run_plain(m, r, w, maku.update, maku.view)?
  Ok(())
}
```

パイプ経由でイベント列を渡して動作を確認できます。

```sh
cd examples/plain
printf 'down\nq\n' | shiki run
```

出力には ANSI エスケープ列が一切含まれず、`> 試料 B` を含むプレーンなフレームが出力されます。

## 独自の状態と非同期コマンド：`examples/form`

実際のアプリケーションでは、独自の状態構造体を定義し、`update`・`view`・非同期効果実行関数 `execute` を `run_effects` に渡します。`examples/form` は入力欄・チェックボックス・ボタン・スピナーと非同期コマンドを組み合わせたサンプルです。

```shiki
import maku as m
import std.cli

struct Form {
  name: m.Editor,
  focus: Int = 0,
  enabled: Bool = false,
  tick: Int = 0,
  status: String = "",
  w: Int = 42,
  h: Int = 8,
}

fn fields(w: Int, h: Int) -> Array[m.Rect] {
  m.split(m.Rect { w, h, .. }, [1, 1, 1, 1, 1, -1], true)
}

fn update(s: Form, ev: m.Event) -> (Form, Array[m.Command]) {
  let rects = fields(s.w, s.h)
  let focus = m.focus(s.focus, rects.slice(1, 4).unwrap(), ev)
  let mut name = s.name
  let mut enabled = s.enabled
  let mut status = s.status
  let mut tick = s.tick
  let mut w = s.w
  let mut h = s.h
  let mut commands = [m.Redraw]
  if ev == m.Quit || ev == m.Key("escape") {
    return (s, [m.Exit])
  }
  match ev {
    m.Resize(x, y) => {
      w = x
      h = y
    },
    m.Tick => { tick += 1 },
    m.Key(k) => { if k == "saved" { status = "確認済み " + s.name.value } },
    _ => (),
  }
  if focus == 0 { name = m.edit(name, ev) }
  if m.activate(ev, rects[2], focus == 1) { enabled = !enabled }
  if m.activate(ev, rects[3], focus == 2) { commands = commands.push(m.Request("confirm")) }
  (Form { name, enabled, focus, status, tick, w, h }, commands)
}

fn view(s: Form) -> m.Frame {
  let t = m.Theme { .. }
  let r = fields(s.w, s.h)
  let base = m.label(m.frame(s.w, s.h), r[0], "名前  Tab 移動 / Esc 終了", t.accent)
  let name = m.input(base, r[1], s.name, s.focus == 0, t)
  let check = m.checkbox(name, r[2], "通知", s.enabled, s.focus == 1, t)
  let btn = m.button(check, r[3], "確認", s.focus == 2, t)
  let status = m.label(btn, r[4], s.status, t.normal)
  m.spinner(status, r[5], s.tick, t)
}

async fn execute(action: String) -> Result[m.Event, String] effects { Async } {
  if action == "confirm" { Ok(m.Key("saved")) } else { Err(action) }
}

async fn main() -> Result[Unit, String] effects { Async, Console } {
  let args = await cli.args()?
  await m.run_effects(Form { name: m.editor("", false), .. }, args.contains("--ansi"), update, view, execute)
}
```

リポジトリ直下から `--tick-ms` を指定して起動すると、300 ms ごとに `Tick` イベントが届きスピナーが回転します。

```sh
python3 examples/viewer/terminal.py examples/form --tick-ms 300
```

- 文字入力や貼り付けで名前を入力し、`Tab` / `Shift+Tab` またはマウスクリックでフォーカスを移動します。
- 「通知」チェックボックスや「確認」ボタンは、Space・Enter・左クリックで操作できます。
- 「確認」を実行すると `Request("confirm")` が発行され、`execute` が返した `Key("saved")` が次のイベントとして処理されてステータス欄が更新されます。
- `Esc` で終了します。

次のガイドでは、画面バッファとレイアウト分割、日本語幅、各種ウィジェットの詳しい使い方を説明します。
