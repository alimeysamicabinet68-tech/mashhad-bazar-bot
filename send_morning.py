import json, os, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0,31,59,90,120,151,181,212,243,273,304,334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + 365*gy + (gy2+3)//4 - (gy2+99)//100 + (gy2+399)//400 + gd + g_d_m[gm-1]
    jy = -1595 + 33*(days//12053)
    days %= 12053
    jy += 4*(days//1461)
    days %= 1461
    if days > 365:
        jy += (days-1)//365
        days = (days-1) % 365
    if days < 186:
        jm = 1 + days//31
        jd = 1 + days % 31
    else:
        jm = 7 + (days-186)//30
        jd = 1 + (days-186) % 30
    return jy, jm, jd

def jalali_year_days(jy):
    return 366 if ((jy + 12) % 33) in {1,5,9,13,17,22,26,30} else 365

def fa(n):
    return f"{n:,}".replace(",", "٬").translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def fa_plain(n):
    return str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))

def parsian_price():
    import re
    try:
        req = urllib.request.Request("https://goldpricetoday.ir/coin/", headers={"User-Agent": "Mozilla/5.0"})
        html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
        m = re.search(r"سکه یک گرمی پارسیان.*?([۰-۹٬,]+)<small>تومان", html, re.S)
        if m:
            digits = m.group(1).translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")).replace("٬", "").replace(",", "")
            return int(digits)
    except Exception:
        pass
    return None

def prices():
    for host in ("call4", "call3", "call2", "call1"):
        try:
            req = urllib.request.Request(f"https://{host}.tgju.org/ajax.json", headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                cur = json.load(r)["current"]
            out = {}
            for key in ("geram18", "sekee", "price_dollar_rl", "price_eur", "price_gbp", "price_iqd"):
                out[key] = int(cur[key]["p"].replace(",", "")) // 10
            out["crypto-bitcoin"] = round(float(cur["crypto-bitcoin"]["p"].replace(",", "")))
            out["parsian"] = parsian_price()
            return out
        except Exception:
            continue
    return None

now = datetime.now(ZoneInfo("Asia/Tehran"))
jy, jm, jd = gregorian_to_jalali(now.year, now.month, now.day)
months = ["فروردین","اردیبهشت","خرداد","تیر","مرداد","شهریور","مهر","آبان","آذر","دی","بهمن","اسفند"]
weekdays = ["دوشنبه","سه‌شنبه","چهارشنبه","پنجشنبه","جمعه","شنبه","یکشنبه"]
month_days = [31,31,31,31,31,31,30,30,30,30,30,29]
if jalali_year_days(jy) == 366:
    month_days[-1] = 30
remaining = jalali_year_days(jy) - (sum(month_days[:jm-1]) + jd) + 1

p = prices()
if p:
    parsian = f"✨ سکه پارسیان ۱ گرمی\n**{fa(p['parsian'])} تومان**\n" if p.get("parsian") else ""
    text = f"""🌅 **صبح بخیر مشهد بازار**
📅 {weekdays[now.weekday()]} {fa_plain(jd)} {months[jm-1]} {fa_plain(jy)} | ⏳ {fa_plain(remaining)} روز تا پایان سال

🟡 **طلا و سکه**
🥇 طلای ۱۸ عیار
**{fa(p['geram18'])} تومان**
🪙 سکه امامی
**{fa(p['sekee'])} تومان**
{parsian}
🟢 **ارز و بیت‌کوین**
💵 دلار: **{fa(p['price_dollar_rl'])} تومان**
💶 یورو: **{fa(p['price_eur'])} تومان**
💷 پوند: **{fa(p['price_gbp'])} تومان**
دینار عراق: **{fa(p['price_iqd'])} تومان**
🪙₿ بیت‌کوین: **{fa(p['crypto-bitcoin'])} دلار**

📣 آگهی کاریابی و خریدوفروش‌ت رو کامل بفرست:
عکس واقعی + محله + قیمت + شماره تماس
👥 یک آشنا از مشهد رو هم به گروه اضافه کن

🌟 امروزت پرروزی، دلت شاد و جیبت پرپول"""
else:
    text = "🌅 **صبح بخیر مشهد بازار**\nقیمت‌ها امروز در دسترس نیست."

if os.environ.get("DRY_RUN") == "1":
    print(text)
    raise SystemExit(0)

token = os.environ["TELEGRAM_BOT_TOKEN"]
chat_id = os.environ.get("TELEGRAM_CHAT_ID", "@mashhad_bazar_karyabi")
data = json.dumps({"chat_id": chat_id, "text": text, "disable_web_page_preview": True, "parse_mode": "Markdown"}).encode()
req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=30) as r:
    result = json.load(r)
print(result.get("ok"), result.get("result", {}).get("message_id"))
