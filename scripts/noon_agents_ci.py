# -*- coding: utf-8 -*-
"""اجراکنندهٔ سروریِ روتینِ روزانهٔ ایجنت‌ها — ساعتِ ۱۲:۴۵ ایران، برای GitHub Actions
==================================================================================
اپِ Streamlit وقتی خواب باشد پیام‌ها را از دست می‌دهد؛ این اسکریپت «همان موتور»
(core/noon_agents.run_due) را یک‌بار روی سرورِ Actions اجرا می‌کند:
  • اگر پنجرهٔ ۱۲:۴۵→۱۳:۴۵ امروز تمام شده باشد: اندازه‌گیریِ کندل‌های
    BTC/ETH/BNB/طلا + رأی و ورودِ کاغذیِ هشت عامل → پیامِ ~۱۳:۴۶ به ربات.
  • اگر پنجرهٔ دیروز باز مانده باشد: بستن با قیمتِ لحظه‌ای + لیدربوردِ تجمعی
    → پیامِ ~۱۲:۴۶ به ربات (اگر اجرای ۱۲:۴۶ از دست رفته باشد، همین‌جا جبران می‌شود).
وضعیت در core/data/nq_noon_agents.json ذخیره و کامیت می‌شود تا هیچ روزی دوبار
پیام نرود.

استفاده:   python scripts/noon_agents_ci.py
متغیرها:   TELEGRAM_BOT_TOKEN ، TELEGRAM_CHAT_ID  (Secrets ریپو)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import noon_agents as NA  # noqa: E402


def main() -> int:
    out = NA.run_due()
    st = NA.load_state()
    if not out:
        print("noon_agents: کاری برای این لحظه نبود (نه پنجره‌ای معوق، نه زمانِ ورود)")
    for kind, msg in out:
        head = " ".join(msg.split("\n")[:1])
        print(f"noon_agents[{kind}] sent=… {head[:110]}")
    cum = st.get("cumulative") or {}
    if cum:
        best = max(cum.items(), key=lambda kv: kv[1].get("pnl", 0))
        print(f"noon_agents: لیدرِ مجموع={best[0]} pnl={best[1].get('pnl'):+.2f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
