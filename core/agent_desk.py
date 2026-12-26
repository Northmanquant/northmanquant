# -*- coding: utf-8 -*-
"""core/agent_desk.py — میزِ عامل‌های زنده 🤖 — سیستمِ کاریِ واقعیِ بخشِ Northmanquant
=====================================================================================
درخواستِ کاربر: «سیستم کاری رو زنده کن وقتی بهش یک ارز میدم برای شناسایی و
کارایی همشون زنده و واقعی باشن» — یعنی عامل‌های داشبورد، از نمایشِ عکس به
سیستمِ واقعی تبدیل شوند: با داده‌ی زنده‌ی بازار (Binance spot عمومی — بدونِ کلید)
کار می‌کنند و هیچ عددی ساختگی نیست؛ اگر داده نیاید، صادقانه خطا می‌نویسند.

چرخه‌ی کاری:
  🧠 YOU     → کاربر یک ارز می‌دهد («SOL»، «BTC-USDT»، «SOLUSDT»…)
  🔍 SCOUT  → کلِ بازارِ USDT را با تیکِ ۲۴ساعتهٔ واقعی اسکن می‌کند (seen واقعی)
  ▽ FILTER  → ۸ قاعدهٔ سخت روی همان ارز با مقادیرِ واقعی ارزیابی می‌شود
              (نقدشوندگی، تعداد معامله، نوسان، فاصله از سقف، حجم/میانگین، RSI،
              جدایی از میانگین، کامل‌بودنِ کندل) — یک مردود = کشته
  📊 ANALYST → نمرهٔ 0–100 واقعی با شش مؤلفهٔ محاسبه‌شده از کندل‌های 1h/1d:
              مومنتوم/ROC، نسبتِ خریدار (حجمِ سبز/قرمز)، نسبتِ کندلِ صعودی،
              شیبِ OBV، صدکِ نقدشوندگی در بازار، پیگیریِ کندل‌های بزرگ
  ⚡ EXECUTOR → فقط اگر همهٔ قواعد پاس و نمره ≥ 70 باشد، پوزیشنِ کاغذی باز
              می‌کند: اندازهٔ 8% از بالانسِ کاغذی (بذرِ $407.07 از عکس) با
              قیمتِ واقعیِ لحظه‌ای
  🛡 RISK   → حدضررِ 8-٪ از ورود؛ بعد از +12% تریل روشن: حدضرر 8% زیرِ قله
              قفل می‌شود — با قیمتِ زنده چک می‌شود و در برخورد، پوزیشن بسته
              و سود/زیانِ تحقق‌یافته به بالانسِ کاغذی می‌رود
  📤 LOGGER → هر رویداد با مُهرِ زمانِ واقعی در core/data/nq_desk_log.jsonl
              (الگوی kronos_log.jsonl) و وضعیت در core/data/nq_desk_state.json

هیچ سفارشِ واقعیِ صرافی ثبت نمی‌شود — معامله «کاغذی» است ولی «داده و قیمت و
سود/زیان» همه واقعی‌اند و از بازارِ زنده می‌آیند."""
from __future__ import annotations

import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.crypto_candles import fetch_candles, pair_symbol
from core.net import get_json

# ---------------------------------------------------------------- ثابت‌ها
_BINANCE_24H = "https://data-api.binance.vision/api/v3/ticker/24hr"
_BINANCE_PRICE = "https://data-api.binance.vision/api/v3/ticker/price"
_HEADERS = {"User-Agent": "Mozilla/5.0 (NorthmanQuant; agent desk)"}

SEED_BALANCE = 407.07          # بذرِ کاغذی — از عکسِ کاربر («started at $407.07»)
MIN_QV = 10_000_000.0          # قاعدهٔ نقدشوندگی: گردشِ ۲۴ساعته ≥ $10M
MIN_TRADES = 50_000            # قاعدهٔ فعالیت: تعدادِ معاملهٔ ۲۴ساعته
MAX_ABS_CHG = 15.0             # قاعدهٔ سلامتِ نوسان: |تغییر ۲۴ساعته| ≤ ۱۵٪
MAX_DROP_FROM_HIGH = 8.0       # قاعدهٔ فاصله از سقف: ≤ ۸٪ زیرِ سقفِ ۲۴ساعته
MIN_VOL_RATIO = 0.7            # قاعدهٔ حجم/میانگینِ ۳۰روزه
RSI_BAND = (28.0, 82.0)        # قاعدهٔ RSI روی 1h
MAX_SMA_GAP = 10.0             # قاعدهٔ جدایی از SMA20 روی 1h: ≤ ±۱۰٪
MIN_CANDLES = 200              # قاعدهٔ دادهٔ کامل: ≥ ۲۰۰ کندلِ 1h
ENTRY_SCORE = 70               # آستانهٔ تحلیل‌گر: فقط ۷۰+ به مجری می‌رسد
SIZE_PCT = 0.08                # اندازهٔ پوزیشن: ۸٪ از بالانس (از عکس)
STOP_PCT = 0.08                # حدضرر: ۸٪ زیرِ ورود (از عکس)
TRAIL_GATE = 0.12              # تریل بعد از +۱۲٪ (از عکس)
TRAIL_PCT = 0.08               # قفلِ ۸٪ زیرِ قله
RULE_W = ["+20", "+18", "+18", "+18", "+18", "+18", "+18", "+18"]

_DATA = Path(__file__).resolve().parent / "data"
STATE_PATH = _DATA / "nq_desk_state.json"
LOG_PATH = _DATA / "nq_desk_log.jsonl"

_UNI_CACHE: Dict[str, Any] = {"rows": None, "ts": 0.0}
_UNI_TTL = 60.0

# ---------------------------------------------------------------- ابزارِ نماد
def normalize_base(raw: str) -> str:
    """«sol» / «SOL-USDT» / «SOLUSDT» / «SOL/USDT» → «SOL». خراب = «»."""
    s = str(raw or "").strip().upper().replace(" ", "")
    if not s:
        return ""
    for sep in ("-", "/"):
        if sep in s:
            s = s.split(sep, 1)[0]
            break
    if s.endswith("USDT"):
        s = s[:-4]
    return s if s.isalpha() and 2 <= len(s) <= 10 else ""


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _f(v: Any) -> Optional[float]:
    try:
        x = float(v)
        return x if math.isfinite(x) else None
    except (TypeError, ValueError):
        return None

# ---------------------------------------------------------------- دادهٔ بازار
def fetch_universe(*, _fetch: Optional[Callable[..., Any]] = None,
                   timeout: float = 15.0) -> Optional[List[Dict[str, Any]]]:
    """کلِ تیکِ ۲۴ساعتهٔ اسپاتِ USDT با دادهٔ واقعی — کشِ ۶۰ثانیه‌ای. خراب = None.
    حالتِ تزریقی (_fetch از بیرون) کش نمی‌شود — مالِ تست است."""
    now = time.time()
    use_cache = _fetch is None
    if use_cache and _UNI_CACHE["rows"] is not None and now - _UNI_CACHE["ts"] < _UNI_TTL:
        return _UNI_CACHE["rows"]
    fetch = _fetch or get_json
    try:
        raw = fetch(_BINANCE_24H, headers=_HEADERS, timeout=timeout)
    except Exception:  # noqa: BLE001 — شبکه/۴۰۳: بیداده، صادقانه
        return None
    if not isinstance(raw, list):
        return None
    rows: List[Dict[str, Any]] = []
    for t in raw:
        sym = str(t.get("symbol", ""))
        if not sym.endswith("USDT") or len(sym) <= 4:
            continue
        base = sym[:-4]
        if any(base.endswith(x) for x in ("UP", "DOWN", "BULL", "BEAR")):
            continue
        qv = _f(t.get("quoteVolume"))
        last = _f(t.get("lastPrice"))
        if qv is None or last is None or qv < MIN_QV or last <= 0:
            continue
        rows.append({
            "base": base, "symbol": sym, "last": last,
            "chg_pct": _f(t.get("priceChangePercent")) or 0.0,
            "qv": qv, "high": _f(t.get("highPrice")) or last,
            "low": _f(t.get("lowPrice")) or last,
            "count": int(_f(t.get("count")) or 0),
        })
    rows.sort(key=lambda r: r["qv"], reverse=True)
    if use_cache:
        _UNI_CACHE["rows"] = rows
        _UNI_CACHE["ts"] = now
    return rows


def live_price(base: str, *, _fetch: Optional[Callable[..., Any]] = None,
               timeout: float = 10.0) -> Optional[float]:
    """قیمتِ لحظه‌ایِ واقعی — خراب = None (هیچ قیمتِ ساختگی‌ای نمی‌سازیم)."""
    sym = pair_symbol(base)
    if not sym:
        return None
    fetch = _fetch or get_json
    try:
        d = fetch(_BINANCE_PRICE, params={"symbol": sym}, headers=_HEADERS,
                  timeout=timeout)
    except Exception:  # noqa: BLE001
        return None
    return _f(d.get("price")) if isinstance(d, dict) else None

# ---------------------------------------------------------------- شاخص‌ها
def rsi(closes: List[float], period: int = 14) -> Optional[float]:
    if len(closes) < period + 1:
        return None
    gains = losses = 0.0
    for i in range(1, period + 1):
        d = closes[i] - closes[i - 1]
        gains += max(d, 0.0)
        losses += max(-d, 0.0)
    ag, al = gains / period, losses / period
    for i in range(period + 1, len(closes)):
        d = closes[i] - closes[i - 1]
        ag = (ag * (period - 1) + max(d, 0.0)) / period
        al = (al * (period - 1) + max(-d, 0.0)) / period
    if al <= 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + ag / al)


def _candles_ok(cl: Optional[List[List[Any]]]) -> List[List[Any]]:
    return cl if cl and len(cl) >= 2 else []


def _col(cl: List[List[Any]], i: int) -> List[float]:
    out = []
    for k in cl:
        v = _f(k[i])
        out.append(v if v is not None else 0.0)
    return out

# ---------------------------------------------------------------- عامل‌ها
def scout(universe: List[Dict[str, Any]], top: int = 4) -> Dict[str, Any]:
    """🔍 — کلِ بازارِ واقعی: تعدادِ دیده‌شده + پرتحرک‌ترین‌های نقدشونده."""
    hot = [r for r in universe if abs(r["chg_pct"]) >= 5.0]
    flow = sorted(universe, key=lambda r: abs(r["chg_pct"]), reverse=True)[:top]
    return {"seen": len(universe), "hot": len(hot), "flow": flow}


def rules_for(base: str, row: Optional[Dict[str, Any]],
              cl_1h: Optional[List[List[Any]]],
              cl_1d: Optional[List[List[Any]]],
              universe: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """▽ — هشت قاعدهٔ سخت با مقادیرِ واقعی. state: ok / fail / warn."""
    hs = _candles_ok(cl_1h)
    closes = _col(hs, 4) if hs else []
    qv = row["qv"] if row else None
    chg = row["chg_pct"] if row else None
    count = row["count"] if row else 0
    high = row["high"] if row else None
    last = row["last"] if row else None

    # r6: گردشِ ۲۴ساعته در برابرِ میانگینِ ۳۰روزه — کندل‌های اپ [ts,o,h,l,c,v]
    # می‌دهند (حجمِ پایه)، پس گردشِ روزانه = حجم × قیمتِ پایانی (تخمینِ واقعی)
    vol_ratio: Optional[float] = None
    if qv and cl_1d and len(cl_1d) >= 10:
        d_qv = [(_f(k[4]) or 0.0) * (_f(k[5]) or 0.0) for k in cl_1d[-31:-1]]
        avg30 = sum(d_qv) / max(len(d_qv), 1)
        if avg30 > 0:
            vol_ratio = qv / avg30
    # r7: RSI واقعی
    r = rsi(closes) if closes else None
    # r8: جدایی از SMA20(1h)
    sma_gap: Optional[float] = None
    if len(closes) >= 20 and last:
        sma20 = sum(closes[-20:]) / 20.0
        if sma20 > 0:
            sma_gap = (last - sma20) / sma20 * 100.0

    def mark(ok: Optional[bool], warn: bool = False) -> str:
        if ok is True:
            return "ok"
        if ok is None or warn:
            return "warn"
        return "fail"

    drop = None
    if high and last and high > 0:
        drop = (high - last) / high * 100.0
    rules = [
        {"text": "دادهٔ کامل", "note": f"{len(hs)} کندل 1h", "state": mark(len(hs) >= MIN_CANDLES)},
        {"text": "نقدشوندگی ≥ $10M", "note": f"${qv / 1e6:,.1f}M" if qv else "بیداده",
         "state": mark(bool(qv and qv >= MIN_QV))},
        {"text": "بازارِ فعال (تعداد معامله)", "note": f"{count:,}", "state": mark(count >= MIN_TRADES)},
        {"text": "نوسانِ سالم (|۲۴ساعته| ≤ ۱۵٪)", "note": f"{chg:+.1f}%" if chg is not None else "بیداده",
         "state": mark(abs(chg) <= MAX_ABS_CHG) if chg is not None else "warn"},
        {"text": "فاصله از سقفِ ۲۴ساعته ≤ ۸٪", "note": f"{drop:.1f}٪" if drop is not None else "بیداده",
         "state": mark(drop is not None and drop <= MAX_DROP_FROM_HIGH)},
        {"text": "حجم در برابر میانگینِ ۳۰روزه ≥ 0.7", "note": f"{vol_ratio:.2f}×" if vol_ratio else "بیداده",
         "state": mark(vol_ratio is not None and vol_ratio >= MIN_VOL_RATIO)},
        {"text": f"RSI(14) در [{RSI_BAND[0]:.0f}، {RSI_BAND[1]:.0f}]", "note": f"{r:.0f}" if r is not None else "بیداده",
         "state": mark(r is not None and RSI_BAND[0] <= r <= RSI_BAND[1])},
        {"text": "جدایی از SMA20(1h) ≤ ±۱۰٪", "note": f"{sma_gap:+.1f}٪" if sma_gap is not None else "بیداده",
         "state": mark(sma_gap is not None and abs(sma_gap) <= MAX_SMA_GAP)},
    ]
    for i, rl in enumerate(rules):
        rl["w"] = RULE_W[i]
    return rules


def rules_pass(rules: List[Dict[str, str]]) -> bool:
    return all(r["state"] != "fail" for r in rules)


def score_for(base: str, row: Optional[Dict[str, Any]],
              cl_1h: Optional[List[List[Any]]],
              universe: List[Dict[str, Any]]) -> Dict[str, Any]:
    """📊 — نمرهٔ 0–100 واقعی با شش مؤلفهٔ محاسبه‌شده از کندل‌های 1h."""
    hs = _candles_ok(cl_1h)
    comps: List[Tuple[str, float]] = []
    if hs and len(hs) >= 60:
        o, h, l, c, v = (_col(hs, i) for i in range(1, 6))
        n = len(c)
        # ۱) مومنتوم: ROCِ ۲۴ساعتهٔ واقعی، ±۸٪ → 0..100
        roc = (c[-1] - c[-25]) / c[-25] * 100.0 if n > 25 and c[-25] > 0 else 0.0
        momentum = max(0.0, min(100.0, 50.0 + roc / 8.0 * 50.0))
        # ۲) خریدار: نسبتِ حجمِ کندل‌های سبز به قرمز در ۴۸ ساعتِ اخیر
        up_v = sum(v[i] for i in range(max(0, n - 48), n) if c[i] >= o[i])
        dn_v = sum(v[i] for i in range(max(0, n - 48), n) if c[i] < o[i])
        buyers = max(0.0, min(100.0, (up_v / dn_v - 0.4) / 1.6 * 100.0)) if dn_v > 0 else 50.0
        # ۳) نسبتِ کندلِ صعودی در ۴۸ ساعت
        bull = sum(1 for i in range(max(0, n - 48), n) if c[i] >= o[i])
        body = min(100.0, bull / max(1, min(48, n)) * 100.0)
        # ۴) شیبِ OBV در ۷ روزِ اخیر
        obv = 0.0
        obvs = []
        for i in range(max(0, n - 168), n):
            obv += v[i] if c[i] >= o[i] else -v[i]
            obvs.append(obv)
        span = max(1.0, sum(v[max(0, n - 168):n]) / max(1, min(168, n)))
        obv_slope = (obvs[-1] - obvs[0]) / span if len(obvs) > 1 else 0.0
        obv_c = max(0.0, min(100.0, 50.0 + obv_slope * 250.0))
        # ۵) صدکِ نقدشوندگی در کلِ بازارِ اسکن‌شده
        if row and universe:
            below = sum(1 for u in universe if u["qv"] <= row["qv"])
            liq = below / len(universe) * 100.0
        else:
            liq = 0.0
        # ۶) پیگیریِ کندل‌های بزرگ (پروکسیِ پولِ باهوش): بدنه > ۱٫۵×ATR
        trs = []
        for i in range(1, n):
            trs.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
        atr = sum(trs[-14:]) / max(1, min(14, len(trs)))
        big = follow = 0
        for i in range(max(1, n - 200), n - 1):
            if atr > 0 and abs(c[i] - o[i]) > 1.5 * atr:
                big += 1
                if (c[i] >= o[i] and c[i + 1] >= o[i + 1]) or (c[i] < o[i] and c[i + 1] < o[i + 1]):
                    follow += 1
        smart = follow / big * 100.0 if big >= 5 else 50.0
        comps = [("momentum", momentum), ("unique buyers", buyers), ("body/bull ratio", body),
                 ("OBV flow", obv_c), ("liquidity rank", liq), ("smart follow-through", smart)]
    total = round(sum(v for _, v in comps) / max(1, len(comps)), 1) if comps else None
    return {"components": comps, "total": total, "coin": base}

# ---------------------------------------------------------------- وضعیتِ میز
def _default_state() -> Dict[str, Any]:
    return {"seed": SEED_BALANCE, "balance": SEED_BALANCE, "position": None,
            "closed": [], "counters": {"scans": 0, "seen": 0, "killed": 0,
                                       "scored": 0, "entries": 0, "stops": 0},
            "started_ts": _now_iso()}


def load_state(path: Path = STATE_PATH) -> Dict[str, Any]:
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(d, dict) and "balance" in d:
            return d
    except Exception:  # noqa: BLE001 — فایلِ خراب/غایب = وضعیتِ تازه
        pass
    return _default_state()


def save_state(st_: Dict[str, Any], path: Path = STATE_PATH) -> None:
    try:
        path.write_text(json.dumps(st_, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:  # noqa: BLE001 — دیسک کامل/مجوز: وضعیت در حافظه می‌ماند
        pass


def log_event(lvl: str, coin: str, msg: str, path: Path = LOG_PATH,
              cap: int = 500) -> None:
    """📤 LOGGER — هر رویداد با مُهرِ واقعی؛ آخرِ ۵۰۰ خط نگه داشته می‌شود."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
        lines.append(json.dumps({"ts": _now_iso(), "lvl": str(lvl).upper(),
                                 "coin": coin, "msg": msg}, ensure_ascii=False))
        path.write_text("\n".join(lines[-cap:]) + "\n", encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def read_log(last: int = 14, path: Path = LOG_PATH) -> List[Dict[str, str]]:
    try:
        rows = []
        for ln in (path.read_text(encoding="utf-8").splitlines() if path.exists() else [])[-last:]:
            try:
                rows.append(json.loads(ln))
            except Exception:  # noqa: BLE001
                continue
        return rows
    except Exception:  # noqa: BLE001
        return []

# ---------------------------------------------------------------- پوزیشنِ کاغذی
def open_position(st_: Dict[str, Any], base: str, entry: float) -> Tuple[Dict[str, Any], str]:
    """⚡ — پوزیشنِ کاغذی با قیمتِ واقعی؛ اندازه = ۸٪ بالانس."""
    if st_.get("position"):
        return st_, "✗ پوزیشنِ بازی باز است — اول ببند."
    if entry <= 0 or st_["balance"] <= 0:
        return st_, "✗ قیمت/بالانس نامعتبر است."
    size = st_["balance"] * SIZE_PCT
    st_["position"] = {"base": base, "qty": size / entry, "entry": entry,
                       "stop": entry * (1.0 - STOP_PCT), "peak": entry,
                       "trail_on": False, "opened_ts": _now_iso()}
    st_["counters"]["entries"] = st_["counters"].get("entries", 0) + 1
    return st_, (f"entry ${entry:,.6g} · size ${size:,.2f} ({SIZE_PCT:.0%}) · "
                 f"stop -{STOP_PCT:.0%} قبل از ورود تنظیم شد")


def tick_position(st_: Dict[str, Any], px: float) -> Tuple[Dict[str, Any], List[str]]:
    """🛡 — چکِ زنده: قله/تریل/حدضرر با قیمتِ واقعی. برخورد = بستنِ واقعیِ کاغذی."""
    p = st_.get("position")
    if not p or px is None or px <= 0:
        return st_, []
    ev: List[str] = []
    p["peak"] = max(p["peak"], px)
    if not p["trail_on"] and p["peak"] >= p["entry"] * (1.0 + TRAIL_GATE):
        p["trail_on"] = True
        ev.append(f"trail on · lock {TRAIL_PCT:.0%} under peak")
    if p["trail_on"]:
        new_stop = p["peak"] * (1.0 - TRAIL_PCT)
        if new_stop > p["stop"]:
            p["stop"] = new_stop
            ev.append(f"trail {TRAIL_PCT:.0%} → ${new_stop:,.6g}")
    if px <= p["stop"]:
        pnl = (px - p["entry"]) * p["qty"]
        pct = (px / p["entry"] - 1.0) * 100.0
        st_["balance"] = round(st_["balance"] + pnl, 2)
        st_["closed"].append({"base": p["base"], "entry": p["entry"], "exit": px,
                              "pnl": round(pnl, 2), "pct": round(pct, 2),
                              "reason": "stop/trail", "ts": _now_iso()})
        st_["closed"] = st_["closed"][-50:]
        st_["counters"]["stops"] = st_["counters"].get("stops", 0) + 1
        st_["position"] = None
        ev.append(f"stopped @ ${px:,.6g} · {'+$' if pnl >= 0 else '-$'}{abs(pnl):,.2f} ({pct:+.1f}%) realized")
    return st_, ev


def close_position(st_: Dict[str, Any], px: float, reason: str = "manual") -> Tuple[Dict[str, Any], str]:
    p = st_.get("position")
    if not p:
        return st_, "✗ پوزیشنی باز نیست."
    pnl = (px - p["entry"]) * p["qty"]
    pct = (px / p["entry"] - 1.0) * 100.0
    st_["balance"] = round(st_["balance"] + pnl, 2)
    st_["closed"].append({"base": p["base"], "entry": p["entry"], "exit": px,
                          "pnl": round(pnl, 2), "pct": round(pct, 2),
                          "reason": reason, "ts": _now_iso()})
    st_["closed"] = st_["closed"][-50:]
    st_["position"] = None
    return st_, f"closed @ ${px:,.6g} · {pct:+.1f}% · {'+$' if pnl >= 0 else '-$'}{abs(pnl):,.2f} realized"


def stats_from(st_: Dict[str, Any]) -> Dict[str, Any]:
    """آمارِ واقعیِ میز از معاملاتِ بسته‌شده."""
    closed = st_.get("closed", [])
    wins = [c for c in closed if c["pnl"] >= 0]
    losses = [c for c in closed if c["pnl"] < 0]
    worst = min(closed, key=lambda c: c["pnl"])["pnl"] if closed else None
    best = max(closed, key=lambda c: c["pnl"])["pnl"] if closed else None
    return {"trades": len(closed), "wins": len(wins), "losses": len(losses),
            "worst": worst, "best": best}

# ---------------------------------------------------------------- چرخهٔ شناسایی
def run_identify(raw: str, *, state_path: Path = STATE_PATH,
                 log_path: Path = LOG_PATH,
                 _uni_fetch: Optional[Callable[..., Any]] = None,
                 _candles_fn: Optional[Callable[..., Any]] = None) -> Tuple[Dict[str, Any], str]:
    """چرخهٔ کاملِ واقعی روی ارزِ داده‌شده — خروجی: (گزارش، پیام).
    _uni_fetch/_candles_fn فقط برای تست (تزریقِ داده) است؛ پیش‌فرض = واقعی."""
    base = normalize_base(raw)
    if not base:
        return {}, "✗ نماد را درست بنویس: «SOL»، «BTC-USDT» یا «SOLUSDT»."
    st_ = load_state(state_path)
    universe = fetch_universe(_fetch=_uni_fetch) if _uni_fetch else fetch_universe()
    row = next((u for u in (universe or []) if u["base"] == base), None)
    if row is None and universe:
        return {"coin": base}, (f"✗ «{base}USDT» در بازارِ نقدشوندهٔ امروزی نیست "
                                f"({len(universe)} جفتِ ≥$10M بررسی شد) — SCOUT نپذیرفت.")
    candles_fn = _candles_fn or fetch_candles
    cl_1h = candles_fn(base, "1hour")
    cl_1d = candles_fn(base, "1day")
    if not cl_1h:
        return {"coin": base}, f"✗ کندلِ 1h برای «{base}» نیامد — شبکه/نماد را چک کن؛ چیزی ساختگی نشان نمی‌دهیم."
    rules = rules_for(base, row, cl_1h, cl_1d, universe or [])
    sc = score_for(base, row, cl_1h, universe or [])
    passed = rules_pass(rules)
    st_["counters"]["seen"] = st_["counters"].get("seen", 0) + len(universe or [])
    if not passed:
        st_["counters"]["killed"] = st_["counters"].get("killed", 0) + 1
    if sc["total"] is not None:
        st_["counters"]["scored"] = st_["counters"].get("scored", 0) + 1
    log_event("SCOUT", f"${base}", f"pair در اسکن دیده شد · qv ${row['qv'] / 1e6:,.1f}M" if row
              else "بازار بررسی شد", log_path)
    for rl in rules:
        if rl["state"] == "fail":
            log_event("FILTER", f"${base}", f"{rl['text']} — مردود ({rl['note']})", log_path)
    msg_parts: List[str] = []
    if passed and sc["total"] is not None and sc["total"] >= ENTRY_SCORE and row:
        st_, m = open_position(st_, base, row["last"])
        log_event("EXEC" if not m.startswith("✗") else "RISK", f"${base}", m, log_path)
        msg_parts.append(m if not m.startswith("✗") else f"EXEC: {m}")
    else:
        why = "قواعد" if not passed else (f"نمرهٔ {sc['total']} < {ENTRY_SCORE}" if sc["total"] is not None else "بی‌نمره")
        log_event("ANALYST", f"${base}", f"score {sc['total']} — {why} مانعِ ورود شد", log_path)
        msg_parts.append(f"ورودِ کاغذی انجام نشد ({why}) — LOGGER ثبت کرد.")
    if universe:
        scv = scout(universe)
        st_["last_flow"] = [{"base": p["base"], "note": f"{p['chg_pct']:+.1f}% 24h · ${p['qv'] / 1e6:,.0f}M"}
                            for p in scv["flow"]]
    st_["last_report"] = {"coin": base, "rules": rules,
                          "score": {"components": sc["components"], "total": sc["total"]}}
    save_state(st_, state_path)
    report = {"coin": base, "rules": rules, "score": sc,
              "row": {"last": row["last"], "chg_pct": row["chg_pct"], "qv": row["qv"],
                      "high": row["high"], "count": row["count"]} if row else None,
              "passed": passed, "state": st_}
    return report, " | ".join(msg_parts) or "چرخه کامل شد."


def run_scan(*, state_path: Path = STATE_PATH, log_path: Path = LOG_PATH,
             top: int = 8, _uni_fetch: Optional[Callable[..., Any]] = None) -> Tuple[Dict[str, Any], str]:
    """🔍 چرخهٔ اسکنِ بازار — بدونِ ورود؛ فقط شمارنده‌ها و جریانِ واقعی."""
    st_ = load_state(state_path)
    universe = fetch_universe(_fetch=_uni_fetch) if _uni_fetch else fetch_universe()
    if not universe:
        return {}, "✗ تیکِ ۲۴ساعته از بازار نیامد — شبکه را چک کن؛ عددِ ساختگی نشان نمی‌دهیم."
    sc = scout(universe)
    st_["counters"]["scans"] = st_["counters"].get("scans", 0) + 1
    st_["counters"]["seen"] = len(universe)
    st_["last_flow"] = [{"base": p["base"], "note": f"{p['chg_pct']:+.1f}% 24h · ${p['qv'] / 1e6:,.0f}M"}
                        for p in sc["flow"]]
    save_state(st_, state_path)
    log_event("SCOUT", "market", f"{sc['seen']} جفتِ نقدشونده دیده شد · {sc['hot']} جفتِ پرتحرک", log_path)
    return {"scout": sc, "state": st_}, f"اسکنِ واقعی: {sc['seen']} جفت ≥$10M · پرتحرک‌ها در LIVE FLOW."
