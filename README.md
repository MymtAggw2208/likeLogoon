# 文体類似分析アプリ MVP（ローカル専用）

## 概要
- 日本語文体の類似作家を判定する、ローカル専用アプリです。
- 入力文と作家コーパスを比較し、類似作家を上位3件表示します。
- 作家ごとに `manifest.json` を使ってデータを管理します。

## ディレクトリ構成
```text
project/
  app/
    main.py
    analyzer.py
    loader.py
  data/
    authors/
      sample_author/
        manifest.json
        texts/
          work_01.txt
  artifacts/
  requirements.txt
```

## セットアップ
1. Python の仮想環境を作成します。
2. 依存パッケージをインストールします。
   - `pip install -r requirements.txt`
3. `data/authors/` 配下に作家データを配置します。
4. アプリを起動します。
   - `streamlit run app/main.py`

## 作家雛形の一括生成
作家フォルダと `manifest.json` 雛形を1コマンドで作成できます。

- 例:
  - `python app/bootstrap_authors.py --authors 夏目漱石 芥川龍之介 太宰治`
- オプション:
  - `--force` : 既存 `manifest.json` を上書き
  - `--authors-dir <path>` : 出力先を変更

複数作家を安全に管理する場合は、`author_id` を明示した CSV 方式を推奨します。

- `python app/bootstrap_authors.py --csv authors.csv`

`authors.csv` 形式:
```csv
author_id,display_name
natsume_soseki,夏目漱石
akutagawa_ryunosuke,芥川龍之介
```

ルール:
- `author_id` は一意であること
- `author_id` に使える文字は `a-z`, `0-9`, `_`, `-`

作成される構成（作家ごと）:
- `data/authors/<author_id>/manifest.json`
- `data/authors/<author_id>/texts/work_01.txt`

雛形作成後は、`texts/work_01.txt` を実データに差し替え、`manifest.json` の `works` を更新してください。

## CSV から works を一括更新
`manifest.json` の `works` セクションを CSV から一括更新できます。

- まず確認のみ（推奨）:
  - `python app/update_works.py --csv works.sample.csv --dry-run`
- `file` キーで追記・更新:
  - `python app/update_works.py --csv works.sample.csv --mode append`
- 作家ごとの `works` を丸ごと置換:
  - `python app/update_works.py --csv works.sample.csv --mode replace`

`works.sample.csv` 形式:
```csv
author_id,file,title,year,source_type,copyright_status
unno_juza,texts/work_01.txt,作品1,1930,personal_copy,check_required
unno_juza,texts/work_02.txt,作品2,1935,personal_copy,check_required
```

必須列:
- `author_id`, `file`, `title`

任意列:
- `year`, `source_type`, `copyright_status`

## テキストから works CSV を自動生成
`data/authors/*/texts/*.txt` を走査して、CSV のたたき台を生成できます。

- `python app/scan_texts_to_csv.py`

オプション:
- `--output works.generated.csv` : 出力先変更
- `--include-disabled` : `enabled=false` の作家も含める

典型的な流れ:
1. 現在のテキスト配置から CSV を生成
2. 生成された CSV の `title` / `year` などを編集
3. `manifest.json` に反映
   - `python app/update_works.py --csv works.generated.csv --dry-run`
   - `python app/update_works.py --csv works.generated.csv --mode append`

## manifest.json の例
```json
{
  "author_id": "sample_author",
  "display_name": "サンプル作家",
  "aliases": [],
  "language": "ja",
  "enabled": true,
  "notes": "local data only",
  "works": [
    {
      "file": "texts/work_01.txt",
      "title": "作品1",
      "year": 2000,
      "source_type": "personal_copy",
      "copyright_status": "check_required"
    }
  ]
}
```

## 注意事項
- `author_id` はフォルダ名と一致させてください。
- `works[].file` は各作家フォルダからの相対パスです。
- テキストファイルは UTF-8 を推奨します。
- 入力文が500文字未満の場合は分析しません。
