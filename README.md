# وب‌چت فارسی برای Ollama (ترجمه + مدل اصلی)

این پروژه یک صفحه وب RTL فارسی (ظاهر حرفه‌ای شبیه چت‌بات‌ها) می‌دهد که:
1) پیام فارسی شما را می‌گیرد  
2) با مدل `translategemma-fa-json:latest` به انگلیسی ترجمه می‌کند  
3) به مدل `martain7r/finance-llama-8b:q4_k_m` می‌فرستد  
4) پاسخ انگلیسی را دوباره به فارسی ترجمه می‌کند  
5) در UI نمایش می‌دهد و تاریخچه چت را در مرورگر نگه می‌دارد  

> نکته مهم: چون **Ollama به‌طور پیش‌فرض روی پورت 11434** اجرا می‌شود، برای اینکه **وب‌سایت روی 11434** بیاید باید Ollama را روی یک پورت دیگر (مثلاً 11435) اجرا کنیم.

---

## 1) پیش‌نیازها
- Ubuntu Server
- Python 3.10+ (یا 3.8+ معمولاً OK)
- Ollama نصب شده + مدل‌ها Pull شده‌اند:
  - `translategemma-fa-json:latest`
  - `martain7r/finance-llama-8b:q4_k_m`

### تست سریع مدل‌ها (اختیاری)
```bash
ollama run translategemma-fa-json:latest
ollama run martain7r/finance-llama-8b:q4_k_m
```

---

## 2) جابه‌جایی Ollama از 11434 به 11435 (لازم برای وب روی 11434)
اگر Ollama را با systemd اجرا می‌کنید:

```bash
sudo systemctl edit ollama
```

این override را اضافه کنید:
```ini
[Service]
Environment="OLLAMA_HOST=127.0.0.1:11435"
```

بعد:
```bash
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

تست:
```bash
curl -s http://127.0.0.1:11435/api/tags | head
```

> اگر Ollama را دستی اجرا می‌کردید:  
> `OLLAMA_HOST=127.0.0.1:11435 ollama serve`

---

## 3) نصب پروژه و اجرای وب‌اپ
### روش پیشنهادی
در مسیر پروژه (مثلاً `/home/pouria/ollama_webchat_fa`) :

```bash
python3 -m venv venv
source venv/bin/activate
pip install -U pip
pip install -r requirements.txt

cp .env.example .env
```

حالا اجرا:
```bash
source venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 11434
```

سپس از داخل شبکه:
- در مرورگر بزنید: `http://192.168.12.11:11434`

---

## 4) اجرا به صورت سرویس systemd (اختیاری ولی حرفه‌ای)
فایل نمونه سرویس در `systemd/ollama-webchat-fa.service` است.

1) مسیر و نام کاربر را در فایل سرویس مطابق سیستم خودتان تنظیم کنید.  
2) سپس:

```bash
sudo cp systemd/ollama-webchat-fa.service /etc/systemd/system/ollama-webchat-fa.service
sudo systemctl daemon-reload
sudo systemctl enable --now ollama-webchat-fa
sudo systemctl status ollama-webchat-fa
```

---

## 5) باز کردن پورت فایروال (اگر بسته است)
### UFW
```bash
sudo ufw allow from 192.168.12.0/24 to any port 11434 proto tcp
sudo ufw reload
sudo ufw status
```

یا اگر می‌خواهید برای همه باز شود (کمتر توصیه می‌شود):
```bash
sudo ufw allow 11434/tcp
```

### iptables (اگر UFW ندارید)
```bash
sudo iptables -A INPUT -p tcp --dport 11434 -s 192.168.12.0/24 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 11434 -j DROP
```

> توجه: برای ماندگار شدن قوانین iptables باید persistence هم تنظیم شود (بسته به سیستم).

---

## 6) نکات مهم
- وب‌اپ روی پورت **11434** است و به وب‌سایت پورت 8000 شما کاری ندارد (هیچ تداخلی ندارد).
- تاریخچه چت در مرورگر (localStorage) نمایش داده می‌شود؛ کانتکست مدل هم تا زمانی که سرویس ری‌استارت نشود در سرور نگه داشته می‌شود.
- اگر می‌خواهید امنیت بالاتر باشد (رمز/لاگین)، باید احراز هویت اضافه شود.

---

## فایل‌های پروژه
- `app/main.py` : بک‌اند FastAPI + ارتباط با Ollama + ترجمه
- `templates/index.html` : صفحه وب RTL فارسی
- `static/styles.css` : استایل حرفه‌ای
- `static/app.js` : منطق فرانت‌اند
- `.env.example` : تنظیمات
- `systemd/ollama-webchat-fa.service` : سرویس آماده
