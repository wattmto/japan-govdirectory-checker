# govdirectory-japan-checker

WikiProject Govdirectory/Japan のデータを週次で検証する GitHub Actions キット。
**Govdirectory 本家の公式チェッカー**(check-expected-results-count.py、MIT ライセンス)を
そのまま使用し、19 種類のカウントを `# expected_result_count:` で検証します。

## 設置方法

1. GitHub に新しいリポジトリ(例: `japan-govdirectory-checker`)を作成
2. このディレクトリの `queries/*.rq`、`check-expected-results-count.py`、
   `requests_shim.py`(nix Python 環境でのみ必要、GH Actions では不要)、
   `.github/workflows/check.yml` を push
3. Actions タブで workflow を有効化(初回は `workflow_dispatch` で手動実行して確認)

## 実行内容

- 毎週月曜 00:30 UTC (09:30 JST) に `check-expected-results-count.py --path queries/` を実行
- 各 `.rq` の `# expected_result_count:` と SPARQL 実測を比較し、PASS/FAIL/ERROR/NO COUNT の表を出力
- FAIL があると process exit code が非ゼロになり、Job が失敗扱い(continue-on-error で Job 自体は成功)

## expected 値の更新ルール

- `expected_result_count` は主ページの「should be ○」と一致させる
- 参照ソースの値と実データの差(例: 独立行政法人 86 vs 22)は FAIL として表示される
  (これは監視目的の既知 FAIL なので、ゼロにするにはデータ側の充実が必要)
- 現在の期待値: ministries 11, supreme 1, high 8, district 50, family 50, summary 438,
  independent 86(既知 FAIL), embassies 158, consulates-general 67, consular-offices 19,
  permanent-missions 13, prefectures 47, cities 674, special-wards 22, towns 667,
  villages 173, subprefectures 38, designated-cities 20, core-cities 50

## 注意

- WDQS は 60 秒タイムアウト、1 IP あたり 5 並列。GitHub Actions ランナーの IP は共有のため、
  429 が出た場合は workflow のリトライを追加するか実行間隔を広げる
- このキットは Wikidata への書き込みをしない。修正は QuickStatements または手動編集で行う
- バッチ投稿前の構文検証は `qs_validate.py`(ローカル用)
