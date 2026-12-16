# mutmut の書き方

mutmut は4つの中で最も速いツールです。この検証では、26個のミュータントを2秒台で調べました。

## 入れる

```sh
pip install mutmut
```

## 設定する

`pyproject.toml` に書きます。

```toml
[tool.mutmut]
source_paths = ["src/shop/"]
```

- `source_paths` にはミュータントを作る対象のコードを書きます。書かないと、`src/` などを自動で探します。
- `tests/` はテストとして自動でコピーされます。テストを絞りたいときは `pytest_add_cli_args_test_selection = ["tests/strong"]` を足します。
- 古い書き方の `paths_to_mutate` と `tests_dir` は3.x では非推奨の警告が出ます。

## 実行する

```sh
mutmut run
```

作業用のコピーは `mutants/` に作られます。`.gitignore` に入れておきます。

並列に動かす数は `mutmut run --max-children 4` で変えられます。

## 結果を見る

```sh
mutmut results                                   # 見逃したミュータントの名前の一覧
mutmut show shop.pricing.x_shipping_fee__mutmut_6  # 1件の差分
mutmut browse                                    # 端末の中で一覧と差分を行き来する
```

`mutmut show` の出力は次のような差分です。

```diff
-    if subtotal >= FREE_SHIPPING_THRESHOLD:
+    if subtotal > FREE_SHIPPING_THRESHOLD:
```

`mutmut apply <名前>` を使うと、そのミュータントを実際のソースに書き込みます。どのテストを足せばよいかを手元で試すときに使います。試したら `git checkout` で戻します。

## 見逃しを除外する

その行にミュータントを作らせたくないときは、行の末尾にコメントを書きます。

```python
def total(subtotal: int, rank: str = "none") -> int:  # pragma: no mutate
```

この検証では、既定値 `"none"` を `"XXnoneXX"` に変えるミュータントが等価ミュータントでした。上のように書くと、ミュータントの数が26から24に減り、見逃しは0件になりました。

## CI で使う

`mutmut run` は、見逃しがあっても終了コード0で終わります。スコアで CI を落としたいときは、集計を JSON に書き出して自分で判定します。

```sh
mutmut run
mutmut export-cicd-stats   # mutants/mutmut-cicd-stats.json に killed、survived、total を書く
python -c "import json,sys; s=json.load(open('mutants/mutmut-cicd-stats.json')); sys.exit(s['survived'] > 0)"
```

## つまずきやすい点

- 文字列のミュータントを多く作ります。エラーメッセージを `"XXsubtotal must be >= 0XX"` に変えるような変更です。メッセージまで確かめないテストでは、これが見逃しとして並びます。`pytest.raises(..., match=...)` でメッセージを確かめると検出できます。
- 設定を変えたあとで結果がおかしいときは、`mutants/` を消してから実行し直します。
