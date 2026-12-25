"""Google Indexing API: yeni iş ilanı sayfalarını (JobPosting) Google'a anında bildirir,
süresi dolup site haritasından çıkan ilan sayfalarını da "URL_DELETED" olarak bildirir.

Google bu API'yi yalnızca JobPosting ve BroadcastEvent içeren sayfalar için kabul eder; bu yüzden
yalnızca /ilan/*.html adresleri gönderilir. Günlük kota varsayılan 200 istektir.

Çalışması için (bir kez):
  1. GOOGLE_INDEX_SA (yoksa FCM_SA) gizli değişkenindeki hizmet hesabının Google Cloud projesinde
     "Web Search Indexing API" etkinleştirilir.
  2. Search Console > Ayarlar > Kullanıcılar ve izinler'de bu hizmet hesabının e-posta adresi
     adaymemur.com.tr mülküne "Sahip" olarak eklenir.
Ayarlanmamışsa betik sessizce çıkar; yayını hiçbir zaman bozmaz.

Kullanım: python seo/google_index.py _site https://adaymemur.com.tr /tmp/eski-sitemap.xml
"""
import json, os, re, sys
from pathlib import Path

KOTA = int(os.environ.get("GOOGLE_INDEX_KOTA", "90"))  # her çalıştırmada en fazla (15 dk'da bir çalışır, günlük 200'ü aşmamak için yeni ilan sayısı genelde düşüktür)
DURUM = Path(os.environ.get("GOOGLE_INDEX_DURUM", "/tmp/google-index-durum.json"))


def locs(p):
    try:
        return re.findall(r"<loc>([^<]+)</loc>", Path(p).read_text(encoding="utf-8"))
    except Exception:
        return []


def main(site, base, eski):
    sa = os.environ.get("GOOGLE_INDEX_SA") or os.environ.get("FCM_SA")
    if not sa:
        print("Google Indexing: hizmet hesabı yok, atlandı"); return
    site = Path(site); base = base.rstrip("/")
    once = locs(eski)
    if not once:
        print("Google Indexing: önceki site haritası yok, ilk çalıştırmada toplu gönderim yapılmaz"); return
    yeni = locs(site / "sitemap.xml")
    ilan = lambda u: u.startswith(base + "/ilan/")
    eklenen = [u for u in yeni if ilan(u) and u not in set(once)]
    # Site haritasından çıkan ilan: süresi doldu → Google'a kaldırıldı bildirimi (sayfa noindex olarak 30 gün durur)
    cikan = [u for u in once if ilan(u) and u not in set(yeni)]
    # API yalnızca JobPosting içeren sayfaları kabul eder
    def is_ilani(u):
        try:
            return '"JobPosting"' in (site / u[len(base) + 1:]).read_text(encoding="utf-8")
        except Exception:
            return False
    toplu = int(os.environ.get("GOOGLE_INDEX_TOPLU") or 0)
    if toplu:  # elle başlatılan toplu gönderim: daha önce bildirilememiş etkin ilanlar
        eklenen += [u for u in yeni if ilan(u) and u not in set(eklenen)]
    eklenen = [u for u in eklenen if is_ilani(u)]
    if toplu:
        eklenen = eklenen[:toplu]
    if not eklenen and not cikan:
        print("Google Indexing: değişiklik yok"); return
    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        kimlik = service_account.Credentials.from_service_account_info(
            json.loads(sa), scopes=["https://www.googleapis.com/auth/indexing"])
        oturum = AuthorizedSession(kimlik)
    except Exception as ex:
        print(f"Google Indexing: kimlik doğrulanamadı ({type(ex).__name__})"); return
    ok = hata = 0; son_hata = ""
    for u, tur in [(u, "URL_UPDATED") for u in eklenen] + [(u, "URL_DELETED") for u in cikan]:
        if ok + hata >= KOTA:
            break
        try:
            r = oturum.post("https://indexing.googleapis.com/v3/urlNotifications:publish", json={"url": u, "type": tur}, timeout=20)
        except Exception as ex:
            hata += 1; son_hata = type(ex).__name__; continue
        if r.status_code == 200:
            ok += 1
        else:
            hata += 1; son_hata = f"HTTP {r.status_code}: {r.text[:160]}"
            if r.status_code in (403, 429):
                break  # izin yok ya da kota doldu: kalanları denemenin anlamı yok
    print(f"Google Indexing: {len(eklenen)} yeni, {len(cikan)} kaldırılan ilan; {ok} gönderildi, {hata} hata" + (f" ({son_hata})" if son_hata else ""))
    if son_hata.startswith("HTTP 403"):
        print("Google Indexing: hizmet hesabını Search Console'da mülk sahibi olarak ekle ve Indexing API'yi etkinleştir (bkz. betik açıklaması)")


if __name__ == "__main__":
    try:
        main(*sys.argv[1:4])
    except Exception as ex:  # yayını asla bozma
        print(f"Google Indexing: atlandı ({type(ex).__name__}: {ex})")
