# ツールごとの書き方の早見表

4つのツールそれぞれについて、入れ方、設定、実行、結果の見方、除外の書き方、CI での使い方を1ページにまとめました。どのページもこのリポジトリの `src/shop` と `tests` を例にしています。

- [mutmut](mutmut.md)
- [cosmic-ray](cosmic-ray.md)
- [pytest-gremlins](pytest-gremlins.md)
- [poodle](poodle.md)

## 4つを並べて見る

| | mutmut | cosmic-ray | pytest-gremlins | poodle |
|---|---|---|---|---|
| 入れる | `pip install mutmut` | `pip install cosmic-ray` | `pip install pytest-gremlins` | `pip install poodle` |
| 設定の場所 | `pyproject.toml` の `[tool.mutmut]` | 専用の TOML（`cosmic-ray.toml` など） | `pyproject.toml` の `[tool.pytest-gremlins]` か pytest のオプション | `poodle.toml` か `pyproject.toml` の `[tool.poodle]` |
| 実行 | `mutmut run` | `cosmic-ray init` → `cosmic-ray exec` | `pytest --gremlins` | `poodle` |
| 見逃しの一覧 | `mutmut results` | `cr-report` | 実行の最後に表示 | 実行の最後に表示 |
| 1件の差分 | `mutmut show <名前>` | `cr-report --show-diff` | `--gremlin-report=html` | 実行の最後に表示 |
| HTML | なし（TUI の `mutmut browse`） | `cr-html` | `--gremlin-report=html` | `--html <フォルダ>` |
| 行を除外 | `# pragma: no mutate` | `# pragma: no mutate` ＋ `cr-filter-pragma` | `# gremlin: pardon[理由] 説明` | `# pragma: no mutate` か `# nomut` |
| スコアで CI を落とす | 自分で判定する | `cr-rate --fail-over` | 自分で判定する | `--fail_under` |

ここに書いたコマンドと除外の書き方は、mutmut 3.10.0、cosmic-ray 8.9.0、pytest-gremlins 1.16.0、poodle 1.4.0 で動くことを確かめました。

## どのツールでも同じ流れ

1. ふつうの `pytest` がすべて成功する状態にします。テストが1件でも失敗していると、どのツールも正しく判定できません。
2. ツールを実行し、見逃したミュータントの一覧を出します。
3. 見逃しを1件ずつ読みます。テストに足りない確認なら、テストを足します。コードの振る舞いが変わらない変更（等価ミュータント）なら、除外のコメントを書きます。
4. もう一度実行して、見逃しが減ったことを確かめます。
