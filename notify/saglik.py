"""Arıza uyarısı: bir ilan kaynağı uzun süre veri vermezse ya da site güncellenmezse yöneticiye e-posta gönderir.

  kontrol <eski saglik.json> <_site/data> <mesaj.json>   kaynak durumunu işler, data/saglik.json yazar
  gonder  <mesaj.json>                                   yayından SONRA çalışır; durum kaydedilmeden e-posta gitmesin
  site    <ilanlar.json adresi>                          Zamanlayıcı'dan çalışır; site 3 saattir güncellenmediyse uyarır
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

TR = timezone(timedelta(hours=3))
AD = {"kariyerkapisi": "Kariyer Kapısı", "ilangov": "ilan.gov.tr", "iskur": "İŞKUR"}
ESIK_SA = 6      # kaynak bu kadar saat veri vermezse uyar
TEKRAR_SA = 24   # sorun sürerse günde bir hatırlat
SITE_ESIK_SA = 3
ALICI = os.environ.get("GONDEREN", "selcukyuss@gmail.com")


def oku(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


def isle(eski, kaynaklar, simdi):
    """(yeni durum, gönderilecek mesajlar)"""
    yeni, mesaj = {}, []
    for k, d in kaynaklar.items():
        e, ad = eski.get(k) or {}, AD.get(k, k)
        if d.get("ok") and (d.get("adet") or 0) > 0:
            if e.get("uyari"):
                mesaj.append(f"✅ {ad} yeniden çalışıyor ({d['adet']} ilan).")
            yeni[k] = {"son": simdi.isoformat(timespec="seconds"), "uyari": None}
            continue
        son = e.get("son") or simdi.isoformat(timespec="seconds")
        uyari = e.get("uyari")
        sure = (simdi - datetime.fromisoformat(son)).total_seconds() / 3600
        if sure >= ESIK_SA and (not uyari or (simdi - datetime.fromisoformat(uyari)).total_seconds() / 3600 >= TEKRAR_SA):
            neden = d.get("hata") or "0 ilan döndü"
            mesaj.append(f"⚠️ {ad} yaklaşık {int(sure)} saattir veri vermiyor. Son başarılı tarama: {datetime.fromisoformat(son).astimezone(TR):%d.%m.%Y %H:%M}. Neden: {neden}")
            uyari = simdi.isoformat(timespec="seconds")
        yeni[k] = {"son": son, "uyari": uyari}
    return yeni, mesaj


def site_uyarisi(guncelleme, simdi):
    """Zamanlayıcı ~15 dk'da bir çalışır; aynı arıza için günde yaklaşık bir uyarı çıkar."""
    yas = (simdi - datetime.fromisoformat(guncelleme)).total_seconds() / 3600 - SITE_ESIK_SA
    return yas >= 0 and yas % 24 < 0.3


def eposta(konu, satirlar):
    anahtar = os.environ.get("BREVO_API_KEY")
    if not anahtar:
        print("Uyarı gönderilemedi: BREVO_API_KEY yok"); return
    html = "".join(f"<p>{escape(s)}</p>" for s in satirlar) + "<p style='color:#767D89;font-size:12px'>Bu, Aday Memur'un otomatik arıza uyarısıdır. Ayrıntı: github.com/sinekvalesii/adaymemurweb/actions</p>"
    ist = urllib.request.Request("https://api.brevo.com/v3/smtp/email", method="POST",
        headers={"api-key": anahtar, "Content-Type": "application/json"},
        data=json.dumps({"sender": {"name": "Aday Memur", "email": ALICI}, "to": [{"email": ALICI}], "subject": konu, "htmlContent": html}).encode())
    with urllib.request.urlopen(ist, timeout=30) as r:
        print("Uyarı e-postası:", r.status)


def main(a):
    simdi = datetime.now(TR)
    if a[0] == "kontrol":
        veri = Path(a[2])
        yeni, mesaj = isle(oku(a[1]), oku(veri / "kaynaklar.json").get("kaynaklar") or {}, simdi)
        (veri / "saglik.json").write_text(json.dumps(yeni), encoding="utf-8")
        Path(a[3]).write_text(json.dumps(mesaj, ensure_ascii=False), encoding="utf-8")
        print("Kaynak sağlığı:", "sorun yok" if all(not v["uyari"] for v in yeni.values()) and not mesaj else mesaj or "sorun sürüyor")
    elif a[0] == "gonder":
        mesaj = oku(a[1])
        if mesaj:
            eposta("Aday Memur: ilan kaynağı uyarısı", mesaj)
    elif a[0] == "site":
        with urllib.request.urlopen(urllib.request.Request(a[1], headers={"Cache-Control": "no-cache", "User-Agent": "adaymemur-saglik"}), timeout=60) as r:
            g = json.load(r)["guncelleme"]
        print("Son güncelleme:", g)
        if site_uyarisi(g, simdi):
            eposta("Aday Memur: site güncellenmiyor", [f"⚠️ adaymemur.com.tr en son {datetime.fromisoformat(g).astimezone(TR):%d.%m.%Y %H:%M} tarihinde güncellendi. Yeni ilanlar siteye düşmüyor olabilir."])


if __name__ == "__main__":
    main(sys.argv[1:])
