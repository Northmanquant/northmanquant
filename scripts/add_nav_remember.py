#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts/add_nav_remember.py — درجِ یک‌باره‌ی فراخوانیِ nav_remember در همه‌ی صفحات
بعد از st.set_page_config (چون components باید پس از آن رندر شود). Idempotent است:
صفحاتی که از قبل فراخوانی دارند دست‌نخورده می‌مانند. اجرا: python3 scripts/add_nav_remember.py"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted((ROOT / "pages").glob("*.py"))
CALL = 'from app_base import nav_remember  # noqa: E402 — ماندن در همان بخش بعد از رفرش\nnav_remember("{stem}")\n'

changed = 0
for p in PAGES:
    src = p.read_text(encoding="utf-8")
    if "nav_remember(" in src:
        print(f"• {p.name} — از قبل دارد، رد شد")
        continue
    lines = src.splitlines(keepends=True)
    start = next((i for i, l in enumerate(lines) if "st.set_page_config" in l), None)
    if start is None:
        print(f"✗ {p.name} — set_page_config پیدا نشد")
        continue
    # پایانِ فراخوانیِ چندخطی: تا بسته‌شدنِ پرانتز
    depth, end = 0, start
    for i in range(start, len(lines)):
        depth += lines[i].count("(") - lines[i].count(")")
        if depth <= 0:
            end = i
            break
    new = "".join(lines[:end + 1]) + "\n" + CALL.format(stem=p.stem) + "".join(lines[end + 1:])
    ast.parse(new)  # سینتکس باید سالم بماند
    p.write_text(new, encoding="utf-8")
    changed += 1
    print(f"✓ {p.name} — nav_remember درج شد")

print(f"--- {changed} صفحه به‌روزرسانی شد از {len(PAGES)}")
