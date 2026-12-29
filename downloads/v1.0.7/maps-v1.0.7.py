#!/usr/bin/env python3
"""Google Maps ヘルパー（任意付録 maps.py）v1.0.7

trip_facts.py から呼ばれる任意付録。導入は任意で、初心者は未導入が既定。
対応: text-search / place-details（A1 Places）、route（A2 Routes）。
未対応: A3 Geocoding、A4 評判要約（保留）。

キーは本人が安全な入力先に GOOGLE_MAPS_API_KEY として登録する。
課金区分別の無料枠の残量と上限を確認済みの場合だけ
区分ごとに TRIP_MAPS_PLACES_CONFIRMED=1 / TRIP_MAPS_ROUTES_CONFIRMED=1 を設定する。どちらか無い間は
ネットワークへ接続せず、保留として終了コード3で終わる。
出力は標準出力にJSONだけ。キーを出力・保存・ログに残さない。
"""
import json
import os
import sys
import urllib.request

PLACES = "https://places.googleapis.com/v1"
ROUTES = "https://routes.googleapis.com/directions/v2:computeRoutes"


def hold(reason):
    print(f"保留（Maps付録: {reason}）", file=sys.stderr)
    return 3


def gate(cmd):
    if not os.environ.get("GOOGLE_MAPS_API_KEY"):
        return "APIキー未登録"
    flag = ("TRIP_MAPS_ROUTES_CONFIRMED" if cmd == "route"
            else "TRIP_MAPS_PLACES_CONFIRMED")
    if os.environ.get(flag) != "1":
        return "その区分の承認と無料枠の残量・上限が未確認"
    return None


def post(url, body, field_mask):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": os.environ["GOOGLE_MAPS_API_KEY"],
            "X-Goog-FieldMask": field_mask,
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def get(url, field_mask):
    req = urllib.request.Request(
        url,
        headers={
            "X-Goog-Api-Key": os.environ["GOOGLE_MAPS_API_KEY"],
            "X-Goog-FieldMask": field_mask,
        },
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def main(argv):
    if not argv:
        return hold("サブコマンドなし")
    cmd, args = argv[0], argv[1:]
    if cmd not in ("text-search", "place-details", "route"):
        return hold("未対応のサブコマンド（A3・A4は保留）")
    reason = gate(cmd)
    if reason:
        return hold(reason)
    try:
        if cmd == "text-search":
            query = args[0]
            limit = 5
            if "--limit" in args:
                limit = int(args[args.index("--limit") + 1])
            data = post(
                f"{PLACES}/places:searchText",
                {"textQuery": query, "languageCode": "ja", "maxResultCount": limit},
                "places.id,places.displayName,places.location,"
                "places.regularOpeningHours,places.rating,places.userRatingCount,places.businessStatus,places.formattedAddress",
            )
            print(json.dumps({"places": data.get("places", [])}, ensure_ascii=False))
        elif cmd == "place-details":
            data = get(
                f"{PLACES}/places/{args[0]}?languageCode=ja",
                "id,displayName,location,regularOpeningHours,rating,userRatingCount,""businessStatus,formattedAddress",
            )
            print(json.dumps(data, ensure_ascii=False))
        else:
            origin, dest = args[0], args[1]
            data = post(
                ROUTES,
                {
                    "origin": {"address": origin},
                    "destination": {"address": dest},
                    "travelMode": "DRIVE",
                },
                "routes.distanceMeters,routes.duration",
            )
            print(json.dumps({"routes": data.get("routes", [])}, ensure_ascii=False))
    except Exception:
        print("取得不可（Maps付録・通信）", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
