# pytest でミューテーションテストを試す

テストの行カバレッジが100%でも、そのテストがバグを見つけられるとは限りません。このリポジトリではテストそのものの質を測る「ミューテーションテスト」を、pytest で使える4つのツールで試して比べました。

- [mutmut](https://github.com/boxed/mutmut) 3.10.0
- [cosmic-ray](https://github.com/sixty-north/cosmic-ray) 8.9.0
- [pytest-gremlins](https://pypi.org/project/pytest-gremlins/) 1.16.0
- [poodle](https://github.com/WiredNerd/poodle) 1.4.0

## ミューテーションテストとは

ツールがソースコードに小さな変更を1か所ずつ入れて、そのたびにテストを実行します。たとえば `if subtotal >= 5000:` を `if subtotal > 5000:` に変えます。変更を入れたコードを「ミュータント」と呼びます。

- テストが失敗したら、テストがその変更を検出できたことになります。
- テストが成功したままなら、テストはその変更を見逃しています。見逃したミュータントはテストに足りない確認の場所を指しています。

検出できたミュータントの割合を「ミューテーションスコア」と呼びます。行カバレッジは「テストがその行を実行したか」しか見ません。ミューテーションスコアは「その行の振る舞いが変わったときにテストが気づくか」を見ます。

## 検証の内容

ネットショップの支払額を計算する小さなモジュール [`src/shop/pricing.py`](src/shop/pricing.py) を用意しました。

- 小計が5000円以上なら送料は0円、それ未満なら500円です。小計が負ならエラーにします。
- 会員ランクが gold なら10%、silver なら5%を割り引きます。
- 支払額は割引後の小計（1円未満は切り捨て）に送料を足した額です。

このモジュールに、2種類のテストを書きました。

- [`tests/weak`](tests/weak/test_pricing_weak.py) は弱いテストです。5件あり、行カバレッジは100%です。ただし境界値を確かめず、`> 0` のようなゆるい比較しかしていません。
- [`tests/strong`](tests/strong/test_pricing_strong.py) は強いテストです。14件あり、行カバレッジは同じく100%です。4999円と5000円のような境界値、具体的な金額、エラーメッセージの文字列まで確かめます。

この2つを、4つのツールでそれぞれ実行しました。

## 結果

| ツール | テスト | ミュータント数 | 検出 | 見逃し | スコア | 実行時間 |
|---|---|---:|---:|---:|---:|---:|
| mutmut | weak | 26 | 12 | 14 | 46.2% | 2.3秒 |
| mutmut | strong | 26 | 24 | 2 | 92.3% | 2.4秒 |
| cosmic-ray | weak | 79 | 50 | 29 | 63.3% | 34.1秒 |
| cosmic-ray | strong | 79 | 76 | 3 | 96.2% | 31.0秒 |
| pytest-gremlins | weak | 17 | 11 | 6 | 64.7% | 7.2秒 |
| pytest-gremlins | strong | 17 | 17 | 0 | 100.0% | 7.1秒 |
| poodle | weak | 38 | 23 | 15 | 60.5% | 6.7秒 |
| poodle | strong | 38 | 37 | 1 | 97.4% | 6.4秒 |

測った環境は Linux、4コア、Python 3.13.18 です。数値は [`results/results.json`](results/results.json) にあり、`python scripts/benchmark.py` で作り直せます。

ツールごとに作るミュータントの種類と数が違うため、ツールをまたいでスコアを比べても意味はありません。同じツールの中で weak と strong を比べてください。

## わかったこと

### 行カバレッジ100%でも、弱いテストは半分前後を見逃す

weak と strong はどちらも行カバレッジ100%です。それでも weak のスコアは46〜65%で、strong は92〜100%でした。行カバレッジだけでは、この2つのテストの差は見えません。

weak が見逃したミュータントを見ると、足りない確認がそのまま分かります。mutmut の出力から3つを抜き出します。

```diff
-    if subtotal >= FREE_SHIPPING_THRESHOLD:
+    if subtotal > FREE_SHIPPING_THRESHOLD:
```

ちょうど5000円のときの送料を確かめていないので、`>=` を `>` に変えても気づきません。

```diff
-    if subtotal < 0:
+    if subtotal <= 0:
```

0円のときを確かめていないので、0円がエラーになっても気づきません。

```diff
-    return discounted + shipping_fee(discounted)
+    return discounted - shipping_fee(discounted)
```

支払額を `> 0` としか比べていないので、送料を引いてしまっても気づきません。

strong はこの3つを `shipping_fee(5000) == 0`、`shipping_fee(0) == 500`、`total(3000, "none") == 3500` で検出します。

### 強いテストでも残るミュータントは、2種類に分かれる

strong でも見逃したミュータントが少し残りました。中身を見ると、性質の違う2種類がありました。

1つ目はコードの振る舞いを変えないミュータントです。「等価ミュータント」と呼びます。mutmut と poodle は引数の既定値 `rank="none"` を `rank="XXnoneXX"` に変えました。gold と silver 以外のランクはどれも割引率0なので、この変更で支払額は変わりません。テストでは検出できないので、見逃しとして残しておくしかありません。

cosmic-ray の `rank == "gold"` を `rank is "gold"` に変えるミュータントも、ほぼこの種類です。CPython は同じ文字列リテラルを1つのオブジェクトとして使い回すことが多いので、このテストでは結果が変わりませんでした。

2つ目はテストに本当に足りない確認です。cosmic-ray だけが次の変更を出しました。

```diff
-    if rank == "silver":
+    if rank >= "silver":
```

文字列の `>=` は辞書順で比べます。strong で試したランク（gold、silver、none、bronze）は辞書順で silver 以下なので、結果が変わりません。ところが `"vip"` のように silver より後ろの文字列を渡すと、割引率0のはずが5%になります。`member_discount_rate("vip") == 0.0` を確かめるテストを1件足せば検出できます。この見逃しは結果を残すため、あえて直していません。

ミューテーションスコアを100%にすること自体を目標にすると、等価ミュータントのために手間がかかります。見逃したミュータントを1つずつ読み、本当に足りない確認だけを足すのが現実的な使い方です。

### ツールごとの違い

| | mutmut | cosmic-ray | pytest-gremlins | poodle |
|---|---|---|---|---|
| 使い方 | `mutmut run` | `cosmic-ray init` → `exec` | `pytest --gremlins` | `poodle` |
| 設定の場所 | `pyproject.toml` の `[tool.mutmut]` | 専用の TOML ファイル | pytest のオプション | `pyproject.toml` か専用の TOML |
| ミュータント数（この検証） | 26 | 79 | 17 | 38 |
| 速さ（この検証） | 最も速い | 最も遅い | 中くらい | 中くらい |
| 結果の見方 | `mutmut results`、`mutmut show`、TUIの `mutmut browse` | `cr-report`、`cr-html` | コンソール、HTML、JSON | コンソール、HTML、JSON |

mutmut は4つの中で最も速く、2秒台で終わりました。ミュータントをすべて1つのファイルに埋め込み、実行時にどれを有効にするかを切り替える仕組みです。テストのプロセスを毎回起動し直さずに済むので速くなります。一方で、エラーメッセージの文字列を `"XXsubtotal must be >= 0XX"` に変えるような、文字列のミュータントも多く作ります。メッセージまで確かめないテストでは、これが見逃しとして並びます。

cosmic-ray は最も多い79個のミュータントを作り、strong の `rank >= "silver"` の見逃しを見つけたのもこのツールだけでした。その代わり、ミュータント1つごとに pytest を起動し直すので、30秒以上かかりました。結果を SQLite に保存するので、途中で止めても続きから再開できます。HTTP で複数のワーカーに配る仕組みもあり、大きなコードでは並列にして時間を縮められます。

pytest-gremlins は pytest のプラグインで、`pytest --gremlins` だけで動きます。この検証で作ったミュータントは比較、境界値、算術の演算子だけで、文字列を変えるものはありませんでした。そのため数は最も少なく、見逃しの一覧も読みやすくなります。事前にカバレッジを測り、変更した行を実行するテストだけを選んで実行します。既定では1つずつ順に実行し、この検証では7秒台でした。`--gremlin-parallel` を付けると、strong で2.8秒まで縮みました。

poodle は既定で（CPU数 − 1）個のワーカーで並列に実行します。この検証では6秒台でした。ただし、最初の設定ではうまく動きませんでした。`pyproject.toml` に `pythonpath = ["src"]` があると、poodle が書き換えたコピーではなく元のコードが import されます。その結果、すべてのミュータントが見逃しになり、スコアは0%でした。テストのコマンドに `-o pythonpath='{PYTHONPATH}'` を付けて上書きすると、正しく動きました（[`scripts/benchmark.py`](scripts/benchmark.py) の `bench_poodle` を参照）。

### どれを選ぶか

- 手元で何度も回して、見逃しを1つずつ直していくなら mutmut が向いています。速く、`mutmut browse` で見逃しを順に見ていけます。
- pytest の使い方を変えずに導入し、CI でも回したいなら pytest-gremlins が向いています。ミュータントの数がしぼってあるので、見逃しの一覧が短く済みます。
- 時間をかけてでも見逃しを多く拾いたいなら cosmic-ray が向いています。この検証で、本当に足りない確認を見つけたのは cosmic-ray だけでした。

## ツールごとの書き方

設定ファイルの書き方、実行と結果の見方、見逃しの除外、CI での使い方を、ツールごとに1ページにまとめました。[docs/](docs/README.md) から見られます。

- [mutmut](docs/mutmut.md)
- [cosmic-ray](docs/cosmic-ray.md)
- [pytest-gremlins](docs/pytest-gremlins.md)
- [poodle](docs/poodle.md)

## 自分で動かす

Python 3.11 以上が必要です。

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt

# 通常のテストと行カバレッジ
pytest --cov=shop --cov-report=term-missing

# 4つのツールを weak と strong の両方で実行し、results/ に書き出す
python scripts/benchmark.py

# ツールを絞る
python scripts/benchmark.py mutmut pytest-gremlins
```

`scripts/benchmark.py` は、ツールごとの設定ファイルやキャッシュが混ざらないよう、毎回一時ディレクトリに `src/`、`pyproject.toml`、対象のテストをコピーしてから実行します。

GitHub Actions でも同じスクリプトを実行し、結果の表をジョブのサマリーに出しています（[`.github/workflows/mutation.yml`](.github/workflows/mutation.yml)）。

## ファイルの構成

```text
src/shop/pricing.py              検証の対象のコード
tests/weak/                      弱いテスト（行カバレッジ100%）
tests/strong/                    強いテスト（行カバレッジ100%）
scripts/benchmark.py             4つのツールを実行して比べるスクリプト
results/                         実行結果（JSON と Markdown の表）
.github/workflows/mutation.yml   CI の設定
docs/                            ツールごとの書き方の早見表
```
