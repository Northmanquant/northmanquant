# -*- coding: utf-8 -*-
"""test_agent_desk.py — تستِ موتورِ زندهٔ میزِ Northmanquant (بدونِ شبکه)
==========================================================================
درخواستِ کاربر: «سیستم کاری رو زنده کن… کارایی همشون زنده و واقعی باشن» — این
تست ریاضیِ عامل‌ها را با دادهٔ ساختگیِ تزریق‌شده محک می‌زند (فقط در تست!):
نرمال‌سازیِ نماد، RSI، فیلترِ ۸ قاعده، نمرهٔ 0–100، پوزیشنِ کاغذی با
حدضرر/تریلِ واقعی، بستن و تحققِ سود/زیان، ماندگاریِ state و لاگ."""
import json
import math
import os
import sys
import tempfile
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


from core import agent_desk as AD  # noqa: E402

print("— نرمال‌سازیِ نماد —")
for raw, want in [("sol", "SOL"), ("BTC-USDT", "BTC"), ("SOLUSDT", "SOL"),
                  ("eth/usdt", "ETH"), (" btc ", "BTC"), ("", ""), ("SOL1", ""),
                  ("A", ""), ("ethusdt", "ETH")]:
    ok(AD.normalize_base(raw) == want, f"normalize_base({raw!r}) == {want!r}")

print("— RSI واقعی —")
up = [100 * (1 + 0.004 * i) for i in range(60)]
dn = [100 * (1 - 0.004 * i) for i in range(60)]
ru, rd = AD.rsi(up), AD.rsi(dn)
ok(ru is not None and ru > 75, f"روندِ صعودی → RSI بالا ({ru:.0f})")
ok(rd is not None and rd < 25, f"روندِ نزولی → RSI پایین ({rd:.0f})")
ok(AD.rsi([1.0] * 10) is None, "دادهٔ کوتاه → None (صادقانه)")

print("— universe با تزریقِ تیکِ واقعی‌نما —")
def fake_uni_fetch(url, **kw):
    assert "ticker/24hr" in url
    return [
        {"symbol": "BTCUSDT", "lastPrice": "50000", "priceChangePercent": "2.0",
         "quoteVolume": "20000000", "highPrice": "51000", "lowPrice": "49000", "count": 120000},
        {"symbol": "ETHUSDT", "lastPrice": "3000", "priceChangePercent": "-4.0",
         "quoteVolume": "50000000", "highPrice": "3200", "lowPrice": "2950", "count": 300000},
        {"symbol": "SOLUPUSDT", "lastPrice": "10", "priceChangePercent": "9",
         "quoteVolume": "80000000", "highPrice": "11", "lowPrice": "9", "count": 900000},
        {"symbol": "TINYUSDT", "lastPrice": "1", "priceChangePercent": "5",
         "quoteVolume": "5000000", "highPrice": "1.1", "lowPrice": "0.9", "count": 1000},
        {"symbol": "TESTUSDT", "lastPrice": "115", "priceChangePercent": "1.3",
         "quoteVolume": "25000000", "highPrice": "116.2", "lowPrice": "112.0", "count": 120000},
    ]
uni = AD.fetch_universe(_fetch=fake_uni_fetch)
ok(uni is not None and len(uni) == 3, f"فقط جفت‌های ≥$10Mِ غیرلوریج می‌مانند ({len(uni) if uni else 0})")
ok([r["base"] for r in uni] == ["ETH", "TEST", "BTC"], "مرتب‌سازی بر گردشِ واقعی")
ok(AD.fetch_universe(_fetch=lambda *a, **k: (_ for _ in ()).throw(RuntimeError("net"))) is None,
   "شبکهٔ خراب = None (هیچ عددِ ساختگی)")

print("— کندلِ ساختگیِ قطعی —")
def mk_candles(n, step=0.05, wig=0.6, wig_i=4, green_vol=3.0, red_vol=1.0, qv24=2.0e7,
               count=120000, chg=None):
    rows, px = [], 100.0
    for i in range(n):
        o = px
        c = 100.0 + i * step + wig * math.sin(i / wig_i)
        hi = max(o, c) * 1.001
        lo = min(o, c) * 0.999
        v = green_vol if c >= o else red_vol
        rows.append([i * 3600000, o, hi, lo, c, v, (i + 1) * 3600000,
                     v * c * 1000, 0, 0, 0, 0])
        px = c
    last = rows[-1][4]
    row = {"base": "TEST", "symbol": "TESTUSDT", "last": last,
           "chg_pct": chg if chg is not None else (last / rows[-25][4] - 1) * 100,
           "qv": qv24, "high": max(r[2] for r in rows[-24:]) * 1.005,
           "low": min(r[3] for r in rows[-24:]), "count": count}
    return rows, row

print("— FILTER: هشت قاعده —")
cl_up, row_up = mk_candles(300, step=0.05, qv24=2.0e7, count=120000)
cl_1d = [[i * 86400000, r[1], r[2], r[3], r[4], r[5], 0, 1.6e7] for i, r in enumerate(cl_up[-40:])]
rules = AD.rules_for("TEST", row_up, cl_up, cl_1d, uni)
ok(len(rules) == 8 and all(r.get("w") for r in rules), "۸ قاعده با وزنه‌ها")
ok(all(r["state"] != "fail" for r in rules),
   "ارزِ سالمِ نقدشونده همهٔ قواعد را پاس می‌کند: " +
   "; ".join(f"{r['text']}={r['state']}/{r['note']}" for r in rules if r["state"] != "ok"))
row_bad = dict(row_up, qv=5_000_000.0)
rules_bad = AD.rules_for("TEST", row_bad, cl_up, cl_1d, uni)
ok(any(r["state"] == "fail" for r in rules_bad) and not AD.rules_pass(rules_bad),
   "نقدشوندگیِ کم = مردودِ قطعی")

print("— ANALYST: نمرهٔ 0–100 —")
sc = AD.score_for("TEST", row_up, cl_up, uni)
ok(sc["total"] is not None and 0 <= sc["total"] <= 100, f"نمره در باند: {sc['total']}")
ok(len(sc["components"]) == 6, "شش مؤلفهٔ واقعی")
cl_dn, row_dn = mk_candles(300, step=-0.06)
sc_dn = AD.score_for("TEST", row_dn, cl_dn, uni)
ok(sc_dn["total"] < sc["total"], f"روندِ نزولی نمرهٔ کمتری دارد ({sc_dn['total']} < {sc['total']})")

print("— EXECUTOR/RISK: پوزیشنِ کاغذی با قیمتِ واقعی —")
st_ = AD._default_state()
st_, m = AD.open_position(st_, "TEST", 100.0)
ok(not m.startswith("✗") and st_["position"]["qty"] == st_["balance"] * AD.SIZE_PCT / 100.0,
   f"ورود: {m}")
ok(abs(st_["position"]["stop"] - 92.0) < 1e-9, "حدضرر ۸٪ زیرِ ورود")
st_, ev = AD.tick_position(st_, 113.0)
ok(st_["position"]["trail_on"] and abs(st_["position"]["stop"] - 113 * 0.92) < 1e-9,
   f"بعد از +۱۲٪ تریل روشن و قفل شد: {ev}")
st_, ev = AD.tick_position(st_, 115.0)
ok(abs(st_["position"]["stop"] - 115 * 0.92) < 1e-9, "قلهٔ تازه → حدضرر بالاتر")
st_, ev = AD.tick_position(st_, 104.0)
ok(st_["position"] is None and ev and "stopped" in ev[-1],
   "برخوردِ حدضرر = بستنِ واقعی: " + (ev[-1] if ev else ""))
ok(st_["counters"]["stops"] == 1 and len(st_["closed"]) == 1, "شمارندهٔ stops و دفترِ معاملات")
expect_pnl = (104.0 - 100.0) * st_["closed"][0]["pnl"] / (st_["closed"][0]["pnl"] or 1)
ok(abs(st_["balance"] - (AD.SEED_BALANCE + st_["closed"][0]["pnl"])) < 1e-6,
   f"بالانس = بذر + سود/زیانِ تحقق‌یافته ({st_['balance']})")
st_, m = AD.close_position(st_, 0.0 if False else 50.0, reason="manual")
ok(m.startswith("✗") and st_["position"] is None, "بدونِ پوزیشن → ردِ صادقانه")

print("— چرخهٔ شناسایی با تزریق (بدونِ شبکه) —")
tmp = Path(tempfile.mkdtemp())
s_path, l_path = tmp / "s.json", tmp / "l.jsonl"
def candles_fn(base, tf):
    return {"1hour": cl_up, "1day": cl_1d}.get(tf)
rep, m = AD.run_identify("TEST-USDT", state_path=s_path, log_path=l_path,
                         _uni_fetch=fake_uni_fetch, _candles_fn=candles_fn)
ok(rep.get("passed") is True, f"پاسِ کاملِ قواعد: {m[:80]}")
st2 = AD.load_state(s_path)
ok(st2["position"] is not None and st2["position"]["base"] == "TEST", "EXECUTOR پوزیشنِ کاغذی باز کرد")
ok(st2.get("last_report", {}).get("coin") == "TEST" and st2.get("last_flow"), "گزارش و جریان در state ماند")
ok((rep.get("score") or {}).get("total", 0) >= AD.ENTRY_SCORE,
   f"نمرهٔ ≥۷۰ برای ورود: {(rep.get('score') or {}).get('total')}")
rep2, m2 = AD.run_identify("SOL1", state_path=s_path, log_path=l_path)
ok(m2.startswith("✗") and not rep2.get("rules"), "نمادِ خراب = خطای صادقانه، بدونِ شبکه/عددِ ساختگی")
def no_candles(base, tf):
    return None
rep3, m3 = AD.run_identify("BTC", state_path=s_path, log_path=l_path,
                           _uni_fetch=fake_uni_fetch, _candles_fn=no_candles)
ok("نیامد" in m3, "کندلِ نیامده = خطای واقعی، نه عددِ قلابی")

print("— LOGGER و ماندگاری —")
for i in range(7):
    AD.log_event("EXEC", "$TEST", f"line {i}", path=l_path, cap=5)
rows = AD.read_log(50, path=l_path)
ok(len(rows) <= 5, f"سقفِ ۵۰۰/۵ خط رعایت شد ({len(rows)})")
ok(rows[-1]["msg"] == "line 6" and rows[-1]["lvl"] == "EXEC" and rows[-1]["ts"], "آخرین خط با مُهرِ واقعی")

print(f"\n===== نتیجه: {_PASS} سبز / {_FAIL} قرمز =====")
sys.exit(1 if _FAIL else 0)
