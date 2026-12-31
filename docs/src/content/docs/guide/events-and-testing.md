---
title: イベント・差分描画・テスト
description: Event と Command による状態更新ループ、非同期効果 run_effects、差分描画エンジン、端末なしヘッドレステストと PTY 統合テストを解説します。
---

Maku のアーキテクチャは、すべての状態遷移を「**状態と `Event` を受け取り、次の状態と `Array[Command]` を返す純粋関数**」に閉じ込める設計に基づいています。端末 I/O・非同期実行・メモリ記録はランナー側が担うため、アプリ本体を一切書き換えずに本番実行とヘッドレステストを両立できます。

## イベントと行プロトコル

### `Event` 列挙型

すべての入力は次の 6 種類の `Event` へ正規化されます。

```shiki
pub enum Event {
  Key(String),
  Paste(String),
  Mouse(Int, Int, Int),
  Resize(Int, Int),
  Tick,
  Quit,
}
```

- `Key(String)`: `"up"` / `"down"` / `"left"` / `"right"` / `"tab"` / `"shift-tab"` / `"enter"` / `"escape"` / `"backspace"` / `"delete"` / `"home"` / `"end"` や単一文字（`"a"`, `"山"`, `" "` など）。
- `Paste(String)`: ブラケット貼り付け（`\x1b[200~...\x1b[201~`）または `paste ...` 行入力。
- `Mouse(x, y, button)`: 0 始まりの座標 `(x, y)` と SGR ボタン番号（`0` は左クリック、`64` は上スクロール、`65` は下スクロール）。
- `Resize(w, h)`: 端末の新しい幅と高さ。
- `Tick`: 定期タイマーイベント（POSIX アダプターの `--tick-ms` や呼び出し側のタイマーから供給）。
- `Quit`: 終了要求。

:::caution[0.2.0 での列挙子追加]
Maku 0.2.0 では `Event` に `Paste` と `Mouse`、`Command` に `Request` が追加されました。全件を `match` で分岐するコードではこれらの列挙子も扱ってください。
:::

### `parse_event` の行プロトコル

`run` / `run_with` / `run_effects` / `run_plain` は標準入力（または `Reader`）から 1 行ずつ読み込み、`parse_event` で `Event` に変換します。

| 入力行 | 解釈される `Event` | 備考 |
|---|---|---|
| `tick` | `Tick` | 完全一致 |
| `quit` | `Quit` | 完全一致 |
| `key <内容>` | `Key(<内容>)` | `key  ` は `Key(" ")` になる |
| `paste <内容>` | `Paste(<内容>)` | `paste quit` で予約語を文字列として入力可 |
| `size <w> <h>` | `Resize(w, h)` | `w` は `0..1024`、`h` は `0..512` にクランプ |
| `mouse <x> <y> <b>` | `Mouse(x, y, b)` | `x, y, b >= 0` の整数 3 つ |
| その他 | `Key(line)` | 末尾改行を除去し、内部の `\r\n` / `\r` / `\n` は空白へ置換 |

POSIX アダプター（`examples/viewer/terminal.py`）では、ブラケット貼り付けの終端 `\x1b[201~` までを 1 つの入力として読み取ります。**65,536 バイト（64 KiB）以上**の貼り付けは操作に変換せず全体を破棄し、改行は空白に変換して `paste ...` として送出します。

## フォーカス・操作ヘルパー

画面上の矩形と `Event` を組み合わせて UI 操作を簡潔に書ける純粋関数が用意されています。

- **`hit(r, x, y)`**: 点 `(x, y)` が矩形 `r` の内側にあるか判定します。
- **`focus(current, areas, ev)`**: `areas: Array[Rect]` の並び順でフォーカス添字を更新します。`Key("tab")` / `Key("\t")` で次へ、`Key("shift-tab")` で前へ循環し、左クリック `Mouse(x, y, 0)` がいずれかの矩形に当たるとその添字へ移動します。`areas` が空なら `-1` を返します。
- **`activate(ev, area, focused)`**: フォーカス中の `Key("enter")` / `Key(" ")` / `Key("")`、または `area` 上での左クリック `Mouse(x, y, 0)` で `true` を返します。
- **`choose(current, n, ev)`**: `0..<n` の範囲で選択肢を移動します。`left` / `up` / `k` / ホイール上（`64`）で `-1`、`right` / `down` / `j` / ホイール下（`65`）で `+1`、`home` で `0`、`end` で `n - 1` に移動します。
- **`binding(key, bindings)`**: `(キー, アクション名)` の配列から対応するアクション名を引き、一致しなければ元の `key` を返します。

```shiki
import maku as m

let action = m.binding("k", [("k", "up"), ("j", "down")])
assert action == "up"
```

## `Command` とランナーの実行順序

状態更新関数 `step(state, ev) -> (state, Array[Command])` は次の 3 種類の `Command` を返します。

- `Redraw`: `render(state)` を呼び出して画面を再描画します。
- `Exit`: イベントループを終了します。
- `Request(String)`: 非同期効果の実行をランナーへ依頼します。

### ランナーの選び方

| ランナー | 用途 | `Request` 対応 | 出力形式 |
|---|---|---|---|
| `run` | 標準 `Model` の対話・行入力実行 | 不可（エラー） | 端末なら ANSI 差分、非端末ならプレーン |
| `run_with` | 独自状態型の対話・行入力実行 | 不可（エラー） | 端末なら ANSI 差分、非端末ならプレーン |
| `run_effects` | 非同期コマンドを使う独自アプリ | 対応（直列実行） | 端末なら ANSI 差分、非端末ならプレーン |
| `run_plain` | 任意の `Reader` / `Writer` 向け | 不可（エラー） | 常にプレーン（制御列なし） |

### `run_effects` の実行サイクル

`run_effects` は 1 サイクルごとに次の順序で処理します。

1. `commands` に `Redraw` が含まれていれば、`render(model)` で `Frame` を作り、`ansi(old, f, color)`（または非端末時 `plain(f)`）を書き出して `flush` します。**書き込みと `flush` が成功したあとにのみ** `old = Some(f)` を確定します。
2. `commands` 内の各 `Request(name)` について `await execute(name)?` を**直列**に実行し、返ってきた `Event` を内部キューの末尾へ積みます。並列タスクスケジューラは含まないため、実行順と再現性が保たれます。
3. キューにイベントが残っていれば先頭を取り出し、空であれば標準入力から次の 1 行を読んで `parse_event` します（EOF なら終了）。
4. `step(model, ev)` を呼び出し、返された `Command` に `Exit` が含まれていれば終了します。

## 差分描画エンジン：`diff`・`apply`・`ansi`・`plain`

Maku の描画パイプラインは、直前のフレーム `old: Option[Frame]` と新しいフレーム `f: Frame` の差分を抽出し、変更のあった連続セルだけを送信します。

- **`diff(old, f) -> Array[DrawOp]`**:
  - `old` が `None`、またはサイズが変化した場合は**全面**を行単位の `DrawOp` として返します。
  - サイズが同じ場合は各行を走査し、異なるセルが連続する区間だけを `DrawOp { x, y, cells }` にまとめます。幅 2 文字の継続セルも欠けずに含まれます。
  - 同一フレーム同士の `diff(Some(a), a)` は空配列 `[]` になります。
- **`apply(base, ops) -> Frame`**:
  - `base` に `DrawOp` 列を適用して新しい `Frame` を返します。範囲外の `DrawOp` や不正な `Frame` は安全に無視されます。
  - リサイズ後の差分を適用するときは、新しいサイズの空フレーム `frame(new_w, new_h)` を `base` に渡してください。
- **`ansi(old, f, color) -> String`**:
  - 全面描画時は画面クリア `\u{1b}[2J` を先頭に付け、各 `DrawOp` の開始座標へカーソル移動 `\u{1b}[y;xH` を行います。
  - `color` が `true` のとき、スタイルが変わったセルだけ SGR コードを出力し、各 `DrawOp` の末尾で `\u{1b}[0m` をリセットします。`color` が `false`（`NO_COLOR` 等）では色指定を一切出力しません。
- **`plain(f) -> String`**:
  - 各行のセル文字を改行 `\n` 区切りで連結したプレーン文字列を返します。すべての文字は `safe` により制御文字が無害化されます。

## 端末を使わないヘッドレステスト

Maku の最大の特長は、端末や疑似端末（PTY）を立ち上げずにアプリ全体を `@test` で検証できる点です。

### `memory` と `memory_with`

`memory`（標準 `Model` 用）と `memory_with`（任意の状態型 `T` 用）は、初期状態と `Array[Event]` を受け取り、`Memory[T] { model, frames, changes }` を返します。

- `frames[0]` が初期フレーム、`changes[0]` が `diff(None, frames[0])` です。
- `Redraw` が発行されるたびに新しい `Frame` と直前フレームとの `diff` が末尾へ追記されます。
- `Exit` を受け取ると残りのイベントは処理されずに停止します。

```shiki
import maku as m

@test fn navigation_and_diff() {
  let initial = m.Model { rows: [["甲", "A"], ["乙", "B"], ["丙", "C"]], w: 12, h: 3, .. }
  let log = m.memory(initial, [m.Key("down"), m.Key("j"), m.Key("up"), m.Resize(4, 1), m.Quit, m.Key("j")])

  assert log.model.selected == 1
  assert m.plain(m.view(log.model)) == ">  B\n"

  // 同サイズのフレーム間では差分適用が次のフレームと完全一致する
  for i in 1..<4 {
    assert m.apply(log.frames[i - 1], log.changes[i]) == log.frames[i]
  }
  // リサイズ後は新しいサイズの空フレームへ適用して一致する
  assert m.apply(m.frame(4, 1), log.changes[4]) == log.frames[4]
}
```

独自の状態型は `memory_with` でそのままテストできます。

```shiki
@test fn custom_counter() {
  let log = m.memory_with(
    0,
    [m.Tick, m.Tick],
    fn(n: Int, ev: m.Event) { (n + 1, [m.Redraw]) },
    fn(n: Int) { m.label(m.frame(1, 1), m.Rect { w: 1, h: 1, .. }, n.to_string(), m.Style { .. }) },
  )
  assert m.plain(log.frames[2]) == "2\n"
  assert log.model == 2
}
```

### `memory_effects` で非同期コマンドを模擬する

`memory_with` は `Command.Request` に対する応答を生成しません。非同期コマンドの往復まで含めてテストしたい場合は `memory_effects` を使い、`execute: fn(String) -> Option[Event]` で模擬応答を返します。`Some(ev)` を返すと、次のイベントとして即座に処理されます。

```shiki
@test fn memory_requests() {
  let log = m.memory_effects(
    0,
    [m.Tick],
    fn(n: Int, ev: m.Event) -> (Int, Array[m.Command]) {
      if ev == m.Tick { (1, [m.Redraw, m.Request("save")]) } else { (2, [m.Redraw]) }
    },
    fn(n: Int) { m.frame(n, 1) },
    fn(name: String) { Some(m.Key(name)) },
  )
  assert log.frames.len() == 3 && log.frames[1].w == 1 && log.frames[2].w == 2
}
```

## Linux 疑似端末（PTY）統合テスト

実端末の cbreak モード復元、`SIGINT` / `SIGTSTP` / `SIGCONT`、ウィンドウリサイズ、`/dev/full` 書込失敗、日本語入力・64 KiB 貼り付け境界・マウスクリックを含めて検証する場合は、リポジトリ直下で `tests/terminal.py` を実行します。

```sh
python3 -m pip install pexpect==4.9.0 ptyprocess==0.7.0
python3 tests/terminal.py
```

また `examples/plain` に対するパイプ出力の疎通確認は次の 1 行で行えます。

```sh
(cd examples/plain && printf 'down\nq\n' | shiki run | grep '> 試料 B')
```
