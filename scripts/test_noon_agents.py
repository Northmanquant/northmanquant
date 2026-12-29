# -*- coding: utf-8 -*-
"""test_noon_agents.py — تستِ «روتینِ روزانهٔ ۱۲:۴۵ ایجنت‌ها» + دروازهٔ tagِ نو
==============================================================================
همه‌چیز با تزریق (بدونِ شبکه، بدونِ رباتِ واقعی): پنجرهٔ ۱۲:۴۵→۱۳:۴۵ ایران با
کندل‌های ساختگیِ قطعی → اندازه‌گیری → رأیِ هشت عامل → ورودِ کاغذی → بستنِ فردا
با قیمتِ تزریقی → لیدربوردِ تجمعی → ضدِتکرار → دروازهٔ تلگرام.
"""
import json
import os
import py_compile
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

os.environ.pop("TG_OPEN", None)
os.environ.pop("TG_ONLY", None)

_PASS = _FAIL = 0


def ok(cond, msg):
    global _PASS, _FAIL
    print(("  ✓ " if cond else "  ✗ ") + msg)
    if cond:
        _PASS += 1
    else:
        _FAIL += 1


print("— compile —")
for rel in ("core/noon_agents.py", "core/telegram.py", "scripts/noon_agents_ci.py"):
    py_compile.compile(os.path.join(ROOT, rel), doraise=True)
    ok(True, f"کامپایل: {rel}")

from core import noon_agents as NA  # noqa: E402
from core import telegram as TG  # noqa: E402

print("— ریاضیِ وقتِ ایران (UTC+3:30 ثابت) —")
DAY1 = datetime(2026, 12, 30, 13, 46, tzinfo=NA.IRAN)
S1 = NA.window_start_ms(DAY1)
E1 = NA.window_end_ms(DAY1)
utc_start = datetime.fromtimestamp(S1 / 1000, __import__("datetime").timezone.utc)
ok(utc_start.strftime("%Y-%m-%d %H:%M") == "2026-12-30 09:15",
   "۱۲:۴۵ تهران = 09:15 UTC همان روز")
ok(E1 == S1 + 60 * 60_000, "پایانِ پنجره = شروع + ۶۰ دقیقه (۱۳:۴۵)")


# ------------------------------------------------------------ دادهٔ ساختگیِ قطعی
def _rows(start_ms, prices, vol=100.0):
    """کندل‌های 5m از فهرستِ کلوزها — o=کلوزِ قبلی · سبز/قرمزِ قطعی."""
    rows = []
    for i in range(len(prices) - 1):
        o, c = prices[i], prices[i + 1]
        h = max(o, c) * 1.0005
        l = min(o, c) * 0.9995
        rows.append([start_ms + i * 300_000, o, h, l, c, vol])
    return rows


RISING = _rows(S1, [100.0 * (1.005 ** i) for i in range(13)])      # +۰.۵٪ در هر کندل
FALLING = _rows(S1, [100.0 / (1.005 ** i) for i in range(13)])     # −۰.۵٪ در هر کندل
FLAT = _rows(S1, [100.0 + (0.02 if i % 2 else -0.02) for i in range(13)])
GOLD_UP = _rows(S1, [2400.0 + 2.0 * i for i in range(13)])          # طلا: صعودیِ ملایم


def _yahoo_payload(rows):
    q = {"open": [r[1] for r in rows], "high": [r[2] for r in rows],
         "low": [r[3] for r in rows], "close": [r[4] for r in rows],
         "volume": [r[5] for r in rows]}
    return {"chart": {"result": [{"timestamp": [int(r[0] // 1000) for r in rows],
                                  "indicators": {"quote": [q]}}]}}


EXITS = {"BTC": 107.0, "ETH": 93.0, "BNB": 108.0, "GOLD": 2440.0}


def fetch_stub(url, params):
    """تزریقِ داده: پنجرهٔ ورود → کندل‌های پنجره · تماسِ قیمت → آخرین کلوزِ تزریقی."""
    if "finance.yahoo.com" in url:
        if int(params.get("period1", 0)) * 1000 == S1 - 60_000:
            return _yahoo_payload(GOLD_UP)                     # کندل‌های پنجرهٔ طلا
        p1 = int(params.get("period1", 0)) * 1000
        rows = _rows(p1, [EXITS["GOLD"]] * 9)                   # قیمتِ لحظه‌ایِ طلا (۹ کندل برای حاشیهٔ مرزی)
        return _yahoo_payload(rows)
    key = str(params.get("symbol", "")).replace("USDT", "")
    if params.get("startTime") == S1 and params.get("endTime") == E1:
        return {"BTC": RISING, "ETH": FALLING, "BNB": RISING}.get(key, [])
    px = EXITS.get(key)
    t = int(params.get("startTime", 0))
    return [[t, px, px, px, px, 0.0]] if px else []


SENT_LOG = []


def send_stub(text, **kw):
    SENT_LOG.append((kw.get("tag"), text))
    return True


print("— اندازه‌گیریِ کندل‌ها —")
m_up = NA.measure(RISING)
ok(m_up and m_up["n"] == 12, "۱۲ کندلِ ۵دقیقه‌ای در پنجرهٔ یک‌ساعته")
ok(m_up["direction"] == "up" and m_up["move"] > 1.0, "حرکتِ خالصِ صعودی + جهتِ بالا")
ok(m_up["greens"] == 12 and m_up["reds"] == 0, "همهٔ کندل‌ها سبز در روندِ صعودی")
ok(m_up["biggest"]["dir"] == "up" and m_up["biggest"]["pct"] > 0.4, "بزرگ‌ترین کندلِ صعودی")
m_dn = NA.measure(FALLING)
ok(m_dn["direction"] == "down" and m_dn["greens"] == 0 and m_dn["reds"] == 12, "روندِ نزولی: همهٔ قرمز + جهتِ پایین")
m_fl = NA.measure(FLAT)
ok(m_fl["direction"] == "flat", "پنجرهٔ بی‌روند → خنثی")
ok(not NA.measure(RISING[:3]), "زیرِ ۶ کندل = بی‌داده")

print("— رأیِ هشت عامل روی داده‌های یک ساعت —")
votes = {a["key"]: NA.AGENT_FNS[a["key"]](RISING) for a in NA.AGENTS}
ok(len(NA.AGENTS) == 8 and len(votes) == 8, "هشت عاملِ «دفترِ ایجنت‌ها»")
for key in ("روند EMA50", "مومنتوم", "شکست کانال", "سوپرترند", "جریان پول", "FVG", "BVG"):
    ok(votes[key][0] == 1, f"{key}: لانگ روی روندِ صعودی ({votes[key][1]})")
ok(votes["بازگشت به میانگین"][0] == -1, "بازگشت به میانگین: شورت روی اوجِ پنجره")
v_dn = NA.AGENT_FNS["روند EMA50"](FALLING)
ok(v_dn[0] == -1, "سوارِ روند: شورت روی روندِ نزولی")
ok(NA.AGENT_FNS["مومنتوم"](FLAT)[0] == 0, "مومنتوم روی پنجرهٔ بی‌روند: خنثی")

print("— ورودهای کاغذیِ عامل‌ها —")
entries = NA.agent_entries({"BTC": RISING, "ETH": FALLING, "GOLD": []})
btc_longs = [e for e in entries if e["symbol"] == "BTC" and e["dir"] == "long"]
eth_shorts = [e for e in entries if e["symbol"] == "ETH" and e["dir"] == "short"]
ok(len(btc_longs) >= 6, f"BTC صعودی → {len(btc_longs)} ورودِ لانگ")
ok(len(eth_shorts) >= 6, f"ETH نزولی → {len(eth_shorts)} ورودِ شورت")
ok(all(e["symbol"] != "GOLD" for e in entries), "طلا بدونِ داده → بدونِ ورود")
ok(all(abs(e["entry"] - RISING[-1][4]) < 1e-9 for e in btc_longs), "ورود با کلوزِ پایانیِ پنجره")

print("— اجرای پنجرهٔ امروز (run_enter با تزریق) —")
TMP = Path(tempfile.mkdtemp())
ST1 = TMP / "s1.json"
SENT_LOG.clear()
w, msg = NA.run_enter(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(w is not None and w["entered"] and w["enter_sent"], "پنجرهٔ ثبت و پیام رفت")
ok("پنجرهٔ ۱۲:۴۵→۱۳:۴۵" in msg, "پیامِ ورود: سرتیترِ پنجره")
ok("اندازه‌گیری" in msg and "ورودهای کاغذی" in msg, "پیامِ ورود: اندازه‌گیری + ورودها")
ok("BTC" in msg and "ETH" in msg and "GOLD" in msg, "هر چهار نماد در پیام")
ok("یاهو" in msg, "منبعِ طلا (یاهو) صادقانه ذکر شده")
meas = w["measurement"]
ok(set(meas) == {"BTC", "ETH", "BNB", "GOLD"}, "اندازه‌گیریِ هر چهار نماد ذخیره شد")
_syms = {e["symbol"] for e in w["entries"]}
ok(_syms == {"BTC", "ETH", "BNB", "GOLD"}, "ورود برای هر چهار نماد ثبت شد (طلا هم)")
ok(len(w["entries"]) >= 24, f"همهٔ رأی‌های غیرِخنثی ثبت شدند ({len(w['entries'])} ورود)")
ok(SENT_LOG and SENT_LOG[0][0] == "noon_agents", "پیام با tag «noon_agents» رفت")
st = NA.load_state(ST1)
ok(st["windows"]["2026-12-30"]["enter_sent"] is True, "ضدِتکرار در فایلِ وضعیت")

print("— ضدِتکرارِ همان روز —")
SENT_LOG.clear()
w2, msg2 = NA.run_enter(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(w2 is None and not SENT_LOG, "اجرای دومِ همان روز: هیچ کار و پیامی ندارد (ضدِتکرار)")

print("— بستنِ فردا + لیدربورد (run_report با تزریق) —")
DAY2 = datetime(2026, 12, 31, 12, 46, tzinfo=NA.IRAN)
SENT_LOG.clear()
rep, rmsg = NA.run_report(DAY2, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(rep is not None and rep["day"] == "2026-12-30", "پنجرهٔ دیروز بسته شد")
ok("گزارشِ روزانهٔ ایجنت‌ها" in rmsg and "لیدربوردِ مجموع" in rmsg, "پیامِ گزارش: نتیجه + لیدربورد")
rows = rep["rows"]
ok(all(r["got_price"] for r in rows), "قیمتِ لحظه‌ایِ همهٔ نمادها آمد")
btc_rows = [r for r in rows if r["symbol"] == "BTC" and r["dir"] == "long"]
ok(all(r["pnl"] > 0 for r in btc_rows), f"لانگ‌های BTC با کلوزِ بالاتر سود دادند ({btc_rows[0]['pnl']:+.2f}٪)")
eth_rows = [r for r in rows if r["symbol"] == "ETH" and r["dir"] == "short"]
ok(all(r["pnl"] > 0 for r in eth_rows), "شورت‌های ETH با کلوزِ پایین‌تر سود دادند")
gold_rows = [r for r in rows if r["symbol"] == "GOLD" and r["dir"] == "long"]
ok(gold_rows and all(r["pnl"] > 0 for r in gold_rows), "لانگ‌های طلا با کلوزِ بالاتر سود دادند")
st = NA.load_state(ST1)
ok(st["results"]["2026-12-30"]["report_sent"] is True, "گزارش در وضعیتِ ارسال‌شده ثبت شد")
cum = st["cumulative"]
ok(cum and all(("pnl" in v and "wins" in v) for v in cum.values()), "لیدربوردِ تجمعی ذخیره شد")
lb = rep["leaderboard"]
ok(lb[0]["pnl"] >= lb[-1]["pnl"], "لیدربورد مرتب است (سودِ نزولی)")
ok("🥇" in rmsg, "مدالِ طلای لیدر در پیام")

print("— ضدِتکرارِ گزارش + dispatchِ run_due —")
SENT_LOG.clear()
rep2, _ = NA.run_report(DAY2, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(rep2 is None and not SENT_LOG, "گزارشِ همان روز دوباره نمی‌رود")
out = NA.run_due(datetime(2026, 12, 31, 12, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "۱۲:۴۶ با هیچ پنجرهٔ معوقی: هیچ پیامی نمی‌رود")
SENT_LOG.clear()
out = NA.run_due(datetime(2026, 12, 30, 12, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "قبل از ۱۳:۴۵: ورودی انجام نمی‌شود (پنجره هنوز تمام نشده)")
SENT_LOG.clear()
out = NA.run_due(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "۱۳:۴۶ِ همان روزِ ثبت‌شده: ضدِتکرار — پیامِ دوباره نمی‌رود")
SENT_LOG.clear()
out = NA.run_due(datetime(2026, 12, 31, 13, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(len(out) == 1 and out[0][0] == "enter", "روزِ دومِ ۱۳:۴۶: پنجرهٔ جدید ثبت شد")
st = NA.load_state(ST1)
ok(set(st["windows"]) == {"2026-12-30", "2026-12-31"}, "دو روز در دفترِ وضعیت")

print("— بستن با بازارِ تعطیلِ طلا —")
ST2 = TMP / "s2.json"
w3, _ = NA.run_enter(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST2)


def fetch_no_gold(url, params):
    if "finance.yahoo.com" in url:
        return _yahoo_payload([])                    # یاهو هیچ داده‌ای نمی‌دهد (تعطیلِ کامل)
    key = str(params.get("symbol", "")).replace("USDT", "")
    if params.get("startTime") == S1 and params.get("endTime") == E1:
        return {"BTC": RISING, "ETH": FALLING, "BNB": RISING, "PAXG": []}.get(key, [])
    px = {"BTC": 107.0, "ETH": 93.0}.get(key)        # BNB عمداً بی‌قیمت — شبیه‌سازیِ قطعیِ شبکه
    if px is None:
        return []
    t = int(params.get("startTime", 0))
    return [[t, px, px, px, px, 0.0]]


rep3, msg3 = NA.run_report(DAY2, _send=send_stub, _fetch=fetch_no_gold, state_path=ST2)
ok(rep3 is not None, "با تعطیلیِ طلا گزارش می‌آید")
ok(any("قیمتِ لحظه‌ای نیامد" in line for line in msg3.split("\n")),
   "طلا: صادقانه «قیمتِ لحظه‌ای نیامد» و pnl صفر")
ok(all(r["pnl"] == 0 for r in rep3["rows"] if r["symbol"] == "GOLD"), "طلا: بدونِ قیمت = pnl صفر، نه عددِ ساختگی")

print("— دروازهٔ ربات: tagِ نو —")
ok(TG._gate("noon_agents") is True, "tag «noon_agents» از دروازه می‌گذرد")
ok(TG._gate("night_range") is True, "tag «night_range» همچنان می‌گذرد")
ok(TG._gate("showcase") is False, "بقیهٔ tagها همچنان پشتِ دروازه")
ok(TG._gate("general", force=True) is True, "force همچنان می‌گذرد")

print("— پیام‌ها: ساختِ متن —")
m = NA.build_enter_message("2026-12-30", {"BTC": NA.measure(RISING)},
                           {"BTC": "Binance", "ETH": "no-data"}, [])
ok("دادهٔ پنجره نیامد" in m, "نبودِ داده = گزارشِ صادقانه")
ok("هیچ عاملی" in m, "بدونِ رأیِ غیرِخنثی = پیامِ شفاف")
r = NA.build_report_message("2026-12-30", [], [], "12:46")
ok("هیچ عاملی" in r, "روزِ بدونِ پوزیشن = پیامِ شفاف")

print(f"\nنتیجه: {_PASS} سبز · {_FAIL} قرمز")
sys.exit(1 if _FAIL else 0)
