# -*- coding: utf-8 -*-
"""core/grok_terminal.py — رندرِ HTMLِ «Northmanquant Terminal» از دادهٔ واقعی
=============================================================================
درخواستِ کاربر: عکس، داشبوردی بود با هفت کارتِ ایجنت که به درخواستِ بعدی
(«سیستم کاری رو زنده کن… کارایی همشون زنده و واقعی باشن») همهٔ اسلات‌هایش به
موتورِ زندهٔ core/agent_desk.py وصل شد: بالانس/معاملات از وضعیتِ واقعیِ
پوزیشنِ کاغذی، جریانِ زنده از تیکِ ۲۴ساعتهٔ واقعیِ بازار، قواعد و نمره از
کندل‌های واقعی، لاگ از nq_desk_log.jsonl. هیچ عددی ساختگی نیست؛ جایِ بی‌داده
«awaiting» صادقانه می‌نشیند.

مؤلفه‌های پوسته (از عکس): گویِ بنفش، بجِ agent-desk v2، هفت کارت
(SCOUT/FILTER/ANALYST/EXECUTOR/RISK/LOGGER/YOU)، پایپ‌لاینِ شش‌مرحله‌ای،
۸ قاعدهٔ فیلتر، نوارهای ANALYST + گیج، نمودارِ trailing stop، STATS و
tail -f night.log.

توجه: sample_view() فقط برای تست/اسکرین‌شات است — صفحهٔ واقعی هرگز از آن
استفاده نمی‌کند."""
from __future__ import annotations

import html as _html
from typing import Any, Dict, List, Optional

# نسخهٔ ماژولِ رندر — صفحهٔ p13 با این نسخه هم‌خوانی می‌کند؛ اگر کشِ Streamlit
# Cloud بعد از پوش، ماژولِ کهنه‌ای را نگه داشته باشد (امضای قدیمیِ
# build_html(tick) که با dictِ تازه TypeError می‌دهد)، صفحه همین نسخه را
# می‌خواهد و ماژول را از دیسک ریلود می‌کند. با هر تغییرِ ناسازگارِ امضا، bump کن.
GT_VERSION = "live-2"

_TONE = {"teal": "#2dd4bf", "red": "#f87171", "blue": "#60a5fa", "green": "#34d399",
         "amber": "#fbbf24", "gray": "#94a3b8", "purple": "#a78bfa", "pink": "#f472b6"}
_LVL = {"EXEC": "green", "EXECUTOR": "green", "RISK": "amber", "SCOUT": "blue",
        "FILTER": "red", "ANALYST": "purple", "LOGGER": "gray", "YOU": "purple"}

# هفت کارتِ عکس — سرِ متن و توضیح همان است؛ پانوشت از دادهٔ واقعی پر می‌شود
AGENTS: List[Dict[str, str]] = [
    {"name": "SCOUT", "ico": "🔍", "tone": "teal", "badge": "SCAN",
     "head": "finds fresh liquid pairs",
     "desc": "کلِ بازارِ USDT با تیکِ ۲۴ساعتهٔ واقعی اسکن می‌شود · گردشِ ≥ $10M"},
    {"name": "FILTER", "ico": "▽", "tone": "red", "badge": "SCREEN",
     "head": "kills what fails the rules",
     "desc": "۸ قاعدهٔ سخت با مقادیرِ واقعی ارزیابی می‌شود · یک مردود = کشته"},
    {"name": "ANALYST", "ico": "📊", "tone": "blue", "badge": "SCORING",
     "head": "scores what's left 0–100",
     "desc": "شش مؤلفهٔ واقعی از کندل‌های 1h: مومنتوم، حجمِ سبز/قرمز، OBV، صدکِ نقدشوندگی…"},
    {"name": "EXECUTOR", "ico": "⚡", "tone": "green", "badge": "LIVE",
     "head": "opens the paper trade",
     "desc": "فقط نمرهٔ ۷۰+ و پاسِ کاملِ قواعد · اندازهٔ ۸٪ بالانسِ کاغذی با قیمتِ واقعی"},
    {"name": "RISK", "ico": "🛡", "tone": "amber", "badge": "GUARD",
     "head": "guards every entry",
     "desc": "حدضررِ ۸-٪ قبل از ورود · بعد از +۱۲٪ تریل روشن و ۸٪ زیرِ قله قفل می‌شود"},
    {"name": "LOGGER", "ico": "▤", "tone": "gray", "badge": "WRITE",
     "head": "writes everything down",
     "desc": "هر اسکن/کشتار/ورود/حدضرر با مُهرِ واقعی در nq_desk_log.jsonl"},
    {"name": "YOU", "ico": "🧠", "tone": "purple", "badge": "PILOT",
     "head": "یک ارز بده — میز کار می‌کند",
     "desc": "ورودیِ بالا را پر کن و «شناسایی» را بزن؛ بقیهٔ عامل‌ها زنجیره‌وار اجرا می‌شوند"},
]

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
 box-shadow:0 0 22px rgba(139,92,246,.75),0 0 60px rgba(139,92,246,.35);color:#fff;font-size:1.05rem;font-weight:700;
 animation:gkpulse 2.4s ease-in-out infinite;}
@keyframes gkpulse{0%,100%{box-shadow:0 0 18px rgba(139,92,246,.6),0 0 46px rgba(139,92,246,.25);}
 50%{box-shadow:0 0 30px rgba(139,92,246,.95),0 0 80px rgba(139,92,246,.45);}}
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
.gk-empty{border:1px dashed #2b3a6e;border-radius:10px;color:#5c6799;font-size:.62rem;padding:10px;text-align:center;}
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
 align-items:center;justify-content:center;margin:0 auto;background:conic-gradient(#7c3aed var(--gk-sc,0%),#1a2144 var(--gk-sc,0%) 100%);}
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
.gk-sk{flex:0 0 150px;font-size:.62rem;color:#aeb9e8;}
.gk-sv{flex:0 0 78px;text-align:right;font-size:.64rem;font-weight:700;color:#fff;}
.gk-sbar{flex:1;height:8px;border-radius:999px;background:#1a2144;position:relative;overflow:hidden;}
.gk-sbar>i{position:absolute;inset:0 auto 0 0;border-radius:999px;display:block;}
.gk-warn{font-size:.58rem;color:#f87171;border-top:1px dashed #3b1d3d;margin-top:8px;padding-top:7px;line-height:1.5;}
.gk-log{font-size:.6rem;line-height:1.75;}
.gk-log .t{color:#5c6799;}
.gk-lv{font-size:.52rem;font-weight:800;border-radius:4px;padding:1px 5px;margin:0 5px;letter-spacing:.4px;}
.gk-coin{color:#fff;font-weight:800;}
.gk-foot{font-size:.56rem;color:#5c6799;text-align:center;margin-top:10px;letter-spacing:.3px;}
"""


def _esc(s: Any) -> str:
    return _html.escape(str(s), quote=False)


def _tone(name: str) -> str:
    return _TONE.get(name, "#94a3b8")


def _agent_card(a: Dict[str, str], foot: str) -> str:
    t = _tone(a["tone"])
    return (f"<div class='gk-card'><div class='gk-ah'>"
            f"<div class='gk-ico' style='background:{t}1a;color:{t};border:1px solid {t}55'>{a['ico']}</div>"
            f"<div class='gk-an' style='color:{t}'>{_esc(a['name'])}</div>"
            f"<div class='gk-ab' style='color:{t};border:1px solid {t}55;background:{t}14'>{_esc(a['badge'])}</div></div>"
            f"<div class='gk-ad'>{_esc(a['head'])} — {_esc(a['desc'])}</div>"
            f"<div class='gk-af' style='color:{t}'>{_esc(foot)}</div></div>")


def _rule_row(r: Dict[str, str]) -> str:
    st = r.get("state", "todo")
    mark = {"ok": "<span class='gk-mark' style='color:#34d399'>✓</span>",
            "warn": "<span class='gk-mark' style='color:#fbbf24'>●</span>",
            "fail": "<span class='gk-mark' style='color:#f87171'>✗</span>",
            "todo": "<span class='gk-mark' style='color:#39437a'>▢</span>"}[st]
    return (f"<div class='gk-rule'>{mark}<span>{_esc(r.get('text', ''))}"
            f"<span style='color:#5c6799'> · {_esc(r.get('note', ''))}</span></span>"
            f"<span class='gk-rw'>{_esc(r.get('w', ''))}</span></div>")


def _score_bars(comps: List[Any]) -> str:
    rows = []
    for k, v in comps:
        v = float(v)
        pct = max(4, min(100, v))
        col = _tone("purple") if v >= 50 else _tone("teal") if v >= 15 else _tone("gray")
        rows.append(f"<div class='gk-brow'><div class='gk-bk'><span>{_esc(k)}</span>"
                    f"<span class='gk-bv'>{v:.0f}</span></div>"
                    f"<div class='gk-bar'><i style='width:{pct:.0f}%;background:{col}'></i></div></div>")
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
            """<text x='190' y='40' fill='#2dd4bf' font-size='8'>trailing stop</text></svg>""")


def _log_rows(rows: List[Dict[str, str]], empty: str) -> str:
    if not rows:
        return f"<div class='gk-empty'>{_esc(empty)}</div>"
    out = []
    for ln in rows:
        c = _tone(_LVL.get(ln.get("lvl", "LOGGER"), "gray"))
        out.append(f"<div><span class='t'>{_esc(ln.get('ts', ''))}</span>"
                   f"<span class='gk-lv' style='color:{c};background:{c}1a'>{_esc(ln.get('lvl', ''))}</span>"
                   f"<span class='gk-coin'>{_esc(ln.get('coin', ''))}</span> {_esc(ln.get('msg', ''))}</div>")
    return "".join(out)


def _stat_row(k: str, v: str, pct: Optional[float], tone: str) -> str:
    bar = (f"<div class='gk-sbar'><i style='width:{max(2, min(100, float(pct))):.0f}%;"
           f"background:{_tone(tone)}'></i></div>") if pct is not None else "<div class='gk-sbar'></div>"
    return f"<div class='gk-stat'><div class='gk-sk'>{_esc(k)}</div>{bar}<div class='gk-sv'>{_esc(v)}</div></div>"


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


def build_html(view: Dict[str, Any]) -> str:
    """کلِ داشبورد از وضعیتِ واقعیِ میز (view) — هیچ عددی اینجا ساخته نمی‌شود."""
    bal = float(view.get("balance", 0.0))
    st_ = view.get("counters") or {}
    seen = int(st_.get("seen", 0) or 0)
    killed = int(st_.get("killed", 0) or 0)
    scored = int(st_.get("scored", 0) or 0)
    entries = int(st_.get("entries", 0) or 0)
    stops = int(st_.get("stops", 0) or 0)
    line_no = int(view.get("line_no", 0) or 0)
    stats = view.get("stats") or {}
    pos = view.get("position")
    rules = view.get("rules") or []
    score = view.get("score") or {}
    comps = score.get("components") or []
    total = score.get("total")
    coin = view.get("coin") or ""

    trades_line = f"{int(stats.get('trades', 0))} trades · {int(stats.get('wins', 0))} W · {int(stats.get('losses', 0))} L"
    pos_badge = "TRAILING" if pos and pos.get("trail_on") else "ARMED"
    gauged = max(0, min(100, float(total))) if total is not None else 0

    feet = view.get("feet") or {}
    agents_html = "".join(_agent_card(a, feet.get(a["name"], "awaiting first cycle")) for a in AGENTS)

    flow = view.get("flow") or []
    flow_html = "".join(
        f"<div class='gk-pair'><div class='gk-pt'>${_esc(p['base'])}</div>"
        f"<div class='gk-pm'>{_esc(p['note'])}</div></div>" for p in flow) or \
        "<div class='gk-empty'>no live scan yet — دکمهٔ «اسکنِ زندهٔ بازار» را بزن</div>"

    pipe = [
        ("🔍", "SCOUT", f"{seen} seen", "teal", None),
        ("▽", "FILTER", f"{killed} killed", "red", ("REMOVE", "red") if killed else None),
        ("📊", "ANALYST", f"{scored} scored", "blue", None),
        ("⚡", "EXECUTOR", f"{entries} entries", "green", None),
        ("🛡", "RISK", f"{stops} stops", "amber", ("GUARD", "amber") if pos else None),
        ("▤", "LOGGER", f"#{line_no}", "gray", None),
    ]
    pipe_html = "".join(_pipe_node(ico, nm, cnt, tn, tg)
                        + ("<div class='gk-arrow'>→</div>" if i < len(pipe) - 1 else "")
                        for i, (ico, nm, cnt, tn, tg) in enumerate(pipe))

    rules_html = "".join(_rule_row(r) for r in rules) or \
        "<div class='gk-empty'>هنوز ارزی برای شناسایی نداده‌ای — یک نماد بنویس و «شناسایی» را بزن</div>"
    ok_n = sum(1 for r in rules if r.get("state") == "ok")
    check_line = (f"checking ${_esc(coin)} · {ok_n}/8 rules ok" if coin and rules
                  else "idle — waiting for YOU to feed a coin")
    score_html = _score_bars(comps) if comps else \
        "<div class='gk-empty'>نمرهٔ واقعی بعد از اولین شناسایی محاسبه می‌شود</div>"
    gauge_num = f"{total:.0f}" if total is not None else "—"
    gauge_cap = "score" if total is not None else "awaiting"

    if pos:
        pnl_pct = pos.get("pnl_pct")
        pnl_html = (f"{float(pnl_pct):+.1f}%" if pnl_pct is not None else "—")
        pos_html = (f"<div class='gk-poscard'><div style='font-weight:800;color:#fff;font-size:.85rem'>"
                    f"${_esc(pos['base'])}<span class='gk-pill' style='margin-left:6px'>{pos_badge}</span></div>"
                    f"<div class='gk-posrow'><span>size</span><b>{_esc(pos['size'])}</b></div>"
                    f"<div class='gk-posrow'><span>entry (real)</span><b>${_esc(pos['entry'])}</b></div>"
                    f"<div class='gk-posrow'><span>stop (live)</span><b style='color:#f87171'>${_esc(pos['stop'])}</b></div>"
                    f"<div class='gk-posrow'><span>trail</span><b>{'on · 8% under peak' if pos.get('trail_on') else 'armed · after +12%'}</b></div>"
                    f"<div class='gk-posrow'><span>pnl (live px)</span>"
                    f"<b style='color:{'#34d399' if (pnl_pct or 0) >= 0 else '#f87171'}'>{pnl_html}</b></div></div>")
    else:
        pos_html = ("<div class='gk-poscard'><div class='gk-empty'>پوزیشنِ کاغذیِ بازی نیست — "
                    "اگر ارزی همهٔ دروازه‌ها را رد کند، EXECUTOR با قیمتِ واقعی باز می‌کند</div></div>")

    wins = int(stats.get("wins", 0) or 0)
    losses = int(stats.get("losses", 0) or 0)
    worst = stats.get("worst")
    best = stats.get("best")
    st_rows = "".join([
        _stat_row("pairs scanned", f"{seen}", min(100.0, seen / 800.0 * 100.0) if seen else None, "teal"),
        _stat_row("killed / rejected", f"{killed}", min(100.0, killed / max(1, seen) * 100.0) if killed else None, "pink"),
        _stat_row("scored by analyst", f"{scored}", min(100.0, scored / max(1, seen) * 100.0) if scored else None, "purple"),
        _stat_row("paper entries", f"{entries}", min(100.0, entries / max(1, seen) * 100.0) if entries else None, "teal"),
        _stat_row("wins / losses", f"{wins} W / {losses} L",
                  wins / max(1, wins + losses) * 100.0 if (wins or losses) else None, "green"),
        _stat_row("worst trade (real)", f"${float(worst):,.2f}" if worst is not None else "—", None, "red"),
        _stat_row("best trade (real)", f"+${float(best):,.2f}" if best is not None else "—", None, "green"),
    ])
    log_html = _log_rows(view.get("logrows") or [],
                         "لاگ خالی است — اولین چرخه را اجرا کن؛ LOGGER از همان لحظه می‌نویسد")

    return ("<style>" + _CSS + "</style>" + f"""<div class='gk-wrap'>
<div class='gk-top'><span>northmanquant — agent desk — real market data</span><span>{_esc(view.get('src_note', 'Binance spot · live'))}</span></div>
<div class='gk-head'><div class='gk-orb'>●</div>
<div><span class='gk-title'>Northmanquant <span style='color:#8b9bd8'>Terminal</span></span>
<span class='gk-pill'>agent-desk v2</span>
<div class='gk-sub'>● running · {_esc(view.get('uptime', '00:00:00'))} &nbsp; <span class='gk-badge'>RISK · paper · stop −8% · trail +12%</span></div>
<div class='gk-sub'>one coin in · seven agents · real data · hard handoffs</div></div>
<div class='gk-right'><div class='gk-bal'>${bal:,.2f}</div>
<div class='gk-note'>balance · paper seed $407.07 · سود/زیان از قیمتِ واقعیِ بازار</div>
<div class='gk-note' style='margin-top:4px'>{_esc(trades_line)}</div></div></div>
<div class='gk-grid'>
<div class='gk-col-agents'>{agents_html}</div>
<div>
<div class='gk-sec'><div class='gk-sh'>LIVE FLOW · TOP MOVERS (REAL)<span class='gk-sb'>{_esc(view.get('flow_note', '24h ticker · real'))}</span></div>
<div class='gk-flow'>{flow_html}</div></div>
<div class='gk-sec'><div class='gk-sh'>PIPELINE · SIX AGENTS · REAL COUNTS</div><div class='gk-pipe'>{pipe_html}</div></div>
<div class='gk-sec'><div class='gk-sh'>FILTER · 8 HARD RULES · REAL VALUES<span class='gk-sb'>SCREEN</span></div>
{rules_html}<div class='gk-check' style='margin-top:8px'>{_esc(check_line)}</div></div>
<div class='gk-sec'><div class='gk-sh'>ANALYST · SCORE 0–100 · REAL<span class='gk-sb'>SIGNAL</span></div>
<div class='gk-flex'><div style='flex:1 1 200px'>{score_html}</div>
<div style='flex:0 0 120px'><div class='gk-gauge' style='--gk-sc:{gauged:.0f}%'><div class='gk-gin'>
<div class='gk-gv'>{gauge_num}</div><div class='gk-gc'>{_esc(gauge_cap)}</div></div></div></div></div></div>
</div>
<div>
<div class='gk-sec'><div class='gk-sh'>EXECUTOR · RISK · POSITION<span class='gk-sb'>paper trade · real prices</span></div>
<div class='gk-flex'><div class='gk-chart'>{_position_svg()}</div>{pos_html}</div></div>
<div class='gk-sec'><div class='gk-sh'>STATS FROM THE DESK<span class='gk-sb'>paper runs first</span></div>
{st_rows}
<div class='gk-warn'>paper ≠ real capital · memecoins and leverage are extremely high risk · you can lose everything · not financial advice</div></div>
<div class='gk-sec'><div class='gk-sh'><span style='color:#8b9bd8'>$</span> tail -f night.log
<span class='gk-sb'>line #{line_no}</span></div><div class='gk-log'>{log_html}</div></div>
</div></div>
<div class='gk-foot'>northmanquant terminal · live engine · paper money on real market data — no fake numbers, no real orders</div>
</div>""")


def sample_view() -> Dict[str, Any]:
    """فقط برای تست/اسکرین‌شات — یک وضعیتِ نمونهٔ کامل. صفحهٔ واقعی استفاده نمی‌کند."""
    return {
        "balance": 431.87, "uptime": "00:41:12", "line_no": 12,
        "src_note": "Binance spot · live ✓",
        "counters": {"scans": 2, "seen": 312, "killed": 5, "scored": 3, "entries": 1, "stops": 0},
        "stats": {"trades": 1, "wins": 1, "losses": 0, "worst": None, "best": 12.31},
        "flow": [{"base": "SOL", "note": "+6.2% 24h · $1.9B"},
                 {"base": "BTC", "note": "+1.1% 24h · $18.4B"},
                 {"base": "ETH", "note": "+2.4% 24h · $9.2B"},
                 {"base": "AVAX", "note": "-3.8% 24h · $412M"}],
        "flow_note": "24h ticker · real",
        "coin": "SOL",
        "rules": [
            {"text": "دادهٔ کامل", "note": "500 کندل 1h", "state": "ok", "w": "+20"},
            {"text": "نقدشوندگی ≥ $10M", "note": "$1,942.3M", "state": "ok", "w": "+18"},
            {"text": "بازارِ فعال (تعداد معامله)", "note": "1,284,322", "state": "ok", "w": "+18"},
            {"text": "نوسانِ سالم (|۲۴ساعته| ≤ ۱۵٪)", "note": "+6.2%", "state": "ok", "w": "+18"},
            {"text": "فاصله از سقفِ ۲۴ساعته ≤ ۸٪", "note": "1.4٪", "state": "ok", "w": "+18"},
            {"text": "حجم در برابر میانگینِ ۳۰روزه ≥ 0.7", "note": "1.12×", "state": "ok", "w": "+18"},
            {"text": "RSI(14) در [28، 82]", "note": "61", "state": "ok", "w": "+18"},
            {"text": "جدایی از SMA20(1h) ≤ ±۱۰٪", "note": "+1.8٪", "state": "ok", "w": "+18"}],
        "score": {"components": [("momentum", 61.0), ("unique buyers", 58.0), ("body/bull ratio", 54.0),
                                 ("OBV flow", 63.0), ("liquidity rank", 97.0), ("smart follow-through", 52.0)],
                  "total": 64.2},
        "position": {"base": "SOL", "size": "$34.56", "entry": "151.20", "stop": "139.10",
                     "trail_on": False, "pnl_pct": 1.8, "px": "153.92"},
        "feet": {"SCOUT": "seen 312 · hot 18", "FILTER": "killed 5 · last reject: liquidity",
                 "ANALYST": "last $SOL 64.2", "EXECUTOR": "$SOL · $34.56 (8%)",
                 "RISK": "armed · stop $139.10", "LOGGER": "line #12 · everything written",
                 "YOU": "fed $SOL · desk working"},
        "logrows": [
            {"ts": "2026-12-26T10:31:02Z", "lvl": "SCOUT", "coin": "$SOL", "msg": "pair در اسکن دیده شد · qv $1,942.3M"},
            {"ts": "2026-12-26T10:31:07Z", "lvl": "FILTER", "coin": "$SOL", "msg": "8/8 rules ok"},
            {"ts": "2026-12-26T10:31:12Z", "lvl": "ANALYST", "coin": "$SOL", "msg": "score 64.2 — نمرهٔ زیرِ ۷۰ مانعِ ورود شد"},
            {"ts": "2026-12-26T10:31:15Z", "lvl": "LOGGER", "coin": "$SOL", "msg": "گزارشِ شناسایی نوشته شد"}],
    }
