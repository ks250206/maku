# maku（幕）

A terminal UI architecture for Shiki with pure state updates and incremental rendering.

状態の更新と画面の描画を分け、端末がなくても操作と表示をテストできるTUIライブラリです。最初のサンプルは、日本語の表を上下キーで選択できるビューアです。

## 使い方

[Shiki 0.10.0（28ed34b）](https://github.com/ks250206/shiki-lang/tree/28ed34bf66755b93d4086dff5d32be8eec4098b1) の Linux Interpreter で確認しています。CLI を PATH に置き、このリポジトリで `shiki test` を実行してください。利用側のプロジェクトからは `shiki add maku --path ../maku` で追加できます。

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
