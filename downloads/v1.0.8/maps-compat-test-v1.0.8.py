#!/usr/bin/env python3
"""maps.py任意付録の互換テスト v1.0.8

ネットワークへ接続せずに確認する。
1. キーなしでは保留（終了コード3）で終わる。
2. キーがあっても上限未確認では保留で終わる。
3. 未対応サブコマンド（A3・A4相当）は保留で終わる。
使い方: python3 maps-compat-test-v1.0.8.py [maps-v1.0.8.pyのパス]
"""
import os
import subprocess
import sys

target = sys.argv[1] if len(sys.argv) > 1 else "maps-v1.0.8.py"


def run(args, env_extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("GOOGLE_MAPS_API_KEY", "TRIP_MAPS_PLACES_CONFIRMED", "TRIP_MAPS_ROUTES_CONFIRMED")}
    env.update(env_extra)
    return subprocess.run([sys.executable, target] + args,
                          capture_output=True, text=True, env=env, timeout=30)


cases = [
    ("キーなしは保留", ["text-search", "店", "--pro", "--limit", "3"], {}),
    ("上限未確認は保留", ["route", "A", "B", "--mode", "DRIVE"],
     {"GOOGLE_MAPS_API_KEY": "dummy-not-a-real-key"}),
    ("未対応は保留", ["geocode", "住所"], {}),
    ("Placesだけ確認済みでも経路は保留", ["route", "A", "B", "--mode", "DRIVE"],
     {"GOOGLE_MAPS_API_KEY": "dummy-not-a-real-key", "TRIP_MAPS_PLACES_CONFIRMED": "1"}),
]
failed = 0
for name, args, env in cases:
    r = run(args, env)
    ok = r.returncode == 3 and "保留" in r.stderr and not r.stdout.strip()
    print(f"{'OK' if ok else 'NG'}: {name}（終了コード{r.returncode}）")
    failed += 0 if ok else 1
print("互換テスト合格" if failed == 0 else f"互換テスト不合格 {failed}件")
sys.exit(1 if failed else 0)
