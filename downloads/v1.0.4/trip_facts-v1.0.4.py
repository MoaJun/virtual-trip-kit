#!/usr/bin/env python3
"""trip_facts.py — 仮想旅の事実取得スクリプト（v1.0.4）

担当が各報告枠で呼ぶ専用ツール。Google Maps は互換ヘルパー（既定名 maps.py、
環境変数 TRIP_MAPS_CMD で指定）をサブプロセスで使う（APIキーは扱わない）。
ヘルパーが無い環境では、Places と経路の機能は動かない。
天気は Open-Meteo、警報は気象庁 bosai JSON（キー不要）。

使い方の例:
  # 店舗名から営業可否・定休日・座標・ストリートビューを取得（指定時刻で判定）
  python3 trip_facts.py --query "店名 地域名" --at "2026-01-13T19:38"
  # 場所ID直指定（行程に保存済みのIDを使い、呼び出しを text-search 1回分節約）
  python3 trip_facts.py --place-id "【場所ID】" --at "2026-01-11T12:38"
  # 同じクエリで指定時刻に営業している候補を自動選択（代替店探し・店選びに使わない、行程確認用）
  python3 trip_facts.py --query "うなぎ 地域名" --at "2026-01-16T12:38" --pick --limit 5
  # 前地点からの走行距離・所要時間（--prev は住所文字列か "lat,lng"）
  python3 trip_facts.py --query "店名 本店" --prev "出発地"
  # route-log.md の距離集計（日別・累積・区間ID重複・未記録日の検出。ネットワーク不要）
  python3 trip_facts.py --sum-route route-log.md
  # JSON出力（--at 省略時は現在時刻扱い、天気も現在の実況）
  python3 trip_facts.py --query "施設名" --json

注意:
- 営業時間・座標は長期保存しない（行程には場所IDのみ残す）。テスト証拠を残すときは伏せ字版にする。
- ストリートビューの座標は単純オフセット（約25〜35m）で、公道上にある保証はない。
  パノラマの実在確認と座標の微調整は担当が行う。
- 臨時休業・季節閉鎖は確認しない（営業している前提で書く）。
- 失敗時は「取得不可（サービス名・種別）」だけを出力する（生のエラー文・URLは出さない）。
"""

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.request
import zoneinfo

MAPS = os.environ.get("TRIP_MAPS_CMD", "maps.py")  # 環境変数 TRIP_MAPS_CMD に maps.py のパスを設定
TZ = zoneinfo.ZoneInfo("Asia/Tokyo")
TRIP_START = dt.date.fromisoformat(os.environ.get("TRIP_START_DATE", "2026-01-01"))
TRIP_END = dt.date.fromisoformat(os.environ.get("TRIP_END_DATE", "2026-01-01"))

PREF_CODES = {
    "北海道": "01", "青森県": "02", "岩手県": "03", "宮城県": "04", "秋田県": "05",
    "山形県": "06", "福島県": "07", "茨城県": "08", "栃木県": "09", "群馬県": "10",
    "埼玉県": "11", "千葉県": "12", "東京都": "13", "神奈川県": "14", "新潟県": "15",
    "富山県": "16", "石川県": "17", "福井県": "18", "山梨県": "19", "長野県": "20",
    "岐阜県": "21", "静岡県": "22", "愛知県": "23", "三重県": "24", "滋賀県": "25",
    "京都府": "26", "大阪府": "27", "兵庫県": "28", "奈良県": "29", "和歌山県": "30",
    "鳥取県": "31", "島根県": "32", "岡山県": "33", "広島県": "34", "山口県": "35",
    "徳島県": "36", "香川県": "37", "愛媛県": "38", "高知県": "39", "福岡県": "40",
    "佐賀県": "41", "長崎県": "42", "熊本県": "43", "大分県": "44", "宮崎県": "45",
    "鹿児島県": "46", "沖縄県": "47",
}
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99}
SNOW_CODES = {71, 73, 75, 77, 85, 86}  # 雪。雨判定としては「雨以外」だが雪ラベルを併記する
WEEKDAYS = ["日", "月", "火", "水", "木", "金", "土"]


def run_maps(args):
    """maps.py を呼ぶ。失敗は種別だけ返し、生のエラー文（APIキー入りURL等）は流さない。"""
    try:
        p = subprocess.run(
            [sys.executable, MAPS] + args, capture_output=True, text=True, timeout=60
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("取得不可（Places: タイムアウト）")
    except OSError:
        raise RuntimeError("取得不可（Places: maps.pyを起動できず）")
    if p.returncode != 0:
        raise RuntimeError("取得不可（Places: 実行失敗）")
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("取得不可（Places: 出力の解析失敗）")


def parse_at(s):
    """--at をJSTのaware datetimeへ。タイムゾーン付き文字列は時刻を換算してJSTへ直す。"""
    if not s:
        return dt.datetime.now(TZ)
    s = s.replace("/", "-")
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(s, fmt).replace(tzinfo=TZ)
        except ValueError:
            pass
    try:
        d = dt.datetime.fromisoformat(s)
    except ValueError:
        raise SystemExit(f"--at の形式が読めません: {s}（例: 2026-01-11T12:38）")
    if d.tzinfo is None:
        return d.replace(tzinfo=TZ)
    return d.astimezone(TZ)  # タイムゾーン付きは付け替えでなく換算


def search_candidates(query, limit):
    data = run_maps(["text-search", query, "--pro", "--limit", str(max(limit, 3))])
    places = data.get("places") or []
    if not places:
        raise SystemExit(f"検索結果なし: {query}")
    return places


def get_place(place_id):
    return run_maps(["place-details", place_id, "--pro"])


def hm(d):
    return f"{d['hour']:02d}:{d['minute']:02d}"


def opening_info(place):
    """regularOpeningHours から (判定材料dict, 人間用テキスト) を作る。"""
    hours = place.get("regularOpeningHours")
    if not hours:
        return None, "営業時間情報なし（APIに登録なし）"
    descs = hours.get("weekdayDescriptions") or []
    periods = hours.get("periods") or []
    if not periods:
        return None, " / ".join(descs) if descs else "営業時間情報なし"
    days = set()
    always_open = False
    for p in periods:
        if "close" not in p:
            always_open = True  # close のない period はGoogle仕様上「毎日24時間」
            days.update(range(7))
        else:
            days.add(p["open"]["day"])
    return {"periods": periods, "days": days, "descs": descs, "always": always_open}, " / ".join(descs)


def judge_open(hours, at):
    """at（aware datetime）時点の営業判定。戻り値: (判定テキスト, 付記)"""
    g = (at.weekday() + 1) % 7  # 月=0 ... 日=6 → Google は 0=日 ... 6=土
    mins = at.hour * 60 + at.minute
    if hours is None:
        return "判定不可", "営業時間情報なし"
    if hours.get("always"):
        return "営業中", "24時間営業（毎日）"
    # 前日の深夜またぎ（前日オープン〜当日未明クローズ）を曜日判定より先に見る。
    # これを後回しにすると、土曜夜〜日曜未明営業の店を日曜1時に「定休日」と誤判定する。
    for p in hours["periods"]:
        if "close" in p and p["open"]["day"] == (g - 1) % 7 and p["close"]["day"] == g:
            c = p["close"]
            if mins < c["hour"] * 60 + c["minute"]:
                return "営業中", f"前日からの深夜営業、{hm(c)} 閉店"
    if g not in hours["days"]:
        return "定休日", f"曜日情報から推定（{WEEKDAYS[g]}曜営業日なし）"
    for p in hours["periods"]:
        o = p["open"]
        if o["day"] == g:
            open_m = o["hour"] * 60 + o["minute"]
            if "close" not in p:
                if mins >= open_m:
                    return "営業中", "24時間営業"
            else:
                c = p["close"]
                if c["day"] == g:
                    if open_m <= mins < c["hour"] * 60 + c["minute"]:
                        return "営業中", f"閉店 {hm(c)}"
                else:  # 当日から翌未明への深夜またぎ
                    if mins >= open_m:
                        return "営業中", f"深夜 {hm(c)} 閉店"
    # 営業時間外。当日の営業時間を付記
    todays = [p for p in hours["periods"] if p["open"]["day"] == g]
    spans = []
    for p in todays:
        o = p["open"]
        span = f"{hm(o)}〜"
        if "close" in p and p["close"]["day"] == g:
            span += hm(p["close"])
        else:
            span += "24時超"
        spans.append(span)
    return "営業時間外（当日は営業あり）", " ".join(spans) or ""


def streetview(lat, lng, place_id=None, name=""):
    # 場所IDリンクは店そのものに正確に飛ぶ。座標オフセットのパノラマ指定は
    # 店内や数画面先にずれるため使わない。
    if place_id:
        from urllib.parse import quote
        return ("https://www.google.com/maps/search/?api=1&query="
                f"{quote(name or 'place')}&query_place_id={place_id}")
    if lat is None or lng is None:
        return "座標なしのため地図リンク不可"
    return f"https://www.google.com/maps/search/?api=1&query={lat},{lng}"


def weather(lat, lng, at, now=None):
    """Open-Meteo。実況と予報を区別し、過去日も past_days で取る。
    戻り値: (rain: bool か None, 説明テキスト)"""
    now = now or dt.datetime.now(TZ)
    same_day = at.date() == now.date()
    params = ["latitude=" + str(lat), "longitude=" + str(lng), "timezone=Asia%2FTokyo"]
    kind = None  # 値の種別（実況／予報）
    if same_day and abs((now - at).total_seconds()) <= 3600:
        params.append("current=weather_code,temperature_2m,precipitation")
        kind = "実況（実行時点の値）"
    else:
        params.append("hourly=weather_code,precipitation")
        if at.date() < now.date():
            back = (now.date() - at.date()).days
            if back > 31:
                return None, "天気取得不可（31日より前の指定）"
            params.append("past_days=" + str(back))
            kind = "実況（指定時刻・過去）"
        else:
            days = (at.date() - now.date()).days + 1
            if days > 16:
                return None, "天気取得範囲外（16日超の先）"
            params.append("forecast_days=" + str(max(days, 1)))
            kind = "予報（指定時刻）"
    url = "https://api.open-meteo.com/v1/forecast?" + "&".join(params)
    req = urllib.request.Request(url, headers={"User-Agent": "trip-facts/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            data = json.loads(r.read())
    except Exception as e:
        return None, f"雨判定取得不可（Open-Meteo: {type(e).__name__}）"
    if same_day and abs((now - at).total_seconds()) <= 3600:
        cur = data.get("current", {})
        code = cur.get("weather_code")
        temp = cur.get("temperature_2m")
    else:
        times = data.get("hourly", {}).get("time", [])
        key = at.strftime("%Y-%m-%dT%H:00")
        if key not in times:
            return None, "雨判定取得不可（指定時刻のデータなし）"
        i = times.index(key)
        codes = data.get("hourly", {}).get("weather_code") or []
        code = codes[i] if i < len(codes) else None
        temp = None
    if code is None:
        return None, "雨判定取得不可（weather_code欠損）"
    if code in RAIN_CODES:
        rain, label = True, "雨"
    elif code in SNOW_CODES:
        rain, label = False, "雪（雨判定は「雨以外」扱い。雪が主題の場所は雪のまま撮る）"
    else:
        rain, label = False, "雨以外"
    extra = f"（気温 {temp}℃）" if temp is not None else ""
    return rain, f"{label} weather_code={code}｜{kind}{extra}"


def jma_warning(pref, now=None):
    """気象庁 bosai JSON。鮮度判定つき: 発報日が当日でなければ「取得不可」に倒し、
    見出し文字列でなく warnings[] の報種と status で警報級を判定する。"""
    now = now or dt.datetime.now(TZ)
    code = PREF_CODES.get(pref)
    if not code:
        return "警報は取得不可（県コード未対応）"
    url = f"https://www.jma.go.jp/bosai/warning/data/warning/{code}0000.json"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read())
    except Exception as e:
        return f"警報は取得不可（{type(e).__name__}）。雨判定のみで運用"
    # 鮮度判定: reportDatetime が当日（JST）でないなら古いフィードとして使わない
    try:
        rep = dt.datetime.fromisoformat(data.get("reportDatetime", ""))
        if rep.tzinfo is None:
            rep = rep.replace(tzinfo=TZ)
        else:
            rep = rep.astimezone(TZ)
    except ValueError:
        return "警報は取得不可（発報日の解析失敗）。雨判定のみで運用"
    if rep.date() != now.date():
        return f"警報は取得不可（発報日 {rep.date()} が当日でない）。雨判定のみで運用"
    # 警報級の判定は見出しでなく各報の報種・status で行う
    active = []
    for at_ in data.get("areaTypes", []):
        for a in at_.get("areas", []):
            for w in a.get("warnings", []):
                t = str(w.get("type", ""))
                code_map = {"02": "暴風雪警報", "03": "大雨警報", "04": "洪水警報", "05": "暴風警報", "06": "大雪警報", "07": "波浪警報", "08": "高潮警報"}
                if not t:
                    c = str(w.get("code", ""))
                    t = code_map.get(c, "特別警報" if c.isdigit() and int(c) >= 32 else "")
                if ("特別警報" in t or t.endswith("警報")) and w.get("status") in ("発表", "継続"):
                    active.append((t, w.get("status")))
    if active:
        kinds = "、".join(sorted({t for t, _ in active}))
        return f"警報級荒天の可能性あり（{kinds}）〔気象庁 {rep}〕雨判定に加えて本文で荒天に触れてよい"
    return f"警報級なし（有効な警報なし）〔気象庁 {rep}〕"


def route(prev, dest, at):
    try:
        data = run_maps(["route", prev, dest, "--mode", "DRIVE"])
    except RuntimeError as e:
        return f"経路取得不可（{e}）"
    except Exception:
        return "経路取得不可（Routes不明の失敗）"
    rts = data.get("routes") or []
    if not rts:
        return "経路なし（ルートが引けなかった）"
    km = (rts[0].get("distanceMeters") or 0) / 1000.0
    dur = rts[0].get("duration") or ""
    secs = 0
    if dur.endswith("s"):
        try:
            secs = int(float(dur[:-1]))
        except ValueError:
            pass
    mins = secs // 60
    return f"{km:.1f} km / 約 {mins} 分（DRIVE、指定地点間の計算）"


LEG_RE = re.compile(
    r"^-\s*(\d{4}-\d{2}-\d{2})\s*[|｜]\s*(.+?)\s*(?:→|->)\s*(.+?)\s*[|｜]\s*([\d.]+)\s*km\s*[|｜]\s*(.+?)\s*$"
)


def sum_route(path):
    """route-log.md を読み、日別・累積を計算し、区間ID重複と未記録日を検出する。"""
    legs = []
    order = []
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = LEG_RE.match(line.strip())
                if not m:
                    continue
                date_s, a, b, km_s, mode = m.groups()
                leg = (date_s, a.strip(), b.strip(), float(km_s), mode.strip())
                legs.append(leg)
                if date_s not in order:
                    order.append(date_s)
    except OSError:
        return [f"集計失敗: {path} が読めません"]
    if not legs:
        return ["集計対象の記録行がありません（route-log.md の記録形式を確認）"]
    out = ["集計対象: " + path]
    # 区間ID（日付＋区間名）の重複検出
    ids = [f"{d}-{a}-{b}" for d, a, b, _, _ in legs]
    dups = sorted({i for i in ids if ids.count(i) > 1})
    if dups:
        out.append("⚠ 区間ID重複（再記録の疑い。1つだけ残すこと）: " + " ／ ".join(dups))
    else:
        out.append("区間ID重複: なし")
    drive_total = ferry_count = 0.0
    for date_s in order:
        day_legs = [l for l in legs if l[0] == date_s]
        dk = sum(l[3] for l in day_legs if l[4].upper().startswith("DRIVE"))
        fk = [l for l in day_legs if l[4].upper().startswith("FERRY")]
        drive_total += dk
        ferry_count += len(fk)
        ftxt = f"（フェリー区間 {len(fk)}）" if fk else ""
        out.append(f"{date_s}: {dk:.1f} km{ftxt}")
    out.append(f"累積（走行のみ）: {drive_total:.1f} km（フェリー {ferry_count} 区間は距離に含めず）")
    # 旅期間中で未記録の日
    recorded = set(order)
    missing = []
    d = TRIP_START
    while d <= TRIP_END:
        if d.isoformat() not in recorded:
            missing.append(d.isoformat())
        d += dt.timedelta(days=1)
    if missing:
        out.append("⚠ 未記録の日（総距離は確定扱いにしない）: " + " ".join(missing))
    else:
        out.append(f"旅期間 {TRIP_START:%m/%d}〜{TRIP_END:%m/%d} の全日に記録あり（区間の網羅性は担当が行程表と照合）")
    return out


def facts(place, at, want_route, prev, want_weather, want_warning):
    out = {}
    out["場所名"] = (place.get("displayName") or {}).get("text", "?")
    out["場所ID"] = place.get("id", "?")
    addr = place.get("formattedAddress", "?")
    out["住所"] = addr
    loc = (place.get("location") or {})
    lat, lng = loc.get("latitude"), loc.get("longitude")
    out["座標"] = f"{lat},{lng}" if lat is not None else "座標情報なし"
    out["指定時刻"] = at.strftime("%Y-%m-%d(%a) %H:%M").replace(
        "Mon", "月").replace("Tue", "火").replace("Wed", "水").replace(
        "Thu", "木").replace("Fri", "金").replace("Sat", "土").replace("Sun", "日")
    status = place.get("businessStatus", "?")
    hours, desc = opening_info(place)
    verdict, note = judge_open(hours, at)
    out["営業判定"] = f"{verdict}（{status}）" + (f"｜{note}" if note else "")
    out["営業時間"] = desc
    out["地図リンク"] = streetview(lat, lng, place.get("id"), out["場所名"])
    if want_weather:
        if lat is not None and lng is not None:
            rain, wtxt = weather(lat, lng, at)
            out["雨判定"] = wtxt
        else:
            out["雨判定"] = "雨判定取得不可（座標なし）"
    if want_warning:
        pref = next((p for p in PREF_CODES if p in addr), None)
        out["警報"] = jma_warning(pref) if pref else "警報は取得不可（住所から県が取れず）"
    if want_route and prev:
        dest = addr if addr != "?" else f"{lat},{lng}" if lat is not None else None
        if dest is None:
            out["経路"] = "経路取得不可（目的地の住所・座標なし）"
        else:
            out["経路"] = route(prev, dest, at)
    return out


def main():
    ap = argparse.ArgumentParser(description="旅の事実取得（営業・定休日・天気・経路・距離集計）")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--query", help="場所名＋地名での検索クエリ")
    g.add_argument("--place-id", help="行程に保存済みの場所ID")
    g.add_argument("--sum-route", metavar="FILE",
                   help="route-log.md を集計（日別・累積・区間ID重複・未記録日）。API不要")
    ap.add_argument("--at", default=None, help="判定時刻 例: 2026-01-11T12:38（省略時は現在）")
    ap.add_argument("--prev", help="前地点（住所文字列か lat,lng）。付けると経路距離・所要を計算")
    ap.add_argument("--pick", action="store_true",
                    help="検索候補から指定時刻に営業している最初の1件を自動選択（行程確認用）")
    ap.add_argument("--limit", type=int, default=3, help="検索候補数（--pick用）")
    ap.add_argument("--no-weather", action="store_true", help="天気取得を省略")
    ap.add_argument("--no-warning", action="store_true", help="気象庁警報取得を省略")
    ap.add_argument("--json", action="store_true", help="JSON出力")
    args = ap.parse_args()

    if args.sum_route:
        for line in sum_route(args.sum_route):
            print(line)
        return

    at = parse_at(args.at)

    try:
        if args.place_id:
            place = get_place(args.place_id)
        else:
            cands = search_candidates(args.query, args.limit)
            if args.pick:
                place = None
                for c in cands:
                    h, _ = opening_info(c)
                    v, _ = judge_open(h, at)
                    if v == "営業中" and c.get("businessStatus") == "OPERATIONAL":
                        place = c
                        break
                if place is None:
                    place = cands[0]
            else:
                place = cands[0]
    except RuntimeError as e:
        raise SystemExit(f"{e}。クエリ・場所IDを確認して再実行するか、既定の代替店手順へ。")

    out = facts(place, at,
                want_route=bool(args.prev), prev=args.prev,
                want_weather=not args.no_weather,
                want_warning=not args.no_warning)

    if args.pick and not args.place_id:
        cand_lines = []
        for c in cands:
            h, _ = opening_info(c)
            v, _ = judge_open(h, at)
            cand_lines.append(
                f"{(c.get('displayName') or {}).get('text', '?')}（{c.get('id')}）: {v}"
            )
        out["候補一覧"] = cand_lines

    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for k, v in out.items():
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
