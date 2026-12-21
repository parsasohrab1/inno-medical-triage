# inno-medical-triage

**تریاژ هوشمند اورژانس**

> وضعیت: **maturity level 5** — ارزیابی بازتولیدپذیر روی **دادهٔ عمومی** NHAMCS (و نمای MIMIC-IV-ED demo). خروجی پیشنهادی است؛ جایگزین قضاوت پرستار یا پزشک نیست.

## نیاز شناسایی‌شده
ازدحام و زمان انتظار طولانی در اورژانس؛ تریاژ وابسته به قضاوت فردی.

## محصول
تریاژ پشتیبان تصمیم بر پایه ESI (قواعد با دلیل متنی)، پیش‌بینی ورود ساعتی ۱–۶ ساعت، و هشدار انتظار بیش از حد.

## راه‌اندازی سریع
```bash
pip install -r requirements.txt
export PYTHONPATH=src
python -m inno_medical_triage pipeline          # دانلود NHAMCS + results.json + figures/
python -m unittest discover -s tests -v
```

## ارزیابی عمومی (مقاله)
- **داده:** NHAMCS ED 2019 و 2021 (CDC/NCHS)، برچسب فوریت `IMMEDR` ۱–۵؛ تکمیل با MIMIC-IV-ED demo برای حساسیت acuity.
- **بازتولید:** `python -m inno_medical_triage pipeline`
- **خروجی:** `results.json`, `figures/fig_*.png`
- **محدودیت‌ها:** `docs/PUBLIC_DATA.md`

اعتبارسنجی مصنوعی قدیمی (فقط توسعه): `python -m inno_medical_triage validate`

## یادداشت
بخشی از مجموعه `inno-medical-*`. مطالعهٔ جدا از **DiagTriage** (UCI acute inflammation). IJMEDI-D-26-07707 را دوباره به IJMEDI نفرستید.