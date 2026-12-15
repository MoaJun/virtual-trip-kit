仮想旅日記 Step2キット v1.0.3
================================

Step1「仮想旅日記」を入れたあとに、任意で足せる拡張キットです。
Step1が入っていなくても、このキットだけで旅は始まりません。先にStep1を入れてください。
入れなくても、Step1だけで旅は最後まで完結します。

■ 中身
- virtual-trip-operations/SKILL.md : 運営Skill（各枠の判断・記録・配信）
- mascot-photo-production/SKILL.md : 写真Skill（生成・判定・作り直し）
- checklists/ : 枠別チェックリスト4枚（昼食・夕食／近況／日記／ゴール到着）
- GOAL-template-v1.0.3.md : 行程と設定の正本 GOAL.md の雛形
- trip_facts.py : 事実取得スクリプト（営業・雨判定・警報・経路・距離集計）
- restaurant-check-runner.py : 行程作成時の食事店チェック（任意。trip-meals.json を用意）
- state-template.yaml : 現在状態のテンプレート
- crons/ : 定期実行5本の詳細（昼食・近況・夕食・日記・ゴール到着）
- image-check-criteria.md : 画像判定の基準
- MANIFEST.txt : 各ファイルのSHA256（取得後の照合に使う）
- LICENSE : MIT

■ 使い方（人間の操作は「URLをエージェントのチャットに貼る」だけ）
1. 配布物一覧表から、必要なファイルのURL（または行全体）をコピーして、エージェントとのチャットに貼る。
2. 取得・SHA256照合・保存はエージェントが行う。
3. 照合が合わない場合は、そのファイルを使わず、一覧表の「代替コピペ」に切り替える。
4. 必要なファイルを個別に取得する。一括配布は行っていない。

■ 置き場所の目安
- Skill 2本 : その環境のSkill保存先（Step1と同じ場所）
- チェックリスト4枚 : 【保存先ルート】/checklists/
- GOAL-template-v1.0.3.md : 【保存先ルート】/GOAL.md として保存し、【】を埋める
- trip_facts.py / restaurant-check-runner.py : 【保存先ルート】/
- state.yaml : Step1の現在状態の保存先（Step1が使っているキーを維持する）
- crons/ : その環境の定期実行の登録画面・設定ファイル（chat_id等の【】を埋める）
- image-check-criteria.md : 【保存先ルート】/reference/

■ GOAL.md について
- 行程と設定の正本は、旅ごとに1つの GOAL.md です。
- 雛形の項目（旅の基本、日ごとの行程表、記録の置き場所、報告の枠、写真の方針、コスプレ、地図リンク、文章、衣装替え、コレクションと食べ比べ、もしも写真、未着・復旧、安全と上限、終了処理）を埋めてください。
- 店は「店名（place_id: …）」の形で、本命・代替・第3候補を書きます。場所IDが取れない場合は、確認済みの座標か最寄り地点のIDを書きます。

■ 環境変数（trip_facts.py）
- TRIP_MAPS_CMD : Google Maps ヘルパーのパス（既定名 maps.py）
- TRIP_START_DATE / TRIP_END_DATE : 旅の開始日・終了日（YYYY-MM-DD。未記録日の検出に使う）
- TRIP_DIR : restaurant-check-runner.py が使う旅の作業フォルダ
- TRIP_YEAR : restaurant-check-runner.py が使う年
- TRIP_MEALS : 食事一覧JSONのパス（既定: 【保存先ルート】/trip-meals.json）

■ Google Maps ヘルパー（maps.py）
- trip_facts.py は、Google Maps の取得を外部ヘルパーに委ねます。ヘルパーは同梱していません。
- 環境変数 TRIP_MAPS_CMD に、実行できるヘルパーのパスを設定してください。
- ヘルパーが無い環境では、trip_facts.py の Places と経路の機能は動きません。その場合は B1 と A1〜A4 を保留にし、天気・警報・距離集計だけを使ってください。
- ヘルパーが受けるサブコマンドと出力の最小仕様:
  - `text-search <検索語> --pro --limit <件数>` : `{"places": [ ... ]}` を返す。各要素は場所ID、名前、座標、営業時間を含む。
  - `place-details <場所ID> --pro` : 場所の詳細JSONを返す。営業時間は `regularOpeningHours` を持つ。
  - `route <出発地> <目的地> --mode DRIVE` : `{"routes": [{"distanceMeters": <m>, "duration": "<秒>s"}]}` を返す。
- 出力は標準出力にJSONだけを出し、エラーは標準エラーに出してください。APIキーを出力しないでください。

■ 注意
- APIキーはチャットに貼らない。実行環境のシークレット設定欄など、安全な入力先に本人が入れる。
- 外部APIと画像生成・判定は、無料枠の範囲だけで動かし、1日と旅全体の上限を決めてから有効にする。
- 画像判定のしきい値・生成経路は環境に合わせて決める。判定は配信を止める条件にしない。
- 旅の文章はStep1の10章どおり。外部の文章スキルや文章lintは同梱しない。
- 記録サイト向けの文章パイプラインは本キットの対象外（使う場合だけ別に用意する）。

■ 照合
sha256sum -c MANIFEST.txt で全ファイルを確認できます（MANIFEST.txt は自身を含みません）。
