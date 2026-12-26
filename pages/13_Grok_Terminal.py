# -*- coding: utf-8 -*-
"""ترمینالِ Northmanquant 🤖 — سیستمِ کاریِ زنده با هفت عامل روی دادهٔ واقعی
==========================================================================
درخواستِ کاربر: «سیستم کاری رو زنده کن وقتی بهش یک ارز میدم برای شناسایی و
کارایی همشون زنده و واقعی باشن» — این صفحه حالا یک میزِ عامل‌های واقعی است:
ارز می‌دهی (مثل SOL یا BTC-USDT) → SCOUT کلِ بازار را با تیکِ واقعیِ ۲۴ساعتهٔ
Binance اسکن می‌کند، FILTER هشت قاعده را با مقادیرِ واقعی می‌سنجد، ANALYST
نمرهٔ 0–100 واقعی از کندل‌های 1h می‌سازد، اگر همهٔ دروازه‌ها رد شد EXECUTOR یک
پوزیشنِ کاغذی (۸٪ بالانس، بذرِ $407.07) با قیمتِ واقعی باز می‌کند، RISK با
قیمتِ زنده حدضرر/تریل را می‌چکاند و LOGGER هر رویداد را در
core/data/nq_desk_log.jsonl می‌نویسد. «زندهٔ خودکار» هم دارد (fragment ۳۰ثانیه‌ای).

⚠️ پول کاغذی است ولی داده/قیمت/سود-زیان همه واقعی‌اند؛ هیچ سفارشِ واقعی ثبت
نمی‌شود و اگر داده از بازار نیاید، صادقانه خطا می‌دهد — عددِ ساختگی نداریم."""
from __future__ import annotations

import time
from datetime import datetime, timezone

import streamlit as st

from core import agent_desk as AD
from core import grok_terminal as GT
from core.help import hint
from core.i18n import setup_i18n

# ضدِ کشِ کهنه: Streamlit Cloud بعد از پوش گاهی ماژولِ قبلی را در حافظه نگه
# می‌دارد (خطای «in _uptime_plus … TypeError» در اسکرین‌شاتِ کاربر — تابعی که
# در نسخهٔ تازه اصلاً وجود ندارد). اگر ماژولِ رندر هم‌نسخهٔ صفحه نباشد، نسخهٔ
# تازهٔ فایل از دیسک ریلود می‌شود تا امضای قدیمیِ build_html(tick) با dict نشکند.
if getattr(GT, "GT_VERSION", "") != "live-2":
    import importlib
    try:
        GT = importlib.reload(GT)
    except Exception:  # noqa: BLE001 — ریلود نشد؟ پنل پیامِ صادقانه می‌دهد
        pass

st.set_page_config(page_title="Northmanquant Terminal",
                   page_icon="🤖", layout="wide")

from app_base import nav_remember  # noqa: E402 — ماندن در همان بخش بعد از رفرش
nav_remember("13_Grok_Terminal")
setup_i18n(page="p13")

st.title("🤖 Northmanquant — میزِ عامل‌های زنده")
hint("یک ارز بده (مثل «SOL» یا «BTC-USDT») و «شناسایی» را بزن: SCOUT بازار را با "
     "دادهٔ واقعی اسکن می‌کند، FILTER هشت قاعده را با مقادیرِ واقعی می‌سنجد "
     "(نقدشوندگی ≥ $10M، نوسان، فاصله از سقف، RSI و…)، ANALYST نمرهٔ 0–100 واقعی "
     "از کندل‌های 1h می‌سازد و اگر همهٔ دروازه‌ها رد شد، EXECUTOR یک پوزیشنِ کاغذی "
     "با قیمتِ واقعی باز می‌کند (۸٪ بالانسِ کاغذی، بذرِ $407.07 از عکسِ تو). RISK "
     "با قیمتِ زنده حدضررِ ۸-٪ را نگه می‌دارد و بعد از +۱۲٪ تریل روشن می‌شود و در "
     "برخورد، معامله بسته و سود/زیانِ تحقق‌یافته به بالانس می‌رود؛ LOGGER همه‌چیز "
     "را با مُهرِ واقعی می‌نویسد. اگر داده نیاید خطای واقعی می‌بینی — هیچ عددی "
     "ساختگی نیست. ⚠️ سفارشِ واقعی صرافی ثبت نمی‌شود (paper روی دادهٔ واقعی).")

# ----------------------------------------------------------------- وضعیتِ نشست
if "nq13_start" not in st.session_state:
    st.session_state.nq13_start = time.time()
if "nq13_msg" not in st.session_state:
    st.session_state.nq13_msg = ""


def _uptime() -> str:
    t = int(time.time() - st.session_state.nq13_start)
    return f"{t // 3600:02d}:{(t % 3600) // 60:02d}:{t % 60:02d}"


def _msg(m: str) -> None:
    st.session_state.nq13_msg = m


# ----------------------------------------------------------------- کنترل‌ها
c_in, c_run, c_scan, c_close, c_auto = st.columns([2, 1.2, 1.4, 1.2, 1.4])
with c_in:
    coin_in = st.text_input("ارز برای شناسایی", value=st.session_state.get("nq13_coin", ""),
                            placeholder="مثلاً SOL یا BTC-USDT یا SOLUSDT",
                            key="nq13_coin_input")
with c_run:
    st.write("")
    if st.button("🎯 شناساییِ این ارز", key="nq13_run", use_container_width=True,
                 type="primary", help="چرخهٔ کاملِ واقعی: اسکن + ۸ قاعده + نمره + ورودِ کاغذی در صورتِ صلاحیت"):
        rep, m = AD.run_identify(coin_in)
        _msg(m)
        st.rerun()
with c_scan:
    st.write("")
    if st.button("🔍 اسکنِ زندهٔ بازار", key="nq13_scan", use_container_width=True,
                 help="کلِ بازارِ USDT با تیکِ واقعیِ ۲۴ساعته — پرتحرک‌ها در LIVE FLOW"):
        _, m = AD.run_scan()
        _msg(m)
        st.rerun()
with c_close:
    st.write("")
    st_ = AD.load_state()
    if st.button("🛑 بستنِ پوزیشن", key="nq13_close", use_container_width=True,
                 disabled=not st_.get("position"),
                 help="بستنِ دستیِ پوزیشنِ کاغذی با قیمتِ واقعیِ همین لحظه"):
        px = AD.live_price(st_["position"]["base"])
        if px is None:
            _msg("✗ قیمتِ زنده نیامد — بستن انجام نشد؛ چیزی ساختگی نمی‌زنیم.")
        else:
            base = st_["position"]["base"]
            st_, m = AD.close_position(st_, px, reason="manual")
            AD.save_state(st_)
            AD.log_event("EXEC", f"${base}", m)
            _msg(m)
        st.rerun()
with c_auto:
    st.write("")
    st.checkbox("زندهٔ خودکار (هر ۳۰ ثانیه)", key="nq13_auto", value=True,
                help="fragment زنده: قیمتِ واقعی، حدضرر/تریل و لاگ هر ۳۰ ثانیه به‌روز می‌شود")

if st.session_state.nq13_msg:
    st.info(st.session_state.nq13_msg)

# ----------------------------------------------------------------- view واقعی
def _build_view(auto: bool = True) -> dict:
    st_ = AD.load_state()
    live_px = None
    pos_view = None
    if st_.get("position"):
        p = st_["position"]
        if auto:
            px = AD.live_price(p["base"])
            if px is not None:
                live_px = px
                st_, ev = AD.tick_position(st_, px)
                for e in ev:
                    AD.log_event("RISK", f"${p['base']}", e)
                AD.save_state(st_)
        size = p["qty"] * p["entry"]
        pnl_pct = ((live_px / p["entry"] - 1.0) * 100.0) if live_px else None
        pos_view = {"base": p["base"], "size": f"${size:,.2f}",
                    "entry": f"{p['entry']:,.6g}", "stop": f"{p['stop']:,.6g}",
                    "trail_on": bool(p["trail_on"]), "pnl_pct": pnl_pct,
                    "px": live_px}
    stt = AD.stats_from(st_)
    logs = AD.read_log(14)
    line_no = len(AD.read_log(500))
    rep = st_.get("last_report") or {}
    coin = rep.get("coin", "")
    sc = rep.get("score") or {}
    seen = int(st_["counters"].get("seen", 0) or 0)
    feet = {
        "SCOUT": f"seen {seen} · scans {st_['counters'].get('scans', 0)}",
        "FILTER": f"killed {st_['counters'].get('killed', 0)} · last {('$' + coin) if coin else '—'}",
        "ANALYST": f"last {('$' + coin + ' ' + str(sc.get('total'))) if coin else '—'}",
        "EXECUTOR": (f"${pos_view['base']} · ${float(pos_view['size'].replace(',', '').replace('$', '')):,.2f}"
                     if pos_view else "flat · awaiting score ≥ 70"),
        "RISK": (f"{'trailing on · stop $' + pos_view['stop'] if pos_view['trail_on'] else 'armed · stop $' + pos_view['stop']}"
                 if pos_view else "no open position"),
        "LOGGER": f"line #{line_no} · real jsonl",
        "YOU": (f"fed ${coin} · desk live" if coin else "give me a coin ↑"),
    }
    return {"balance": st_["balance"], "uptime": _uptime(),
            "src_note": "Binance spot · live ✓" if live_px or seen else "awaiting first fetch",
            "counters": st_["counters"], "stats": stt, "line_no": line_no,
            "flow": st_.get("last_flow") or [], "coin": coin,
            "rules": rep.get("rules") or [], "score": sc,
            "position": pos_view, "feet": feet, "logrows": logs}


@st.fragment(run_every="30s")
def desk_panel() -> None:
    """پنلِ میز — همیشه رندر می‌شود؛ با «زندهٔ خودکار» هر ۳۰ ثانیه قیمتِ واقعی
    می‌گیرد و حدضرر/تریل/لاگ را تیک می‌زند، خاموش = پنلِ ثابت تا رفرشِ دستی."""
    try:
        st.markdown(GT.build_html(_build_view(auto=st.session_state.get("nq13_auto", False))),
                    unsafe_allow_html=True)
    except Exception as e:  # noqa: BLE001 — خطای رندر نباید کنترل‌ها و بقیهٔ بخش را فلج کند
        st.error("پنل رندر نشد — نسخهٔ صفحه و ماژولِ رندر هم‌خوان نیست. یک‌بار رفرش کن؛ "
                 "اگر درست نشد، از «Manage app» → Reboot استفاده کن. "
                 f"جزئیات فنی: `{type(e).__name__}: {e}`")


desk_panel()

with st.expander("🧭 این میز چطور کار می‌کند؟ — نقشهٔ عامل‌ها و قواعد", expanded=False):
    st.markdown("""
| عامل | کارِ واقعی‌اش |
| --- | --- |
| 🧠 YOU | ارز می‌دهی («SOL»، «BTC-USDT»، «SOLUSDT») + دکمهٔ شناسایی |
| 🔍 SCOUT | تیکِ ۲۴ساعتهٔ واقعیِ کلِ اسپاتِ USDT از Binance (عمومی، بدونِ کلید)؛ `seen` = تعدادِ واقعیِ جفت‌های ≥$10M |
| ▽ FILTER | ۸ قاعدهٔ واقعی: کندلِ کافی، نقدشوندگی ≥ $10M، ≥۵۰هزار معاملهٔ ۲۴ساعته، \|نوسان\| ≤ ۱۵٪، فاصله از سقف ≤ ۸٪، حجم/میانگینِ ۳۰روزه ≥ 0.7، RSI(14) در [۲۸، ۸۲]، جدایی از SMA20 ≤ ±۱۰٪ |
| 📊 ANALYST | نمرهٔ 0–100 واقعی: ROCِ ۲۴ساعته، نسبتِ حجمِ سبز/قرمز، سهمِ کندلِ صعودی، شیبِ OBV، صدکِ نقدشوندگی در بازار، پیگیریِ کندل‌های بزرگ (>۱٫۵×ATR) |
| ⚡ EXECUTOR | فقط پاسِ ۸/۸ و نمرهٔ ≥۷۰ → پوزیشنِ کاغذی: ۸٪ بالانس با قیمتِ واقعیِ لحظه‌ای |
| 🛡 RISK | حدضررِ ۸-٪ از ورود؛ قله‌گیریِ زنده؛ بعد از +۱۲٪ تریل روشن (۸٪ زیرِ قله)؛ برخورد = بستن و تحققِ سود/زیان |
| 📤 LOGGER | هر رویداد با UTC واقعی در `core/data/nq_desk_log.jsonl` (الگوی kronos_log) |
""")

st.caption("⚠️ پولِ کاغذی روی دادهٔ واقعی — هیچ سفارشی به صرافی نمی‌رود؛ توصیهٔ مالی نیست. "
           "منبعِ داده: Binance spot عمومی (data-api.binance.vision) بدونِ کلید.")

# ── 🕯 روتینِ شبانهٔ 00:45 ایران ─────────────────────────────────────────────
# درخواستِ کاربر: هر شب ساعتِ 00:45 ایران، کندلِ ۵دقیقه‌ای بسته می‌شود؛ سقف و
# کفِ همان کندل به‌صورت دو خطِ صاف تا دو ساعت بعد (02:45) کشیده می‌شود، جهتِ
# شکست (اولین کلوزِ ۵دقیقه‌ای بیرون از بازه) به هفت عاملِ همین میز سپرده می‌شود
# تا تحلیل و تریدِ کاغذیِ خودشان را انجام دهند و فقط «نتیجهٔ همین روتین» به
# رباتِ تلگرام می‌رود — در core/telegram دروازهٔ tag گذاشته‌ایم و بقیهٔ پیام‌های
# push فعلاً بسته‌اند (بازکردن: TG_OPEN=1).
from core import night_range as NR  # noqa: E402

st.markdown("---")
st.subheader("🕯 روتینِ شبانهٔ 00:45 ایران")
st.caption("هر شب ساعتِ 00:45 به وقتِ ایران، کندلِ ۵دقیقه‌ایِ همان لحظه بسته می‌شود؛ سقف و کفِ همان "
           "یک کندل به‌صورت دو خطِ صاف تا 02:45 کشیده می‌شود و اولین کلوزِ ۵دقیقه‌ایِ بیرون از بازه، "
           "«جهتِ شکست» است. جهت به هفت عاملِ همین میز داده می‌شود تا تحلیل و تریدِ کاغذیِ خودشان را "
           "انجام دهند؛ فقط نتیجهٔ همین روتین به رباتِ تلگرام می‌رود — فعلاً هیچ پیامِ دیگری به ربات "
           "نمی‌رود. ⏾ اگر اپ در پنجرهٔ شب خواب مانده باشد هم مشکلی نیست: با اولین بازدیدِ بعدی (این "
           "صفحه یا داشبورد) کلِ همان شب از کندل‌های واقعیِ صرافی بازسازی و نتیجه یک‌بار به ربات "
           "می‌رود. برای تحویلِ سرِ وقت، اپ را باز بگذار یا با یک pinger رایگان هر ~۱۰ دقیقه بیدارش "
           "نگه دار؛ دکمهٔ اجرای دستی هم همیشه هست.")
try:
    NR.ensure_thread()                       # نخِ شبانه — یک‌بار برای هر پروسه
except Exception:  # noqa: BLE001 — نخ اگر نشد، مسیرِ دستی کار می‌کند
    pass

_nr_st = NR.load_status()
_c1, _c2, _c3 = st.columns([1.4, 1.4, 2.2])
with _c1:
    _sym_in = st.text_input("نمادِ روتینِ شبانه", value=_nr_st.get("symbol", "BTC"),
                            help="مثل BTC یا BTC-USDT — در فایلِ وضعیت می‌ماند تا نخ بخواند",
                            key="nq13_nr_sym")
with _c2:
    st.write("")
    if st.button("💾 ذخیرهٔ نماد", key="nq13_nr_save", use_container_width=True):
        st.success(f"نمادِ روتینِ شبانه ذخیره شد: {NR.set_symbol(_sym_in)}USDT")
with _c3:
    st.write("")
    if st.button("▶ اجرای چرخهٔ همین حالا (دستی)", key="nq13_nr_run", use_container_width=True,
                 help="همان چرخهٔ کامل: کندلِ 00:45 → دو خط تا 02:45 → جهتِ شکست → عامل‌ها → ربات. "
                      "اجرای دستی هم فقط نتیجهٔ همین روتین را می‌فرستد."):
        with st.spinner("چرخهٔ شبانه در جریان است…"):
            try:
                _st_run, _msg_run = NR.run_cycle(_sym_in)
            except Exception as e:  # noqa: BLE001 — خطا صادقانه نمایش داده می‌شود
                _st_run, _msg_run = None, f"✗ خطا: {type(e).__name__}: {e}"
        st.info(_msg_run.replace("\n", "  \n"))

_nr_st = NR.load_status()
st.caption(NR.schedule_note())
try:
    st.markdown(NR.svg_window(_nr_st), unsafe_allow_html=True)
except Exception as e:  # noqa: BLE001 — رسم نباید بقیهٔ بخش را ببُرد
    st.caption(f"رسمِ پنجره در دسترس نیست: {e}")
_bo = _nr_st.get("breakout")
if _bo:
    _dir_fa = "🚀 رو به بالا" if _bo.get("dir") == "up" else "⤵️ رو به پایین"
    st.success(f"جهتِ ثبت‌شدهٔ امشب: {_dir_fa} · کلوزِ {_bo.get('px'):g}")
_am = str(_nr_st.get("agent_msg") or "")
if _am:
    with st.expander("🤖 نتیجهٔ عامل‌ها روی شکستِ شبانه", expanded=False):
        st.write(_am)
_bt = _nr_st.get("bot") or {}
if _bt.get("sent"):
    st.caption("📨 نتیجهٔ امشب به ربات ارسال شد (فقط همین روتین؛ بقیهٔ پیام‌ها پشتِ دروازه‌اند).")
elif _bt.get("disabled"):
    st.caption("🔇 رباتِ تلگرام پیکربندی نشده (TELEGRAM_BOT_TOKEN/TELEGRAM_CHAT_ID) — نتیجه در همین "
               "صفحه و دفترِ LOGGER ثبت می‌شود؛ با ست‌کردنِ آن دو متغیر، ارسالِ خودکار روشن می‌شود.")
