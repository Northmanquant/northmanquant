# -*- coding: utf-8 -*-
"""ترمینالِ Northmanquant 🤖 — بازسازیِ کاملِ داشبوردِ شش‌ایجنته از اسکرین‌شاتِ کاربر
=================================================================================
درخواستِ کاربر: «میخوام یک بخش درست کنی برای همین عکسی که فرستادم، تمام چیزایی
که داخلش می‌بینی تو بخش جدید اضافه کن» — همه‌ی چیزی که در عکس دیده می‌شود اینجا
رندر می‌شود: سرصفحه (گویِ بنفش + بالانسِ $876.67 + 28 trades)، هفت کارتِ ایجنت
(SCOUT/FILTER/ANALYST/EXECUTOR/RISK/LOGGER/YOU)، جریانِ زنده‌ی کوین‌ها،
پایپ‌لاینِ شش‌مرحله‌ای، ۸ قاعده‌ی سختِ فیلتر، نوارهای نمره‌ی تحلیل‌گر با گیج،
پوزیشنِ $GUMBO با trailing stop، آمارِ شب و لاگِ tail -f night.log.
به درخواستِ بعدیِ کاربر («اسمش بشه Northmanquant») برندِ سرصفحه و منو هم
Northmanquant شد.

⚠️ حالتِ paper/display: عددها از خودِ عکس کپی شده‌اند و «تیکِ بعدی» فقط همان
نمایش را جلو می‌برد — هیچ اتصالِ زنده یا معامله‌ی واقعی در کار نیست."""
from __future__ import annotations

import streamlit as st

from core import grok_terminal as GT
from core.help import hint
from core.i18n import setup_i18n

st.set_page_config(page_title="Northmanquant Terminal",
                   page_icon="🤖", layout="wide")

from app_base import nav_remember  # noqa: E402 — ماندن در همان بخش بعد از رفرش
nav_remember("13_Grok_Terminal")
setup_i18n(page="p13")

st.title("🤖 Northmanquant — ترمینالِ بازسازی‌شده‌ی عکسِ تو")
hint("هر چیزی که در اسکرین‌شات دیده می‌شد، عیناً در پنلِ زیر است: شعارِ «یک پرامپت · شش ایجنت · "
     "تحویلِ سختِ کار · هیچ کوینی با دست انتخاب نمی‌شود»، بالانسِ $876.67 (شروعِ $407.07)، "
     "28 معامله با 12 برد و 8 باخت، هفت کارتِ ایجنت، جریانِ زنده‌ی $KIKIKI/$MODEE/$GUMBO/$PEEL، "
     "پایپ‌لاینِ شش‌مرحله‌ای، ۸ قاعده‌ی سختِ فیلتر، نمره‌ی 0–100 تحلیل‌گر، پوزیشنِ $GUMBO با "
     "trailing stop، آمارِ شب و لاگِ tail -f night.log. دکمه‌ی «تیکِ بعدی» فقط نمایش را جلو "
     "می‌برد (عددها از خودِ عکس‌اند). ⚠️ حالتِ paper — نه اتصالِ زنده‌ای هست و نه معامله‌ی واقعی؛ "
     "و هشدارِ خودِ عکس سر جایش است: «یک نتیجه ≠ الگوی همیشگی · مم‌کوین ریسکِ بالایِ شدید دارد · "
     "میتوانی همه‌چیز را از دست بدهی · توصیه‌ی مالی نیست».")

# ----------------------------------------------------------------- کنترلِ تیکِ نمایشی
if "nq13_tick" not in st.session_state:
    st.session_state.nq13_tick = 0
c1, c2 = st.columns([1, 3])
with c1:
    if st.button("⟳ تیکِ بعدی (paper)", key="nq13_tick_btn",
                 help="یک گامِ نمایشی: تایمر، شمارنده‌ها و لاگِ شب جلو می‌روند — داده‌ی عکس، بدونِ اتصال"):
        st.session_state.nq13_tick += 1
with c2:
    st.caption(f"tik: {st.session_state.nq13_tick} · همه‌ی عدد‌های پایه از اسکرین‌شاتِ تو کپی شده‌اند · "
               "dir داخلِ پنل لترال است تا عینِ عکس رندر شود")

st.markdown(GT.build_html(st.session_state.nq13_tick), unsafe_allow_html=True)

with st.expander("🧭 چیزهایی که از عکس به این بخش آمده — نقشه‌ی کامل", expanded=False):
    st.markdown("""
| از عکس | در این بخش |
| --- | --- |
| گویِ بنفشِ در حالِ ضبط + running · 03:09:26 | سرصفحه — با هر «تیکِ بعدی» ۲۰ ثانیه جلو می‌رود |
| بالانسِ $876.67 · شروعِ $407.07 · 28 trades · 12 W · 8 L | گوشه‌ی راستِ سرصفحه |
| بجِ قرمزِ RISK · شعارِ یک‌پرامپت/شش‌ایجنت | زیرِ تیتر |
| ۷ کارت: SCOUT · FILTER · ANALYST · EXECUTOR · RISK · LOGGER · YOU | ستونِ چپ، با همان بج‌ها و متنِ پانوشت‌ها |
| LIVE FLOW با $KIKIKI · $MODEE · $GUMBO · $PEEL + IDLE $D0OMX | کارتِ «جریانِ زنده» |
| پایپ‌لاین: 658 seen → 658 killed → 82 scored → 22 trades → 22 stops → #738 | نوارِ شش‌مرحله‌ای با فلش‌ها و تگِ REMOVE/PAUSE |
| FILTER · 8 HARD RULES + checking $Z0RBI · rule 2/8 | چک‌لیستِ ۸ قاعده با ✓/●/▢ و وزنه‌ها |
| ANALYST · SCORE 0–100 با شش نوار + گیجِ scoring… | نوارها + گیجِ گرد |
| EXECUTOR · RISK · POSITION — $GUMBO · TRAILING · +$89.0% | نمودارِ SVGِ trailing stop + کارتِ پوزیشن |
| STATS FROM THE NIGHT (paper runs first) + هشدارِ ریسک | هفت ردیفِ نوار + متنِ هشدار |
| tail -f night.log · line #790 + ۱۱ خطِ EXEC/RISK/SCOUT/… | بخشِ لاگِ شب |
""")

st.caption("⚠️ این بخش فقط بازسازیِ ظاهر و مفهومِ عکس است (paper/illustrative) — توصیه‌ی مالی نیست "
           "و به هیچ صرافی یا بلاکچینی وصل نیست.")
