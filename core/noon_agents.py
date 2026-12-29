# -*- coding: utf-8 -*-
"""core/noon_agents.py — روتینِ شبانهٔ ایجنت‌ها، ساعتِ ۰۰:۴۵ نیمه‌شبِ ایران
================================================================================
درخواستِ کاربر: «می‌خوام BTC · ETH · BNB · Gold رو روزانه مطابق ساعتِ ۰۰:۴۵ شب
گزارش بده؛ از زمانِ شروع تا یک ساعت کندل‌ها رو جهت‌گیری و اندازه‌گیری کنن؛ بعد
ایجنت‌ها بر اساسِ داده‌های اون یک ساعت پوزیشن باز کنن و نتیجه رو بفرسته برای
ربات تا ببینیم کدومشون موفق‌تر بودن.» — و تکمیلِ بعدی: «عامل‌ها گزارشِ کارشون
رو به ایجنت‌های تازه‌ای بدن تا اونا تحلیلِ قوی‌تر و دقیق‌تری انجام بدن و معلوم
شه چقدر به سود‌دهی و واقعیت نزدیک‌ترن.»

منحنیِ کار (سروری — مستقل از اپ):
  • پنجرهٔ اندازه‌گیری: ۰۰:۴۵ → ۰۱:۴۵ ایران — کندل‌های ۵دقیقه‌ای واقعی (۱۲ کندل).
  • نمادها: BTC · ETH · BNB از Binance spot واقعی (با فال‌بکِ هاست‌ها)؛
    طلا از یاهو فاینانس (XAUUSD=X → GC=F) و اگر هیچ‌کدام نبود پروکسیِ PAXG از
    Binance — منبعِ هر نماد صادقانه در پیام ذکر می‌شود.
  • اندازه‌گیریِ کندل‌های پنجره: تعدادِ سبز/قرمز، حرکتِ خالصِ درصد، جهتِ کلی،
    بزرگ‌ترین کندل، میانگینِ بدنه و دامنه.
  • هشت عاملِ «دفترِ ایجنت‌ها» روی داده‌های همان یک ساعت رأی می‌دهند؛ رأیِ
    غیرِخنثی = ورودِ کاغذی (لانگ/شورت) با قیمتِ پایانیِ پنجره.
  • لایهٔ سرپرست‌ها: گزارشِ کارِ همهٔ عامل‌ها به سه ایجنتِ سرپرستِ تازه می‌رسد —
    «اجماع» (رأیِ وزن‌دار با کارنامهٔ تجمعی)، «مخالف‌خوان» (چالشِ اکثریتِ
    غیرقاطع) و «ریسک» (فقط در باندِ حرکتِ سالم). ورودِ کاغذی‌شان جدا ثبت می‌شود
    تا در لیدربوردِ خودشان با عامل‌ها مقایسه شوند: «چقدر به سود‌دهی و واقعیت
    نزدیک‌ترن».
  • پیامِ ~۰۱:۴۶ ایران: اندازه‌گیری + ورودهای عامل‌ها و سرپرست‌ها.
  • پیامِ ~۰۰:۴۶ ایرانِ شبِ بعد: بستنِ پوزیشن‌های شبِ قبل با قیمتِ لحظه‌ای +
    نتیجه + دو لیدربوردِ تجمعی (عامل‌ها / سرپرست‌ها) + مقایسهٔ بهترین‌ها.
  • فقط نتیجهٔ همین روتین به ربات می‌رود — دروازهٔ tag با «noon_agents».
  • هیچ عددی ساختگی نیست؛ نبودِ داده = گزارشِ صادقانهٔ no-data. ترید کاغذی است.

اجرا: scripts/noon_agents_ci.py روی GitHub Actions با دو cron شبانه
(۲۱:۱۶ و ۲۲:۱۶ UTC = ۰۰:۴۶ و ۰۱:۴۶ ایران). اجرای دستی هم امن است — ضدِتکرار
روی فایلِ وضعیت است. (نامِ داخلیِ «noon» فقط شناسهٔ تاریخیِ فایل/تگ است؛ روتین
نیمه‌شبِ ایران است.)"""
from __future__ import annotations

import json
import statistics
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from core import telegram as TG
from core.net import get_json

IRAN = timezone(timedelta(hours=3, minutes=30))     # ایران: ثابت UTC+3:30
# هاست‌های Binance به‌ترتیبِ تلاش — همان ترتیبِ روتینِ شبانه (vision اول است چون
# api.binance.com از سرورهای کلودِ آمریکا بلاک است).
BINANCE_HOSTS = ("https://data-api.binance.vision", "https://api.binance.com")
DATA = Path(__file__).resolve().parent / "data"
STATE_PATH = DATA / "nq_noon_agents.json"

WINDOW_HM = (0, 45)           # شروعِ پنجره: ۰۰:۴۵ نیمه‌شبِ ایران
WINDOW_MIN = 60               # یک ساعتِ اندازه‌گیری
TF_MS = 5 * 60_000            # کندلِ ۵ دقیقه‌ای
MOVE_EPS = 0.05               # حدِ جهتِ کلی (٪) — زیرِ آن «خنثی»

SYMBOLS: List[Dict[str, str]] = [
    {"key": "BTC", "name": "بیت‌کوین", "icon": "🪙", "source": "binance"},
    {"key": "ETH", "name": "اتریوم", "icon": "🪙", "source": "binance"},
    {"key": "BNB", "name": "بایننس‌کوین", "icon": "🪙", "source": "binance"},
    {"key": "GOLD", "name": "طلا", "icon": "🥇", "source": "yahoo"},
]
SYMBOL_KEYS = [s["key"] for s in SYMBOLS]

# همان هشت عاملِ «دفترِ ایجنت‌ها» در اپ — منطقشان برای پنجرهٔ یک‌ساعته بومی‌سازی شده
AGENTS: List[Dict[str, str]] = [
    {"key": "روند EMA50", "name": "سوار روند", "en": "TREND RIDER", "tag": "TR", "color": "#0ea5e9"},
    {"key": "مومنتوم", "name": "مومنتوم", "en": "MOMENTUM", "tag": "MO", "color": "#8b5cf6"},
    {"key": "بازگشت به میانگین", "name": "بازگشت به میانگین", "en": "MEAN REV", "tag": "MR", "color": "#ec4899"},
    {"key": "شکست کانال", "name": "شکست کانال", "en": "BREAKOUT", "tag": "BO", "color": "#f59e0b"},
    {"key": "سوپرترند", "name": "سوپرترند", "en": "SUPERTREND", "tag": "ST", "color": "#10b981"},
    {"key": "جریان پول", "name": "جریان پول", "en": "FLOW", "tag": "FL", "color": "#f97316"},
    {"key": "FVG", "name": "شکارچی FVG", "en": "FVG HUNTER", "tag": "FV", "color": "#6366f1"},
    {"key": "BVG", "name": "ناحیه BVG", "en": "BVG / BPR", "tag": "BV", "color": "#a855f7"},
]

Fetch = Optional[Callable[..., Any]]
Send = Optional[Callable[..., bool]]


# ----------------------------------------------------------------- زمانِ ایران
def ir_now() -> datetime:
    return datetime.now(IRAN)


def window_start_ms(day_ir: datetime) -> int:
    """اپوکِ msِ شروعِ پنجره (۱۲:۴۵ ایرانِ آن روز)."""
    dt = day_ir.replace(hour=WINDOW_HM[0], minute=WINDOW_HM[1], second=0, microsecond=0)
    return int(dt.timestamp() * 1000)


def window_end_ms(day_ir: datetime) -> int:
    """پایانِ پنجره: شروع + ۶۰ دقیقه (۱۳:۴۵ ایران)."""
    return window_start_ms(day_ir) + WINDOW_MIN * 60_000


def _day(day_ir: datetime) -> str:
    return day_ir.strftime("%Y-%m-%d")


# ----------------------------------------------------------------- دادهٔ واقعی
def _get(url: str, params: Optional[dict] = None) -> Any:
    # یاهو بدونِ User-Agent واقعی پاسخِ ۴۲۹ می‌دهد — هدرِ مرورگرِ سبک مثلِ core/forex.py
    return get_json(url, params=params, headers={"User-Agent": "Mozilla/5.0 (compatible; northmanquant/1.0)",
                                                  "accept": "application/json"},
                    timeout=15, retries=1)


def klines(base: str, start_ms: int, end_ms: int, *, _fetch: Fetch = None) -> List[list]:
    """کندل‌های 5m از Binance spot — با فال‌بکِ هاست؛ خروجیِ خالی = بی‌داده."""
    fn = _fetch or _get
    last_err = ""
    for host in BINANCE_HOSTS:
        try:
            rows = fn(f"{host}/api/v3/klines", {
                "symbol": f"{base}USDT", "interval": "5m",
                "startTime": start_ms, "endTime": end_ms, "limit": 100})
            if isinstance(rows, list) and rows:
                return [r for r in rows if len(r) >= 6 and float(r[4]) > 0]
        except Exception as e:  # noqa: BLE001 — هاستِ بعدی
            last_err = str(e)
    if last_err:
        print(f"⚠️ noon_agents klines({base}) ناموفق: {last_err}", flush=True)
    return []


def yahoo_candles(symbol: str, start_ms: int, end_ms: int, *, _fetch: Fetch = None) -> List[list]:
    """کندل‌های 5m از اندپوینتِ chart یاهو — برای طلا (XAUUSD=X / GC=F).
    هر خطای شبکه/پارس = خروجیِ خالی؛ خرابیِ یاهو هرگز کلِ روتین را نمی‌شکند
    (فال‌بکِ بعدی: GC=F و بعد PAXG از Binance)."""
    fn = _fetch or _get
    try:
        payload = fn("https://query1.finance.yahoo.com/v8/finance/chart/" + symbol, {
            "interval": "5m", "period1": int(start_ms // 1000) - 60,
            "period2": int(end_ms // 1000) + 60, "includePrePost": "false"})
        res = (payload or {}).get("chart", {}).get("result") or []
        q = (res[0].get("indicators", {}).get("quote") or [{}])[0]
        ts = res[0].get("timestamp") or []
        rows = []
        for i, t in enumerate(ts):
            try:
                o = float(q["open"][i]); h = float(q["high"][i])
                l = float(q["low"][i]); c = float(q["close"][i])
                v = float(q.get("volume", [0] * len(ts))[i] or 0)
                if c > 0 and o > 0 and start_ms - 60_000 <= int(t) * 1000 <= end_ms + 60_000:
                    rows.append([int(t) * 1000, o, h, l, c, v])
            except (TypeError, ValueError, KeyError, IndexError):
                continue
        return rows
    except Exception:  # noqa: BLE001 — خطای شبکه/۴۲۹/بدنهٔ خراب = بی‌داده، نه کرش
        return []


def gold_candles(start_ms: int, end_ms: int, *, _fetch: Fetch = None) -> Tuple[List[list], str]:
    """طلا: اول XAUUSD=X (اسپات) · بعد GC=F (فیوچرز) · آخر PAXG از Binance (پروکسیِ ۲۴ساعته)."""
    for sym in ("XAUUSD=X", "GC=F"):
        rows = yahoo_candles(sym, start_ms, end_ms, _fetch=_fetch)
        if len(rows) >= 6:
            return rows, sym
    rows = klines("PAXG", start_ms, end_ms, _fetch=_fetch)
    if len(rows) >= 6:
        return rows, "PAXGUSDT (پروکسیِ کریپتوییِ طلا)"
    return [], "no-data"


def live_price(key: str, *, _fetch: Fetch = None) -> Optional[float]:
    """قیمتِ لحظه‌ای برای بستنِ پوزیشن — آخرین کلوزِ کندلِ 5m در دسترس.
    پنجرهٔ ۴۵دقیقه‌ای تا حتی با افتِ یک‌دو کندلِ مرزی (گردشدنِ زمان/تعطیلیِ کوتاه)
    حداقلِ ۶ کندل برای gold_candles کامل بماند."""
    now_ms = int(ir_now().timestamp() * 1000)
    if key == "GOLD":
        rows, _src = gold_candles(now_ms - 45 * 60_000, now_ms, _fetch=_fetch)
    else:
        rows = klines(key, now_ms - 45 * 60_000, now_ms, _fetch=_fetch)
    if not rows:
        return None
    return float(rows[-1][4])


# ------------------------------------------------------------- اندازه‌گیریِ پنجره
def measure(rows: List[list]) -> Dict[str, Any]:
    """جهت‌گیری و اندازه‌گیریِ کندل‌های پنجره — همه از دادهٔ واقعی."""
    if len(rows) < 6:
        return {}
    o = [float(r[1]) for r in rows]; h = [float(r[2]) for r in rows]
    l = [float(r[3]) for r in rows]; c = [float(r[4]) for r in rows]
    bodies = [(c[i] - o[i]) / o[i] * 100 for i in range(len(rows))]
    greens = sum(1 for b in bodies if b > 0)
    reds = sum(1 for b in bodies if b < 0)
    move = (c[-1] / o[0] - 1) * 100
    direction = "up" if move >= MOVE_EPS else "down" if move <= -MOVE_EPS else "flat"
    bi = max(range(len(bodies)), key=lambda i: abs(bodies[i]))
    rng = (max(h) - min(l)) / o[0] * 100
    return {
        "n": len(rows), "greens": greens, "reds": reds,
        "move": round(move, 3), "direction": direction,
        "biggest": {"dir": "up" if bodies[bi] > 0 else "down", "pct": round(abs(bodies[bi]), 3)},
        "avg_body": round(statistics.fmean(bodies), 3),
        "range": round(rng, 3),
        "open": o[0], "close": c[-1],
    }


# ------------------------------------------------------------------ هشت عامل
def _ema(vals: List[float], span: int) -> List[float]:
    k = 2.0 / (span + 1)
    out, e = [], vals[0]
    for v in vals:
        e = v * k + e * (1 - k)
        out.append(e)
    return out


def _slope_per_bar(vals: List[float]) -> float:
    """شیبِ رگرسیونِ خطیِ ساده — واحد: درصدِ قیمت در هر کندل."""
    n = len(vals)
    xs = list(range(n))
    mx, my = statistics.fmean(xs), statistics.fmean(vals)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, vals))
    var = sum((x - mx) ** 2 for x in xs)
    if var <= 0:
        return 0.0
    return (cov / var) / my * 100


def agent_trend(rows: List[list]) -> Tuple[int, str]:
    c = [float(r[4]) for r in rows]
    if len(c) < 10:
        return 0, "کندلِ کافی نیست"
    e5, e10 = _ema(c, 5)[-1], _ema(c, 10)[-1]
    diff = (e5 - e10) / c[-1] * 100
    if abs(diff) < 0.02:
        return 0, "EMAها چسبیده‌اند"
    side = "روی" if diff > 0 else "زیر"
    return (1 if diff > 0 else -1), f"EMA5 {side} EMA10 ({abs(diff):.2f}٪)"


def agent_momentum(rows: List[list]) -> Tuple[int, str]:
    o = [float(r[1]) for r in rows]; c = [float(r[4]) for r in rows]
    bodies = [(c[i] - o[i]) / o[i] * 100 for i in range(len(rows))]
    s = statistics.fmean(bodies[-6:]) * 6
    if abs(s) < 0.05:
        return 0, "مومنتوم خنثی"
    return (1 if s > 0 else -1), f"مجموعِ بدنهٔ ۶ کندلِ آخر {s:+.2f}٪"


def agent_meanrev(rows: List[list]) -> Tuple[int, str]:
    c = [float(r[4]) for r in rows]
    if len(c) < 8:
        return 0, "کندلِ کافی نیست"
    sd = statistics.stdev(c)
    if sd <= 0:
        return 0, "پنجرهٔ بی‌نوسان"
    z = (c[-1] - statistics.fmean(c)) / sd
    if z > 0.9:
        return -1, f"قیمت {z:.1f}σ بالای میانگینِ پنجره — بازگشت"
    if z < -0.9:
        return 1, f"قیمت {abs(z):.1f}σ زیرِ میانگینِ پنجره — بازگشت"
    return 0, "نزدیکِ میانگین"


def agent_breakout(rows: List[list]) -> Tuple[int, str]:
    h = [float(r[2]) for r in rows]; l = [float(r[3]) for r in rows]
    c = [float(r[4]) for r in rows]
    if len(c) < 10:
        return 0, "کندلِ کافی نیست"
    hi, lo = max(h[:8]), min(l[:8])
    if c[-1] > hi:
        return 1, f"کلوز بالای سقفِ ۸ کندلِ اول ({hi:g})"
    if c[-1] < lo:
        return -1, f"کلوز زیرِ کفِ ۸ کندلِ اول ({lo:g})"
    return 0, "داخلِ کانال"


def agent_supertrend(rows: List[list]) -> Tuple[int, str]:
    c = [float(r[4]) for r in rows]
    if len(c) < 10:
        return 0, "کندلِ کافی نیست"
    s = _slope_per_bar(c)
    if abs(s) < 0.01:
        return 0, "شیبِ خنثی"
    return (1 if s > 0 else -1), f"شیبِ روندِ پنجره {s:+.3f}٪/کندل"


def agent_flow(rows: List[list]) -> Tuple[int, str]:
    score, vsum = 0.0, 0.0
    for r in rows:
        o, h, l, c, v = (float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5]) if len(r) > 5 else 0.0)
        rng = max(h - l, 1e-12)
        w = float(v) if float(v) > 0 else abs(c - o) / rng   # یاهو/طلا: حجمِ صفر → وزنِ بدنه
        score += w * (c - o) / rng
        vsum += w
    if vsum <= 0:
        return 0, "جریانی برای سنجش نیست"
    norm = score / vsum
    if abs(norm) < 0.08:
        return 0, "جریانِ پول متوازن"
    return (1 if norm > 0 else -1), f"جریانِ پولِ وزن‌دار {norm:+.2f}"


def agent_fvg(rows: List[list]) -> Tuple[int, str]:
    h = [float(r[2]) for r in rows]; l = [float(r[3]) for r in rows]
    if len(rows) < 8:
        return 0, "کندلِ کافی نیست"
    bull = any(l[i] > h[i - 2] for i in range(max(2, len(rows) - 6), len(rows)))
    bear = any(h[i] < l[i - 2] for i in range(max(2, len(rows) - 6), len(rows)))
    if bull and not bear:
        return 1, "گپِ صعودیِ FVG باز و زیرِ قیمت"
    if bear and not bull:
        return -1, "گپِ نزولیِ FVG باز و بالای قیمت"
    return 0, "گپِ بازِ جهت‌دار نیست"


def agent_bvg(rows: List[list]) -> Tuple[int, str]:
    h = [float(r[2]) for r in rows]; l = [float(r[3]) for r in rows]
    c = [float(r[4]) for r in rows]
    if len(c) < 10:
        return 0, "کندلِ کافی نیست"
    lo, hi = min(l), max(h)
    rng = max(hi - lo, 1e-12)
    pos = (c[-1] - lo) / rng
    mid = (statistics.fmean(c[:6]) - lo) / rng
    if pos > 0.8 and mid < 0.6:
        return 1, "چرخشِ قیمت از نیمهٔ پایینِ پنجره به سقف"
    if pos < 0.2 and mid > 0.4:
        return -1, "چرخشِ قیمت از نیمهٔ بالا به کفِ پنجره"
    return 0, "داخلِ ناحیهٔ متوازن"


AGENT_FNS: Dict[str, Callable[[List[list]], Tuple[int, str]]] = {
    "روند EMA50": agent_trend, "مومنتوم": agent_momentum,
    "بازگشت به میانگین": agent_meanrev, "شکست کانال": agent_breakout,
    "سوپرترند": agent_supertrend, "جریان پول": agent_flow,
    "FVG": agent_fvg, "BVG": agent_bvg,
}


def agent_entries(per_symbol: Dict[str, List[list]]) -> List[Dict[str, Any]]:
    """رأیِ هر عامل روی هر نماد؛ رأیِ غیرِخنثی = ورودِ کاغذی با کلوزِ پایانیِ پنجره."""
    entries: List[Dict[str, Any]] = []
    for key in SYMBOL_KEYS:
        rows = per_symbol.get(key) or []
        if len(rows) < 6:
            continue
        entry_px = float(rows[-1][4])
        for a in AGENTS:
            d, why = AGENT_FNS[a["key"]](rows)
            if d:
                entries.append({
                    "agent": a["key"], "agent_en": a["en"], "symbol": key,
                    "dir": "long" if d > 0 else "short",
                    "entry": entry_px, "why": why, "kind": "agent",
                })
    return entries


# ------------------------------------------------------------------ سرپرست‌ها
# درخواستِ تکمیلیِ کاربر: «اون ۵ تا ایجنت گزارشِ کار بدن به این ایجنت‌های جدید
# تا اونا تحلیلِ قوی‌تر و دقیق‌تر انجام بدن؛ ببینن چقدر به سود‌دهی و واقعیت
# نزدیک‌تره.» — گزارشِ کارِ همهٔ عامل‌ها (رأی‌ها) به سه سرپرستِ تازه می‌رسد؛
# هر سرپرست با روشِ خودش رأی می‌دهد، ورودِ کاغذیِ جداگانه می‌گیرد و در
# لیدربوردِ خودش با عامل‌ها مقایسه می‌شود.
SUPERVISORS: List[Dict[str, str]] = [
    {"key": "سرپرست اجماع", "en": "CONSENSUS", "tag": "SU-C", "color": "#38bdf8"},
    {"key": "سرپرست مخالف‌خوان", "en": "CONTRARIAN", "tag": "SU-K", "color": "#f43f5e"},
    {"key": "سرپرست ریسک", "en": "RISK GUARD", "tag": "SU-R", "color": "#facc15"},
]


def _agent_weight(akey: str, cum: Optional[Dict[str, Any]]) -> float:
    """وزنِ رأیِ هر عامل برای سرپرستِ اجماع — کارنامهٔ تجمعی حرف می‌زند:
    سوددهٔ ثبت‌شده (≥۳ ورود) = ۱.۵ · ضرردهٔ ثبت‌شده = ۰.۷۵ · بی‌کارنامه = ۱.۰"""
    c = (cum or {}).get(akey) or {}
    try:
        n = int(c.get("entries") or 0)
        p = float(c.get("pnl") or 0.0)
    except (TypeError, ValueError):
        return 1.0
    if n >= 3:
        return 1.5 if p > 0 else 0.75
    return 1.0


def sup_consensus(votes: List[Tuple[str, int]], m: Optional[dict] = None,
                  cum: Optional[Dict[str, Any]] = None) -> Tuple[int, str]:
    """سرپرستِ اجماع — رأیِ وزن‌دارِ کارنامه‌دار؛ وزنِ دوپاره = ورود نمی‌کند."""
    if len(votes) < 4:
        return 0, "رأیِ کافی نیست (کمتر از ۴ رأیِ غیرِخنثی)"
    w_up = sum(_agent_weight(a, cum) for a, d in votes if d > 0)
    w_dn = sum(_agent_weight(a, cum) for a, d in votes if d < 0)
    total = w_up + w_dn
    if total <= 0:
        return 0, "رأیِ وزن‌داری نیست"
    share = max(w_up, w_dn) / total
    if share < 0.6:
        return 0, f"وزنِ رأی‌ها دوپاره‌است ({share * 100:.0f}٪ با اکثریت) — ورود نمی‌کنم"
    return (1 if w_up > w_dn else -1), \
        f"{share * 100:.0f}٪ِ وزنِ رأی‌ها با اکثریت هم‌جهت است — کارنامهٔ سودده‌ها سنگین‌تر"


def sup_contrarian(votes: List[Tuple[str, int]], m: Optional[dict] = None,
                   cum: Optional[Dict[str, Any]] = None) -> Tuple[int, str]:
    """سرپرستِ مخالف‌خوان — اکثریتِ غیرقاطعِ عامل‌ها را به چالش می‌کشد."""
    if len(votes) < 4:
        return 0, "رأیِ کافی نیست"
    ups = sum(1 for _, d in votes if d > 0)
    downs = len(votes) - ups
    maj = max(ups, downs)
    if maj == len(votes):
        return 0, "همهٔ عامل‌ها یکدست رأی دادند — جایی برای شکارِ معکوس نیست"
    if maj / len(votes) >= 0.75:
        return (-1 if ups > downs else 1), \
            f"اکثریتِ {maj} از {len(votes)} قاطع نیست — خلافِ جریانِ جمع رأی می‌دهم"
    return 0, f"رأی‌ها پراکنده‌اند ({maj} از {len(votes)}) — معکوسِ قابلِ اتکا نیست"


def sup_risk(votes: List[Tuple[str, int]], m: Optional[dict] = None,
             cum: Optional[Dict[str, Any]] = None) -> Tuple[int, str]:
    """سرپرستِ ریسک — فقط در باندِ حرکتِ سالم با اکثریت؛ تعقیبِ پیک ممنوع."""
    if not m:
        return 0, "اندازه‌گیریِ پنجره نیست — بدونِ متر، معامله هم نیست"
    mv, rng = abs(float(m.get("move") or 0.0)), float(m.get("range") or 0.0)
    if mv < 0.10:
        return 0, f"حرکتِ {mv:.2f}٪ِ پنجره بی‌کشش است"
    if mv > 1.2 or rng > 1.8:
        return 0, f"حرکتِ {mv:.2f}٪ و دامنهٔ {rng:.2f}٪ تند است — تعقیبِ پیکِ حرکت ممنوع"
    if len(votes) < 3:
        return 0, "رأیِ کافی نیست"
    ups = sum(1 for _, d in votes if d > 0)
    if ups * 2 == len(votes):
        return 0, "رأی‌ها سرِ به‌سرِ هم‌اند — جهتِ امنی نیست"
    return (1 if ups * 2 > len(votes) else -1), \
        f"حرکتِ سالمِ {mv:.2f}٪ (دامنهٔ {rng:.2f}٪) — هم‌جهت با اکثریت، با گاردِ ریسک"


SUP_FNS: Dict[str, Callable[[List[Tuple[str, int]], Optional[dict], Optional[dict]],
                            Tuple[int, str]]] = {
    "سرپرست اجماع": sup_consensus,
    "سرپرست مخالف‌خوان": sup_contrarian,
    "سرپرست ریسک": sup_risk,
}


def agent_votes(per_symbol: Dict[str, List[list]]) -> Dict[str, List[Tuple[str, int]]]:
    """گزارشِ کارِ عامل‌ها به ازای هر نماد — ورودیِ رسمیِ سرپرست‌ها."""
    out: Dict[str, List[Tuple[str, int]]] = {}
    for key in SYMBOL_KEYS:
        rows = per_symbol.get(key) or []
        if len(rows) < 6:
            continue
        vs: List[Tuple[str, int]] = []
        for a in AGENTS:
            d, _why = AGENT_FNS[a["key"]](rows)
            if d:
                vs.append((a["key"], d))
        if vs:
            out[key] = vs
    return out


def supervisor_entries(votes_per_symbol: Dict[str, List[Tuple[str, int]]],
                       per_symbol: Dict[str, List[list]],
                       measurement: Dict[str, Dict[str, Any]],
                       cum: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """رأیِ سرپرست‌ها روی گزارشِ عامل‌ها + اندازه‌گیریِ پنجره + کارنامهٔ تجمعی —
    رأیِ غیرِخنثی = ورودِ کاغذی با کلوزِ پایانیِ پنجره (مثل عامل‌ها)."""
    entries: List[Dict[str, Any]] = []
    for key in SYMBOL_KEYS:
        votes = votes_per_symbol.get(key) or []
        rows = per_symbol.get(key) or []
        if len(rows) < 6 or len(votes) < 3:
            continue
        entry_px = float(rows[-1][4])
        for s in SUPERVISORS:
            d, why = SUP_FNS[s["key"]](votes, measurement.get(key) or {}, cum)
            if d:
                entries.append({
                    "agent": s["key"], "agent_en": s["en"], "symbol": key,
                    "dir": "long" if d > 0 else "short",
                    "entry": entry_px, "why": why, "kind": "supervisor",
                })
    return entries


# ----------------------------------------------------------------- وضعیت
def load_state(path: Path = STATE_PATH) -> Dict[str, Any]:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 — فایلِ غایب/خراب = شروعِ تازه
        return {"version": 1, "windows": {}, "results": {}, "cumulative": {}}


def save_state(st: Dict[str, Any], path: Path = STATE_PATH) -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, ensure_ascii=False, indent=1), encoding="utf-8")


# ----------------------------------------------------------------- پیام‌ها
def _fmt_px(v: Any) -> str:
    try:
        v = float(v)
        return f"{v:,.2f}" if v >= 10 else f"{v:,.4f}" if v >= 0.1 else f"{v:.6f}".rstrip("0").rstrip(".")
    except (TypeError, ValueError):
        return "—"


_DIR_ICON = {"long": "🟢 لانگ", "short": "🔴 شورت"}


def build_enter_message(day: str, measurement: Dict[str, Dict[str, Any]],
                        sources: Dict[str, str], entries: List[Dict[str, Any]]) -> str:
    """پیامِ ~۰۱:۴۶ — اندازه‌گیریِ کندل‌ها + ورودهای عامل‌ها و سرپرست‌ها."""
    dname = datetime.strptime(day, "%Y-%m-%d").strftime("%Y-%m-%d")
    lines = [f"🕯 <b>پنجرهٔ ۰۰:۴۵→۰۱:۴۵ ایران — اندازه‌گیریِ کندل‌ها</b> ({dname})", ""]
    icons = {s["key"]: s["icon"] for s in SYMBOLS}
    for key in SYMBOL_KEYS:
        m = measurement.get(key) or {}
        if not m:
            lines.append(f"{icons.get(key, '•')} <b>{key}</b> ({sources.get(key, '—')}): "
                         "✗ دادهٔ پنجره نیامد (بازار تعطیل؟) — بدونِ اندازه‌گیری")
            continue
        d_fa = {"up": "بالا ⬆️", "down": "پایین ⬇️", "flat": "خنثی ↔️"}[m["direction"]]
        lines.append(
            f"{icons.get(key, '•')} <b>{key}</b> ({sources.get(key, '—')}): "
            f"{m['n']} کندل · {m['greens']}🟢/{m['reds']}🔴 · "
            f"حرکتِ <b>{m['move']:+.2f}٪</b> ({d_fa}) · "
            f"بزرگ‌ترینِ کندل: {m['biggest']['pct']:.2f}٪ · دامنه: {m['range']:.2f}٪")
    lines.append("")
    ag = [e for e in entries if (e.get("kind") or "agent") == "agent"]
    sup = [e for e in entries if e.get("kind") == "supervisor"]
    if ag:
        lines.append("🤖 <b>ورودهای کاغذیِ عامل‌ها</b> (بر اساسِ داده‌های همین یک ساعت):")
        groups: Dict[Tuple[str, str], List[str]] = {}
        px: Dict[Tuple[str, str], float] = {}
        for e in ag:
            k = (e["symbol"], e["dir"])
            groups.setdefault(k, []).append(str(e["agent"]))
            px[k] = float(e["entry"])
        for (sym, d), names in groups.items():
            lines.append(f"• {sym} {_DIR_ICON[d]} ×{len(names)} @ {_fmt_px(px[(sym, d)])} — "
                         + "، ".join(names))
    else:
        lines.append("🤖 هیچ عاملی در این پنجره رأیِ غیرِخنثی نداد — ورودی ثبت نشد.")
    lines.append("")
    if sup:
        lines.append("🧠 <b>سرپرست‌ها — گزارشِ همهٔ عامل‌ها را گرفتند و خودشان تحلیل کردند:</b>")
        for e in sup:
            lines.append(f"• <b>{e['agent']}</b> → {e['symbol']} {_DIR_ICON[e['dir']]} "
                         f"@ {_fmt_px(e['entry'])} · {e['why']}")
    else:
        lines.append("🧠 سرپرست‌ها در این پنجره رأیِ قابلِ ثبت نداشتند.")
    lines.append("")
    lines.append("⏳ نتیجه و لیدربوردِ تجمعی، فردا حدودِ ۰۰:۴۶ به ربات می‌آید.")
    return "\n".join(lines)


def _is_sup(name: str) -> bool:
    """نامِ سرپرست؟ (سرپرست‌ها با پیشوندِ «سرپرست» از عامل‌ها جدا می‌شوند)"""
    return str(name).startswith("سرپرست")


def build_report_message(day: str, rows: List[Dict[str, Any]],
                         leaderboard: List[Dict[str, Any]],
                         closed_at: str) -> str:
    """پیامِ ~۰۰:۴۶ — نتیجهٔ پوزیشن‌های شبِ قبل + دو لیدربوردِ تجمعی + مقایسه."""
    lines = [f"📊 <b>گزارشِ روزانهٔ ایجنت‌ها</b> — نتیجهٔ پنجرهٔ ۰۰:۴۵ِ {day}",
             f"⏱ بسته‌شدن: {closed_at} ایران (نگه‌داری ~۲۳ ساعت)", ""]
    order = {k: i for i, k in enumerate(SYMBOL_KEYS)}
    if rows:
        for kind, title in (("agent", "🧾 نتیجهٔ عامل‌ها (درصد):"),
                            ("supervisor", "🧠 نتیجهٔ سرپرست‌ها (درصد):")):
            sub = [r for r in rows if (r.get("kind") or "agent") == kind]
            if not sub:
                continue
            lines.append(title)
            groups: Dict[Tuple[str, str], List[Dict[str, Any]]] = {}
            for r in sub:
                groups.setdefault((r["symbol"], r["dir"]), []).append(r)
            for (sym, d), g in sorted(groups.items(),
                                      key=lambda kv: (order.get(kv[0][0], 9), kv[0][1])):
                names = "، ".join(str(x["agent"]) for x in g)
                pnl = sum(float(x["pnl"]) for x in g) / len(g)
                mark = "✅" if pnl > 0 else "❌" if pnl < 0 else "➖"
                note = "" if all(x.get("got_price") for x in g) \
                    else " · قیمتِ لحظه‌ای نیامد (بازار تعطیل؟)"
                lines.append(f"• {sym} {_DIR_ICON[d]} — {names} · "
                             f"{_fmt_px(g[0]['entry'])} → {_fmt_px(g[0]['exit'])} · "
                             f"<b>{pnl:+.2f}٪</b> {mark}{note}")
            lines.append("")
    else:
        lines.append("🧾 دیروز هیچ عاملی و سرپرستی رأیِ غیرِخنثی نداد — پوزیشنی برای بستن نبود.")
        lines.append("")
    if leaderboard:
        ags = [a for a in leaderboard if not _is_sup(a["agent"])]
        sups = [a for a in leaderboard if _is_sup(a["agent"])]
        for board, title in ((ags, "🏆 <b>لیدربوردِ عامل‌ها</b> (از شروعِ روتین):"),
                             (sups, "🧠 <b>لیدربوردِ سرپرست‌ها</b> (از شروعِ روتین):")):
            if not board:
                continue
            lines.append(title)
            for i, a in enumerate(board, 1):
                medal = "🥇" if i == 1 else "🥈" if i == 2 else "🥉" if i == 3 else f"{i}."
                lines.append(f"{medal} <b>{a['agent']}</b> — {a['entries']} ورود · "
                             f"{a['wins']}✅/{a['losses']}❌ · مجموعِ <b>{a['pnl']:+.2f}٪</b>")
            lines.append("")
        if ags and sups:
            b_ag, b_sup = ags[0], sups[0]        # هر دو لیست مرتبِ نزولیِ سودند
            if b_sup["pnl"] > b_ag["pnl"]:
                verdict = "سرپرست‌ها جلوترند — تحلیلِ رویِ گزارشِ عامل‌ها تا حالا دقیق‌تر بوده"
            elif b_sup["pnl"] < b_ag["pnl"]:
                verdict = "عامل‌ها جلوترند — سرپرست‌ها هنوز به سودِ آن‌ها نرسیده‌اند"
            else:
                verdict = "پا به پایِ هم‌اند"
            lines.append(f"⚔️ مقایسه: بهترینِ سرپرست <b>{b_sup['agent']}</b> ({b_sup['pnl']:+.2f}٪) "
                         f"در برابرِ بهترینِ عامل <b>{b_ag['agent']}</b> ({b_ag['pnl']:+.2f}٪) — {verdict}")
    return "\n".join(lines)


# ------------------------------------------------------------- اجرای روتین
def fetch_window(day_ir: datetime, *, _fetch: Fetch = None) -> Tuple[Dict[str, List[list]], Dict[str, str]]:
    """کندل‌های ۵دقیقه‌ایِ پنجرهٔ ۱۲:۴۵→۱۳:۴۵ برای هر چهار نماد + منبعِ هرکدام."""
    s_ms, e_ms = window_start_ms(day_ir), window_end_ms(day_ir)
    per, sources = {}, {}
    for s in SYMBOLS:
        key = s["key"]
        if s["source"] == "binance":
            rows = klines(key, s_ms, e_ms, _fetch=_fetch)
            sources[key] = "Binance"
        else:
            rows, src = gold_candles(s_ms, e_ms, _fetch=_fetch)
            sources[key] = f"یاهو · {src}" if src != "no-data" else "no-data"
        per[key] = rows
    return per, sources


def run_enter(now_ir: Optional[datetime] = None, *, bot: bool = True,
              _send: Send = None, _fetch: Fetch = None,
              state_path: Path = STATE_PATH) -> Tuple[Optional[Dict[str, Any]], str]:
    """پنجرهٔ امروز: اندازه‌گیری + رأیِ عامل‌ها + پیامِ ورودها (ضدِتکرار روی همان روز)."""
    now_ir = now_ir or ir_now()
    day = _day(now_ir)
    st = load_state(state_path)
    w = (st.get("windows") or {}).get(day) or {}

    if w.get("entered") and w.get("enter_sent"):
        return None, ""                      # امروز انجام شده — ضدِتکرار

    if w.get("entered"):                     # ثبت شده ولی پیام نرفته → فقط دوباره بفرست
        msg = build_enter_message(day, w.get("measurement") or {},
                                  w.get("sources") or {}, w.get("entries") or [])
        _send = _send or TG.send
        if bot and _send(msg, tag="noon_agents"):
            w["enter_sent"] = True
            st.setdefault("windows", {})[day] = w
            save_state(st, state_path)
        return w, msg

    per, sources = fetch_window(now_ir, _fetch=_fetch)
    measurement = {k: measure(v) for k, v in per.items()}
    measurement = {k: v for k, v in measurement.items() if v}
    votes = agent_votes(per)
    cum = st.get("cumulative") or {}          # کارنامهٔ تجمعی — وزنِ رأیِ سرپرستِ اجماع
    entries = agent_entries(per) + supervisor_entries(votes, per, measurement, cum)
    msg = build_enter_message(day, measurement, sources, entries)

    w = {"entered": True, "enter_sent": False,
         "enter_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
         "measurement": measurement, "sources": sources, "entries": entries,
         "votes": {k: [list(v) for v in vs] for k, vs in votes.items()}}
    st.setdefault("windows", {})[day] = w
    save_state(st, state_path)

    if bot:
        _send = _send or TG.send
        if _send(msg, tag="noon_agents"):
            w["enter_sent"] = True
            st.setdefault("windows", {})[day] = w
            save_state(st, state_path)
    return w, msg


def _aggregate(rows: List[Dict[str, Any]]) -> Dict[str, Dict[str, float]]:
    """تجمیعِ نتیجه‌ها بر اساسِ عامل."""
    agg: Dict[str, Dict[str, float]] = {}
    for r in rows:
        a = agg.setdefault(r["agent"], {"entries": 0, "wins": 0, "losses": 0, "pnl": 0.0})
        a["entries"] += 1
        a["pnl"] += r["pnl"]
        if r["pnl"] > 0:
            a["wins"] += 1
        elif r["pnl"] < 0:
            a["losses"] += 1
    return agg


def run_report(now_ir: Optional[datetime] = None, *, bot: bool = True,
               _send: Send = None, _fetch: Fetch = None,
               state_path: Path = STATE_PATH) -> Tuple[Optional[Dict[str, Any]], str]:
    """بستنِ پوزیشن‌های روزهای قبل + پیامِ نتیجه و لیدربورد (ضدِتکرار روی همان روز)."""
    now_ir = now_ir or ir_now()
    today = _day(now_ir)
    st = load_state(state_path)
    windows = st.get("windows") or {}
    results = st.setdefault("results", {})

    pending = [d for d, w in windows.items()
               if d < today and w.get("entered") and not (results.get(d) or {}).get("report_sent")]
    if not pending:
        return None, ""
    day = sorted(pending)[-1]
    w = windows[day]

    rows: List[Dict[str, Any]] = []
    for e in (w.get("entries") or []):
        exit_px = live_price(e["symbol"], _fetch=_fetch)
        got = exit_px is not None
        if not got:
            exit_px = float(e["entry"])
        sign = 1 if e["dir"] == "long" else -1
        pnl = sign * (float(exit_px) / float(e["entry"]) - 1) * 100
        rows.append({"agent": e["agent"], "symbol": e["symbol"], "dir": e["dir"],
                     "kind": str(e.get("kind") or "agent"),
                     "entry": float(e["entry"]), "exit": float(exit_px),
                     "pnl": round(pnl, 3), "got_price": got})

    agg = _aggregate(rows)
    cum = st.setdefault("cumulative", {})
    for agent, a in agg.items():
        c = cum.setdefault(agent, {"entries": 0, "wins": 0, "losses": 0, "pnl": 0.0})
        c["entries"] += int(a["entries"]); c["wins"] += int(a["wins"])
        c["losses"] += int(a["losses"]); c["pnl"] = round(c["pnl"] + a["pnl"], 3)
    for k in cum:
        cum[k]["pnl"] = round(float(cum[k]["pnl"]), 3)

    leaderboard = sorted(
        [{"agent": k, **v} for k, v in cum.items()],
        key=lambda x: (-x["pnl"], -x["wins"]))[:8]
    closed_at = now_ir.strftime("%H:%M")
    msg = build_report_message(day, rows, leaderboard, closed_at)

    results[day] = {"closed_at": closed_at, "rows": rows,
                    "leaderboard": leaderboard, "report_sent": False}
    save_state(st, state_path)

    if bot:
        _send = _send or TG.send
        if _send(msg, tag="noon_agents"):
            results[day]["report_sent"] = True
            save_state(st, state_path)
    return {"day": day, "rows": rows, "leaderboard": leaderboard}, msg


def run_due(now: Optional[datetime] = None, *, bot: bool = True,
            _send: Send = None, _fetch: Fetch = None,
            state_path: Path = STATE_PATH) -> List[Tuple[str, str]]:
    """بیدارباش: اول گزارشِ معوقه (جبرانِ ۰۰:۴۶ِ ازدست‌رفته)، بعد ورودِ امروزِ (پس از ۰۱:۴۵)."""
    now = now or ir_now()
    out: List[Tuple[str, str]] = []
    rep = run_report(now, bot=bot, _send=_send, _fetch=_fetch, state_path=state_path)
    if rep[0] is not None:
        out.append(("report", rep[1]))
    due = (now.hour > WINDOW_HM[0] + 1
           or (now.hour == WINDOW_HM[0] + 1 and now.minute >= WINDOW_HM[1]))
    if due:
        ent = run_enter(now, bot=bot, _send=_send, _fetch=_fetch, state_path=state_path)
        if ent[0] is not None:
            out.append(("enter", ent[1]))
    return out
