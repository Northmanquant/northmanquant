# -*- coding: utf-8 -*-
"""test_night_window.py — تستِ چارتِ شبانهٔ 00:45 اپ
=====================================================
۱) fetch_window_candles: پنجرهٔ یک‌ساعته = دقیقاً ۱۲ کندلِ ۵دقیقه‌ای از 00:45،
   مرتب، با تزریق (بدونِ شبکه)؛ خروجِ خرابِ شبکه = [] (صادقانه).
۲) night_candles_svg: دو خطِ صافِ سقف/کف + ۱۲ کندل + نقطهٔ شکست + محورِ تهران.
۳) ضدلگ: وجودِ کش‌های جدید (_tick_cached / _top_coins_cached / _night_candles_cached)."""
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

_PASS = _FAIL = 0


def ok(cond, msg):
    global _PASS, _FAIL
    print(("  ✓ " if cond else "  ✗ ") + msg)
    if cond:
        _PASS += 1
    else:
        _FAIL += 1


print("— پنجرهٔ کندل‌ها (تزریقی، بدونِ شبکه) —")
from core import night_range as NR  # noqa: E402

DAY = datetime(2026, 3, 15, 1, 0, tzinfo=NR.IRAN)
start = NR.candle_open_ms(DAY)
rows = [[start + i * 300_000, "100", "110", "95", str(100 + i), "10"] for i in range(12)]
candles = NR.fetch_window_candles("BTC", DAY, hours=1.0, _fetch=lambda *a, **k: rows)
ok(len(candles) == 12, "پنجرهٔ یک‌ساعت = ۱۲ کندلِ ۵دقیقه‌ای")
ok(candles[0]["t"] == start, "اولین کندل دقیقاً بازشدنِ 00:45 است")
ok([c["t"] for c in candles] == sorted(c["t"] for c in candles), "کندل‌ها مرتب‌اند")
ok(NR.fetch_window_candles("BTC", DAY, hours=1.0, _fetch=lambda *a, **k: []) == [],
   "شبکهٔ خراب = [] صادقانه")

print("— SVGِ چارتِ شبانه —")
import app_base as B  # noqa: E402

svg = B.night_candles_svg(candles)
ok(svg.count("<rect") == 12, "۱۲ بدنهٔ کندل کشیده شد")
ok("stroke='#34d399'" in svg and "stroke='#fb7185'" in svg, "دو خطِ سقف/کف با رنگِ سبز/قرمز")
ok("high 110" in svg and "low 95" in svg, "برچسبِ قیمتِ خطوط واقعی است")
ok("00:45" in svg and "01:45" in svg, "محورِ زمان به وقتِ تهران")
bo = NR.detect_breakout({"h": 110.0, "l": 95.0}, [[c["t"], c["c"]] for c in candles[1:]])
ok(bo is not None and bo["dir"] == "up", "شکست: اولین کلوزِ بالای سقف (111 > 110)")
svg2 = B.night_candles_svg(candles, breakout=bo)
ok("breakout" in svg2 and "<circle" in svg2, "نقطهٔ شکست روی چارت")
ok(B.night_candles_svg([]) == "", "بدونِ داده = بدونِ SVG (پیامِ صادقانه در تب)")

print("— ضدلگ: کش‌های جدید —")
ok(hasattr(B, "_tick_cached"), "کشِ ۸ثانیه‌ایِ تیک تعریف شده")
ok(hasattr(B, "_top_coins_cached"), "کشِ ۶۰ثانیه‌ایِ برترین‌ها تعریف شده")
ok(hasattr(B, "_night_candles_cached"), "کشِ کندل‌های شبانه تعریف شده")
ok(B._tick_cached.__wrapped__ is not None and B._top_coins_cached.__wrapped__ is not None,
   "هر دو واقعاً cache_data هستند")
src = open(os.path.join(ROOT, "app_base.py"), encoding="utf-8").read()
ok("fetch_top_coins(exchange, 500_000, 14)" not in src.replace(
    "def fetch_top_coins", ""), "مارکی دیگر در هر rerun شبکه را نمی‌کوبید")

print(f"\nنتیجه: {_PASS} سبز / {_FAIL} قرمز")
sys.exit(1 if _FAIL else 0)
