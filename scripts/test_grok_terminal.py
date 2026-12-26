# -*- coding: utf-8 -*-
"""test_grok_terminal.py — تستِ بخشِ «Northmanquant Terminal» (p13)
===================================================================
میزِ عامل‌های زنده: صفحه در منو ثبت است، داشبورد از state واقعی رندر می‌شود
(با sample_viewِ تستی و حالتِ خالیِ صادقانه)، هیچ ردی از برندِ قدیمی نیست و
رندرِ واقعیِ AppTest بدونِ exception است — و در حالتِ اولیه هیچ شبکه‌ای نمی‌خواهد."""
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
for rel in ("core/grok_terminal.py", "pages/13_Grok_Terminal.py", "core/agent_desk.py"):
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
ok(p13[3] == "Northmanquant", "برچسبِ منو = Northmanquant")

print("— محتوای صفحه —")
_pg = open(os.path.join(ROOT, "pages", "13_Grok_Terminal.py"), encoding="utf-8").read()
ok('nav_remember("13_Grok_Terminal")' in _pg, "nav_remember ثبت شده (ماندگاریِ رفرش)")
ok('setup_i18n(page="p13")' in _pg, "setup_i18n با p13")
ok("agent_desk" in _pg and "run_identify" in _pg, "موتورِ زنده در صفحه وصل است")
ok("run_every" in _pg and "fragment" in _pg, "fragmentِ زندهٔ ۳۰ثانیه‌ای")
ok("text_input" in _pg, "ورودیِ ارز برای شناسایی")
ok("paper" in _pg and "واقعی" in _pg, "هشدارِ paper-روی-دادهٔ-واقعی")
ok("GT_VERSION" in _pg and "importlib.reload" in _pg, "گاردِ ضدِ کشِ کهنه (ریلودِ ماژولِ ناهم‌نسخه)")
ok("except Exception" in _pg and "Reboot" in _pg, "خطای رندرِ پنل فلج‌کننده نیست — پیامِ صادقانه")

print("— داشبورد از state واقعی (sample_viewِ تستی) —")
from core import grok_terminal as GT  # noqa: E402
ok(getattr(GT, "GT_VERSION", "") == "live-2", "GT_VERSION در ماژولِ رندر ثبت شده")
html = GT.build_html(GT.sample_view())
need = ["Northmanquant", "agent-desk v2", "running · 00:41:12",
        "RISK · paper · stop −8% · trail +12%", "one coin in · seven agents · real data",
        "$431.87", "paper seed $407.07", "1 trades · 1 W · 0 L",
        "SCOUT", "FILTER", "ANALYST", "EXECUTOR", "RISK", "LOGGER", "YOU",
        "LIVE FLOW", "$SOL", "+6.2% 24h", "PIPELINE · SIX AGENTS · REAL COUNTS",
        "312 seen", "5 killed", "FILTER · 8 HARD RULES · REAL VALUES",
        "نقدشوندگی ≥ $10M", "RSI(14)", "checking $SOL", "8/8 rules ok",
        "ANALYST · SCORE 0–100 · REAL", "momentum", "liquidity rank", "score", "64",
        "EXECUTOR · RISK · POSITION", "trailing stop", "$SOL", "TRAILING" if False else "ARMED",
        "entry (real)", "stop (live)", "pnl (live px)", "+1.8%",
        "STATS FROM THE DESK", "pairs scanned", "wins / losses", "best trade (real)",
        "not financial advice", "tail -f night.log", "line #12",
        "2026-12-26T10:31:02Z", "no fake numbers, no real orders"]
miss = [k for k in need if k not in html]
ok(not miss, f"همه‌ی {len(need)} مؤلفه در HTML هست" + (f" — نیست: {miss}" if miss else ""))
ok("<span class='gk-title'>Northmanquant" in html, "تیترِ دو‌رنگِ سرصفحه: Northmanquant Terminal")
ok("Grok Bot" not in html and "grok-bot" not in html, "برندِ قدیمی حذف شده — نام = Northmanquant")
ok("$876.67" not in html and "28 trades" not in html, "عددهای نمایشیِ عکس دیگر در خروجیِ واقعی نیستند")

print("— حالتِ خالی = صادقانه، نه ساختگی —")
empty = GT.build_html({})
ok("no live scan yet" in empty, "بدونِ اسکن → راهنمای صادقانه در LIVE FLOW")
ok("awaiting first cycle" in empty, "پانوشتِ کارت‌ها در انتظارِ اولین چرخه")
ok("$0.00" in empty, "بالانسِ صفرِ تازه — بذر بعد از اولین save واقعی می‌نشیند")
ok("idle — waiting for YOU" in empty, "خطِ checking در حالتِ idle")

print("— رندرِ واقعی با AppTest (بدونِ شبکه در حالتِ اولیه) —")
from streamlit.testing.v1 import AppTest  # noqa: E402
at = AppTest.from_file(os.path.join(ROOT, "pages", "13_Grok_Terminal.py"), default_timeout=300)
at.run()
ok(not at.exception, "صفحه بدونِ exception رندر شد")
_md = "".join(getattr(x, "value", "") or "" for x in at.markdown)
ok("Northmanquant" in _md and "tail -f night.log" in _md, "داشبورد در خروجیِ واقعیِ Streamlit هست")
ok("tail -f night.log" in _md, "بخشِ لاگِ زنده رندر شد")
ti = [x for x in at.text_input if x.key == "nq13_coin_input"]
ok(bool(ti), "ورودیِ ارز رندر شده")
btn = [b for b in at.button if b.key == "nq13_run"]
ok(bool(btn), "دکمهٔ «شناساییِ این ارز» رندر شده")

print(f"\n===== نتیجه: {_PASS} سبز / {_FAIL} قرمز =====")
sys.exit(1 if _FAIL else 0)
