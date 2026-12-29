# -*- coding: utf-8 -*-
"""test_noon_agents.py — تستِ «روتینِ شبانهٔ ایجنت‌ها (۰۰:۴۵ ایران)» + سرپرست‌ها
================================================================================
همه‌چیز با تزریق (بدونِ شبکه، بدونِ رباتِ واقعی): پنجرهٔ ۰۰:۴۵→۰۱:۴۵ ایران با
کندل‌های ساختگیِ قطعی → اندازه‌گیری → رأیِ هشت عامل → گزارشِ کار به سرپرست‌ها
و رأیِ سرپرست‌ها → ورودِ کاغذی → بستنِ شبِ بعد با قیمتِ تزریقی → دو لیدربوردِ
تجمعی → ضدِتکرار → دروازهٔ تلگرام.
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
DAY1 = datetime(2026, 12, 30, 1, 46, tzinfo=NA.IRAN)
S1 = NA.window_start_ms(DAY1)
E1 = NA.window_end_ms(DAY1)
utc_start = datetime.fromtimestamp(S1 / 1000, __import__("datetime").timezone.utc)
ok(utc_start.strftime("%Y-%m-%d %H:%M") == "2026-12-29 21:15",
   "۰۰:۴۵ تهران = 21:15 UTCِ شبِ قبل")
ok(E1 == S1 + 60 * 60_000, "پایانِ پنجره = شروع + ۶۰ دقیقه (۰۱:۴۵)")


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

print("— سرپرست‌ها: رأی روی گزارشِ کارِ عامل‌ها —")
V_UP = [("روند EMA50", 1), ("مومنتوم", 1), ("شکست کانال", 1), ("سوپرترند", 1),
        ("جریان پول", 1), ("FVG", 1), ("BVG", 1), ("بازگشت به میانگین", -1)]
ok(len(NA.SUPERVISORS) == 3, "سه سرپرستِ تازه تعریف شده‌اند")
ok(NA.sup_consensus(V_UP, None, {})[0] == 1, "اجماع: اکثریتِ وزنیِ لانگ روی ۷/۸")
ok(NA.sup_contrarian(V_UP, None)[0] == -1, "مخالف‌خوان: خلافِ اکثریتِ ۷/۸ِ غیرقاطع")
ok(NA.sup_contrarian([(f"a{i}", 1) for i in range(6)], None)[0] == 0,
   "مخالف‌خوان: رأیِ یکدستِ جمع → بدونِ شکارِ معکوس")
ok(NA.sup_risk(V_UP, {"move": 0.50, "range": 0.90})[0] == 1,
   "ریسک: حرکتِ سالمِ ۰.۵٪ → هم‌جهت با اکثریت")
ok(NA.sup_risk(V_UP, {"move": 6.17, "range": 6.30})[0] == 0,
   "ریسک: حرکتِ تندِ ۶٪ → تعقیبِ پیک ممنوع")
ok(NA.sup_risk(V_UP, {"move": 0.04, "range": 0.30})[0] == 0,
   "ریسک: حرکتِ بی‌کشش → بدونِ ورود")
V_TIE = [("ش۱", -1), ("ش۲", -1), ("ش۳", -1), ("ش۴", -1), ("ش۵", -1),
         ("س۱", 1), ("س۲", 1), ("س۳", 1), ("س۴", 1), ("س۵", 1)]
CUM_W = {name: {"entries": 5, "pnl": 3.0} for name in ("س۱", "س۲", "س۳", "س۴", "س۵")}
ok(NA.sup_consensus(V_TIE, None, {})[0] == 0, "اجماع: تساویِ بی‌کارنامه → ورود نمی‌کند")
ok(NA.sup_consensus(V_TIE, None, CUM_W)[0] == 1,
   "اجماع: کارنامهٔ سودده سنگین‌تر از تعدادِ رأی است (تساویِ ۵/۵ → سمتِ سودده‌ها)")
vm = NA.agent_votes({"BTC": RISING})
ok(bool(vm.get("BTC")) and vm["BTC"][0][0] == "روند EMA50",
   "گزارشِ کارِ عامل‌ها برای سرپرست‌ها ساخته می‌شود")
sup_only = NA.supervisor_entries({"BTC": vm["BTC"]}, {"BTC": RISING},
                                 {"BTC": NA.measure(RISING)}, {})
ok(len(sup_only) == 2, f"روی حرکتِ تندِ BTC فقط اجماع و مخالف‌خوان وارد شدند ({len(sup_only)})")
ok(all(e["kind"] == "supervisor" and e["entry"] == RISING[-1][4] for e in sup_only),
   "ورودِ سرپرست‌ها: kind + کلوزِ پایانیِ پنجره")

print("— اجرای پنجرهٔ امروز (run_enter با تزریق) —")
TMP = Path(tempfile.mkdtemp())
ST1 = TMP / "s1.json"
SENT_LOG.clear()
w, msg = NA.run_enter(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(w is not None and w["entered"] and w["enter_sent"], "پنجرهٔ ثبت و پیام رفت")
ok("پنجرهٔ ۰۰:۴۵→۰۱:۴۵" in msg, "پیامِ ورود: سرتیترِ پنجرهٔ نیمه‌شب")
ok("اندازه‌گیری" in msg and "ورودهای کاغذیِ عامل‌ها" in msg, "پیامِ ورود: اندازه‌گیری + ورودهای عامل‌ها")
ok("سرپرست" in msg and "گزارشِ همهٔ عامل‌ها" in msg, "پیامِ ورود: بخشِ سرپرست‌ها با تحلیلِ خودشان")
ok("BTC" in msg and "ETH" in msg and "GOLD" in msg, "هر چهار نماد در پیام")
ok("یاهو" in msg, "منبعِ طلا (یاهو) صادقانه ذکر شده")
meas = w["measurement"]
ok(set(meas) == {"BTC", "ETH", "BNB", "GOLD"}, "اندازه‌گیریِ هر چهار نماد ذخیره شد")
_syms = {e["symbol"] for e in w["entries"]}
ok(_syms == {"BTC", "ETH", "BNB", "GOLD"}, "ورود برای هر چهار نماد ثبت شد (طلا هم)")
ag_n = sum(1 for e in w["entries"] if (e.get("kind") or "agent") == "agent")
sup_n = sum(1 for e in w["entries"] if e.get("kind") == "supervisor")
ok(ag_n >= 24, f"همهٔ رأی‌های غیرِخنثیِ عامل‌ها ثبت شدند ({ag_n} ورود)")
ok(sup_n >= 9, f"سرپرست‌ها روی گزارشِ عامل‌ها ورود گرفتند ({sup_n} ورود)")
btc_pairs = {(e["agent"], e["dir"]) for e in w["entries"]
             if e["symbol"] == "BTC" and e.get("kind") == "supervisor"}
ok(("سرپرست اجماع", "long") in btc_pairs and ("سرپرست مخالف‌خوان", "short") in btc_pairs,
   "BTC تندِ صعودی: اجماع لانگ · مخالف‌خوان شورت")
ok(all(a != "سرپرست ریسک" for a, _ in btc_pairs), "ریسک روی حرکتِ تندِ BTC ورود نکرد")
gold_pairs = {(e["agent"], e["dir"]) for e in w["entries"]
              if e["symbol"] == "GOLD" and e.get("kind") == "supervisor"}
ok(("سرپرست ریسک", "long") in gold_pairs, "طلا با حرکتِ سالمِ ~۱٪: ریسک هم لانگ شد")
ok(bool((w.get("votes") or {}).get("BTC")), "گزارشِ رأیِ عامل‌ها در وضعیت ذخیره شد")
ok(SENT_LOG and SENT_LOG[0][0] == "noon_agents", "پیام با tag «noon_agents» رفت")
st = NA.load_state(ST1)
ok(st["windows"]["2026-12-30"]["enter_sent"] is True, "ضدِتکرار در فایلِ وضعیت")

print("— ضدِتکرارِ همان روز —")
SENT_LOG.clear()
w2, msg2 = NA.run_enter(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(w2 is None and not SENT_LOG, "اجرای دومِ همان روز: هیچ کار و پیامی ندارد (ضدِتکرار)")

print("— بستنِ شبِ بعد + دو لیدربورد (run_report با تزریق) —")
DAY2 = datetime(2026, 12, 31, 0, 46, tzinfo=NA.IRAN)
SENT_LOG.clear()
rep, rmsg = NA.run_report(DAY2, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(rep is not None and rep["day"] == "2026-12-30", "پنجرهٔ شبِ قبل بسته شد (۰۰:۴۶ ایران)")
ok("گزارشِ روزانهٔ ایجنت‌ها" in rmsg and "لیدربوردِ عامل‌ها" in rmsg, "پیامِ گزارش: نتیجه + لیدربوردِ عامل‌ها")
ok("لیدربوردِ سرپرست‌ها" in rmsg and "⚔️" in rmsg, "لیدربوردِ سرپرست‌ها + مقایسهٔ بهترین‌ها")
ok("نتیجهٔ سرپرست‌ها" in rmsg, "نتیجهٔ ورودهای سرپرست‌ها جداگانه در گزارش")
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
out = NA.run_due(datetime(2026, 12, 31, 0, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "۰۰:۴۶ با هیچ پنجرهٔ معوقی: هیچ پیامی نمی‌رود")
SENT_LOG.clear()
out = NA.run_due(datetime(2026, 12, 30, 0, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "قبل از ۰۱:۴۵: ورودی انجام نمی‌شود (پنجره هنوز تمام نشده)")
SENT_LOG.clear()
out = NA.run_due(DAY1, _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(out == [], "۰۱:۴۶ِ همان شبِ ثبت‌شده: ضدِتکرار — پیامِ دوباره نمی‌رود")
SENT_LOG.clear()
out = NA.run_due(datetime(2026, 12, 31, 1, 46, tzinfo=NA.IRAN),
                 _send=send_stub, _fetch=fetch_stub, state_path=ST1)
ok(len(out) == 1 and out[0][0] == "enter", "شبِ دومِ ۰۱:۴۶: پنجرهٔ جدید ثبت شد")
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
r = NA.build_report_message("2026-12-30", [], [], "00:46")
ok("هیچ عاملی" in r, "شبِ بدونِ پوزیشن = پیامِ شفاف")

print(f"\nنتیجه: {_PASS} سبز · {_FAIL} قرمز")
sys.exit(1 if _FAIL else 0)
