# -*- coding: utf-8 -*-
"""test_night_range.py — تستِ «روتینِ شبانهٔ 00:45 ایران» + دروازهٔ ربات
=====================================================================
همه‌چیز با تزریق (بدونِ شبکه، بدونِ رباتِ واقعی): کندلِ 00:45 → دو خطِ صاف
تا 02:45 → جهتِ شکست با کلوز → تحویل به عامل‌ها → فقط tagِ night_range به
ربات می‌گذرد و بقیهٔ pushها پشتِ دروازه می‌مانند. ریاضیِ وقتِ ایران هم چک
می‌شود: 00:45 تهران = 21:15 UTCِ روزِ قبل."""
import json
import os
import py_compile
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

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
for rel in ("core/night_range.py", "core/telegram.py", "pages/13_Grok_Terminal.py"):
    py_compile.compile(os.path.join(ROOT, rel), doraise=True)
    ok(True, f"کامپایل: {rel}")

print("— ریاضیِ وقتِ ایران (UTC+3:30 ثابت) —")
from core import night_range as NR  # noqa: E402
from core import telegram as TG  # noqa: E402

DAY = datetime(2026, 3, 15, 1, 0, tzinfo=NR.IRAN)          # وسطِ پنجره
open_ms = NR.candle_open_ms(DAY)
utc_open = datetime.fromtimestamp(open_ms / 1000, timezone.utc)
ok(utc_open == datetime(2026, 3, 14, 21, 15, tzinfo=timezone.utc),
   "00:45 تهران = 21:15 UTCِ روزِ قبل")
ok(NR.watch_end_ms(DAY) == open_ms + 120 * 60_000, "پایانِ پنجره = بازشدن + ۱۲۰ دقیقه (02:45)")
ok(NR.in_window(datetime(2026, 3, 15, 0, 45, tzinfo=NR.IRAN)), "00:45 داخلِ پنجره")
ok(NR.in_window(datetime(2026, 3, 15, 2, 44, tzinfo=NR.IRAN)), "02:44 داخلِ پنجره")
ok(not NR.in_window(datetime(2026, 3, 15, 2, 46, tzinfo=NR.IRAN)), "02:46 بیرونِ پنجره")
ok(not NR.in_window(datetime(2026, 3, 15, 0, 30, tzinfo=NR.IRAN)), "00:30 بیرونِ پنجره")
ok("00:45 ایران" in NR.schedule_note(DAY) or "فعال" in NR.schedule_note(DAY),
   "یادداشتِ زمان‌بندی صادقانه")

print("— تشخیصِ جهت با کلوز (تماسِ خط حکم نمی‌دهد) —")
candle = {"t": open_ms, "o": 95.0, "h": 100.0, "l": 90.0, "c": 97.0}
ok(NR.detect_breakout(candle, [[open_ms + 300_000, 101.0]])["dir"] == "up",
   "کلوزِ بالای سقف = شکستِ رو به بالا")
ok(NR.detect_breakout(candle, [[open_ms + 300_000, 89.5]])["dir"] == "down",
   "کلوزِ زیرِ کف = شکستِ رو به پایین")
ok(NR.detect_breakout(candle, [[open_ms + 300_000, 100.0]]) is None,
   "کلوزِ دقیقاً روی سقف = شکست نیست")
ok(NR.detect_breakout(candle, [[open_ms + 300_000, 90.0]]) is None,
   "کلوزِ دقیقاً روی کف = شکست نیست")
ok(NR.detect_breakout(candle, [[open_ms + 300_000, 95.0]]) is None, "داخلِ بازه = هیچ")

print("— چرخهٔ کامل با تزریق (شکستِ رو به بالا) —")
tmp = tempfile.mkdtemp()
NR.STATE_PATH = Path(tmp) / "nr.json"
NR.DESK_LOG = Path(tmp) / "desk.jsonl"
TG.enabled = lambda: True   # باتِ پیکربندی‌شده فرض می‌شود — ارسالِ واقعی با fake_send جایگزین است
TF_MS = NR.TF_MS
KLS = {
    open_ms: [[open_ms, "95", "100", "90", "97", "0", open_ms + TF_MS - 1]],
    open_ms + TF_MS: [
        [open_ms + TF_MS, "95", "96", "91", "92", "0", open_ms + 2 * TF_MS - 1],
        [open_ms + 2 * TF_MS, "95", "102", "94", "101", "0", open_ms + 3 * TF_MS - 1],
        [open_ms + 3 * TF_MS, "95", "104", "95", "103", "0", open_ms + 4 * TF_MS - 1],
    ],
}


class _R:
    def __init__(self, rows):
        self._rows = rows

    def json(self):
        return self._rows


def fake_fetch(url, params=None, timeout=None, **kw):
    return _R(KLS.get(params["startTime"], []))


sends = []


def fake_send(msg, tag="general", **kw):
    sends.append((msg, tag))
    return True


def fake_identify(base):
    return {}, f"تحلیلِ تستی برای {base}: ورودِ کاغذی در مسیرِ شکست"


st, msg = NR.run_cycle("BTC-USDT", now=DAY, _fetch=fake_fetch,
                       _identify=fake_identify, _send=fake_send)
ok(st.get("status") == "up", "وضعیتِ شب = up")
ok(st.get("high") == 100.0 and st.get("low") == 90.0, "سقف/کفِ واقعیِ کندلِ 00:45")
ok(len(sends) == 1 and sends[0][1] == "night_range",
   "فقط یک پیام با tag night_range به ربات رفت")
ok("شکستِ رو به بالا" in msg and "تحلیلِ تستی برای BTC" in msg,
   "پیامِ ربات = جهتِ شکست + نتیجهٔ عامل‌ها")
ok(f"خطِ سقف: <b>{100.0:g}</b>" in msg and f"خطِ کف: <b>{90.0:g}</b>" in msg,
   "دو خطِ صاف با اعدادِ واقعی در پیام")
saved = json.loads(NR.STATE_PATH.read_text(encoding="utf-8"))
ok(saved.get("breakout", {}).get("dir") == "up" and saved.get("bot", {}).get("sent") is True,
   "فایلِ وضعیت: شکست + ارسالِ یک‌بارِ ربات")
ok(NR.DESK_LOG.exists() and "night-range" in NR.DESK_LOG.read_text(encoding="utf-8"),
   "جهت در دفترِ LOGGER ثبت شد (تحویل به عامل‌ها)")
ok(NR.svg_window(st).count("stroke-dasharray") == 2, "SVG = دو خطِ صافِ dashed")
ok("circle" in NR.svg_window(st), "نقطهٔ شکست روی SVG")

print("— حالت‌های صادقانهٔ دیگر —")
sends.clear()
st2, msg2 = NR.run_cycle("BTC-USDT", now=datetime(2026, 3, 15, 0, 10, tzinfo=NR.IRAN),
                         _fetch=fake_fetch, _identify=fake_identify, _send=fake_send)
ok(st2.get("status") == "pending" and not sends, "قبل از 00:45 = pending و بدونِ پیام به ربات")
sends.clear()
NR.STATE_PATH.unlink(missing_ok=True)      # شبِ تازه — وگرنه «یک‌بار در شب» درست است و دوباره نمی‌فرستد
KLS_FLAT = {
    open_ms: [[open_ms, "95", "100", "90", "97", "0", open_ms + TF_MS - 1]],
    open_ms + TF_MS: [
        [open_ms + TF_MS, "95", "96", "91", "92", "0", open_ms + 2 * TF_MS - 1],
        [open_ms + 2 * TF_MS, "95", "97", "92", "93", "0", open_ms + 3 * TF_MS - 1],
        [open_ms + 3 * TF_MS, "95", "96", "91", "91", "0", open_ms + 4 * TF_MS - 1],
    ],
}
st3, msg3 = NR.run_cycle("BTC-USDT", now=datetime(2026, 3, 15, 3, 0, tzinfo=NR.IRAN),
                         _fetch=lambda u, params=None, timeout=None, **kw: _R(KLS_FLAT.get(params["startTime"], [])),
                         _identify=fake_identify, _send=fake_send)
ok(st3.get("status") == "flat" and "بدونِ شکست" in msg3, "پایانِ پنجره بدونِ شکست = flat")
ok(len(sends) == 1 and sends[0][1] == "night_range", "نتیجهٔ flat هم فقط یک‌بار به ربات رفت")
sends.clear()
KLS2 = {open_ms: []}   # کندل نیامد
st4, msg4 = NR.run_cycle("BTC-USDT", now=DAY,
                         _fetch=lambda u, params=None, timeout=None, **kw: _R(KLS2.get(params["startTime"], [])),
                         _identify=fake_identify, _send=fake_send)
ok(st4.get("status") == "no-data" and "نیامد" in msg4, "بدونِ داده = no-dataِ صادقانه، بدونِ عددِ ساختگی")
print("— بیدارباش از خواب: بازسازیِ کاملِ شبِ ازدست‌رفته —")
sends.clear()
NR.save_status({"date": "2026-03-14", "symbol": "BTC", "status": "up",
                "bot": {"sent": True}, "closes": []})
ok(NR._maybe_run(now=datetime(2026, 3, 15, 9, 0, tzinfo=NR.IRAN),
                 _fetch=fake_fetch, _identify=fake_identify, _send=fake_send) is True,
   "اپ کل شب خواب بود + بازدیدِ صبح → شبِ جدید از کندل‌های واقعی بازسازی شد")
_saved = json.loads(NR.STATE_PATH.read_text(encoding="utf-8"))
ok(_saved.get("date") == "2026-03-15" and _saved.get("status") == "up",
   "وضعیتِ بازسازی‌شده = up برای شبِ جدید")
ok(len(sends) == 1 and sends[0][1] == "night_range",
   "نتیجهٔ بازسازی‌شده یک‌بار به ربات رفت")
sends.clear()
ok(NR._maybe_run(now=datetime(2026, 3, 15, 9, 30, tzinfo=NR.IRAN),
                 _fetch=fake_fetch, _identify=fake_identify, _send=fake_send) is False
   and not sends, "بازدیدِ بعدی در همان روز = بدونِ تکرار و بدونِ پیامِ دوم")
NR.save_status({"date": "2026-03-15", "symbol": "BTC", "status": "pending", "closes": []})
ok(NR._maybe_run(now=datetime(2026, 3, 15, 0, 10, tzinfo=NR.IRAN),
                 _fetch=fake_fetch, _identify=fake_identify, _send=fake_send) is False,
   "قبل از 00:45 با وضعیتِ pending = نخ کاری نمی‌کند")

print("— دروازهٔ ربات: غیر از night_range هیچ پیامی عبور نمی‌کند —")
ok(TG._gate("general") is False, "pushِ عمومی (autopilot/daily_report/…) رد می‌شود")
ok(TG._gate("night_range") is True, "پیامِ روتینِ شبانه عبور می‌کند")
ok(TG._gate("general", force=True) is True, "force پاسخِ دستوریِ بات را از مسیرِ مستقل باز می‌گذارد")
ok(TG.send("", tag="night_range") is False, "متنِ خالی = بدونِ ارسال")
TG._cfg = lambda: ("tok", "1")          # پیکربندیِ فرضی — دروازه قبل از شبکه رد می‌کند
ok(TG.send("سلام", tag="general") is False, "پیامِ tag غیرمجاز حتی با باتِ پیکربندی‌شده رد می‌شود")

print("— اتصالِ صفحه و پاک‌سازیِ چارت خصوصی —")
_pg = open(os.path.join(ROOT, "pages", "13_Grok_Terminal.py"), encoding="utf-8").read()
ok("from core import night_range as NR" in _pg and "ensure_thread" in _pg,
   "p13 نخِ شبانه را بوت می‌کند")
ok("روتینِ شبانهٔ 00:45 ایران" in _pg and "run_cycle" in _pg,
   "بخشِ شبانه در p13: وضعیت + اجرای دستی")
_ab = open(os.path.join(ROOT, "app_base.py"), encoding="utf-8").read()
ok('if section != "🎨 چارت خصوصی":' in _ab, "تیکر/سشن‌ها در چارت خصوصی رندر نمی‌شوند")
ok("candle_count = 160" in _ab, "پیش‌فرضِ تعدادِ کندل جایگزینِ اسلایدر شد")
ok('st.slider("تعداد کندل روی چارت"' not in _ab and "نمایش نواحی FVG / BVG روی چارت" not in _ab,
   "اسلایدر و چک‌باکسِ حذف‌شده دیگر در app_base نیستند")
ok("_NR.ensure_thread()" in _ab, "داشبورد هم نخِ شبانه را بوت می‌کند — بازسازی بعد از خواب")

print(f"===== نتیجه: {_PASS} سبز / {_FAIL} قرمز =====")
sys.exit(1 if _FAIL else 0)
