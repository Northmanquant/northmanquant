#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/test_app_sections.py — رندرِ واقعیِ اپِ تک‌صفحه‌ای + سوییچ به «🎨 چارت خصوصی»
اجرا: python3 scripts/test_app_sections.py
تحلیل زنده باید بدونِ چارتِ قدیمی رندر شود و بخشِ خصوصیِ چارت بدونِ exception بالا بیاید."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from streamlit.testing.v1 import AppTest  # noqa: E402

SECTION = "🎨 چارت خصوصی"

# ---- ۱) رندرِ پیش‌فرض — تحلیل زنده (حالا بدونِ چارتِ جاسازی‌شده) -------------
at = AppTest.from_file(os.path.join(ROOT, "app.py"), default_timeout=300)
at.run()
if at.exception:
    print(f"✗ رندرِ پیش‌فرض (تحلیل زنده): {at.exception[0].value}")
    sys.exit(1)
print("✓ رندرِ پیش‌فرض (تحلیل زنده) — تمیز، بدونِ exception")

md = "\n".join(str(e.value) for e in at.markdown) + "\n" + \
     "\n".join(str(e.value) for e in at.caption)
print("✓ اشاره‌گرِ «چارت خصوصی» در تحلیل زنده هست"
      if "چارت خصوصی" in md else "⚠ اشاره‌گر در متن‌های رندرشده پیدا نشد (هشدار)")

# ---- ۲) سوییچ به بخشِ خصوصی ---------------------------------------------------
r = next((x for x in at.radio if SECTION in (x.options or [])), None)
if r is None:
    print("✗ رادیوی بخش‌ها گزینه‌ی «چارت خصوصی» ندارد")
    sys.exit(1)
r.set_value(SECTION)
at.run()
if at.exception:
    print(f"✗ بخشِ چارت خصوصی: {at.exception[0].value}")
    sys.exit(1)
labels = [str(s.value) for s in at.subheader]
print("✓ بخشِ «🎨 چارت خصوصی» رندر شد — تمیز"
      if any("چارتِ خصوصی" in l for l in labels) else f"⚠ subheader پیدا نشد — {labels[:4]}")

# ---- ۳) موتورِ یکپارچه: رادیوی «موتورِ چارت» باید حذف شده باشد ----------------
mode_radio = next((x for x in at.radio
                   if any("موتورِ خودم" in str(o) for o in (x.options or []))), None)
if mode_radio is not None:
    print("✗ رادیوی دوحالته هنوز هست — ادغام کامل نشده")
    sys.exit(1)
print("✓ رادیوی دوحالته حذف شد — موتورِ یکپارچه")

# ---- ۴) موتورِ یکپارچه رندر می‌شود: متریک‌ها بالای چارت ------------------------
metrics = [str(m.label) for m in at.metric]
print("✓ موتورِ یکپارچه (زومِ ＋/－ + خطوطِ پلن/FVG) رندر شد — تمیز"
      if any("RSI 14" in l for l in metrics)
      else f"⚠ متریکِ RSI پیدا نشد — {metrics[:6]}")

# ---- ۵) خروجیِ HTMLِ موتور: دکمه‌های زوم و ابزارهای TV -------------------------
from core.tv_chart import build_tv_chart_html  # noqa: E402
_html = build_tv_chart_html(
    candles=[[1700000000, 1, 2, 0.5, 1.5, 10]],
    tfs={"1hour": [[1700000000, 1, 2, 0.5, 1.5, 10]]},
    base_tf="1hour", symbol="BTC-USDT", zones=[], levels=[],
    title="BTC-USDT · 1hour", dec=2)
need = ("btnZin", "btnZout", "zoomStep", "btnFit", "btnFull", "btnNow",
        "btnLive", "livePoll", "liveApply", "liveRepaint",
        "btnPct", "PriceScaleMode.Percentage",
        "btnGear", "pdlg", "IND_P_DEF", "clearCalc", "saveIndP",
        "drawVP", "پروفایلِ حجمِ بازه‌ی دید",
        "btnReplay", "rpStartAt", "rpStep", "rpPlayPause", "rpExit", "rpReset",
        "rbar", "rpSpd", "rpPos", "REPLAY_ARR", "بازپخش",
        "btnWl", "wlRows", "switchSym", "restoreSym", "refreshWL",
        "TF_BIN", "SYM_NATIVE", "PRICE_DEC", "واچ‌لیست",
        "btnGrid", "gridEnter", "gridExit", "miniCycle", "loadMini",
        "miniPoll", "gridRefill", "MINI_TFS", "gcell", "چندچارتی",
        "NQChart v1.0", "موتورِ چارتِ خودمان", "کانواسیِ نورث‌من‌کانت",
        "TITLE0", "nqtv:lastsym", "autoSym", "بازگشتِ خودکار به آخرین نماد",
        "buildLRail", "lrail", "rrail", "btnSym", "btnUndo", "btnRedo",
        "btnTheme", "applyTheme", "thCols", "nqtv:theme", "body.light",
        "pollBA", "bookTicker", "baBid", "baAsk", "tvtheme", "mid",
        "pax", "syncOvlClip", "clipPath", "_dbl", "زومِ عمودی", "TF_BIN[S.tf][0]",
        "replace(/[^A-Za-z0-9]/g", "نگاشتِ تایم‌فریم→Binance")
if all(k in _html for k in need):
    print("✓ زوم · زنده · ٪ · ⚙ · ⏪ · ☰ · ▦ · موتورِ خودمان · ماندگاری · ریل‌های TV · تمِ روشن · Bid/Ask — همه در خروجی")
else:
    missing = [k for k in need if k not in _html]
    print(f"✗ در HTMLِ موتور نیست: {missing}")
    sys.exit(1)

# ---- ۶) ماندگاری بعد از رفرش: nav_remember در صفحات + سکشنِ کوئری‌پارامتریِ خانه ----
from pathlib import Path  # noqa: E402

_ab = (Path(__file__).resolve().parent.parent / "app_base.py").read_text(encoding="utf-8")
for _k in ("def nav_remember", "nq:page", 'st.query_params.get("sec")', "nav_section"):
    if _k not in _ab:
        print(f"✗ در app_base.py نیست: {_k}")
        sys.exit(1)
_pgs = sorted((Path(__file__).resolve().parent.parent / "pages").glob("*.py"))
_miss = [p.name for p in _pgs if f'nav_remember("{p.stem}")' not in p.read_text(encoding="utf-8")]
if _miss:
    print(f"✗ این صفحات nav_remember ندارند: {_miss}")
    sys.exit(1)
_cs = (Path(__file__).resolve().parent.parent / "pages" / "12_Chart_Studio.py").read_text(encoding="utf-8")
for _k in ('_qp_get("cs")', '_qp_set("wl"', '_qp_get("src")'):
    if _k not in _cs:
        print(f"✗ چارت‌استودیو ماندگاریِ qp ندارد: {_k}")
        sys.exit(1)
print(f"✓ ماندگاری بعد از رفرش — nav_remember در {len(_pgs)} صفحه + سکشنِ کوئری‌پارامتریِ خانه + نمادِ چارت‌استودیو")

print("✅ app_sections پاس شد — هر سه مسیر سبز")
