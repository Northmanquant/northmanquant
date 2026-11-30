# -*- coding: utf-8 -*-
"""تولیدِ صفحه‌ی تستِ موتورِ چارت با داده‌ی سینتتیک — برای تستِ واقعیِ مرورگر
(agent-browser). بدونِ شبکه: رسم‌ها/زوم/تم باید بدونِ اینترنت هم کار کنند.
خروجی: /home/z/my-project/download/nq_chart_test.html
"""
import random
import sys
import time

sys.path.insert(0, "/home/z/my-project/northmanquant")
from core.tv_chart import build_tv_chart_html  # noqa: E402

OUT = "/home/z/my-project/download/nq_chart_test.html"

random.seed(7)
BASE = int(time.time()) - 500 * 300  # 500 کندلِ ۵ دقیقه‌ای تا «الان»
price = 59000.0
rows = []
for i in range(500):
    o = price
    drift = random.gauss(0, 12) + (30 if random.random() < 0.3 else -30 if random.random() < 0.3 else 0)
    c = max(1000.0, o + drift)
    h = max(o, c) + abs(random.gauss(0, 9))
    l = min(o, c) - abs(random.gauss(0, 9))
    v = abs(random.gauss(400, 120))
    rows.append([BASE + i * 300, o, h, l, c, v])
    price = c


def agg(rows, n):
    out = []
    for i in range(0, len(rows) - n + 1, n):
        chunk = rows[i:i + n]
        out.append([chunk[0][0], chunk[0][1], max(r[2] for r in chunk),
                    min(r[3] for r in chunk), chunk[-1][4], sum(r[5] for r in chunk)])
    return out


tfs = {"5min": rows, "15min": agg(rows, 3), "30min": agg(rows, 6),
       "1hour": agg(rows, 12), "4hour": agg(rows, 48), "1day": agg(rows, 288)}

html = build_tv_chart_html(
    candles=rows, tfs=tfs, base_tf="5min",
    symbol="BTC/USDT", zones=[], levels=[],
    title="TEST · BTC/USDT · 5min", dec=2,
    initial_bars=180, tvtheme=True, sync=None)

with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
print("نوشته شد:", OUT, len(html), "بایت — کندل‌ها:", len(rows))
