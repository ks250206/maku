# maku（幕）

A terminal UI architecture for Shiki with pure state updates and incremental rendering.

状態の更新と画面の描画を分け、端末がなくても操作と表示をテストできるTUIライブラリです。最初のサンプルは、日本語の表を上下キーで選択できるビューアです。

## 使い方

[Shiki 0.13.0（4035eef）](https://github.com/ks250206/shiki-lang/tree/4035eef42f653e2b321ab59a91e9a6ecc896c72f) の Linux Interpreter で確認しています。CLI を PATH に置き、このリポジトリで `shiki test` を実行してください。利用側のプロジェクトからは `shiki add maku --path ../maku` で追加できます。

```sh
cd examples/viewer
shiki run
# POSIX 端末で矢印キーを使う場合
python3 terminal.py
```

行入力では `j` / `k` または `down` / `up` の後に Enter を押します。`q` で終了します。Python 標準ライブラリを使う POSIX アダプターは、端末の入力モード、単キー入力、サイズ変更、終了時の復元を担当します。リダイレクト時は行入力とプレーン表示に切り替わります。NO_COLOR で色指定を省けます。

## 端末を使わずにテストする

```shiki
import maku as m

@test fn choose() {
  let model = m.Model { rows: [["東京"], ["京都"], ["大阪"]], w: 12, h: 3, .. }
  let log = m.memory(model, [m.Key("down"), m.Key("down"), m.Key("up")])
  assert log.model.selected == 1
  assert m.apply(log.frames[2], log.changes[3]) == log.frames[3]
}
```

`memory_with` と `run_with` は任意の状態型に対応します。更新関数は状態と Event を受け取り、新しい状態と Command 配列を返します。Redraw は再描画、Exit は終了です。描画関数は状態から Frame を作ります。行入力では `size 80 24`、`tick`、`quit` もイベントに変換します。タイマーの起動は呼び出し側で行います。

- `split` は正の指定を固定セル数、負の指定を重みとして領域を分けます。例として `[2,-1,-2]` は2セルを確保し、残りを1対2に分けます。
- `label`、`border`、`list_view`、`table` で描画します。幅は std.text を使い、`write_with` で幅関数を交換できます。絵文字の表示幅は端末によって異なります。
- `diff` は初回とサイズ変更時に全面を返します。`apply` の適用先は新しいサイズの Frame にしてください。`ansi` と `plain` は出力用の文字列を作ります。

Linux の疑似端末テストはリポジトリ直下で `python3 -m pip install pexpect`、`python3 tests/terminal.py` の順に実行します。

[設計書](DESIGN.md) · [テスト](tests/core.shiki)

## 0.2 のフォーム

リポジトリ直下から起動します。

~~~sh
python3 examples/viewer/terminal.py examples/form --tick-ms 300
~~~

名前を入力し、Tab または Shift+Tab で移動します。通知の切替と確認は空白キー・Enter・マウスで操作できます。Esc で終了します。[フォームのコード](examples/form/src/main.shiki) は更新と描画の分離、選択中の部品、非同期コマンドの受け取り方を示します。

| 用途 | API |
|---|---|
| 編集 | editor、edit、input。multiline で複数行を有効にします。左右・上下・Home・End・Backspace・Delete に対応します |
| 選択 | button、checkbox、radios、select、tabs、choose、activate |
| 操作 | focus、binding、hit、grid。矩形の並び順でフォーカスを移動します |
| 表示 | progress、spinner、scrollbar、dialog、log_view、sparkline、chart |
| ツリー | tree_rows、toggle_branch、tree。展開状態は子の添字の配列で保持します |
| ファイル選択 | picker がディレクトリ内の一覧を取得し、pick が選択した要素を返します。読取ポリシーが必要です |
| 色 | Theme、Style、rgb。0〜255 はパレット色で、それ以外の直接色は rgb で作ります |

### 実行とテスト

- run_effects は Request に応じて利用側の非同期関数を呼び、戻り値を次の Event にします。実行中はイベント処理を待ちます。並列タスクのスケジューラは含みません。
- POSIX アダプターからは1キーずつ key、貼り付けは paste、座標は mouse x y button の形式で渡します。座標は0始まりです。貼り付けは64 KiB 未満で、改行は空白に変換します。行単位の入力では予約語を文字列として扱うために paste を使えます。
- 標準ストリームで色を使わない場合は [run_plain](examples/plain/src/main.shiki) を使えます。端末・標準入力を使うランナーは Shiki の Interpreter で実行してください。単キー入力は Python 3 の POSIX アダプターが必要です。
- [描画テスト](tests/widgets.shiki) は入力、差分、カラー出力、チャートなどを検証します。結合文字と一部の絵文字は複数のコードポイントをまとめますが、全ての書記素や端末で同一表示になる保証はありません。

### 入力と再描画の境界

- 貼り付けは終端まで一つの入力です。65,536 バイト以上は操作に変換せず全体を破棄します。端末が一時停止しても貼り付けの終了を待ちます。
- 複数行の上下移動は表示列を基準にします。表示領域に収まらない全角文字や国旗のペアは途中で切りません。範囲外の DrawOp は無視します。
- run_effects は Redraw のフレームを出力してから Request を実行します。テストで応答を模擬する場合は memory_effects にコマンド名から Option[Event] を返す関数を渡します。memory_with は応答を生成しません。
- select_focused で選択欄のフォーカスを指定できます。chart と sparkline は幅を超えたとき末尾を表示します。
