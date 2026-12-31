---
title: レイアウトとウィジェット
description: 画面バッファ Frame・Rect 分割・日本語の表示幅・スタイルと 24bit カラー・各種ウィジェットの使い方を解説します。
---

Maku の描画関数はすべて**不変の `Frame` を受け取って新しい `Frame` を返す純粋関数**です。画面を矩形領域 `Rect` に分割し、必要な部品を順番に重ねて 1 枚の `Frame` を組み立てます。

## 画面バッファと座標系

- **`Rect`**: 左上を原点 `(0, 0)` とし、端末セル単位で位置 `(x, y)` と寸法 `(w, h)` を表します。`x` と `y` の既定値は `0` です。
- **`Frame`**: 幅 `w`、高さ `h`、長さ `w * h` の `cells: Array[Cell]` を保持する 2 次元セルバッファです。`frame(w, h)` で空白セルで初期化された `Frame` を作成します（負の寸法は `0` に丸められます）。
- **`Cell`**: `glyph: String`、`width: Int`、`style: Style` を持ちます。全角文字など幅 2 の文字を置くと、右隣のセルには継続セル `Cell { glyph: "", width: 0, style }` が自動で記録されます。

不正な `Frame`（`w < 0`、`h < 0`、`cells.len() != w * h` など）や画面外の `Rect` を渡してもパニックせず安全に元の `Frame` を返します。

## レイアウト分割：`split` と `grid`

### `split`：固定セル数と重み配分

`split(r, tracks, vertical)` は矩形 `r` を縦方向（`vertical: true`）または横方向（`vertical: false`）に分割します。`tracks: Array[Int]` の各要素は次の規則で解釈されます。

- **0 以上の値**: 固定セル数を優先的に確保します（残り領域を超える場合は残りセル数で切り詰めます）。
- **負の値**: 固定トラックを確保したあとの残余スペースを、絶対値の重み比で配分します。整数除算で生じた端数は、先頭側の重み付きトラックから 1 セルずつ割り当てます。

```shiki
import maku as m

// 横幅 9 を [重み1, 固定2, 重み1] で分割 -> 幅 4, 2, 3（端数 1 は先頭へ）
let cols = m.split(m.Rect { w: 9, h: 2, .. }, [-1, 2, -1], false)
assert cols[0].w == 4 && cols[1].w == 2 && cols[2].x == 6 && cols[2].w == 3

// 縦方向にヘッダ 1 行・本文（重み1）・詳細（重み2）・フッタ 1 行へ分割
let rows = m.split(m.Rect { w: 80, h: 24, .. }, [1, -1, -2, 1], true)
```

領域が不足しても親矩形をはみ出さず、後ろのトラックの幅または高さが `0` になります。

### `grid`：2 次元格子

`grid(r, columns, rows)` はまず `rows` で縦分割し、各行を `columns` で横分割して行優先（左上から右、次の行へ）の `Array[Rect]` を返します。

```shiki
// 12x4 を 2 列 × 2 行（4 領域）に分割
let areas = m.grid(m.Rect { w: 12, h: 4, .. }, [-1, -1], [1, -1])
// areas[0]: (0,0,6,1), areas[1]: (6,0,6,1), areas[2]: (0,1,6,3), areas[3]: (6,1,6,3)
```

## 日本語幅・結合文字・制御文字の扱い

テキスト描画の核となる `label` と `write_with` は、端末表示が崩れないように次の保護を行います。

- **表示幅の計算**: `label` は `std.text.display_width` を用いて各クラスタの表示幅（0 / 1 / 2）を求めます。絵文字など端末ごとの幅差を調整したい場合は `write_with(f, r, s, style, measure)` に独自の幅関数を渡せます。
- **全角文字の境界保護**:
  - 右端に 1 セルしか残っていない位置へ幅 2 の全角文字や国旗絵文字ペアを書くとき、文字を途中で分断せずそこで描画を打ち切ります。
  - 既存の全角文字の左側または右側（継続セル）へ半角文字を上書きした場合、残ったもう片側のセルを自動で空白に戻します。
- **結合文字と絵文字のクラスタ化**: 幅 0 の結合文字（例: `a\u{301}`）、ZWJ（`U+200D`）による幅 2 絵文字の結合、国旗の Regional Indicator ペア（例: `🇯🇵`）を 1 クラスタとして扱います。先頭に単独で現れた結合文字は無視されます。
- **制御文字の無害化**: `0..31` および `127..159` の制御文字（ESC `\u{1b}` など）は描画前に置換文字（U+FFFD）へ変換されます。データ中のエスケープ列が端末へそのまま抜けることはありません。

```shiki
import maku as m

let r = m.Rect { w: 4, h: 1, .. }
let s = m.Style { .. }

// "日"(2) + "A"(1) = 3 セル。残り 1 セルに "語"(2) は入らないため空白のまま
let a = m.label(m.frame(4, 1), r, "日A語", s)
assert m.plain(a) == "日A \n"
assert a.cells[1].width == 0

// 全角 "日" の左半分を "x" で上書きすると、右半分も自動で空白になる
let b = m.label(a, r, "x", s)
assert m.plain(b) == "x A \n"
```

## スタイル・色・テーマ

### `Style` と `rgb`

`Style` は前景色 `fg`・背景色 `bg`・太字 `bold` を持ちます。`fg` と `bg` の値域は次の 4 通りです。

| 値の範囲 | 意味 | 出力される ANSI SGR |
|---|---|---|
| `-1`（既定値） | 端末のデフォルト色 | 色指定なし |
| `0` 〜 `7` | 基本 8 色（黒・赤・緑・黄・青・マゼンタ・シアン・白） | `30..37` / `40..47` |
| `8` 〜 `255` | 256 色パレット | `38;5;n` / `48;5;n` |
| `rgb(r, g, b)` の戻り値 | 24-bit TrueColor（`16777216..33554431`） | `38;2;r;g;b` / `48;2;r;g;b` |

`rgb(red, green, blue)` は各成分が `0..255` の範囲内であることを検証し、`Result[Int, String]` を返します。範囲外なら `Err("color outside 0..255")` を返します。

```shiki
import maku as m

let violet = m.rgb(79, 59, 140).unwrap()
let accent = m.Style { fg: violet, bg: 220, bold: true }
```

### `Theme`

ウィジェットの多くは `Theme` を受け取り、役割ごとのスタイルを統一します。構造体リテラルの省略記法 `m.Theme { .. }` で既定テーマを使えます。

| フィールド | 既定値 | 主な用途 |
|---|---|---|
| `normal` | `Style.default()` | 通常テキスト、非選択項目、背景クリア |
| `active` | `Style { fg: 0, bg: 6, bold: true }` | フォーカス中のボタン・入力カーソル・選択タブ・ダイアログ見出し |
| `muted` | `Style { fg: 8, .. }` | プログレスバーの未達部分、スクロールバーの軌道、負値の棒グラフ |
| `accent` | `Style { fg: 6, bold: true, .. }` | 枠線、スピナー、進捗、スクロールつまみ、スパークライン、正値の棒グラフ |

## ウィジェット一覧

### 基本描画・枠・表・一覧

- **`label(f, r, s, style)` / `write_with(f, r, s, style, measure)`**: 1 行テキストを領域 `r` に書き込みます。
- **`border(f, area, style)`**: `+---+` / `|   |` による ASCII 罫線枠を描画します（`w < 2` または `h < 2` なら無変更）。
- **`table(f, r, rows, selected)`**: 左端 2 セルを選択インジケーター（`> `）に確保し、残りの幅を最大列数で均等分割して表を描画します。選択行が表示高さ `r.h` を超える場合は自動で縦スクロールします。
- **`list_view(f, r, items, selected)`**: 1 列の `table` として一覧を描画します。

### テキスト編集：`Editor`・`editor`・`edit`・`input`

テキスト入力は状態 `Editor { value, cursor, multiline }` と更新 `edit`、描画 `input` に分かれています。

- `editor(value, multiline)`: 改行を `\n` に正規化し（単一行モードでは空白へ変換）、カーソルを末尾へ置いた `Editor` を作ります。
- `edit(e, ev)`: クラスタ（書記素）単位でカーソル移動と編集を行います。
  - 対応キー：`left` / `right` / `home` / `end` / `backspace` / `delete`、複数行モードでの `up` / `down` / `enter`（または空文字 `""`）、単一表示文字、および `Paste(s)`。
  - 複数行の上下移動は文字数ではなく**表示列（`display_width` の累計）**を基準に最も近い位置へ移動します。
  - 制御文字（`\t`、`\u{1b}`、`\u{7f}` など）はそのまま入力されません。
- `input(f, r, e, focused, theme)`: フォーカス中はカーソル位置のクラスタ（末尾では空白）を `theme.active` で強調し、入力幅が `r.w` を超える場合はカーソルが見えるように自動で横スクロール（複数行では縦スクロールも）します。

```shiki
import maku as m

let e0 = m.editor("東京", false)
let e1 = m.edit(m.edit(e0, m.Key("left")), m.Paste("a b"))
assert e1.value == "東a b京" && e1.cursor == 4

let f = m.input(m.frame(8, 1), m.Rect { w: 8, h: 1, .. }, e1, true, m.Theme { .. })
```

### フォームと選択コントロール

- **`button(f, r, s, focused, t)`**: `[ ラベル ]` を描画します。`focused` が `true` のとき `t.active` になります。
- **`checkbox(f, r, s, checked, focused, t)`**: `[x] ラベル` または `[ ] ラベル` を描画します。
- **`radios(f, r, items, selected, t)`**: 選択行を `(*) `（`t.accent`）、非選択行を `( ) ` で縦に並べ、高さ超過時は自動スクロールします。
- **`select(f, r, options, selected, expanded, t)` / `select_focused(..., focused, t)`**: 先頭行に `+ 選択値`（展開時は `- 選択値`）を表示し、`expanded && r.h >= 2` のとき 2 行目以降に `radios` で候補を展開します。`select` は `focused: true` の省略形です。
- **`tabs(f, r, items, selected, t)`**: `items` を横方向に均等分割し、選択タブを `t.active` で強調します。

### 状態表示・スクロール・ダイアログ

- **`progress(f, r, ratio, t)`**: `0.0..1.0` の比率に応じて完了部分を `#`（`t.accent`）、未完部分を `-`（`t.muted`）で描きます。`NaN` や無限大では無変更です。
- **`spinner(f, r, tick, t)`**: `tick % 4` に応じて `|`, `/`, `-`, `\` を切り替えます。
- **`scrollbar(f, r, offset, total, t)`**: `total > r.h` のとき、軌道 `|`（`t.muted`）とつまみ `#`（`t.accent`）を縦に表示します。
- **`log_view(f, r, lines, offset, t)`**: `offset` 行目から `lines` を表示します。行数が `r.h` を超える場合は右端 1 列に自動で `scrollbar` を配置します。
- **`dialog(f, r, title, lines, t)`**: `r` の内部を空白で塗りつぶしたうえで `border`、上辺タイトル（`t.active`）、本文 `log_view` を重ねてモーダル枠を描画します（`r.w < 3` または `r.h < 3` のときは無変更）。

### ツリーとファイル選択

ツリー表示は階層データ `TreeNode` を平坦な `Array[TreeRow]` へ変換して描画します。展開状態は「ルートからの添字パス配列 `Array[Array[Int]]`」として純粋な値で保持します。

```shiki
import maku as m

let nodes = [
  m.TreeNode { name: "src", children: [m.TreeNode { name: "lib.shiki", .. }] },
  m.TreeNode { name: "README.md", .. },
]
let closed = m.tree_rows(nodes, [])
let open = m.toggle_branch([], closed[0])
let rows = m.tree_rows(nodes, open)
// rows[0].label == "- src", rows[1].label == "  " + "  lib.shiki", rows[1].path == [0, 0]
let f = m.tree(m.frame(20, 4), m.Rect { w: 20, h: 4, .. }, rows, 1)
```

ディレクトリのファイル選択には `files`、`picker`、`pick` を使います（`files` と `picker` は `effects { Async, FileSystem }` が必要です）。

```shiki
let p = await m.picker(".")?
let (p2, chosen) = m.pick(p, m.Key("down"))
let (p3, selected_file) = m.pick(p2, m.Key("enter"))
// selected_file は Option[String]
```

### データ可視化：`sparkline` と `chart`

- **`sparkline(f, r, xs, t)`**: `Array[F64]` を 8 段階ブロック文字 `▁▂▃▄▅▆▇█` で 1 行に描画します。データ数が幅 `r.w` を超える場合は末尾の `r.w` 点が表示されます。非有限値（`NaN` / 無限大）は空白として描画され、極端に大きいレンジ（`-1.0e308..1.0e308`）でもオーバーフローしません。
- **`chart(f, area, data, t)`**: `Array[F64]` を縦棒グラフ（`#`）で描画します。`0.0` を含む範囲から自動でベースライン行を計算し、正の値は上方向へ `t.accent`、負の値は下方向へ `t.muted` で伸びます。データ数が幅を超える場合は末尾の要素が使われます。
