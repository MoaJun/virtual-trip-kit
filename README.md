# 仮想旅日記 配布物

「仮想旅日記」のStep1本体と、任意で足せるStep2キットの配布リポジトリです。
エージェントとのチャットにURLを貼ると、取得・保存・SHA256照合までをエージェントが行います。

## 収録物（v1.0.3）

いずれも `downloads/v1.0.3/` にあります。

### Step1

- `step1-skill-v1.0.3.md` : 仮想旅日記の本体Skill

### Step2（任意）

- `step2-installer-v1.0.3.md` : 後付け拡張の対話インストーラ
- `virtual-trip-operations-v1.0.3.md` : 運営Skill
- `mascot-photo-production-v1.0.3.md` : 写真Skill
- `checklist-meal-v1.0.3.md` / `checklist-status-v1.0.3.md` / `checklist-diary-v1.0.3.md` / `checklist-goal-v1.0.3.md` : 枠別チェックリスト
- `GOAL-template-v1.0.3.md` : 行程と設定の正本 `GOAL.md` の雛形
- `trip_facts-v1.0.3.py` : 事実取得スクリプト
- `restaurant-check-runner-v1.0.3.py` : 食事店チェック（任意）
- `state-template-v1.0.3.yaml` : 現在状態のテンプレート
- `cron-01-lunch-v1.0.3.md` 〜 `cron-05-goal-v1.0.3.md` : 定期実行5本の詳細
- `image-check-criteria-v1.0.3.md` : 画像判定の基準

### 共通

- `README.txt` : キットの説明と置き場所
- `LICENSE` : MIT
- `MANIFEST.txt` : 各ファイルのSHA256

ファイルごとのURLとSHA256は [01-配布物一覧表.md](01-配布物一覧表.md) にまとめています。

## 使い方

1. [01-配布物一覧表.md](01-配布物一覧表.md) から、必要なファイルのURL（または行全体）をコピーします。
2. エージェントとのチャットに貼ります。
3. 取得・SHA256照合・保存はエージェントが行います。
4. 照合が合わないファイルは使わず、一覧表の「代替コピペ」に切り替えます。

Step1だけなら、Step2のファイルは不要です。Step2は任意で、入れなくても旅は最後まで完結します。

## 照合

リポジトリのルートで、次の1行で全ファイルを確認できます。

```sh
sha256sum -c 02-SHA256SUMS.txt
```

個別に取得した場合は、`sha256sum <ファイル名>` の値と、一覧表のSHA256を比べてください。

## バージョン

- `downloads/v1.0.3/` : 現行版
- `downloads/v1.0.2/` : 旧版

修正するときはバージョンを上げ、旧版を上書きせずに新しいディレクトリへ置きます。

## 注意

- APIキーはチャットに貼らないでください。実行環境のシークレット設定欄など、安全な入力先に本人が入力します。
- 外部APIと画像の生成・判定は、無料枠の範囲だけで動かし、1日と旅全体の上限を決めてから有効にしてください。
- `trip_facts.py` の Places と経路の機能は、別途用意するGoogle Mapsヘルパー（既定名 `maps.py`）が必要です。ヘルパーが無い場合は、その機能を保留にしてください。詳しくは `README.txt` を参照してください。

## ライセンス

MIT。詳細は [LICENSE](downloads/v1.0.3/LICENSE) を参照してください。
