# -*- coding: utf-8 -*-
"""core/night_range.py — روتینِ شبانهٔ 00:45 ایران (درخواستِ کاربر)
=================================================================
درخواستِ کاربر: «به وقتِ ایران ساعتِ 00:45، کندلِ ۵دقیقه‌ای را بگیر، یک
خطِ صاف بکش تا دو ساعت، حرکاتِ عرض (سقف/کفِ همان کندل) را در نظر بگیر و
ببین به کدام جهت می‌رود؛ بعد بر اساسِ آن با ایجنت‌ها در میان بگذار تا
تحلیل و تریدِ خودشان را انجام دهند و نتیجه را برای ربات بفرست.»

منحنیِ کار، دقیق و واقعی:
  • هر شبِ ایران (UTC+3:30 ثابت) کندلِ 5m که ساعتِ 00:45 باز می‌شود
    (بازهٔ 00:45→00:50) از Binance spot واقعی خوانده می‌شود.
  • سقف و کفِ همان یک کندل = دو خطِ صاف که تا 02:45 (دو ساعتِ بعد) کشیده
    می‌شوند — «عرضِ» کندل.
  • نظارت روی کلوزِ کندل‌های 5m بعدی (کلوزهای 00:50 تا 02:45):
    اولین کلوزِ بالای سقف = شکستِ رو به بالا (up)؛ اولین کلوزِ زیرِ کف =
    شکستِ رو به پایین (down)؛ هیچ‌کدام نشد = بدونِ شکست (flat).
    (تماسِ دقیقِ با خط = شکست نیست؛ فقط کلوزِ بیرون از بازه حکم می‌دهد.)
  • جهتِ شکست در دفترِ میزِ عامل‌ها (core/agent_desk.log_event) ثبت و به
    چرخهٔ کاملِ هفت عامل (AD.run_identify — اسکن/۸ قاعده/نمره/ورودِ کاغذی)
    سپرده می‌شود؛ خروجی‌شان در پیامِ ربات می‌نشیند.
  • فقط «نتیجهٔ همین روتین» به رباتِ تلگرام می‌رود: در core/telegram دروازهٔ
    tag گذاشتیم — بقیهٔ پیام‌های push بی‌صدا رد می‌شوند (TG_OPEN=1 باز می‌کند).

⚠️ همه‌چیز روی دادهٔ واقعی است؛ اگر Binance جواب ندهد، صادقانه «no-data»
ثبت می‌شود — هیچ عددی ساختگی نیست. تریدِ عامل‌ها کاغذی است.

اجرا: نخِ پس‌زمینه با ensure_thread() از صفحهٔ میز (p13) بوت می‌شود؛ هر ۳۰
ثانیه چک می‌کند و در پنجرهٔ 00:45→02:45 ایران، هر شبِ یک‌بار (با catch-up
اگر پروسه دیر بیدار شود) run_cycle را می‌زند. اگر اپ خواب باشد (کسی صفحه
را باز نگه ندارد) Streamlit Cloud ممکن است پنجره را از دست بدهد — صادقانه
در UI نوشته شده؛ اجرای دستی هم در p13 هست."""
from __future__ import annotations

import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from core import agent_desk as AD
from core import telegram as TG

IRAN = timezone(timedelta(hours=3, minutes=30))    # ایران: ثابت UTC+3:30
# هاست‌های بازارِ دادهٔ Binance به‌ترتیبِ تلاش — دامنهٔ vision اول است چون از
# سرورهای کلود (مثل GitHub Actions با IP آمریکا — جایی که api.binance.com
# بلاک است و پاسخِ no-data می‌داد) و از شبکه‌های محدود هم باز می‌شود؛
# خودِ پروژه هم برای کندل‌ها همین دامنه را استفاده می‌کند (core/crypto_candles.py).
BINANCE_HOSTS = ("https://data-api.binance.vision", "https://api.binance.com")
DATA = Path(__file__).resolve().parent / "data"
STATE_PATH = DATA / "nq_night_range.json"
DESK_LOG = AD.LOG_PATH            # دفترِ میزِ عامل‌ها — در تست با مسیرِ موقت عوض می‌شود

CANDLE_HM = (0, 45)          # کندلِ هدف: بازشدنِ 00:45 به وقتِ ایران
TF_MS = 5 * 60_000           # کندلِ ۵ دقیقه‌ای
WATCH_MIN = 120              # دو خطِ صاف تا دو ساعت بعد (02:45)
POST_STATUSES = {"up", "down", "flat", "no-data"}   # وضعیت‌های پایان‌یافته

Fetch = Optional[Callable[..., Any]]


# ----------------------------------------------------------------- زمانِ ایران
def ir_now() -> datetime:
    return datetime.now(IRAN)


def candle_open_ms(day_ir: datetime) -> int:
    """اِپوکِ msِ بازشدنِ کندلِ 00:45 ایرانِ آن روز — 00:45 تهران = 21:15 UTCِ روزِ قبل."""
    dt = day_ir.replace(hour=CANDLE_HM[0], minute=CANDLE_HM[1],
                        second=0, microsecond=0)
    return int(dt.timestamp() * 1000)


def watch_end_ms(day_ir: datetime) -> int:
    """پایانِ پنجرهٔ دو‌ساعته: 02:45 ایران همان روز (بازشدنِ کندل + ۱۲۰د)."""
    return candle_open_ms(day_ir) + WATCH_MIN * 60_000


def in_window(now_ir: Optional[datetime] = None) -> bool:
    """پنجرهٔ فعالِ شبانه: از 00:45 تا 02:45 به وقتِ ایران."""
    n = now_ir or ir_now()
    m = n.hour * 60 + n.minute
    return CANDLE_HM[0] * 60 + CANDLE_HM[1] <= m <= CANDLE_HM[0] * 60 + CANDLE_HM[1] + WATCH_MIN


# ----------------------------------------------------------------- دادهٔ واقعی
def _base_of(raw: str) -> str:
    return AD.normalize_base(raw) or "BTC"


def _klines(base: str, start_ms: int, end_ms: int, *,
            _fetch: Fetch = None) -> List[List[Any]]:
    """کندل‌های 5m Binance در بازه — واقعی؛ خرابی = [] (صادقانه).
    هاست‌ها به‌ترتیبِ BINANCE_HOSTS امتحان می‌شوند؛ اولین پاسخِ سالمِ برنده است."""
    import requests  # noqa: PLC0415
    fn = _fetch or requests.get
    last_err: Any = None
    for host in BINANCE_HOSTS:
        try:
            r = fn(f"{host}/api/v3/klines", params={
                "symbol": f"{base}USDT", "interval": "5m",
                "startTime": int(start_ms), "endTime": int(end_ms), "limit": 30,
            }, timeout=12)
            rows = r.json() if hasattr(r, "json") else r
            if isinstance(rows, list):
                return rows
            last_err = f"{host} پاسخِ غیرمنتظرهٔ {type(rows).__name__} داد"
        except Exception as e:  # noqa: BLE001 — شبکهٔ خراب، عدد ساختگی نداریم
            last_err = e
    print(f"⚠️ night_range klines ناموفق: {last_err}", flush=True)
    return []


def fetch_candle(base: str, day_ir: datetime, *,
                 _fetch: Fetch = None) -> Optional[Dict[str, Any]]:
    """کندلِ 5m ساعتِ 00:45 ایرانِ آن روز — None یعنی نیامد."""
    open_ms = candle_open_ms(day_ir)
    for k in _klines(base, open_ms, open_ms + TF_MS - 1, _fetch=_fetch):
        if int(k[0]) == open_ms:
            return {"t": open_ms, "o": float(k[1]), "h": float(k[2]),
                    "l": float(k[3]), "c": float(k[4])}
    return None


def fetch_closes(base: str, day_ir: datetime, *,
                 _fetch: Fetch = None) -> List[List[float]]:
    """کلوزِ کندل‌های 5m بعد از کندلِ هدف تا پایانِ پنجره — [[t_ms, close], …]."""
    start = candle_open_ms(day_ir) + TF_MS
    out: List[List[float]] = []
    for k in _klines(base, start, watch_end_ms(day_ir), _fetch=_fetch):
        t = int(k[0])
        if start <= t < watch_end_ms(day_ir):
            out.append([t, float(k[4])])
    return out


def fetch_window_candles(base: str, day_ir: datetime, hours: float = 1.0, *,
                         _fetch: Fetch = None) -> List[Dict[str, Any]]:
    """کندل‌های 5m از کندلِ 00:45 به مدتِ `hours` ساعت — [{t,o,h,l,c}, …] واقعی.
    برای چارتِ شبانهٔ اپ (کندل‌ها + دو خطِ سقف/کفِ کندلِ اول). خالی = داده نیامد
    (صادقانه؛ هیچ عددی ساختگی نمی‌شود)."""
    start = candle_open_ms(day_ir)
    end = start + int(hours * 3600_000)
    out: List[Dict[str, Any]] = []
    for k in _klines(base, start, end - 1, _fetch=_fetch):
        t = int(k[0])
        if start <= t < end:
            out.append({"t": t, "o": float(k[1]), "h": float(k[2]),
                        "l": float(k[3]), "c": float(k[4])})
    out.sort(key=lambda x: x["t"])
    return out


def detect_breakout(candle: Dict[str, Any], closes: List[List[float]]) -> Optional[Dict[str, Any]]:
    """اولین کلوزِ بیرون از بازه = جهتِ حرکت؛ تماسِ خط حکم نمی‌دهد، کلوز حکم می‌دهد."""
    if not candle:
        return None
    hi, lo = float(candle["h"]), float(candle["l"])
    for t, px in closes or []:
        if px > hi:
            return {"dir": "up", "t": int(t), "px": float(px)}
        if px < lo:
            return {"dir": "down", "t": int(t), "px": float(px)}
    return None


# ----------------------------------------------------------------- وضعیتِ شب
def load_status(path: Optional[Path] = None) -> Dict[str, Any]:
    """مسیرِ None = STATE_PATHِ زمانِ اجرا (تست مسیرِ موقت می‌گذارد)."""
    p = Path(path) if path else STATE_PATH
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except Exception:  # noqa: BLE001 — فایلِ نبود/خراب = شروعِ تازه
        return {}


def save_status(st: Dict[str, Any], path: Optional[Path] = None) -> None:
    p = Path(path) if path else STATE_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    st["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    p.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def set_symbol(raw: str, path: Optional[Path] = None) -> str:
    """انتخابِ نمادِ روتینِ شبانه از UI — در فایلِ وضعیت می‌ماند تا نخ بخواند."""
    st = load_status(path)
    st["symbol"] = _base_of(raw)
    save_status(st, path)
    return st["symbol"]


def schedule_note(now_ir: Optional[datetime] = None) -> str:
    """«پنجرهٔ بعدی…» برای UI — داخلِ پنجره = فعال؛ بیرون = شمارشِ معکوس."""
    n = now_ir or ir_now()
    open_t = n.replace(hour=CANDLE_HM[0], minute=CANDLE_HM[1], second=0, microsecond=0)
    end_t = open_t + timedelta(minutes=WATCH_MIN)
    if open_t <= n <= end_t:
        return "🕯 پنجرهٔ شبانهٔ فعال است — تا 02:45 ایران زیرِ نظر"
    tgt = open_t if n < open_t else open_t + timedelta(days=1)
    d = tgt - n
    h, m = d.seconds // 3600, d.seconds % 3600 // 60
    return (f"🕯 پنجرهٔ بعدی: {tgt.strftime('%Y-%m-%d')} ساعتِ 00:45 ایران — "
            f"{h} ساعت و {m} دقیقه مانده")


# ----------------------------------------------------------------- چرخهٔ اصلی
def run_cycle(raw: str = "BTC-USDT", *, bot: bool = True,
              now: Optional[datetime] = None,
              _fetch: Fetch = None,
              _identify: Optional[Callable[[str], Tuple[Dict[str, Any], str]]] = None,
              _send: Optional[Callable[..., bool]] = None) -> Tuple[Dict[str, Any], str]:
    """یک شبِ کامل: کندلِ 00:45 → دو خط تا 02:45 → جهتِ شکست → عامل‌ها → ربات.
    تزریق‌ها فقط برای تست‌اند؛ پیش‌فرض = دادهٔ واقعی + عامل‌های واقعی + ربات."""
    base = _base_of(raw)
    ir = now or ir_now()
    day = ir.strftime("%Y-%m-%d")
    st = load_status()
    prev = st if st.get("date") == day else {}

    open_dt = datetime.fromtimestamp(candle_open_ms(ir) / 1000, IRAN)
    if ir < open_dt:
        # قبل از بازشدنِ کندلِ امشب — چیزِ قابلِ اندازه‌گیری نیست؛ ربات هم پیامی نمی‌گیرد
        st = {"date": day, "symbol": base, "status": "pending",
              "note": "پنجرهٔ امشب هنوز باز نشده — کندلِ 00:45 بعد از بازشدنِ ساعتِ 00:45 اندازه گرفته می‌شود",
              "closes": [], "bot": prev.get("bot", {})}
        msg = (f"🕯 <b>روتینِ شبانهٔ 00:45 ایران</b>\n💎 {base}USDT\n"
               f"⏳ پنجرهٔ امشب هنوز باز نشده — بعد از 00:45 ایران اجرا/نظارت می‌شود.")
        save_status(st)
        return st, msg

    candle = fetch_candle(base, ir, _fetch=_fetch)
    if not candle:
        st = {"date": day, "symbol": base, "status": "no-data",
              "note": "کندلِ 00:45 از Binance نیامد — شبکه/نماد را چک کن",
              "bot": prev.get("bot", {}), "closes": prev.get("closes", [])}
        msg = (f"🕯 <b>روتینِ شبانهٔ 00:45 ایران</b>\n💎 {base}USDT\n"
               "✗ کندلِ 00:45 از صرافی نیامد — امشب دادهٔ واقعی نبود؛ چیزی ساختگی نشان نمی‌دهیم.")
        _finish(st, msg, bot, _send)
        return st, msg

    closes = fetch_closes(base, ir, _fetch=_fetch)
    bo = detect_breakout(candle, closes)
    ended = (ir >= ir.replace(hour=CANDLE_HM[0] + 2, minute=CANDLE_HM[1],
                              second=0, microsecond=0))
    status = ("flat" if ended else "monitoring") if not bo else str(bo["dir"])

    st = {"date": day, "symbol": base, "status": status,
          "candle": candle, "high": candle["h"], "low": candle["l"],
          "closes": closes, "breakout": bo or None,
          "bot": prev.get("bot", {})}

    agent_msg = ""
    if bo:
        # در میان گذاشتن با عامل‌ها — ثبت در دفترِ میز + چرخهٔ کاملِ هفت عامل
        dir_fa = "رو به بالا 🚀" if bo["dir"] == "up" else "رو به پایین ⤵️"
        AD.log_event("SCOUT", f"${base}",
                     f"🕯 night-range {bo['dir']} @ {bo['px']:g} — شکستِ خطوطِ کندلِ 00:45 ایران",
                     DESK_LOG)
        try:
            _, agent_msg = (_identify or AD.run_identify)(base)
        except Exception as e:  # noqa: BLE001 — خرابیِ عامل‌ها شب را نمی‌سوزاند
            agent_msg = f"✗ چرخهٔ عامل‌ها خطا داد: {e}"
        st["agent_msg"] = agent_msg
        AD.log_event("LOGGER", f"${base}", f"نتیجهٔ عامل‌ها روی شکستِ شبانه: {agent_msg[:140]}",
                     DESK_LOG)

    msg = build_message(st)
    _finish(st, msg, bot and bool(bo or ended), _send)
    return st, msg


def _finish(st: Dict[str, Any], msg: str, bot: bool,
            _send: Optional[Callable[..., bool]]) -> None:
    """ارسالِ یک‌بارِ شبانه به ربات (فقط همین روتین) + ذخیرهٔ وضعیت."""
    if bot and not (st.get("bot") or {}).get("sent"):
        if not TG.enabled():
            st["bot"] = {"sent": False, "disabled": True}   # بات پیکربندی نیست — بدونِ تلاشِ تکراری
        else:
            try:
                sent = bool((_send or TG.send)(msg, tag="night_range"))
            except Exception as e:  # noqa: BLE001 — ربات هرگز شب را نمی‌شکند
                print(f"⚠️ night_range ربات: {e}", flush=True)
                sent = False
            st["bot"] = {"sent": sent, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    save_status(st)


def build_message(st: Dict[str, Any]) -> str:
    """پیامِ HTML ربات — فقط محتوای همین روتین؛ اعداد از دادهٔ واقعی."""
    b = st.get("candle") or {}
    hi, lo = st.get("high"), st.get("low")
    lines = [f"🕯 <b>روتینِ شبانهٔ 00:45 ایران</b>",
             f"💎 {st.get('symbol', '—')}USDT · کندلِ 5m ساعتِ 00:45"]
    if b:
        lines.append(f"📏 خطِ سقف: <b>{hi:g}</b> · خطِ کف: <b>{lo:g}</b> — تا 02:45 کشیده شد")
    bo = st.get("breakout")
    if bo:
        t = datetime.fromtimestamp(bo["t"] / 1000, IRAN).strftime("%H:%M")
        d = "🚀 شکستِ رو به بالا" if bo["dir"] == "up" else "⤵️ شکستِ رو به پایین"
        lines.append(f"{d} در {t} تهران · کلوزِ <b>{bo['px']:g}</b>")
    elif st.get("status") == "flat":
        lines.append("⚖️ تا 02:45 هیچ کلوزی از بازه بیرون نرفت — بدونِ شکست")
    elif st.get("status") == "monitoring":
        lines.append("⏳ پنجره هنوز باز است — تا 02:45 زیرِ نظر")
    elif st.get("status") == "no-data":
        lines.append("✗ کندل از صرافی نیامد — دادهٔ ساختگی نداریم")
    am = str(st.get("agent_msg") or "").strip()
    if am:
        lines.append(f"🤖 عامل‌ها: {am[:600]}")
    lines.append("🧾 تریدِ عامل‌ها کاغذی است (پول واقعی نیست) — فقط داده و قیمت واقعی‌اند")
    return "\n".join(lines)


# ----------------------------------------------------------------- نخِ شبانه
_thr_lock = threading.Lock()
_thr_started = False


def _maybe_run(now: Optional[datetime] = None, **kw: Any) -> bool:
    """بیدارباشِ روتین — در پنجرهٔ فعال نظارتِ زنده؛ اگر اپ کل شب خواب مانده
    باشد هم بعد از پنجره اجرا می‌شود و کلِ همان شب از کندل‌های واقعیِ صرافی
    بازسازی می‌شود (کندل‌های تاریخی کامل‌اند) — True یعنی اجرا شد.
    تزریق‌ها فقط برای تست‌اند؛ پیش‌فرض = واقعی."""
    ir = now or ir_now()
    day = ir.strftime("%Y-%m-%d")
    st = load_status()
    if st.get("date") == day and st.get("status") in POST_STATUSES \
            and ((st.get("bot") or {}).get("sent") or (st.get("bot") or {}).get("disabled")):
        return False                      # شبِ امروز تمام/ارسال شده — بدونِ تکرار
    if st.get("date") == day and st.get("status") == "pending" and not in_window(ir):
        return False                      # هنوز 00:45 نشده — کاری برای انجام دادن نیست
    run_cycle(st.get("symbol") or "BTC-USDT", bot=True, now=ir, **kw)
    return True


def _loop(interval_s: float = 30.0) -> None:
    while True:
        try:
            _maybe_run()
        except Exception as e:  # noqa: BLE001 — نخ هرگز نمی‌میرد
            print(f"⚠️ night_range thread: {e}", flush=True)
        time.sleep(interval_s)


def ensure_thread(interval_s: float = 30.0) -> bool:
    """بوتِ یک‌بارِ نخِ پس‌زمینه از p13 — True یعنی همین حالا شروع شد."""
    global _thr_started
    with _thr_lock:
        if _thr_started:
            return False
        threading.Thread(target=_loop, args=(interval_s,), daemon=True,
                         name="nq-night-range").start()
        _thr_started = True
        return True


# ----------------------------------------------------------------- رسمِ SVG
def svg_window(st: Dict[str, Any], *, width: int = 720, height: int = 170) -> str:
    """دو خطِ صافِ سقف/کف روی حرکتِ واقعیِ کلوزها — اگر کندل نیامده، پیامِ صادقانه."""
    if not st.get("candle"):
        return ("<div dir='rtl' style='color:#94a3b8;font-size:13px;padding:18px;"
                "border:1px dashed #334155;border-radius:10px'>🕯 پنجرهٔ امشب هنوز باز نشده — "
                "بعد از بسته‌شدنِ کندلِ 00:45 ایران، دو خطِ سقف/کف اینجا کشیده می‌شوند.</div>")
    hi, lo = float(st["high"]), float(st["low"])
    pts: List[List[float]] = [[float(st["candle"]["t"]), float(st["candle"]["c"])]]
    pts += [[float(t), float(px)] for t, px in (st.get("closes") or [])]
    t0 = float(st["candle"]["t"])
    t1 = t0 + WATCH_MIN * 60_000
    ys = [hi, lo] + [p[1] for p in pts]
    pad = max((max(ys) - min(ys)) * 0.08, 1e-9)
    y_min, y_max = min(ys) - pad, max(ys) + pad
    W, H = width - 76, height - 30

    def X(t: float) -> float:
        return 8 + (t - t0) / (t1 - t0) * W

    def Y(p: float) -> float:
        return 15 + (y_max - p) / (y_max - y_min) * H

    pline = " ".join(f"{X(t):.1f},{Y(p):.1f}" for t, p in pts)
    bo = st.get("breakout")
    dot = ""
    if bo:
        col = "#34d399" if bo["dir"] == "up" else "#f87171"
        dot = (f"<circle cx='{X(float(bo['t'])):.1f}' cy='{Y(float(bo['px'])):.1f}' "
               f"r='4' fill='{col}'/>")
    svg = (f"<div dir='ltr' style='max-width:{width}px'><svg viewBox='0 0 {width} {height}' "
           f"width='100%' height='auto' role='img'>"
           f"<rect x='8' y='{Y(hi):.1f}' width='{W:.0f}' height='{max(Y(lo) - Y(hi), 1):.1f}' "
           f"fill='rgba(96,165,250,0.06)'/>"
           f"<line x1='8' x2='{8 + W:.0f}' y1='{Y(hi):.1f}' y2='{Y(hi):.1f}' "
           f"stroke='#34d399' stroke-width='1.4' stroke-dasharray='5 3'/>"
           f"<text x='{8 + W + 6}' y='{Y(hi) + 4:.1f}' fill='#34d399' font-size='11'>high</text>"
           f"<line x1='8' x2='{8 + W:.0f}' y1='{Y(lo):.1f}' y2='{Y(lo):.1f}' "
           f"stroke='#f87171' stroke-width='1.4' stroke-dasharray='5 3'/>"
           f"<text x='{8 + W + 6}' y='{Y(lo) + 4:.1f}' fill='#f87171' font-size='11'>low</text>"
           f"<polyline points='{pline}' fill='none' stroke='#60a5fa' stroke-width='1.6'/>"
           f"{dot}</svg></div>")
    return svg
