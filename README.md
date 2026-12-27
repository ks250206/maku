# maku（幕）

A terminal UI architecture for Shiki with pure state updates and incremental rendering.

状態の更新と画面の描画を分け、端末がなくても操作と表示をテストできるTUIライブラリです。最初のサンプルは、日本語の表を上下キーで選択できるビューアです。

## 使い方

[Shiki 0.13.0 開発版（51c83cb）](https://github.com/ks250206/shiki-lang/tree/51c83cb45101867aadb9c1361a2b77a87b8ce948) の Linux Interpreter で確認しています。CLI を PATH に置き、このリポジトリで `shiki test` を実行してください。利用側のプロジェクトからは `shiki add maku --path ../maku` で追加できます。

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
- 標準ストリームで色を使わない場合は [run_plain](examples/plain/src/main.shiki) を使えます。端末・標準入力を使うランナーは Shiki の Interpreter で実行してください。単キー入力には Rust アダプターまたは Python 3 の POSIX アダプターを使用します。
- [描画テスト](tests/widgets.shiki) は入力、差分、カラー出力、チャートなどを検証します。結合文字と一部の絵文字は複数のコードポイントをまとめますが、全ての書記素や端末で同一表示になる保証はありません。

### 入力と再描画の境界

- 貼り付けは終端まで一つの入力です。65,536 バイト以上は操作に変換せず全体を破棄します。端末が一時停止しても貼り付けの終了を待ちます。
- 複数行の上下移動は表示列を基準にします。表示領域に収まらない全角文字や国旗のペアは途中で切りません。範囲外の DrawOp は無視します。
- run_effects は Redraw のフレームを出力してから Request を実行します。テストで応答を模擬する場合は memory_effects にコマンド名から Option[Event] を返す関数を渡します。memory_with は応答を生成しません。
- select_focused で選択欄のフォーカスを指定できます。chart と sparkline は幅を超えたとき末尾を表示します。

## 入力とバックグラウンド処理

単キー入力を使う場合、Rust と Cargo があれば次の手順で Python なしで起動できます。Shiki CLI を PATH に置いてください。

~~~sh
cargo run --locked --manifest-path terminal/Cargo.toml -- examples/viewer
~~~

Rust アダプターは crossterm でキー、マウス、貼り付け、サイズ変更、250 ms 間隔の Tick を送ります。Ctrl+C で終了します。端末以外では行入力に切り替えます。POSIX の一時停止・再開が必要なら既存の Python アダプターを使用してください。

- `background(ui, worker)` は2つの非同期関数を同時に実行し、先に完了した側がもう一方をキャンセルします。作業側が完了すれば true、画面側が完了すれば false、失敗時は Err です。`notify` は総数、完了数、メッセージを容量16のチャネルに送ります。画面側で受け取ってください。キャンセルが必要な長い計算では途中で非同期処理を挟みます。[動作例](examples/background/src/main.shiki)
- `virtual_table` は表示範囲の行だけコールバックで取得します。先頭と選択位置は0始まりです。`query_rows` はメモリ上の行を検索・絞り込み・文字列順ソートし、元の行番号を返します。列番号が負なら元の順序を保ちます。
- `validate_field` で必須・最大長・数値を検査し、`remap` でキー操作を変更します。`flex` は各要素の基本幅または高さと間隔を確保してから残りを重みで配分します。
- `navigate` はページ履歴とモーダルを扱います。Back で最前面のモーダルを閉じ、モーダルがなければ前のページに戻ります。
- `markdown` で見出し、リスト、引用、コードなどを行単位で表示します。`highlight` は空白区切りの Shiki キーワードと行コメントを色分けします。[利用例](tests/application.shiki)

## API と互換性

[公開 API 一覧](API.md) と [変更履歴](CHANGELOG.md) を参照してください。既存の Result 戻り値を保ち、必要な箇所で `context("load", result)` を使うと、ライブラリ名、操作名、元のエラーを持つ Failure に変換できます。

`shiki test` でテストを実行します。`python tools/quality.py` は API 一覧と実装の一致を検査し、[性能測定用の例](examples/performance/src/main.shiki) を Interpreter で測定します。中央値が設定した上限を超えると失敗します。実行環境の差を考慮した粗い検査です。公開 API の変更時は互換性と移行方法を確認して変更履歴に記載し、`python tools/quality.py --update` で一覧を更新します。将来廃止する API は削除前に代替手段を案内します。
