# -*- coding: utf-8 -*-
"""dev_grok_shot.py — اسکرین‌شاتِ پنلِ گروک‌بات برای بررسیِ بصری (دسکتاپ + موبایل)."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import grok_terminal as GT  # noqa: E402

OUT = "/tmp/render"
os.makedirs(OUT, exist_ok=True)
DOC = ("<!doctype html><html><head><meta charset='utf-8'>"
       "<meta name='viewport' content='width=device-width, initial-scale=1'>"
       "<style>body{margin:0;background:#06070d;padding:18px;}"
       "</style></head><body>" + GT.build_html(GT.sample_view()) + "</body></html>")
SRC = os.path.join(OUT, "grok.html")
open(SRC, "w", encoding="utf-8").write(DOC)

from playwright.sync_api import sync_playwright  # noqa: E402

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for name, w, h in (("desktop", 1280, 1400), ("mobile", 390, 1200)):
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.goto("file://" + SRC)
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(OUT, f"grok_{name}.png"), full_page=True)
        print(f"grok_{name}.png ✓")
        pg.close()
    b.close()
