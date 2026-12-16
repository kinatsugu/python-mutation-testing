# poodle の書き方

poodle は既定で並列に実行するツールです。ワーカーの数は（CPU の数 − 1）です。この検証では38個のミュータントを6秒台で調べました。

## 入れる

```sh
pip install poodle
```

## 設定する

`poodle.toml` か、`pyproject.toml` の `[tool.poodle]` に書きます。両方あれば `poodle.toml` を使います。

```toml
[tool.poodle]
source_folders = ["src"]
runner_opts = { command_line = "pytest -x --assert=plain -o pythonpath='{PYTHONPATH}' tests" }
```

- `source_folders` にはミュータントを作る対象のフォルダを書きます。
- `runner_opts.command_line` にはテストを実行するコマンドを書きます。`{PYTHONPATH}` は、poodle がミュータントを入れたコピーの場所に置き換えます。

## 実行する

```sh
poodle                        # 設定ファイルを自動で探して実行する
poodle -c poodle.toml         # 設定ファイルを指定する
poodle -w 2                   # ワーカーの数を2にする
```

## 結果を見る

実行の最後に、見逃したミュータントの差分が並びます。`Mutant Not Found` と出たものが見逃しです。

```sh
poodle --html poodle-report   # poodle-report/ に HTML
poodle --json poodle.json     # JSON（summary に found、not_found などの件数）
poodle -q                     # 出力を減らす
```

## 見逃しを除外する

行の末尾にコメントを書きます。どちらの書き方でも除外できます。

```python
def total(subtotal: int, rank: str = "none") -> int:  # pragma: no mutate
def total(subtotal: int, rank: str = "none") -> int:  # nomut
```

範囲で除外するときは `# nomut: start` と `# nomut: end` で囲みます。特定の種類だけを除外するときは `# nomut: String` のように種類の名前を書きます。

この検証では、既定値の行を除外するとミュータントが38個から37個に減り、スコアは100%になりました。

## CI で使う

`--fail_under` で、スコアが下限を下回ったら終了コードを0以外にできます。

```sh
poodle --fail_under 90
```

## つまずきやすい点

`pyproject.toml` の pytest の設定に `pythonpath = ["src"]` があるときは、注意が要ります。この設定があると、pytest は poodle が書き換えたコピーではなく、元の `src/` を import します。すると、すべてのミュータントが見逃しになり、スコアが0%になります。

テストのコマンドに `-o pythonpath='{PYTHONPATH}'` を付けて、pytest の設定を上書きしてください。上の設定例にはこれを入れてあります。
