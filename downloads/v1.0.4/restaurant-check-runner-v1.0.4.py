#!/usr/bin/env python3
"""restaurant-check-runner.py — 行程作成時の全日分・食事店の定休日チェック（テンプレート）

各食事枠のクエリ候補（| 区切りでフォールバック）を順に trip_facts.py --pick で確認し、
restaurant-check.md に追記する。Places API の呼び出しは基本1食事あたり1回。

- 営業時間そのものは保存しない（合否と定休曜日のみ）。
- 代替店は同じ検索候補から採り、簡易チェック（検索結果の営業時間情報のみ、place-details未実施）。
"""
import datetime as dt
import json
import os
import subprocess
import sys

HERE = os.environ.get("TRIP_DIR", ".")  # 旅の作業フォルダ（checklists/trip_facts.py がある場所）
TZ = dt.timezone(dt.timedelta(hours=9))
YEAR = os.environ.get("TRIP_YEAR", "2026")

# 食事一覧は trip-meals.json から読む（TRIP_MEALS でパスを変更可）。
# 形式: [[Day, "MM/DD", "昼" か "夕", "HH:MM", "本命のクエリ|代替のクエリ"], ...]
MEALS_JSON = os.environ.get("TRIP_MEALS", os.path.join(HERE, "trip-meals.json"))
try:
    with open(MEALS_JSON, encoding="utf-8") as f:
        MEALS = json.load(f)
except OSError:
    MEALS = []


def main():
    if not MEALS:
        print(f"食事一覧がありません: {MEALS_JSON} を作成してください（形式はコメント参照）。")
        return
    lines = []
    for day, date, meal, hm, queries in MEALS:
        at = f"{YEAR}-{date.replace('/', '-')}T{hm}"
        chosen = None
        for q in queries.split("|"):
            p = subprocess.run(
                [sys.executable, os.path.join(HERE, "trip_facts.py"), "--query", q,
                 "--at", at, "--pick", "--no-weather", "--no-warning", "--json"],
                capture_output=True, text=True, timeout=90,
            )
            if p.returncode != 0:
                lines.append(f"Day{day} {date} {meal}（{hm}）: 検索失敗「{q}」 {p.stderr.strip()[:80]}")
                continue
            out = json.loads(p.stdout)
            chosen = out
            verdict = out["営業判定"].split("（")[0]
            note = out["営業判定"].split("｜")[-1] if "｜" in out["営業判定"] else ""
            alts = "、".join(out.get("候補一覧", [])[1:3]) or "（同一検索内に代替なし、代替は当日未確認扱い）"
            print(f"D{day} {meal} {q} -> {out['場所名']} [{verdict}]")
            lines.append(
                f"Day{day} {date} {meal}（{hm}）クエリ「{q}」\n"
                f"- 本命: {out['場所名']}（{out['場所ID']}）判定: {verdict}{('｜' + note) if note else ''} → {'✅合' if verdict == '営業中' else '❌要組み替え'}\n"
                f"- 代替（簡易チェック＝検索結果の営業時間のみ）: {alts}"
            )
            break
        if chosen is None:
            lines.append(f"Day{day} {date} {meal}（{hm}）: ★全クエリ失敗、行程で組み替え必要")
    with open(f"{HERE}/restaurant-check.md", "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"done: {len(lines)} entries")


if __name__ == "__main__":
    main()
