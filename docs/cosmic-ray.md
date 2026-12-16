# cosmic-ray の書き方

cosmic-ray は4つの中で最も多くのミュータントを作るツールです。この検証では79個を作り、強いテストに残っていた本当の抜けを見つけたのもこのツールだけでした。その代わり、ミュータント1つごとにテストを起動し直すので、30秒以上かかりました。

## 入れる

```sh
pip install cosmic-ray
```

## 設定する

専用の TOML ファイルを作ります。`cosmic-ray new-config cosmic-ray.toml` で質問に答えながら作ることもできます。

```toml
[cosmic-ray]
module-path = "src/shop/pricing.py"
timeout = 10.0
excluded-modules = []
test-command = "python -m pytest -q -x tests"

[cosmic-ray.distributor]
name = "local"
```

- `module-path` にはミュータントを作る対象のファイルかディレクトリを書きます。
- `test-command` にはテストを実行するコマンドをそのまま書きます。`-x` を付けると、最初の失敗で止まるので速くなります。
- `timeout` は、ミュータント1つのテストにかけてよい秒数です。無限ループになるミュータントがあるので、必ず書きます。

## 実行する

実行は2段階です。

```sh
cosmic-ray init cosmic-ray.toml session.sqlite   # ミュータントの一覧を作って SQLite に保存する
cosmic-ray exec cosmic-ray.toml session.sqlite   # 保存した一覧を順にテストする
```

`exec` を途中で止めても、もう一度 `exec` を実行すると続きから再開します。

`cosmic-ray baseline cosmic-ray.toml` を先に実行すると、変更を入れないコードでテストが成功するかを確かめられます。

## 結果を見る

```sh
cr-report session.sqlite                 # 件数と、見逃したミュータントの一覧
cr-report --show-diff session.sqlite     # 差分つきで出す
cr-html session.sqlite > report.html     # HTML のレポート
cosmic-ray dump session.sqlite           # 1件ずつ JSON で出す（自分で集計するとき）
```

## 見逃しを除外する

行の末尾に `# pragma: no mutate` を書き、`init` のあとで `cr-filter-pragma` を実行します。この順でないと除外されません。

```python
    if rank == "silver":  # pragma: no mutate
```

```sh
cosmic-ray init cosmic-ray.toml session.sqlite
cr-filter-pragma session.sqlite
cosmic-ray exec cosmic-ray.toml session.sqlite
```

除外したミュータントは `skipped` になります。この検証で上の1行を除外すると、79個のうち8個が `skipped` になりました。

ほかにも演算子の種類で除外する `cr-filter-operators` と、git で変更した行だけを対象にする `cr-filter-git` があります。

## CI で使う

`cr-rate` で、見逃した割合が上限を超えたら終了コードを0以外にできます。

```sh
cr-rate --fail-over 10 session.sqlite   # 見逃しが10%を超えたら失敗
```

## つまずきやすい点

- 使える演算子の種類が多く、`==` を `is` に変えるようなミュータントも作ります。CPython では同じ文字列リテラルが使い回されることが多いので、この変更はテストで検出できないことがあります。
- 既定の `local` は1つずつ順に実行します。大きなコードでは、`http` の distributor と `cr-http-workers` で複数のワーカーに配ると速くなります。
