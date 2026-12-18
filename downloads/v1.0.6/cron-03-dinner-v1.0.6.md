---
id: trip-dinner
title: 【旅の名前】 夕食
enabled: true
owner: 【プロジェクトID】
mode: task
schedule:
  kind: daily
  timezone: Asia/Tokyo
  time: 18:38:00
delivery:
  - chat_id: 【配信先チャットID】
metadata:
  tags: [cron:exact-time]
  presentation_locale: ja-JP
---
【旅の名前】の夕食ポストを作って、このチャットに届けてください。
まず 【保存先ルート】/checklists/checklist-meal.md（夕食。最終日はガードで終了）と 【保存先ルート】/state.yaml を読むこと。
行程と設定の正本は 【保存先ルート】/GOAL.md（必要な日だけ読む）。
Skill全文（virtual-trip-operations / mascot-photo-production）は例外時のみ読む。
チェックリストの手順どおりに実行し、冒頭ガード（期間【開始日〜終了日】外・完了状態・最終日の対象外枠では何も送らず終了）を必ず守ること。
本文と画像を日別ログへ保存し、state.yamlの送信済み枠に送信試行済み（未確認）を記録してから最終メッセージを出すこと。
この予約は、ユーザーが明示的に任せた範囲でだけ登録・有効化すること。試験枠の着信と状態の読み取りを確認できるまでは、自動配信（試験中）として扱うこと。
