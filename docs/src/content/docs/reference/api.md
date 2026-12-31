---
title: API リファレンス
description: Maku（src/lib.shiki）が公開するすべての型・列挙型・関数の完全なリファレンスです。
---

Maku `0.2.0`（`src/lib.shiki`）が `pub` として公開しているすべての型（14 種）と関数（50 種）をカテゴリ別にまとめています。利用側からは `import maku` または `import maku as m` で読み込みます。

## 公開型・列挙型

### 座標・スタイル・バッファ

#### `Rect`

```shiki
pub struct Rect {
  pub x: Int = 0,
  pub y: Int = 0,
  pub w: Int,
  pub h: Int,
}
```

左上原点 `(0, 0)` の矩形領域を端末セル単位で表します。

#### `Style`

```shiki
pub struct Style {
  pub fg: Int = -1,
  pub bg: Int = -1,
  pub bold: Bool = false,
}
```

セルの前景色 `fg`・背景色 `bg`・太字 `bold` を表します。`-1` はデフォルト色、`0..7` は基本 8 色、`8..255` は 256 色パレット、`rgb` の戻り値（`16777216..33554431`）は 24-bit TrueColor です。

#### `Theme`

```shiki
pub struct Theme {
  pub normal: Style = Style.default(),
  pub active: Style = Style { fg: 0, bg: 6, bold: true },
  pub muted: Style = Style { fg: 8, .. },
  pub accent: Style = Style { fg: 6, bold: true, .. },
}
```

ウィジェット群で共通利用する 4 役割のスタイルセットです。

#### `Cell`

```shiki
pub struct Cell {
  pub glyph: String,
  pub width: Int,
  pub style: Style,
}
```

フレーム上の 1 セルです。全角など幅 2 文字の 2 セル目は `Cell { glyph: "", width: 0, style }` として記録されます。

#### `Frame`

```shiki
pub struct Frame {
  pub w: Int,
  pub h: Int,
  pub cells: Array[Cell],
}
```

幅 `w`、高さ `h`、行優先で `w * h` 個の `Cell` を持つ画面バッファです。

#### `DrawOp`

```shiki
pub struct DrawOp {
  pub x: Int,
  pub y: Int,
  pub cells: Array[Cell],
}
```

行 `y` の列 `x` から連続して書き換えるセル列を表す差分描画命令です。

### イベント・コマンド・状態・テスト記録

#### `Event`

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

入力および制御イベントです。`Mouse(x, y, button)` の座標は 0 始まり、ホイール上は `64`、ホイール下は `65`、左クリックは `0` です。

#### `Command`

```shiki
pub enum Command {
  Exit,
  Redraw,
  Request(String),
}
```

状態更新関数がランナーへ返す命令です。`Exit` で終了、`Redraw` で再描画、`Request(name)` で非同期効果の実行を要求します。

#### `Model`

```shiki
pub struct Model {
  pub rows: Array[Array[String]],
  pub selected: Int = 0,
  pub w: Int,
  pub h: Int,
}
```

標準の表ビューア用モデルです。`view`・`update`・`run`・`memory` と組み合わせて使います。

#### `Memory[T]`

```shiki
pub struct Memory[T] {
  pub model: T,
  pub frames: Array[Frame],
  pub changes: Array[Array[DrawOp]],
}
```

ヘッドレス実行（`memory` / `memory_with` / `memory_effects`）の結果です。最終状態 `model`、初期フレームを含む全フレーム履歴 `frames`、各フレームに対応する差分列 `changes` を保持します。

### ウィジェット状態型

#### `Editor`

```shiki
pub struct Editor {
  pub value: String,
  pub cursor: Int,
  pub multiline: Bool,
}
```

単一行・複数行テキスト入力の状態です。`cursor` はクラスタ（書記素単位）インデックスです。

#### `TreeNode`

```shiki
pub struct TreeNode {
  pub name: String,
  pub children: Array[TreeNode] = [],
}
```

ツリー表示用の階層ノードです。

#### `TreeRow`

```shiki
pub struct TreeRow {
  pub label: String,
  pub path: Array[Int],
  pub branch: Bool,
}
```

`tree_rows` が生成する平坦化済みの 1 行です。`label` にはインデントと開閉記号（`"- "` / `"+ "` / `"  "`）が含まれ、`path` はルートからの添字列、`branch` は子を持つかを表します。

#### `Picker`

```shiki
pub struct Picker {
  pub entries: Array[String],
  pub selected: Int,
}
```

ディレクトリ一覧と現在の選択位置を保持するファイル選択状態です。エントリが空のとき `selected` は `-1` になります。

---

## レイアウト・フレーム・色

| 関数 | シグネチャと説明 |
|---|---|
| `frame` | `pub fn frame(w: Int, h: Int) -> Frame`<br/>空白セルで満たされた `w × h` の `Frame` を作成します。負の寸法は `0` に丸められます。 |
| `split` | `pub fn split(r: Rect, tracks: Array[Int], vertical: Bool) -> Array[Rect]`<br/>`r` を縦（`vertical: true`）または横（`false`）に分割します。`tracks` の `>= 0` は固定セル数、`< 0` は絶対値を重みとして残余を配分し、端数は先頭側の重み付きトラックから 1 セルずつ配ります。 |
| `grid` | `pub fn grid(r: Rect, columns: Array[Int], rows: Array[Int]) -> Array[Rect]`<br/>`rows` で縦分割した各行を `columns` で横分割し、行優先の `Array[Rect]` を返します。 |
| `rgb` | `pub fn rgb(red: Int, green: Int, blue: Int) -> Result[Int, String]`<br/>各成分 `0..255` から 24-bit TrueColor 用の色整数（`16777216 + r*65536 + g*256 + b`）を返します。範囲外は `Err("color outside 0..255")` です。 |
| `hit` | `pub fn hit(r: Rect, x: Int, y: Int) -> Bool`<br/>点 `(x, y)` が矩形 `r` の内側にあるとき `true` を返します。 |

---

## 描画・ウィジェット

すべての描画関数は不変の `Frame` を受け取り、更新済みの新しい `Frame` を返します。

### テキスト・枠・表・一覧

| 関数 | シグネチャと説明 |
|---|---|
| `write_with` | `pub fn write_with(f: Frame, r: Rect, s: String, style: Style, measure: fn(String) -> Int) -> Frame`<br/>任意の表示幅関数 `measure` を用いて文字列 `s` を `r` の先頭行に書き込みます。制御文字の無害化、結合文字・ZWJ・国旗ペアのクラスタ化、全角境界の保護を行います。 |
| `label` | `pub fn label(f: Frame, r: Rect, s: String, style: Style) -> Frame`<br/>`std.text.display_width` を幅関数に指定した `write_with` のラッパーです。 |
| `border` | `pub fn border(f: Frame, area: Rect, style: Style) -> Frame`<br/>`area` をフレーム内にクリップした領域へ `+---+` / `\|   \|` 枠を描画します。クリップ後の幅または高さが 2 未満なら変更しません。 |
| `table` | `pub fn table(f: Frame, r: Rect, rows: Array[Array[String]], selected: Int) -> Frame`<br/>先頭 2 セルを選択マーク `> ` に割り当て、残りの幅を最大列数で均等分割して表を描画します。選択行は `Style { fg: 0, bg: 6, bold: true }` で強調され、高さ超過時は自動スクロールします。 |
| `list_view` | `pub fn list_view(f: Frame, r: Rect, items: Array[String], selected: Int) -> Frame`<br/>各要素を 1 列の行に変換して `table` で一覧描画します。 |

### フォーム・選択コントロール

| 関数 | シグネチャと説明 |
|---|---|
| `input` | `pub fn input(f: Frame, r: Rect, e: Editor, focused: Bool, theme: Theme) -> Frame`<br/>`Editor` の内容を描画します。フォーカス時はカーソル位置を `theme.active` で強調し、単一行の横スクロールおよび複数行の縦スクロールを自動調整します。 |
| `button` | `pub fn button(f: Frame, r: Rect, s: String, focused: Bool, t: Theme) -> Frame`<br/>`"[ " + s + " ]"` を描画します（`focused` 時は `t.active`、非フォーカス時は `t.normal`）。 |
| `checkbox` | `pub fn checkbox(f: Frame, r: Rect, s: String, checked: Bool, focused: Bool, t: Theme) -> Frame`<br/>`"[x] " + s` または `"[ ] " + s` を描画します。 |
| `radios` | `pub fn radios(f: Frame, r: Rect, items: Array[String], selected: Int, t: Theme) -> Frame`<br/>選択行を `"(*) "`（`t.accent`）、非選択行を `"( ) "`（`t.normal`）で縦に描画し、高さ超過時は自動スクロールします。 |
| `tabs` | `pub fn tabs(f: Frame, r: Rect, items: Array[String], selected: Int, t: Theme) -> Frame`<br/>`items` を横方向に均等分割して並べ、選択タブを `t.active` で強調します。 |
| `select` | `pub fn select(f: Frame, r: Rect, options: Array[String], selected: Int, expanded: Bool, t: Theme) -> Frame`<br/>`select_focused` を `focused: true` で呼び出します。 |
| `select_focused` | `pub fn select_focused(f: Frame, r: Rect, options: Array[String], selected: Int, expanded: Bool, focused: Bool, t: Theme) -> Frame`<br/>1 行目に `"+ "`（展開時は `"- "`）と現在値を描画し、`expanded && r.h >= 2` のとき 2 行目以降に `radios` で候補を展開します。 |

### インジケーター・ログ・ダイアログ・グラフ

| 関数 | シグネチャと説明 |
|---|---|
| `progress` | `pub fn progress(f: Frame, r: Rect, ratio: F64, t: Theme) -> Frame`<br/>`ratio`（`0.0..1.0` にクランプ）に応じて完了セルを `"#"`（`t.accent`）、未完セルを `"-"`（`t.muted`）で描画します。非有限値や `r.w <= 0` では無変更です。 |
| `spinner` | `pub fn spinner(f: Frame, r: Rect, tick: Int, t: Theme) -> Frame`<br/>`nonnegative(tick) % 4` に対応する `"\|"`, `"/"`, `"-"`, `"\\"` を `t.accent` で描画します。 |
| `scrollbar` | `pub fn scrollbar(f: Frame, r: Rect, offset: Int, total: Int, t: Theme) -> Frame`<br/>`total > r.h` のとき、軌道 `"\|"`（`t.muted`）とつまみ `"#"`（`t.accent`）を縦方向に描画します。 |
| `log_view` | `pub fn log_view(f: Frame, r: Rect, lines: Array[String], offset: Int, t: Theme) -> Frame`<br/>`offset` を有効範囲に収めて `lines` を表示します。`lines.len() > r.h` の場合は右端 1 列に自動で `scrollbar` を描画します。 |
| `dialog` | `pub fn dialog(f: Frame, r: Rect, title: String, lines: Array[String], t: Theme) -> Frame`<br/>`r.w >= 3 && r.h >= 3` のとき、内部を空白で塗りつぶし、`border`（`t.accent`）、上辺の `title`（`t.active`）、本文 `log_view` を重ねて描画します。 |
| `sparkline` | `pub fn sparkline(f: Frame, r: Rect, xs: Array[F64], t: Theme) -> Frame`<br/>`xs`（幅超過時は末尾 `r.w` 要素）を `▁▂▃▄▅▆▇█` の 8 段階で 1 行に描画します。非有限値は空白になります。 |
| `chart` | `pub fn chart(f: Frame, area: Rect, data: Array[F64], t: Theme) -> Frame`<br/>`data`（幅超過時は末尾 `r.w` 要素）を縦棒グラフ（`"#"`）で描画します。`0.0` 基準のベースラインから正値は上へ `t.accent`、負値は下へ `t.muted` で描きます。 |

### ツリー・ファイル選択

| 関数 | シグネチャと説明 |
|---|---|
| `tree_rows` | `pub fn tree_rows(nodes: Array[TreeNode], open: Array[Array[Int]]) -> Array[TreeRow]`<br/>展開中パス `open` に従って `TreeNode` の木構造を表示用の平坦な `Array[TreeRow]` へ展開します。 |
| `toggle_branch` | `pub fn toggle_branch(open: Array[Array[Int]], row: TreeRow) -> Array[Array[Int]]`<br/>`row.branch` が `true` のとき、`open` における `row.path` の有無を切り替えた新しい配列を返します。 |
| `tree` | `pub fn tree(f: Frame, r: Rect, rows: Array[TreeRow], selected: Int) -> Frame`<br/>`TreeRow.label` を `list_view` で描画します。 |
| `files` | `pub async fn files(dir: String) -> Result[Array[String], String] effects { Async, FileSystem }`<br/>ディレクトリ `dir` のエントリ一覧を取得し、昇順にソートして返します。読取ポリシーが必要です。 |
| `picker` | `pub async fn picker(dir: String) -> Result[Picker, String] effects { Async, FileSystem }`<br/>`files(dir)` を読み込み、初期選択 `0`（空なら `-1`）の `Picker` を返します。 |
| `pick` | `pub fn pick(p: Picker, ev: Event) -> (Picker, Option[String])`<br/>`choose` で選択位置を更新し、`ev` が `Key("enter")` または `Key("")` のとき選択中のエントリを `Some(name)` として返します。 |

---

## 入力・操作・編集ヘルパー

| 関数 | シグネチャと説明 |
|---|---|
| `parse_event` | `pub fn parse_event(line: String) -> Event`<br/>1 行テキストを `Event` へ変換します（`tick`, `quit`, `paste ...`, `key ...`, `size w h`, `mouse x y b`, それ以外は `Key`）。 |
| `focus` | `pub fn focus(current: Int, areas: Array[Rect], ev: Event) -> Int`<br/>`Tab` / `Shift+Tab` または左クリック `Mouse(x, y, 0)` でフォーカス対象の添字を更新します。`areas` が空なら `-1`。 |
| `activate` | `pub fn activate(ev: Event, area: Rect, focused: Bool) -> Bool`<br/>フォーカス中の `enter` / `" "` / `""`、または `area` 内での左クリック `Mouse(x, y, 0)` で `true` を返します。 |
| `binding` | `pub fn binding(key: String, bindings: Array[(String, String)]) -> String`<br/>`bindings` の先頭から `key` に一致するアクション名を返し、見つからなければ `key` をそのまま返します。 |
| `choose` | `pub fn choose(current: Int, n: Int, ev: Event) -> Int`<br/>`0..<n` の範囲で選択肢を移動します（`left`/`up`/`k`/ホイール上 `64`、`right`/`down`/`j`/ホイール下 `65`、`home`、`end`）。`n <= 0` なら `-1`。 |
| `editor` | `pub fn editor(value: String, multiline: Bool) -> Editor`<br/>改行を正規化し（`multiline: false` では空白に置換）、カーソルを末尾へ配置した `Editor` を作成します。 |
| `edit` | `pub fn edit(e: Editor, ev: Event) -> Editor`<br/>`Key` と `Paste` に応じてクラスタ単位でカーソル移動・文字挿入・削除を行った新しい `Editor` を返します。複数行の `up`/`down` は表示列幅を基準に移動します。 |

---

## 標準モデル・差分描画・シリアライズ

| 関数 | シグネチャと説明 |
|---|---|
| `view` | `pub fn view(m: Model) -> Frame`<br/>`Model` を `frame(m.w, m.h)` 全面の `table` として描画します。 |
| `update` | `pub fn update(m: Model, ev: Event) -> (Model, Array[Command])`<br/>標準表モデルの更新関数です。`q` / `Quit` で `[Exit]`、`down`/`j`/`\u{1b}[B`・`up`/`k`/`\u{1b}[A`・マウスホイール/左クリックで選択移動、`Resize` で寸法更新を行い `[Redraw]` を返します。 |
| `diff` | `pub fn diff(old: Option[Frame], f: Frame) -> Array[DrawOp]`<br/>直前フレーム `old` と `f` を比較し、変更された連続セル列を `DrawOp` 配列として返します。初回（`None`）およびサイズ変更時は全面を返します。 |
| `apply` | `pub fn apply(base: Frame, ops: Array[DrawOp]) -> Frame`<br/>`base` へ `ops` を順に適用した新しい `Frame` を返します。範囲外の `DrawOp` や不正 `Frame` は無視します。 |
| `plain` | `pub fn plain(f: Frame) -> String`<br/>`Frame` を改行区切りのプレーンテキストへ変換します。すべてのセル文字は制御文字を無害化します。 |
| `ansi` | `pub fn ansi(old: Option[Frame], f: Frame, color: Bool) -> String`<br/>`diff(old, f)` の結果を ANSI エスケープ列へ変換します。全面描画時は `\u{1b}[2J` を先頭に付与し、`color: true` では変更時のみ SGR 色指定と末尾リセット `\u{1b}[0m` を出力します。 |

---

## ヘッドレステストとランナー

### ヘッドレステスト（純粋実行）

| 関数 | シグネチャと説明 |
|---|---|
| `memory` | `pub fn memory(initial: Model, events: Array[Event]) -> Memory[Model]`<br/>標準の `update` と `view` で `events` をメモリ内実行し、`Memory[Model]` を返します。 |
| `memory_with` | `pub fn memory_with[T](initial: T, events: Array[Event], step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Memory[T]`<br/>任意の状態型 `T` で `events` を実行します。`Request` に対する応答イベントは生成しません。 |
| `memory_effects` | `pub fn memory_effects[T](initial: T, events: Array[Event], step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame, execute: fn(String) -> Option[Event]) -> Memory[T]`<br/>`Request(name)` ごとに `execute(name)` を呼び、`Some(ev)` が返れば次のイベントとして処理します。 |

### 実端末・ストリームランナー

| 関数 | シグネチャと説明 |
|---|---|
| `run` | `pub async fn run(initial: Model, interactive: Bool) -> Result[Unit, String] effects { Async, Console }`<br/>標準の `update` と `view` を使って `run_with` を実行します。 |
| `run_with` | `pub async fn run_with[T](initial: T, interactive: Bool, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Result[Unit, String] effects { Async, Console }`<br/>`interactive && cli.is_terminal("stdout")` が真なら ANSI 差分出力、そうでなければプレーン出力でイベントループを実行します。`Request` が返るとエラーになります。 |
| `run_effects` | `pub async fn run_effects[T](initial: T, interactive: Bool, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame, execute: async fn(String) -> Result[Event, String] effects { Async \| e }) -> Result[Unit, String] effects { Async, Console \| e }`<br/>`Redraw` のフレームを出力・フラッシュしてから `Request` を `execute` で直列実行し、返却 `Event` をキューへ積むイベントループを実行します。`NO_COLOR` 時は色指定を自動省略します。 |
| `run_plain` | `pub async fn run_plain[T, R: Reader, W: Writer](initial: T, reader: R, writer: W, step: fn(T, Event) -> (T, Array[Command]), render: fn(T) -> Frame) -> Result[T, String] effects { Async }`<br/>端末判定を行わず、任意の `Reader` / `Writer` に対して制御列なしの完全なプレーンフレームのみを書き出します。終了時の最終状態 `T` を返します。`Request` が返るとエラーになります。 |
