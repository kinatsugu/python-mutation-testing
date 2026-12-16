# pytest-gremlins の書き方

pytest-gremlins は pytest のプラグインです。いつもの `pytest` に `--gremlins` を付けるだけで動きます。この検証では17個のミュータントを作り、7秒台で調べました。ミュータントの数がしぼってあるので、見逃しの一覧が短く済みます。

このツールではミュータントを gremlin、検出することを zap と呼びます。

## 入れる

```sh
pip install pytest-gremlins
```

## 設定する

設定がなくても動きます。対象を決めておきたいときは `pyproject.toml` に書きます。

```toml
[tool.pytest-gremlins]
paths = ["src/shop"]
```

コマンドラインで `--gremlin-targets=src/shop` と渡しても同じです。

## 実行する

```sh
pytest --gremlins                       # 順に実行する
pytest --gremlins --gremlin-parallel    # CPU の数だけ並列に実行する
pytest --gremlins tests/strong          # 使うテストを絞る
```

実行の前にカバレッジを測り、変更した行を実行するテストだけを選んで流します。ログに出る `running 4/5 tests` は5件のうち4件を選んだという意味です。

この検証では、`--gremlin-parallel` を付けると強いテストの実行が7.1秒から2.8秒になりました。

## 結果を見る

実行の最後に、検出した数と見逃した数、見逃した場所が出ます。

```text
Zapped: 11 gremlins (65%)
Survived: 6 gremlins (35%)

Top surviving gremlins:
  src/shop/pricing.py:11 >= to >              (comparison)
```

ほかの形式でも出せます。

```sh
pytest --gremlins --gremlin-report=html          # coverage/gremlins/ に HTML
pytest --gremlins --gremlin-report=console,json  # coverage/gremlins/gremlins.json にも書く
```

## 見逃しを除外する

`# gremlin: pardon[理由] 説明` と書きます。行の末尾にも、対象の行のすぐ上にも書けます。

```python
    # gremlin: pardon[equivalent] gold 以外の不明なランクはどれも割引率0になる
    if rank == "gold":
```

理由には `equivalent`（振る舞いが変わらない）、`untestable`（テストできない）、`out_of_scope`（対象外）のどれかを書きます。説明が空だと除外されません。

除外したミュータントは `Pardoned` として数え、スコアの分母から外します。除外を書きすぎないように、次のオプションで上限を決められます。

```sh
pytest --gremlins --gremlin-audit-pardons         # 除外の一覧を出す
pytest --gremlins --max-pardons=3                 # 除外が3件を超えたら失敗
pytest --gremlins --gremlin-max-pardons-pct=10    # 除外が10%を超えたら失敗
```

## CI で使う

`pytest --gremlins` は、見逃しがあっても終了コード0で終わります。スコアで CI を落としたいときは、JSON に書き出して自分で判定します。

```sh
pytest --gremlins --gremlin-report=json
python -c "import json,sys; s=json.load(open('coverage/gremlins/gremlins.json'))['summary']; sys.exit(s['survived'] > 0)"
```

`--gremlin-cache` を付けると、変わっていないコードの結果を再利用するので、2回目以降が速くなります。

## つまずきやすい点

- 作るミュータントは比較、境界値、算術、真偽値、`return` の演算子が中心です。文字列の中身は変えないので、エラーメッセージを確かめていなくても見逃しには出ません。
- 結果の JSON と HTML は `coverage/gremlins/` に書かれます。`.gitignore` に入れておきます。
