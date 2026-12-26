"""IndexNow: yeni ve değişen sayfaları Bing, Yandex ve diğer IndexNow arama motorlarına bildirir.

Anahtar dosyası site/<anahtar>.txt olarak yayınlanır (herkese açık olması gerekir, gizli değildir).
Önceki yayında anahtar dosyası yoksa sitemap'teki tüm adresler, varsa yalnızca yeni adresler
lastmod'u değişen adresler ve (yeni ya da değişen adres varsa) sık değişen liste sayfaları gönderilir.
Kullanım: python seo/indexnow.py _site https://adaymemur.com.tr /tmp/eski-sitemap.xml <onceki_anahtar_var:0|1>
"""
import json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

SIK = ("/", "/ilanlar/", "/ilanlar/yeni-eklenen-ilanlar.html", "/ilanlar/son-gunu-yaklasan-ilanlar.html")


def locs(p):
    try:
        return re.findall(r"<loc>([^<]+)</loc>", Path(p).read_text(encoding="utf-8"))
    except Exception:
        return []


def lastmodlar(p):
    try:
        return dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", Path(p).read_text(encoding="utf-8")))
    except Exception:
        return {}


def main(site, base, eski, onceki_anahtar):
    site = Path(site); base = base.rstrip("/")
    anahtarlar = [p for p in site.glob("*.txt") if re.fullmatch(r"[0-9a-f]{32}", p.stem) and p.read_text().strip() == p.stem]
    if not anahtarlar:
        print("IndexNow: anahtar dosyası yok"); return
    key = anahtarlar[0].stem
    yeni = locs(site / "sitemap.xml")
    simdi = datetime.now(timezone.utc)
    haftalik = simdi.weekday() == 0 and simdi.hour == 3 and simdi.minute < 15  # pazartesi 06:00 TSİ civarı tam liste
    if onceki_anahtar == "1" and os.environ.get("INDEXNOW_HEPSI") != "1" and not haftalik:
        once = set(locs(eski))
        farkli = [u for u in yeni if u not in once]
        # İçeriği güncellenen sayfalar (ör. genişletilen rehber): lastmod değiştiyse yeniden bildirilir.
        lm_eski, lm_yeni = lastmodlar(eski), lastmodlar(site / "sitemap.xml")
        farkli += [u for u in yeni if u in lm_eski and lm_yeni.get(u) and lm_yeni[u] != lm_eski[u] and u not in farkli]
        # Liste sayfaları yalnızca yeni ilan geldiğinde eklenir; her 15 dakikada boşuna bildirim yapılmaz.
        gonder = list(dict.fromkeys(farkli + [base + y for y in SIK])) if farkli else []
    else:
        gonder = yeni
    gonder = [u for u in gonder if u.startswith(base + "/")][:10000]
    if not gonder:
        print("IndexNow: gönderilecek adres yok"); return
    govde = {"host": urlparse(base).hostname, "key": key, "keyLocation": f"{base}/{key}.txt", "urlList": gonder}
    # Yayından hemen sonra anahtar dosyası CDN'e ulaşmamış olabilir (403); birkaç kez bekleyip yeniden dene.
    for deneme in range(4):
        try:
            r = urlopen(Request("https://api.indexnow.org/indexnow", data=json.dumps(govde).encode(),
                                headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "AdayMemur-IndexNow/1.0"}), timeout=30)
            print(f"IndexNow: {len(gonder)} adres gönderildi, yanıt {r.status}"); return
        except Exception as ex:
            print(f"IndexNow: deneme {deneme + 1} başarısız ({ex})")
            time.sleep(45)
    print("IndexNow: gönderilemedi")


if __name__ == "__main__":
    main(*sys.argv[1:5])
