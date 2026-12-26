# -*- coding: utf-8 -*-
"""core/grok_terminal.py — ترمینالِ Northmanquant 🤖 — بازسازیِ کاملِ داشبوردِ شش‌ایجنته
=================================================================================
درخواستِ کاربر: «میخوام یک بخش درست کنی برای همین عکسی که فرستادم، تمام چیزایی
که داخلش می‌بینی تو بخش جدید اضافه کن» — عکس، داشبوردی بود که سرصفحه‌اش «Grok
Bot Terminal» نوشته بود؛ بعداً به درخواستِ کاربر («اسمش بشه Northmanquant»)
برندِ آن به «Northmanquant Terminal» تغییر کرد. مفهومِ عکس:

همه‌ی عددها و برچسب‌ها از خودِ اسکرین‌شات کپی شده‌اند (حالتِ paper — نمایشی).
هیچ اتصالِ زنده‌ای به بلاکچین/صرافی ندارد و معامله‌ی واقعی انجام نمی‌دهد؛
دکمه‌ی «تیکِ بعدی» در صفحه فقط همان عددِ اسکرین‌شات را جلو می‌برد.

مؤلفه‌های عکس (همه باید در HTML باشند):
  سرصفحه   → گویِ بنفش، «Grok Bot Terminal»، بجِ sol-desk v2، running · 03:09:26،
             شعارِ یک‌پرامپت، بجِ قرمزِ RISK، بالانسِ $876.67 (شروعِ $407.07)،
             28 trades · 12 W · 8 L، نوارِ بالا: grok-bot — sol-desk — …
  ایجنت‌ها  → SCOUT / FILTER / ANALYST / EXECUTOR / RISK / LOGGER / YOU (هفت کارت)
  جریانِ زنده → $KIKIKI · $MODEE · $GUMBO · $PEEL + جعبه‌ی IDLE $D0OMX
  پایپ‌لاین  → SCOUT 658 seen → FILTER 658 killed → ANALYST 82 scored →
             EXECUTOR 22 trades → RISK 22 stops → LOGGER #738
  فیلتر    → 8 قاعده‌ی سخت با تیک/نقطه/جعبه و وزنه‌ها (+20 … +18)
  تحلیل‌گر → شش نوارِ نمره + گیجِ گردِ «scoring…»
  پوزیشن   → نمودارِ trailing stop + کارتِ $GUMBO (size/stop/trail/+$89.0%)
  آمارِ شب  → جفت‌های اسکن‌شده، کشتارِ ۸۱٪، برد/باخت، بدترین/بهترین + هشدارِ ریسک
  لاگِ شب   → ۱۱ خطِ tail -f night.log با مُهرِ EXEC/RISK/SCOUT/FILTER/ANALYST
"""
from __future__ import annotations

import html as _html
from typing import Dict, List

# ---------------------------------------------------------------- داده‌ی اسکرین‌شات
SNAPSHOT: Dict[str, object] = {
    "title": "Northmanquant Terminal",
    "badge": "sol-desk v2",
    "uptime": "03:09:26",
    "slogan": "one prompt · six agents · hard handoffs · no coin picked by hand",
    "risk_badge": "RISK · LOSERS $PIPPIP",
    "balance": "$876.67",
    "balance_note": "balance · started at $407.07 · on night",
    "trades_line": "28 trades · 12 W · 8 L",
    "topbar_left": "northmanquant — sol-desk — six agents — hard handoffs",
    "topbar_right": "$BCoriki.1x · paper ✓ · live",
    "flow_note": "2.1 pairs/min · 00:20",
    "flow_pairs": [("KIKIKI", "2m old · $1.2m"), ("MODEE", "10m old · $1.5m"),
                   ("GUMBO", "1h old · $3.4m"), ("PEEL", "5m old · $4.6m")],
    "idle_pair": ("D0OMX", "IDLE"),
    "checking": "checking $Z0RBI · rule 2/8",
    "gauge": ("10", "scoring…"),
    "pos_coin": "$GUMBO", "pos_badge": "TRAILING", "pos_size": "$82.02 (8%)",
    "pos_stop": "-8%", "pos_trail": "trail on · lock under peak", "pos_pnl": "+$89.0%",
    "pos_entry": "entry", "pos_trail_tag": "+150 trail", "pos_price": "$82.02",
    "stats_note": "paper runs first",
    "line_no": 738, "log_line_no": 790,
}

AGENTS: List[Dict[str, str]] = [
    {"name": "SCOUT", "ico": "🔍", "tone": "teal", "badge": "SCAN",
     "head": "finds fresh Solana pairs",
     "desc": "pairs 20m–48h old · mcap $250k–$15M · DexScanner",
     "foot": "seen 658 · new $UMPP"},
    {"name": "FILTER", "ico": "▽", "tone": "red", "badge": "SCREEN",
     "head": "kills what fails the rules",
     "desc": "8 hard rules · one fail = killed",
     "foot": "killed 658 · said no to ~93%"},
    {"name": "ANALYST", "ico": "📊", "tone": "blue", "badge": "SCORING",
     "head": "scores what's left 0–100",
     "desc": "only 70+ gets through",
     "foot": "last $PIPLOF 83 →"},
    {"name": "EXECUTOR", "ico": "⚡", "tone": "green", "badge": "LIVE",
     "head": "places the trades",
     "desc": "max 8% of balance per trade",
     "foot": "$GUMBO · $82.02 (8%)"},
    {"name": "RISK", "ico": "🛡", "tone": "amber", "badge": "GUARD",
     "head": "guards every entry",
     "desc": "stop −8% set before entry · trail after +12%",
     "foot": "trailing on · $GUMBO"},
    {"name": "LOGGER", "ico": "▤", "tone": "gray", "badge": "WRITE",
     "head": "writes everything down",
     "desc": "every kill and every trade",
     "foot": "line #738 · loss logged"},
    {"name": "YOU", "ico": "🧠", "tone": "purple", "badge": "SLEEP",
     "head": "phone on charge · went to sleep",
     "desc": "one prompt at night — the desk runs itself",
     "foot": "asleep · phone charging 98%"},
]

RULES: List[Dict[str, str]] = [
    {"state": "ok", "text": "mint / freeze revoked", "note": "revoked", "w": "+20"},
    {"state": "ok", "text": "LP burned or locked", "note": "burned", "w": "+18"},
    {"state": "warn", "text": "liquidity ≥ $40k", "note": "$135k", "w": "+18"},
    {"state": "todo", "text": "dev to holders ≤ 20%", "note": "", "w": "+18"},
    {"state": "todo", "text": "top 10 holders ≤ 30%", "note": "", "w": "+18"},
    {"state": "todo", "text": "avg 5m vol / mcap past", "note": "", "w": "+18"},
    {"state": "todo", "text": "bundled wallets < 5%", "note": "", "w": "+18"},
    {"state": "todo", "text": "pump > 75%", "note": "", "w": "+18"},
]

SCORES: List[Dict[str, object]] = [
    {"k": "momentum", "v": 68}, {"k": "unique buyers", "v": 58},
    {"k": "body/sell ratio", "v": 6}, {"k": "holder growth", "v": 8},
    {"k": "liquidity / mcap", "v": 6}, {"k": "smart wallets", "v": 4},
]

STATS: List[Dict[str, object]] = [
    {"k": "pairs scanned", "v": "665", "bar": .92, "tone": "teal"},
    {"k": "killed: 81%", "v": "606", "bar": .81, "tone": "pink"},
    {"k": "scored by analyst", "v": "50", "bar": .38, "tone": "purple"},
    {"k": "trades taken", "v": "20", "bar": .28, "tone": "teal"},
    {"k": "wins / losses", "v": "12 W / 8 L", "bar": .60, "tone": "green"},
    {"k": "worst loss", "v": "-$4.77", "bar": .08, "tone": "red"},
    {"k": "best trade", "v": "+$118.03", "bar": .88, "tone": "green"},
]

LOG: List[Dict[str, str]] = [
    {"t": "02:14:35", "lvl": "EXEC", "coin": "$ZIZI", "msg": "8/8 rules ok · analyst 67"},
    {"t": "02:20:11", "lvl": "EXEC", "coin": "$PIPLOF", "msg": "+4.1% trail locked"},
    {"t": "02:23:06", "lvl": "EXEC", "coin": "$SCK0ME", "msg": "+$2.46 · stopped +4.2m"},
    {"t": "02:30:11", "lvl": "EXEC", "coin": "$GUMBO", "msg": "+$2.17 · 0% size"},
    {"t": "02:31:35", "lvl": "RISK", "coin": "$PEEL", "msg": "8/8 rules ok"},
    {"t": "02:37:16", "lvl": "SCOUT", "coin": "$YAYA", "msg": "pair 20m · 0% size"},
    {"t": "02:41:32", "lvl": "EXEC", "coin": "$GUMBO", "msg": "entry $2.46 · mcap $2.5m"},
    {"t": "02:45:00", "lvl": "EXEC", "coin": "$YAYA", "msg": "wait momentum"},
    {"t": "02:55:27", "lvl": "RISK", "coin": "$PIPLOF", "msg": "8/8 rules ok · analyst 67"},
    {"t": "02:55:37", "lvl": "EXEC", "coin": "$SCK0ME", "msg": "+$15.26 · 0% size"},
    {"t": "02:58:54", "lvl": "RISK", "coin": "$PIPPA", "msg": "trail 11% → $PIPPIP"},
]

# خط‌های ساختگیِ دکمه‌ی «تیکِ بعدی» — همان سبکِ لاگِ عکس
NEXT_LOG: List[Dict[str, str]] = [
    {"t": "03:00:15", "lvl": "FILTER", "coin": "$KIKIKI", "msg": "rule 6: top-10 ≤ 30% — killed"},
    {"t": "03:01:40", "lvl": "ANALYST", "coin": "$Z0RBI", "msg": "score 72 → executor"},
    {"t": "03:02:22", "lvl": "EXEC", "coin": "$PEEL", "msg": "8/8 rules ok · analyst 74"},
    {"t": "03:03:05", "lvl": "RISK", "coin": "$GUMBO", "msg": "trail 12% locked"},
    {"t": "03:04:44", "lvl": "SCOUT", "coin": "$D0OMX", "msg": "pair 21m · mcap $2.1m"},
]

_TONE = {"teal": "#2dd4bf", "red": "#f87171", "blue": "#60a5fa", "green": "#34d399",
         "amber": "#fbbf24", "gray": "#94a3b8", "purple": "#a78bfa", "pink": "#f472b6"}
_LVL = {"EXEC": "green", "RISK": "amber", "SCOUT": "blue", "FILTER": "red",
        "ANALYST": "purple", "LOGGER": "gray"}

_CSS = """
.gk-wrap{direction:ltr;text-align:left;font-family:ui-monospace,'JetBrains Mono',Menlo,Consolas,monospace;
 color:#dbe4ff;background:#06070d;border-radius:18px;border:1px solid #1c2342;
 padding:14px;max-width:1180px;margin:0 auto;box-shadow:0 0 60px rgba(124,58,237,.12) inset;}
.gk-top{display:flex;justify-content:space-between;gap:8px;font-size:.62rem;color:#5c6799;
 letter-spacing:.4px;margin-bottom:10px;flex-wrap:wrap;}
.gk-head{display:flex;gap:14px;align-items:center;background:#0d1226;border:1px solid #232b52;
 border-radius:14px;padding:14px 16px;flex-wrap:wrap;margin-bottom:12px;}
.gk-orb{width:52px;height:52px;border-radius:50%;flex:0 0 auto;display:flex;align-items:center;justify-content:center;
 background:radial-gradient(circle at 35% 30%,#c4b5fd,#7c3aed 55%,#3b1d8f);
 box-shadow:0 0 22px rgba(139,92,246,.75),0 0 60px rgba(139,92,246,.35);color:#fff;font-size:1.05rem;font-weight:700;}
.gk-title{font-family:'Segoe UI',Vazirmatn,sans-serif;font-size:1.5rem;font-weight:800;color:#fff;}
.gk-pill{display:inline-block;font-size:.6rem;letter-spacing:.6px;border-radius:999px;padding:2px 8px;margin-left:8px;
 vertical-align:middle;border:1px solid #2b3a6e;color:#34d399;background:rgba(52,211,153,.08);}
.gk-sub{font-size:.66rem;color:#7c88b8;margin-top:3px;}
.gk-badge{font-size:.58rem;letter-spacing:.5px;border-radius:6px;padding:3px 7px;
 border:1px solid #7f1d1d;color:#fca5a5;background:rgba(248,113,113,.1);}
.gk-right{margin-left:auto;text-align:right;}
.gk-bal{font-size:1.7rem;font-weight:800;color:#fff;font-family:'Segoe UI',Vazirmatn,sans-serif;}
.gk-note{font-size:.6rem;color:#7c88b8;}
.gk-grid{display:grid;grid-template-columns:270px minmax(0,1fr) minmax(0,1fr);gap:12px;align-items:start;}
@media (max-width:980px){.gk-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr);}.gk-col-agents{grid-row:2;}}
@media (max-width:660px){.gk-grid{grid-template-columns:minmax(0,1fr);}.gk-col-agents{grid-row:auto;}}
.gk-card{background:#0f152c;border:1px solid #212950;border-radius:12px;padding:10px 12px;margin-bottom:9px;}
.gk-ah{display:flex;align-items:center;gap:8px;}
.gk-ico{width:30px;height:30px;border-radius:9px;display:flex;align-items:center;justify-content:center;font-size:.9rem;}
.gk-an{font-weight:800;font-size:.8rem;letter-spacing:.5px;}
.gk-ab{margin-left:auto;font-size:.53rem;letter-spacing:.6px;border-radius:999px;padding:2px 7px;}
.gk-ad{font-size:.66rem;color:#8b97c4;margin:6px 0 0 38px;line-height:1.45;}
.gk-af{font-size:.63rem;margin:5px 0 0 38px;font-weight:700;}
.gk-sec{background:#0f152c;border:1px solid #212950;border-radius:12px;padding:10px 12px;margin-bottom:11px;}
.gk-sh{display:flex;align-items:center;gap:8px;font-size:.66rem;font-weight:800;letter-spacing:.6px;
 color:#aeb9e8;margin-bottom:8px;flex-wrap:wrap;}
.gk-sb{margin-left:auto;font-size:.55rem;letter-spacing:.5px;color:#7c88b8;border:1px solid #232b52;
 border-radius:999px;padding:2px 8px;}
.gk-flow{display:flex;gap:8px;flex-wrap:wrap;}
.gk-pair{flex:1 1 100px;background:#0c1124;border:1px solid #262f5c;border-radius:10px;padding:8px 10px;}
.gk-pt{font-weight:800;font-size:.78rem;color:#fff;}
.gk-pm{font-size:.58rem;color:#7c88b8;margin-top:3px;}
.gk-idle{border-style:dashed;color:#5c6799;}
.gk-pipe{display:flex;align-items:stretch;gap:4px;flex-wrap:wrap;}
.gk-node{flex:1 1 88px;text-align:center;position:relative;padding-top:2px;}
.gk-circ{width:46px;height:46px;margin:0 auto;border-radius:50%;display:flex;align-items:center;justify-content:center;
 font-size:1rem;border:2px solid #262f5c;background:#0c1124;}
.gk-tag{position:absolute;top:-4px;right:2px;font-size:.5rem;letter-spacing:.4px;border-radius:5px;padding:1px 5px;}
.gk-nl{font-size:.56rem;font-weight:800;letter-spacing:.5px;margin-top:6px;}
.gk-nc{font-size:.6rem;color:#7c88b8;margin-top:2px;}
.gk-arrow{align-self:center;color:#39437a;font-size:.8rem;flex:0 0 auto;}
.gk-rule{display:flex;align-items:center;gap:8px;font-size:.66rem;padding:4px 0;border-bottom:1px dashed #1c2342;}
.gk-rule:last-of-type{border-bottom:none;}
.gk-mark{width:16px;text-align:center;font-weight:800;flex:0 0 auto;}
.gk-rw{margin-left:auto;color:#5c6799;font-size:.6rem;}
.gk-check{background:#0c1124;border:1px solid #262f5c;border-radius:10px;padding:8px 10px;
 font-size:.62rem;color:#7c88b8;text-align:center;}
.gk-bar{height:8px;border-radius:999px;background:#1a2144;margin-top:4px;position:relative;overflow:hidden;}
.gk-bar>i{position:absolute;inset:0 auto 0 0;border-radius:999px;display:block;}
.gk-brow{margin-bottom:7px;}
.gk-bk{display:flex;justify-content:space-between;font-size:.63rem;color:#aeb9e8;}
.gk-bv{color:#fff;font-weight:700;}
.gk-gauge{width:104px;height:104px;border-radius:50%;border:10px solid #232b52;display:flex;flex-direction:column;
 align-items:center;justify-content:center;margin:0 auto;background:conic-gradient(#7c3aed 10%,#1a2144 10% 100%);}
.gk-gin{width:80px;height:80px;border-radius:50%;background:#0f152c;display:flex;flex-direction:column;
 align-items:center;justify-content:center;}
.gk-gv{font-size:1.25rem;font-weight:800;color:#fff;}
.gk-gc{font-size:.55rem;color:#7c88b8;letter-spacing:.5px;}
.gk-flex{display:flex;gap:10px;align-items:center;flex-wrap:wrap;}
.gk-chart{flex:1 1 220px;min-width:200px;}
.gk-poscard{flex:1 1 190px;background:#0c1124;border:1px solid #262f5c;border-radius:10px;padding:10px 12px;}
.gk-posrow{display:flex;justify-content:space-between;font-size:.63rem;color:#8b97c4;padding:2.5px 0;}
.gk-posrow b{color:#fff;}
.gk-stat{display:flex;align-items:center;gap:10px;margin-bottom:7px;}
.gk-sk{flex:0 0 128px;font-size:.62rem;color:#aeb9e8;}
.gk-sv{flex:0 0 74px;text-align:right;font-size:.64rem;font-weight:700;color:#fff;}
.gk-sbar{flex:1;height:8px;border-radius:999px;background:#1a2144;position:relative;overflow:hidden;}
.gk-sbar>i{position:absolute;inset:0 auto 0 0;border-radius:999px;display:block;}
.gk-warn{font-size:.58rem;color:#f87171;border-top:1px dashed #3b1d3d;margin-top:8px;padding-top:7px;line-height:1.5;}
.gk-log{font-size:.6rem;line-height:1.75;}
.gk-log .t{color:#5c6799;}
.gk-lv{font-size:.52rem;font-weight:800;border-radius:4px;padding:1px 5px;margin:0 5px;letter-spacing:.4px;}
.gk-coin{color:#fff;font-weight:800;}
.gk-foot{font-size:.56rem;color:#5c6799;text-align:center;margin-top:10px;letter-spacing:.3px;}
"""


def _esc(s: str) -> str:
    return _html.escape(str(s), quote=False)


def _tone(name: str) -> str:
    return _TONE.get(name, "#94a3b8")


def _agent_card(a: Dict[str, str]) -> str:
    t = _tone(a["tone"])
    return (f"<div class='gk-card'><div class='gk-ah'>"
            f"<div class='gk-ico' style='background:{t}1a;color:{t};border:1px solid {t}55'>{a['ico']}</div>"
            f"<div class='gk-an' style='color:{t}'>{_esc(a['name'])}</div>"
            f"<div class='gk-ab' style='color:{t};border:1px solid {t}55;background:{t}14'>{_esc(a['badge'])}</div></div>"
            f"<div class='gk-ad'>{_esc(a['head'])} — {_esc(a['desc'])}</div>"
            f"<div class='gk-af' style='color:{t}'>{_esc(a['foot'])}</div></div>")


def _rule_row(r: Dict[str, str]) -> str:
    mark = {"ok": ("<span class='gk-mark' style='color:#34d399'>✓</span>", "#34d39933"),
            "warn": ("<span class='gk-mark' style='color:#fbbf24'>●</span>", "#fbbf2422"),
            "todo": ("<span class='gk-mark' style='color:#39437a'>▢</span>", "transparent")}[r["state"]]
    note = f" · {_esc(r['note'])}" if r["note"] else ""
    return (f"<div class='gk-rule'>{mark[0]}<span>{_esc(r['text'])}"
            f"<span style='color:#5c6799'>{note}</span></span>"
            f"<span class='gk-rw'>{_esc(r['w'])}</span></div>")


def _score_bars() -> str:
    rows = []
    for s in SCORES:
        v = int(s["v"])
        pct = max(6, min(100, v))
        rows.append(f"<div class='gk-brow'><div class='gk-bk'><span>{_esc(s['k'])}</span>"
                    f"<span class='gk-bv'>{v}</span></div>"
                    f"<div class='gk-bar'><i style='width:{pct}%;background:{_tone('purple') if v>=50 else _tone('teal') if v>=10 else _tone('gray')}'></i></div></div>")
    return "".join(rows)


def _position_svg() -> str:
    return ("""<svg viewBox='0 0 300 110' width='100%' height='110' xmlns='http://www.w3.org/2000/svg'>"""
            """<defs><linearGradient id='gkf' x1='0' y1='0' x2='0' y2='1'>"""
            """<stop offset='0' stop-color='#2dd4bf' stop-opacity='.35'/>"""
            """<stop offset='1' stop-color='#2dd4bf' stop-opacity='0'/></linearGradient></defs>"""
            """<path d='M6,92 L52,86 L96,70 L140,60 L184,44 L228,30 L272,16 L294,10 L294,105 L6,105 Z' fill='url(#gkf)'/>"""
            """<path d='M6,92 L52,86 L96,70 L140,60 L184,44 L228,30 L272,16 L294,10' fill='none' stroke='#34d399' stroke-width='2.2'/>"""
            """<path d='M6,96 L52,92 L96,79 L140,71 L184,57 L228,45 L272,33' fill='none' stroke='#2dd4bf' stroke-width='1.4' stroke-dasharray='5 4'/>"""
            """<line x1='6' y1='88' x2='60' y2='88' stroke='#5c6799' stroke-width='1' stroke-dasharray='3 3'/>"""
            """<text x='8' y='84' fill='#7c88b8' font-size='8'>entry</text>"""
            """<text x='196' y='40' fill='#2dd4bf' font-size='8'>+150 trail</text>"""
            """<text x='252' y='104' fill='#34d399' font-size='9' font-weight='700'>$82.02</text></svg>""")


def _log_lines(tick: int) -> str:
    lines = list(LOG) + NEXT_LOG[:tick]
    rows = []
    for ln in lines:
        c = _tone(_LVL[ln["lvl"]])
        rows.append(f"<div><span class='t'>{ln['t']}</span>"
                    f"<span class='gk-lv' style='color:{c};background:{c}1a'>{ln['lvl']}</span>"
                    f"<span class='gk-coin'>{_esc(ln['coin'])}</span> {_esc(ln['msg'])}</div>")
    return "".join(rows)


def _stats_rows() -> str:
    rows = []
    for s in STATS:
        rows.append(f"<div class='gk-stat'><div class='gk-sk'>{_esc(s['k'])}</div>"
                    f"<div class='gk-sbar'><i style='width:{int(float(s['bar'])*100)}%;background:{_tone(s['tone'])}'></i></div>"
                    f"<div class='gk-sv'>{_esc(s['v'])}</div></div>")
    return "".join(rows)


def _uptime_plus(base: str, tick: int) -> str:
    h, m, s = (int(x) for x in base.split(":"))
    total = h * 3600 + m * 60 + s + tick * 20
    return f"{total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}"


def _pipe_node(ico: str, nm: str, cnt: str, tone: str, tag) -> str:
    t = _tone(tone)
    tag_html = ""
    if tag:
        c = _tone(tag[1])
        tag_html = (f"<div class='gk-tag' style='color:{c};border:1px solid {c}66;"
                    f"background:{c}14'>{tag[0]}</div>")
    return (f"<div class='gk-node'>{tag_html}"
            f"<div class='gk-circ' style='color:{t};border-color:{t}66'>{ico}</div>"
            f"<div class='gk-nl' style='color:{t}'>{nm}</div>"
            f"<div class='gk-nc'>{cnt}</div></div>")


def build_html(tick: int = 0) -> str:
    """کلِ داشبوردِ عکس به‌صورتِ HTML/CSS مستقل — tick فقط چند عدد را جلو می‌برد."""
    sn = SNAPSHOT
    up = _uptime_plus(sn["uptime"], tick)
    seen = 658 + tick * 2
    killed = 658 + tick * 2
    scored = 82 + tick // 2
    trades = 22 + tick // 3
    line_no = sn["line_no"] + tick
    log_no = sn["log_line_no"] + tick
    pairs = "".join(
        f"<div class='gk-pair'><div class='gk-pt'>${p}</div><div class='gk-pm'>{_esc(m)}</div></div>"
        for p, m in sn["flow_pairs"])
    idle = sn["idle_pair"]
    idle_html = (f"<div class='gk-pair gk-idle'><div class='gk-pt' style='color:#5c6799'>${idle[0]}</div>"
                 f"<div class='gk-pm'>{idle[1]}</div></div>")
    pipe = [
        ("🔍", "SCOUT", f"{seen} seen", "teal", None),
        ("▽", "FILTER", f"{killed} killed", "red", ("REMOVE", "red")),
        ("📊", "ANALYST", f"{scored} scored", "blue", None),
        ("⚡", "EXECUTOR", f"{trades} trades", "green", ("PAUSE", "amber")),
        ("🛡", "RISK", f"{trades} stops", "amber", None),
        ("▤", "LOGGER", f"#{line_no}", "gray", None),
    ]
    pipe_html = "".join(_pipe_node(ico, nm, cnt, tn, tg)
                        + ("<div class='gk-arrow'>→</div>" if i < len(pipe) - 1 else "")
                        for i, (ico, nm, cnt, tn, tg) in enumerate(pipe))
    agents_html = "".join(_agent_card(a) for a in AGENTS)
    rules_html = "".join(_rule_row(r) for r in RULES)
    stats_html = _stats_rows()
    log_html = _log_lines(tick)
    gv, gc = sn["gauge"]
    return ("<style>" + _CSS + "</style>" +
            f"""<div class='gk-wrap'>
<div class='gk-top'><span>{_esc(sn['topbar_left'])}</span><span>{_esc(sn['topbar_right'])}</span></div>
<div class='gk-head'><div class='gk-orb'>❚❚</div>
<div><span class='gk-title'>Northmanquant <span style='color:#8b9bd8'>Terminal</span></span>
<span class='gk-pill'>{_esc(sn['badge'])}</span>
<div class='gk-sub'>● running · {_esc(up)} &nbsp; <span class='gk-badge'>{_esc(sn['risk_badge'])}</span></div>
<div class='gk-sub'>{_esc(sn['slogan'])}</div></div>
<div class='gk-right'><div class='gk-bal'>{_esc(sn['balance'])}</div>
<div class='gk-note'>{_esc(sn['balance_note'])}</div>
<div class='gk-note' style='margin-top:4px'>{_esc(sn['trades_line'])}</div></div></div>
<div class='gk-grid'>
<div class='gk-col-agents'>{agents_html}</div>
<div>
<div class='gk-sec'><div class='gk-sh'>LIVE FLOW · HARD HANDOFFS · ONE JOB EACH
<span class='gk-sb'>{_esc(sn['flow_note'])}</span></div>
<div class='gk-flow'>{pairs}{idle_html}</div></div>
<div class='gk-sec'><div class='gk-sh'>PIPELINE · SIX AGENTS</div><div class='gk-pipe'>{pipe_html}</div></div>
<div class='gk-sec'><div class='gk-sh'>FILTER · 8 HARD RULES<span class='gk-sb'>SCREEN</span></div>
{rules_html}<div class='gk-check' style='margin-top:8px'>{_esc(sn['checking'])}</div></div>
<div class='gk-sec'><div class='gk-sh'>ANALYST · SCORE 0–100<span class='gk-sb'>SIGNAL</span></div>
<div class='gk-flex'><div style='flex:1 1 200px'>{_score_bars()}</div>
<div style='flex:0 0 120px'><div class='gk-gauge'><div class='gk-gin'>
<div class='gk-gv'>{_esc(gv)}</div><div class='gk-gc'>{_esc(gc)}</div></div></div></div></div></div>
</div>
<div>
<div class='gk-sec'><div class='gk-sh'>EXECUTOR · RISK · POSITION<span class='gk-sb'>trade detail — illustrative</span></div>
<div class='gk-flex'><div class='gk-chart'>{_position_svg()}</div>
<div class='gk-poscard'><div style='font-weight:800;color:#fff;font-size:.85rem'>{_esc(sn['pos_coin'])}
<span class='gk-pill' style='margin-left:6px'>{_esc(sn['pos_badge'])}</span></div>
<div class='gk-posrow'><span>size</span><b>{_esc(sn['pos_size'])}</b></div>
<div class='gk-posrow'><span>stop</span><b style='color:#f87171'>{_esc(sn['pos_stop'])}</b></div>
<div class='gk-posrow'><span>trail</span><b>{_esc(sn['pos_trail'])}</b></div>
<div class='gk-posrow'><span>pnl</span><b style='color:#34d399'>{_esc(sn['pos_pnl'])}</b></div></div></div></div>
<div class='gk-sec'><div class='gk-sh'>STATS FROM THE NIGHT<span class='gk-sb'>{_esc(sn['stats_note'])}</span></div>
{stats_html}
<div class='gk-warn'>one result ≠ net typical · memecoins are extremely high risk · you can lose everything · not financial advice</div></div>
<div class='gk-sec'><div class='gk-sh'><span style='color:#8b9bd8'>$</span> tail -f night.log
<span class='gk-sb'>line #{log_no}</span></div><div class='gk-log'>{log_html}</div></div>
</div></div>
<div class='gk-foot'>northmanquant terminal · rebuilt from the user's screenshot · paper mode — no real trades</div>
</div>""")
