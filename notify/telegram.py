"""Yeni ilanları Telegram kanalına gönderir.

Ortam: TELEGRAM_TOKEN (BotFather'dan), TELEGRAM_KANAL (ör. @adaymemur), SITE_URL.
Token yoksa sessizce çıkar. İlk çalıştırmada (eski veri yoksa) hiçbir şey göndermez, böylece
mevcut yüzlerce ilan kanala bir anda dökülmez.
Her sabah 09:00–09:14 (TSİ) arasındaki çalıştırmada "Bugün son gün" özeti de gönderilir.
"""
import html
import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
KANAL = os.environ.get("TELEGRAM_KANAL", "@adaymemur_ilan").strip()
SITE = os.environ.get("SITE_URL", "https://adaymemur.com.tr").rstrip("/")
PLAY = "https://play.google.com/store/apps/details?id=com.selcukyus.adaymemur"
EN_FAZLA = 15

IL = {"01": "Adana", "02": "Adıyaman", "03": "Afyonkarahisar", "04": "Ağrı", "05": "Amasya", "06": "Ankara", "07": "Antalya",
      "08": "Artvin", "09": "Aydın", "10": "Balıkesir", "11": "Bilecik", "12": "Bingöl", "13": "Bitlis", "14": "Bolu", "15": "Burdur",
      "16": "Bursa", "17": "Çanakkale", "18": "Çankırı", "19": "Çorum", "20": "Denizli", "21": "Diyarbakır", "22": "Edirne",
      "23": "Elazığ", "24": "Erzincan", "25": "Erzurum", "26": "Eskişehir", "27": "Gaziantep", "28": "Giresun", "29": "Gümüşhane",
      "30": "Hakkari", "31": "Hatay", "32": "Isparta", "33": "Mersin", "34": "İstanbul", "35": "İzmir", "36": "Kars", "37": "Kastamonu",
      "38": "Kayseri", "39": "Kırklareli", "40": "Kırşehir", "41": "Kocaeli", "42": "Konya", "43": "Kütahya", "44": "Malatya",
      "45": "Manisa", "46": "Kahramanmaraş", "47": "Mardin", "48": "Muğla", "49": "Muş", "50": "Nevşehir", "51": "Niğde", "52": "Ordu",
      "53": "Rize", "54": "Sakarya", "55": "Samsun", "56": "Siirt", "57": "Sinop", "58": "Sivas", "59": "Tekirdağ", "60": "Tokat",
      "61": "Trabzon", "62": "Tunceli", "63": "Şanlıurfa", "64": "Uşak", "65": "Van", "66": "Yozgat", "67": "Zonguldak", "68": "Aksaray",
      "69": "Bayburt", "70": "Karaman", "71": "Kırıkkale", "72": "Batman", "73": "Şırnak", "74": "Bartın", "75": "Ardahan", "76": "Iğdır",
      "77": "Yalova", "78": "Karabük", "79": "Kilis", "80": "Osmaniye", "81": "Düzce"}
EG = {"ilkogretim": "İlköğretim", "ortaogretim": "Lise", "onlisans": "Önlisans", "lisans": "Lisans", "yukseklisans": "Yüksek lisans", "doktora": "Doktora"}
TUR = {"memur": "Memur", "sozlesmeli": "Sözleşmeli", "isci": "İşçi", "akademik": "Akademik", "kolluk": "Askerî/Kolluk"}
AY = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
e = lambda s: html.escape(str(s or ""), quote=False)


def tarih(s):
    try:
        y, m, g = str(s)[:10].split("-")
        return f"{int(g)} {AY[int(m)]}"
    except Exception:
        return ""


def gonder(metin):
    for deneme in range(3):
        r = requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", timeout=20, json={
            "chat_id": KANAL, "text": metin, "parse_mode": "HTML", "disable_web_page_preview": True})
        if r.status_code == 429:
            time.sleep(int(r.json().get("parameters", {}).get("retry_after", 5)) + 1)
            continue
        if not r.ok:
            print("Telegram hata:", r.status_code, r.text[:200])
        return r.ok
    return False


def ilan_mesaji(i):
    iller = ", ".join(IL.get(x, x) for x in (i.get("iller") or [])[:4]) or "Türkiye geneli"
    if len(i.get("iller") or []) > 4:
        iller += f" +{len(i['iller']) - 4}"
    eg = ", ".join(EG.get(x, x) for x in (i.get("egitim") or []))
    kpss = ", ".join(k["tur"] + (f" ≥{k['min']}" if k.get("min") else "") for k in (i.get("kpss") or []) if k.get("tur"))
    satirlar = [f"🆕 <b>{e(i['baslik'])}</b>"]
    if i.get("kurum"):
        satirlar.append(f"🏛 {e(i['kurum'])}")
    satirlar.append(f"📍 {e(iller)}" + (f" · {e(TUR[i['tur']])}" if i.get("tur") in TUR else "") + (f" · {i['kadro']} kadro" if i.get("kadro") else ""))
    if eg or kpss:
        satirlar.append("🎓 " + " · ".join(x for x in [e(eg), f"KPSS {e(kpss)}" if kpss else ("KPSS şartı yok" if i.get("kpssGerekli") is False else "")] if x))
    if i.get("sonBasvuru"):
        satirlar.append(f"⏳ Son başvuru: <b>{tarih(i['sonBasvuru'])}</b>")
    satirlar.append(f"\n👉 <a href=\"{SITE}/ilan/{i['id']}.html\">Şartlar ve uygun muyum?</a>")
    return "\n".join(satirlar)


def main(eski_yol, yeni_yol):
    if not TOKEN:
        print("Telegram: token yok, atlandı")
        return
    yeni = json.load(open(yeni_yol, encoding="utf-8"))["ilanlar"]
    if os.environ.get("TELEGRAM_TANITIM"):
        acik = [i for i in yeni if not i.get("duyuru") and (i.get("sonBasvuru") or "9999") >= (datetime.now(timezone.utc) + timedelta(hours=3)).date().isoformat()]
        ok = gonder(
            "📢 <b>Aday Memur | Kamu İlanları</b>\n\n"
            "Kariyer Kapısı, ilan.gov.tr ve İŞKUR'daki kamu personel alımı ilanları tek kanalda.\n\n"
            "🆕 Yeni ilanlar yayımlandıkça buraya düşer\n"
            "⏰ Her sabah 09:00'da son günü gelen ilanlar\n"
            "🎯 KPSS puanına ve öğrenimine uygun ilanları görmek için siteye bak\n\n"
            f"Şu an <b>{len(acik)}</b> açık ilan var 👉 <a href=\"{SITE}/ilanlar/\">Tüm ilanlar</a>\n"
            f"📲 <a href=\"{PLAY}\">Android uygulaması</a> · 🌐 <a href=\"{SITE}\">adaymemur.com.tr</a>")
        print("Telegram tanıtım:", "gönderildi" if ok else "HATA")
    simdi = datetime.now(timezone.utc) + timedelta(hours=3)
    bugun = simdi.date().isoformat()
    aktif = [i for i in yeni if (i.get("sonBasvuru") or "9999") >= bugun and not i.get("duyuru")]
    try:
        eski_veri = json.load(open(eski_yol, encoding="utf-8"))["ilanlar"]
        eski = {x["id"] for x in eski_veri} | {a for x in eski_veri for a in x.get("ayni") or []}
    except Exception:
        eski = None

    if eski is not None and eski:
        taze = [i for i in aktif if i["id"] not in eski and not any(x in eski for x in i.get("ayni") or [])]
        taze.sort(key=lambda i: i.get("sonBasvuru") or "9999")
        for i in taze[:EN_FAZLA]:
            gonder(ilan_mesaji(i))
            time.sleep(3)
        if len(taze) > EN_FAZLA:
            gonder(f"➕ <b>{len(taze) - EN_FAZLA} yeni ilan daha</b>\n👉 <a href=\"{SITE}/ilanlar/\">Tüm güncel ilanlar</a>")
        print(f"Telegram: {min(len(taze), EN_FAZLA)} ilan gönderildi ({len(taze)} yeni)")
    else:
        print("Telegram: önceki veri yok, yeni ilan gönderilmedi")

    # Sabah özeti: bugün son günü olan ilanlar
    if simdi.hour == 9 and simdi.minute < 15:
        son = [i for i in aktif if (i.get("sonBasvuru") or "")[:10] == bugun]
        if son:
            liste = "\n".join(f"• <a href=\"{SITE}/ilan/{i['id']}.html\">{e(i['baslik'][:90])}</a>" for i in son[:25])
            ek = f"\n…ve {len(son) - 25} ilan daha" if len(son) > 25 else ""
            gonder(f"⏰ <b>Bugün son gün</b> ({len(son)} ilan)\n\n{liste}{ek}\n\n📲 Bildirim almak için: <a href=\"{PLAY}\">Aday Memur uygulaması</a>")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
