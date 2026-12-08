# Seros Gravity

**Created by Seros Shekari (سیروس شکاری)**

An autonomous, lightweight, and screen-reader accessible (NVDA-friendly) local AI coding and Windows system assistant powered by Google Gemini.

---

## English Documentation

### Overview
**Seros Gravity** is a modular Windows desktop assistant designed for high speed, low CPU overhead, and full accessibility for blind and visually impaired users (tested with **NVDA**). It combines AI-driven project management with native Windows hardware and software controls without requiring Administrator (UAC) privileges for standard tasks.

### Key Features
- **Modular Architecture:** Separated into independent Python modules (`config.py`, `permissions.py`, `tools.py`, `agent.py`, `ui.py`, `seros_gravity.py`).
- **NVDA Screen-Reader Support:** Clean headings (`You` vs. `Seros Gravity`), automatic speech announcement (`aria-live`), and an optional **NVDA Concise Mode** in Settings.
- **Hardware & Radio Control:** Turn **Bluetooth** and **Wi-Fi** ON/OFF via Windows WinRT APIs without Admin privileges, scan Wi-Fi networks, view saved Wi-Fi passwords, control volume/mute/brightness, and inspect CPU, RAM, GPU, battery, and connected USB/audio devices.
- **Fast Storage & System Utilities:** Fast drive/media/software scanning via `os.scandir`, quick file and text search, safe file/folder deletion, clipboard read/write, temp cleanup, and scheduled/delayed actions.
- **Granular Permissions & GitHub Publishing:** Approve actions **Once**, **Always**, or **Deny**, and publish repositories or releases to GitHub.
- **Standalone EXE & Installer:** Run `python build_installer.py` to build `dist/SerosGravity.exe` and `dist/SerosGravity_Setup.exe` (via Inno Setup).

### Installation & Usage
1. Install **Python 3.10+** on Windows.
2. Run `pip install -r requirements.txt`.
3. Run `python seros_gravity.py` and enter your **Gemini API Key** on first setup.

### License & Attribution
Released under the **MIT License**. Anyone may use, download, modify, or distribute the source code and release archives with proper attribution to **Seros Shekari (سیروس شکاری)**.

---

## مستندات فارسی

### معرفی پروژه
**Seros Gravity** یک دستیار هوش مصنوعی محلی، سبک و دسترس‌پذیر برای ویندوز است که توسط **سیروس شکاری (Seros Shekari)** ساخته شده است. این برنامه با تمرکز بر سازگاری با صفحه‌خوان **NVDA**، سرعت بالا، فشار کم به پردازنده و اجرای بسیاری از کارها بدون نیاز به دسترسی ادمین طراحی شده است.

### قابلیت‌های کلیدی
- **ساختار ماژولار:** تفکیک بخش‌های تنظیمات، مجوزها، ابزارهای سیستمی، ایجنت هوش مصنوعی و رابط کاربری در فایل‌های مستقل.
- **سازگاری با صفحه‌خوان NVDA:** هدینگ‌های تمیز بین پیام‌های **شما** و **Seros Gravity**، اعلام خودکار پاسخ نهایی و گزینه **حالت فوق‌خلاصه ویژه NVDA** در تنظیمات.
- **کنترل سخت‌افزار و شبکه بدون نیاز به ادمین:** روشن و خاموش کردن **بلوتوث** و **وای‌فای** از طریق WinRT API، اسکن شبکه‌های وای‌فای، نمایش رمز شبکه فعلی، تنظیم صدا و روشنایی و گزارش وضعیت سیستم و دستگاه‌های متصل.
- **مدیریت سریع فایل‌ها و ابزارهای سیستم:** اسکن سریع درایوها و فایل‌ها با `os.scandir`، جستجوی سریع نام فایل و متن، حذف ایمن فایل و پوشه، کار با کلیپ‌بورد، پاکسازی پوشه `Temp` و زمان‌بندی کارها.
- **سیستم مجوزدهی و انتشار در GitHub:** تایید عملیات به صورت **فقط همین یک بار**، **مجوز برای همیشه** یا **رد کردن**، همراه با امکان انتشار در گیت‌هاب.
- **ساخت فایل اجرایی و نصاب:** با اجرای `python build_installer.py` فایل اجرایی مستقل و نصاب ویندوز ساخته می‌شود.

### نحوه نصب و اجرا
1. **Python 3.10** یا بالاتر را روی ویندوز نصب کنید.
2. دستور `pip install -r requirements.txt` را اجرا نمایید.
3. برنامه را با دستور `python seros_gravity.py` اجرا کنید و در صفحه اول زبان و **کلید API جمینای** را وارد نمایید.

### مجوز استفاده و ذکر منبع
این پروژه تحت مجوز **MIT** منتشر شده است. دانلود فایل زیپ سورس، استفاده از فایل‌های Release و توسعه آن برای عموم آزاد است؛ لطفاً نام سازنده و منبع (**Seros Shekari / سیروس شکاری**) را ذکر کنید.
