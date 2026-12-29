# -*- coding: utf-8 -*-
"""اجراکنندهٔ سروریِ روتینِ شبانهٔ 00:45 ایران — برای GitHub Actions
=================================================================
اپِ Streamlit وقتی خواب باشد (کسی صفحه را باز نگه ندارد) پنجرهٔ شبانه را از
دست می‌دهد و پیام به ربات نمی‌رسد. این اسکریپت «همان موتور»
(core/night_range.run_cycle) را یک‌بار روی سرورِ Actions اجرا می‌کند:
  • کندلِ 5m ساعتِ 00:45 ایران از Binance واقعی
  • دو خطِ سقف/کف تا 02:45 · تشخیصِ جهت با کلوزها
  • در میان گذاشتن با چرخهٔ عامل‌ها
  • فقط نتیجهٔ همین روتین به ربات تلگرام (دروازهٔ tag)
وضعیت در core/data/nq_night_range.json ذخیره و در همان اجرا کامیت می‌شود تا
هیچ شبی دوبار پیام نرود و اپِ صبحِ فردا هم تکراری نفرستد.

استفاده:   python scripts/night_range_ci.py
متغیرها:   TELEGRAM_BOT_TOKEN ، TELEGRAM_CHAT_ID  (Secrets ریپو)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import night_range as NR  # noqa: E402


def main() -> int:
    # _maybe_run = بیدارباش با ضدِتکرار: اگر همین شب از قبل ارسال/ثبت شده باشد،
    # کاری نمی‌کند (اجرای دستیِ تکراری هم امن است).
    ran = NR._maybe_run()
    st = NR.load_status()
    status = str(st.get("status") or "—")
    bot = st.get("bot") or {}
    print(f"night_range: ran={ran} status={status} "
          f"bot_sent={bot.get('sent')} symbol={st.get('symbol')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
