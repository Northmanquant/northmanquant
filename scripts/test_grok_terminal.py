# -*- coding: utf-8 -*-
"""test_grok_terminal.py — تستِ بخشِ «ترمینالِ گروک‌بات» (p13)
============================================================
بازسازیِ کاملِ داشبوردِ اسکرین‌شاتِ کاربر باید کامل باشد: همه‌ی مؤلفه‌های عکس
در HTML هستند، صفحه در منو ثبت است، و تیکِ نمایشی عددها را درست جلو می‌برد."""
import ast
import os
import py_compile
import sys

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


print("— compile —")
for rel in ("core/grok_terminal.py", "pages/13_Grok_Terminal.py"):
    py_compile.compile(os.path.join(ROOT, rel), doraise=True)
    ok(True, f"کامپایل: {rel}")

print("— ثبت در منو —")
from core import i18n as I  # noqa: E402
ids = {p[0] for p in I.NAV_PAGES}
ok("p13" in ids, "p13 در NAV_PAGES است")
p13 = next(p for p in I.NAV_PAGES if p[0] == "p13")
ok(p13[1] == "pages/13_Grok_Terminal.py" and os.path.exists(os.path.join(ROOT, p13[1])),
   "مسیرِ p13 درست و فایل موجود است")
ok("p13" in I.NAV_GROUPS[0][2], "p13 در گروهِ کریپتو است")

print("— محتوای صفحه —")
_pg = open(os.path.join(ROOT, "pages", "13_Grok_Terminal.py"), encoding="utf-8").read()
ok('nav_remember("13_Grok_Terminal")' in _pg, "nav_remember ثبت شده (ماندگاریِ رفرش)")
ok('setup_i18n(page="p13")' in _pg, "setup_i18n با p13")
ok("paper" in _pg and "اتصال" in _pg, "هشدارِ paper/بدونِ اتصال در صفحه هست")

print("— همه‌ی مؤلفه‌های عکس در HTML —")
from core import grok_terminal as GT  # noqa: E402
html = GT.build_html(0)
need = ["Northmanquant", "sol-desk v2", "running · 03:09:26",
        "one prompt · six agents · hard handoffs", "RISK · LOSERS $PIPPIP",
        "$876.67", "$407.07", "28 trades · 12 W · 8 L",
        "northmanquant — sol-desk — six agents — hard handoffs", "$BCoriki.1x · paper ✓ · live",
        "SCOUT", "FILTER", "ANALYST", "EXECUTOR", "RISK", "LOGGER", "YOU",
        "finds fresh Solana pairs", "kills what fails the rules", "scores what's left 0–100",
        "places the trades", "guards every entry", "writes everything down",
        "phone on charge · went to sleep", "phone charging 98%",
        "$KIKIKI", "$MODEE", "$GUMBO", "$PEEL", "$D0OMX", "IDLE",
        "2.1 pairs/min", "658 seen", "658 killed", "82 scored", "22 trades", "22 stops",
        "#738", "REMOVE", "PAUSE",
        "FILTER · 8 HARD RULES", "mint / freeze revoked", "LP burned or locked",
        "liquidity ≥ $40k", "top 10 holders ≤ 30%", "bundled wallets &lt; 5%",
        "checking $Z0RBI · rule 2/8",
        "ANALYST · SCORE 0–100", "momentum", "unique buyers", "smart wallets",
        "scoring", "EXECUTOR · RISK · POSITION", "illustrative",
        "TRAILING", "$82.02 (8%)", "-8%", "trail on · lock under peak", "+$89.0%",
        "+150 trail", "entry",
        "STATS FROM THE NIGHT", "paper runs first", "665", "606", "81%",
        "12 W / 8 L", "-$4.77", "+$118.03",
        "one result ≠ net typical", "memecoins are extremely high risk",
        "you can lose everything", "not financial advice",
        "tail -f night.log", "line #790", "02:14:35", "$ZIZI", "$PIPLOF",
        "$SCK0ME", "$YAYA", "$PIPPA", "trail 11%"]
miss = [k for k in need if k not in html]
ok(not miss, f"همه‌ی {len(need)} مؤلفه‌ی عکس در HTML هست" + (f" — نیست: {miss}" if miss else ""))
ok("Grok Bot" not in html and "grok-bot" not in html,
   "برندِ قدیمی حذف شده — به درخواستِ کاربر نامِ بخش شد Northmanquant")

print("— تیکِ نمایشی (بدونِ اتصال) —")
h3 = GT.build_html(3)
ok("running · 03:10:26" in h3, "تایمر با ۳ تیک ۶۰ ثانیه جلو رفته (03:10:26)")
ok("#741" in h3 and "line #793" in h3, "شماره‌ی خطِ لاگر و لاگ جلو رفته")
ok("664 seen" in h3, "شمارنده‌ی SCOUT با تیک جلو رفته")
ok("03:00:15" in h3 and "rule 6: top-10 ≤ 30% — killed" in h3, "خطِ تازه‌ی لاگ اضافه شده")
ok("02:14:35" in h3, "لاگِ اصلیِ عکس دست‌نخورده مانده")

print("— رندرِ واقعی با AppTest —")
from streamlit.testing.v1 import AppTest  # noqa: E402
at = AppTest.from_file(os.path.join(ROOT, "pages", "13_Grok_Terminal.py"), default_timeout=300)
at.run()
ok(not at.exception, "صفحه بدونِ exception رندر شد")
_md = "".join(getattr(x, "value", "") or "" for x in at.markdown)
ok("$876.67" in _md and "tail -f night.log" in _md, "داشبورد در خروجیِ واقعیِ Streamlit هست")
btn = [b for b in at.button if b.key == "nq13_tick_btn"]
ok(bool(btn), "دکمه‌ی «تیکِ بعدی» رندر شده")
if btn:
    btn[0].click()
    at.run()
    ok(not at.exception, "بعد از کلیکِ تیک هم بدونِ exception")
    ok("03:09:46" in "".join(getattr(x, "value", "") or "" for x in at.markdown),
       "با یک تیک، تایمر ۲۰ ثانیه جلو رفت")

print(f"\n===== نتیجه: {_PASS} سبز / {_FAIL} قرمز =====")
sys.exit(1 if _FAIL else 0)
