"""Arama motorları için statik sayfalar üretir.

_site/data/ilanlar.json'dan:
  ilan/<id>.html        her ilan için okunabilir sayfa (+ JobPosting, uygunsa)
  ilanlar/index.html    tüm aktif ilanlar
  ilanlar/<il>.html     il başına liste ("İstanbul memur alımı ilanları")
  ilanlar/<tur>.html    kadro türü başına liste
  sitemap.xml, robots.txt
Kullanım: python seo/olustur.py _site https://kullanici.github.io/depo
"""
import html, json, re, sys, unicodedata
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

IL = {"01":"Adana","02":"Adıyaman","03":"Afyonkarahisar","04":"Ağrı","05":"Amasya","06":"Ankara","07":"Antalya","08":"Artvin","09":"Aydın","10":"Balıkesir","11":"Bilecik","12":"Bingöl","13":"Bitlis","14":"Bolu","15":"Burdur","16":"Bursa","17":"Çanakkale","18":"Çankırı","19":"Çorum","20":"Denizli","21":"Diyarbakır","22":"Edirne","23":"Elazığ","24":"Erzincan","25":"Erzurum","26":"Eskişehir","27":"Gaziantep","28":"Giresun","29":"Gümüşhane","30":"Hakkari","31":"Hatay","32":"Isparta","33":"Mersin","34":"İstanbul","35":"İzmir","36":"Kars","37":"Kastamonu","38":"Kayseri","39":"Kırklareli","40":"Kırşehir","41":"Kocaeli","42":"Konya","43":"Kütahya","44":"Malatya","45":"Manisa","46":"Kahramanmaraş","47":"Mardin","48":"Muğla","49":"Muş","50":"Nevşehir","51":"Niğde","52":"Ordu","53":"Rize","54":"Sakarya","55":"Samsun","56":"Siirt","57":"Sinop","58":"Sivas","59":"Tekirdağ","60":"Tokat","61":"Trabzon","62":"Tunceli","63":"Şanlıurfa","64":"Uşak","65":"Van","66":"Yozgat","67":"Zonguldak","68":"Aksaray","69":"Bayburt","70":"Karaman","71":"Kırıkkale","72":"Batman","73":"Şırnak","74":"Bartın","75":"Ardahan","76":"Iğdır","77":"Yalova","78":"Karabük","79":"Kilis","80":"Osmaniye","81":"Düzce"}
TUR = {"memur": ("Memur", "memur-alimi"), "sozlesmeli": ("Sözleşmeli personel", "sozlesmeli-personel-alimi"),
       "isci": ("İşçi", "isci-alimi"), "akademik": ("Akademik personel", "akademik-personel-alimi"),
       "kolluk": ("Askerî / kolluk", "polis-asker-alimi"), "diger": ("Diğer", "diger-kamu-ilanlari")}
EG = {"ilkogretim": "İlköğretim", "ortaogretim": "Ortaöğretim (lise)", "onlisans": "Önlisans", "lisans": "Lisans",
      "yukseklisans": "Yüksek lisans", "doktora": "Doktora"}
EG_SCHEMA = {"ilkogretim": "high school", "ortaogretim": "high school", "onlisans": "associate degree",
             "lisans": "bachelor degree", "yukseklisans": "postgraduate degree", "doktora": "postgraduate degree"}
AY = ["", "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
PLAY = "https://play.google.com/store/apps/details?id=com.selcukyus.adaymemur"
# Sık aranan unvan/alan sayfaları: (slug, başlık, başlık+unvanlarda aranacak katlanmış ifade)
ANAHTAR = [
    ("zabita-memuru-alimi", "Zabıta memuru alımı", r"zabita"),
    ("guvenlik-gorevlisi-alimi", "Güvenlik görevlisi alımı", r"guvenlik gorevli|koruma ve guvenlik|ozel guvenlik"),
    ("vhki-veri-hazirlama-alimi", "VHKİ (veri hazırlama ve kontrol işletmeni) alımı", r"veri hazirlama|vhki"),
    ("buro-personeli-alimi", "Büro personeli alımı", r"buro personel|buro memuru|sekreter"),
    ("temizlik-personeli-alimi", "Temizlik personeli alımı", r"temizlik"),
    ("saglik-personeli-alimi", "Sağlık personeli alımı (hemşire, ebe, sağlık teknikeri)", r"hemsire|ebe\b|saglik personel|saglik teknik|saglik memuru|tibbi|eczaci|hekim|fizyoterapist|diyetisyen|ebe "),
    ("polis-bekci-asker-alimi", "Polis, bekçi ve asker alımı", r"polis|bekci|jandarma|astsubay|uzman erbas|subay|sozlesmeli er"),
    ("itfaiye-eri-alimi", "İtfaiye eri alımı", r"itfaiye"),
    ("sofor-alimi", "Şoför alımı", r"sofor|surucu"),
    ("muhendis-alimi", "Mühendis alımı", r"muhendis"),
    ("tekniker-teknisyen-alimi", "Tekniker ve teknisyen alımı", r"tekniker|teknisyen"),
    ("ogretim-uyesi-alimi", "Öğretim üyesi ve öğretim görevlisi alımı", r"ogretim uyesi|ogretim gorevlisi|ogretim elemani|doktor ogretim"),
    ("arastirma-gorevlisi-alimi", "Araştırma görevlisi alımı", r"arastirma gorevlisi"),
    ("avukat-alimi", "Avukat alımı", r"avukat"),
    ("bilisim-personeli-alimi", "Bilişim personeli alımı", r"bilisim|yazilim|bilgisayar|programci|sistem uzman"),
    ("uzman-yardimcisi-alimi", "Uzman yardımcısı ve müfettiş yardımcısı alımı", r"uzman yardimcisi|mufettis yardimcisi|denetci yardimcisi"),
    ("belediye-personel-alimi", "Belediye personel alımı", r"belediye"),
    ("universite-personel-alimi", "Üniversite personel alımı", r"universite"),
]
e = lambda s: html.escape(str(s or ""), quote=True)


def slug(s):
    s = s.replace("ı", "i").replace("İ", "i").lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def katla(s):
    s = (s or "").replace("ı", "i").replace("İ", "i").replace("I", "i").lower()
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s)


def tarih(s):
    try:
        d = date.fromisoformat(str(s)[:10]); return f"{d.day} {AY[d.month]} {d.year}"
    except Exception:
        return ""


def kalan(s):
    try:
        return (date.fromisoformat(str(s)[:10]) - date.today()).days
    except Exception:
        return None


CSS = """*{box-sizing:border-box}body{margin:0;font:16px/1.6 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#15181d;background:#f6f7f9}
a{color:#0b57d0}header{background:#15181d;color:#fff;padding:14px 20px}header a{color:#fff;text-decoration:none;font-weight:700}
header span{color:#ffd84d}main{max-width:820px;margin:0 auto;padding:20px}h1{font-size:1.6rem;line-height:1.25;margin:.2em 0 .4em}
.kurum{color:#5b6270;margin:0 0 12px}.kutu{background:#fff;border:1px solid #e3e6eb;border-radius:14px;padding:18px;margin:14px 0}
.bilgi{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}.bilgi div span{display:block;color:#5b6270;font-size:.85rem}
.metin{white-space:pre-wrap}.btn{display:inline-block;padding:12px 18px;border-radius:12px;font-weight:700;text-decoration:none;margin:4px 6px 4px 0}
.b1{background:#ffd84d;color:#15181d}.b2{background:#15181d;color:#fff}.not{color:#5b6270;font-size:.88rem}
ul.l{list-style:none;padding:0;margin:0}ul.l li{background:#fff;border:1px solid #e3e6eb;border-radius:12px;padding:12px 14px;margin:8px 0}
ul.l li a{font-weight:600;text-decoration:none;color:#15181d}ul.l small{display:block;color:#5b6270}
.etiket{display:flex;flex-wrap:wrap;gap:8px}.etiket a{background:#fff;border:1px solid #e3e6eb;border-radius:20px;padding:4px 12px;text-decoration:none;color:#15181d;font-size:.9rem}
.kutu h2{margin:0 0 .4em;font-size:1.15rem}footer{max-width:820px;margin:0 auto;padding:20px;color:#5b6270;font-size:.85rem}"""


def sayfa(base, yol, baslik, aciklama, govde, ek_head=""):
    url = f"{base}/{yol}"
    kok = "../" if "/" in yol else ""
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title><meta name="description" content="{e(aciklama)}"><link rel="canonical" href="{e(url)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Aday Memur"><meta property="og:title" content="{e(baslik)}">
<meta property="og:description" content="{e(aciklama)}"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(base)}/og.png">
<meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{kok}favicon.svg"><meta name="theme-color" content="#15181d">
<style>{CSS}</style>{ek_head}</head><body><header><a href="{kok}./">Aday<span>Memur</span></a></header><main>{govde}</main>
<footer>Aday Memur bağımsız bir uygulamadır; hiçbir kamu kurumuyla bağlantısı yoktur ve başvuru almaz. Bilgiler resmî kaynaklardan derlenir; başvurmadan önce resmî ilanı oku.<br>
<a href="{kok}ilanlar/">Tüm ilanlar</a> · <a href="{PLAY}">Android uygulaması</a> · Yapan: selcukyus</footer></body></html>"""


def iller(i):
    return ", ".join(IL.get(x, x) for x in (i.get("iller") or [])) or "Türkiye geneli"


def satir(i, kok):
    k = kalan(i.get("sonBasvuru"))
    son = f"Son başvuru {tarih(i['sonBasvuru'])}" + (f" · {k} gün kaldı" if k and k > 0 else " · son gün bugün" if k == 0 else "") if i.get("sonBasvuru") else ""
    alt = " · ".join(x for x in [i.get("kurum"), iller(i), son] if x)
    return f'<li><a href="{kok}ilan/{e(i["id"])}.html">{e(i["baslik"])}</a><small>{e(alt)}</small></li>'


def jobposting(i, metin):
    unv = [u for u in (i.get("unvanlar") or []) if u]
    if i.get("duyuru") or len(set(unv)) != 1 or len(metin) < 200 or not i.get("kurum"):
        return ""
    k = kalan(i.get("sonBasvuru"))
    if k is not None and k < 0:
        return ""
    yer = {"@type": "Place", "address": {"@type": "PostalAddress", "addressCountry": "TR"}}
    if len(i.get("iller") or []) == 1:
        yer["address"]["addressRegion"] = IL.get(i["iller"][0], "")
    d = {"@context": "https://schema.org/", "@type": "JobPosting", "title": unv[0],
         "description": "<p>" + html.escape(metin).replace("\n\n", "</p><p>").replace("\n", "<br>") + "</p>",
         "datePosted": str(i.get("yayin") or i.get("eklenme") or date.today())[:10],
         "hiringOrganization": {"@type": "Organization", "name": i["kurum"]},
         "jobLocation": yer, "directApply": False, "identifier": {"@type": "PropertyValue", "name": "Aday Memur", "value": i["id"]},
         "employmentType": "FULL_TIME" if i.get("tur") in ("memur", "akademik", "kolluk") else "OTHER"}
    if i.get("sonBasvuru"):
        d["validThrough"] = str(i["sonBasvuru"])[:10] + "T23:59:00+03:00"
    eg = [EG_SCHEMA[x] for x in (i.get("egitim") or []) if x in EG_SCHEMA]
    if eg:
        d["educationRequirements"] = {"@type": "EducationalOccupationalCredential", "credentialCategory": eg[0]}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def ilan_sayfasi(i, metin, base):
    k = kalan(i.get("sonBasvuru"))
    son = (tarih(i["sonBasvuru"]) + (f" ({k} gün kaldı)" if k and k > 0 else " (son gün bugün)" if k == 0 else " (süresi doldu)" if k is not None and k < 0 else "")) if i.get("sonBasvuru") else "İlan metninde"
    kpss = ", ".join(f"{x['tur']} ≥ {x['min']}" if x.get("min") else x["tur"] for x in (i.get("kpss") or []) if x.get("tur")) or ("Gerekli" if i.get("kpssGerekli") else "Belirtilmemiş")
    eg = ", ".join(EG.get(x, x) for x in (i.get("egitim") or [])) or "İlan metninde"
    unv = list(dict.fromkeys(i.get("unvanlar") or []))
    bilgi = [("Kurum", i.get("kurum")), ("Kadro yeri", iller(i)), ("Kadro türü", TUR.get(i.get("tur"), ("",))[0]),
             ("Kadro sayısı", i.get("kadro")), ("Öğrenim", eg), ("KPSS", kpss),
             ("Başvuru başlangıcı", tarih(i.get("basvuruBaslangic")) if i.get("basvuruBaslangic") else None), ("Son başvuru", son),
             ("Süre uzatımı", f"{tarih((i.get('uzatma') or {}).get('eski')) or 'Önceki tarih'} → {tarih(i['uzatma']['yeni'])}" if (i.get("uzatma") or {}).get("yeni") else None)]
    govde = f"""<h1>{e(i['baslik'])}</h1><p class="kurum">{e(i.get('kurum'))} · {e(iller(i))}</p>
{''.join(f'<div class="kutu" style="border-left:4px solid #b3261e"><b>{"⚠ Bu ilanla ilgili iptal duyurusu yayımlandı" if d.get("tip") == "iptal" else "Bu ilan için düzeltme duyurusu yayımlandı"}</b> ({e(tarih(d.get("tarih")))}). Duyuru ilanın tamamını ya da bazı kadroları kapsayabilir. <a href="{e(d.get("url"))}" rel="nofollow noopener" target="_blank">Duyuruyu aç ↗</a></div>' for d in (i.get("duyurular") or []))}
{'<div class="kutu"><b>Bu bir duyurudur.</b> Yeni bir başvuru ilanı değildir; kurumun daha önce yayımladığı bir ilanla ilgilidir.</div>' if i.get("duyuru") else ''}
<div class="kutu bilgi">{''.join(f'<div><span>{e(a)}</span><b>{e(b)}</b></div>' for a, b in bilgi if b)}</div>
<p><a class="btn b1" href="{e(i.get('url'))}" rel="nofollow noopener" target="_blank">Resmî ilanı aç ↗</a>
<a class="btn b2" href="../#/ilan/{e(i['id'])}">Uygun muyum? Kontrol et</a></p>
{f'<div class="kutu"><h2>Unvanlar</h2><p>{e(", ".join(unv[:40]))}{"…" if len(unv) > 40 else ""}</p></div>' if unv else ''}
<div class="kutu"><h2>İlan özeti</h2><div class="metin">{e(metin or i.get('ozet') or 'Ayrıntılar resmî ilan metnindedir.')}</div>
<p class="not">Özet resmî metinden otomatik çıkarılmıştır ve hata içerebilir. Başvurmadan önce şartları kurumun resmî ilanından doğrula.</p></div>
<div class="kutu"><b>Bu tür ilanları kaçırma.</b> KPSS puanına ve öğrenimine uygun yeni ilanlar çıktığında bildirim al.<br>
<a class="btn b1" href="{PLAY}">Google Play'den indir</a> <a class="btn b2" href="../#/kayit">Sitede ücretsiz hesap aç</a></div>"""
    ozet = re.sub(r"\s+", " ", f"{i.get('kurum') or ''} {iller(i)} {i['baslik']}. Son başvuru: {son}. KPSS: {kpss}. Öğrenim: {eg}.").strip()
    return sayfa(base, f"ilan/{i['id']}.html", f"{i['baslik']} | Aday Memur", ozet[:158], govde, jobposting(i, metin))


def liste_sayfasi(base, yol, h1, aciklama, ilanlar, gezinti):
    govde = f"<h1>{e(h1)}</h1><p class='kurum'>{e(aciklama)}</p>{gezinti}<ul class='l'>{''.join(satir(i, '../') for i in ilanlar)}</ul>" if ilanlar else \
        f"<h1>{e(h1)}</h1><p>Şu an aktif ilan yok. Yeni ilan çıkınca haber almak için <a href='{PLAY}'>uygulamayı indir</a>.</p>{gezinti}"
    return sayfa(base, yol, f"{h1} | Aday Memur", aciklama[:158], govde)


def main(site, base):
    site = Path(site); base = base.rstrip("/")
    d = json.loads((site / "data/ilanlar.json").read_text(encoding="utf-8"))
    aktif = [i for i in d["ilanlar"] if (kalan(i.get("sonBasvuru")) is None or kalan(i.get("sonBasvuru")) >= 0)]
    yil = date.today().year
    (site / "ilan").mkdir(exist_ok=True); (site / "ilanlar").mkdir(exist_ok=True)
    url_listesi = [(f"{base}/", None), (f"{base}/ilanlar/", None)]
    jp = 0
    for i in aktif:
        p = site / "data/ilan" / f"{i['id']}.json"
        metin = json.loads(p.read_text(encoding="utf-8")).get("metin", "") if p.exists() else ""
        s = ilan_sayfasi(i, metin, base); jp += "JobPosting" in s
        (site / "ilan" / f"{i['id']}.html").write_text(s, encoding="utf-8")
        url_listesi.append((f"{base}/ilan/{i['id']}.html", str(i.get("eklenme") or "")[:10]))
    il_say = {}
    for i in aktif:
        for x in i.get("iller") or []:
            il_say.setdefault(x, []).append(i)
    tur_say = {}
    for i in aktif:
        tur_say.setdefault(i.get("tur") or "diger", []).append(i)
    gez = ("<div class='kutu'><b>Kadro türüne göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{TUR[t][1]}.html'>{e(TUR[t][0])} ({len(tur_say[t])})</a>" for t in TUR if t in tur_say) +
        "</div><br><b>İle göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{slug(IL[k])}-memur-alimi.html'>{e(IL[k])} ({len(v)})</a>" for k, v in sorted(il_say.items(), key=lambda kv: IL.get(kv[0], "")) if k in IL) + "</div><br><b>Unvana göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{sl}.html'>{e(ad.split(' (')[0])}</a>" for sl, ad, _ in ANAHTAR) + "</div></div>")
    (site / "ilanlar/index.html").write_text(liste_sayfasi(base, "ilanlar/", f"Güncel kamu personel alımı ilanları {yil}",
        f"Başvurusu devam eden {len(aktif)} kamu ilanı: memur, sözleşmeli personel, işçi, polis ve akademik alımlar. KPSS şartları ve son başvuru tarihleriyle.", aktif, gez), encoding="utf-8")
    for k, v in il_say.items():
        if k not in IL: continue
        ad = IL[k]; yol = f"ilanlar/{slug(ad)}-memur-alimi.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} memur ve personel alımı ilanları {yil}",
            f"{ad} kadrolu {len(v)} güncel kamu ilanı: memur, sözleşmeli, işçi alımları. KPSS şartları, son başvuru tarihleri ve resmî ilan bağlantıları.", v, gez), encoding="utf-8")
        url_listesi.append((f"{base}/{yol}", None))
    for t, v in tur_say.items():
        if t not in TUR: continue
        ad, s = TUR[t]; yol = f"ilanlar/{s}.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} alımı ilanları {yil}",
            f"Başvurusu devam eden {len(v)} {ad.lower()} alımı ilanı. KPSS puan şartları, kadro yerleri ve son başvuru tarihleri.", v, gez), encoding="utf-8")
        url_listesi.append((f"{base}/{yol}", None))
    # Unvan / alan sayfaları (her zaman üretilir; ana sayfadaki "popüler aramalar" bağlantıları bunlara gider)
    ilan_aktif = [i for i in aktif if not i.get("duyuru")]
    for sl, ad, rx in ANAHTAR:
        r_ = re.compile(rx)
        v = [i for i in ilan_aktif if r_.search(katla(" ".join([i["baslik"], i.get("kurum") or "", " ".join(i.get("unvanlar") or [])])))]
        yol = f"ilanlar/{sl}.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} ilanları {yil}",
            (f"Başvurusu devam eden {len(v)} {ad.lower()} ilanı: kurum, kadro yeri, KPSS şartı ve son başvuru tarihleriyle. Resmî kaynaklardan otomatik derlenir." if v else
             f"{ad} ilanları resmî kaynaklardan her 15 dakikada taranır. Şu an açık ilan yoksa yeni ilan çıktığında bildirim almak için uygulamayı indir."), v, gez), encoding="utf-8")
        url_listesi.append((f"{base}/{yol}", None))
    # Kurum sayfaları ("Sağlık Bakanlığı personel alımı" gibi aramalar) — en az 2 açık ilanı olan kurumlar
    kurumlar = defaultdict(list)
    for i in ilan_aktif:
        if i.get("kurum"):
            kurumlar[i["kurum"].strip()].append(i)
    (site / "kurum").mkdir(exist_ok=True)
    kurum_link = []
    for ad, v in sorted(kurumlar.items(), key=lambda kv: -len(kv[1])):
        if len(v) < 2 or not slug(ad):
            continue
        yol = f"kurum/{slug(ad)[:80]}.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} personel alımı ilanları {yil}",
            f"{ad} tarafından yayımlanan ve başvurusu devam eden {len(v)} ilan: kadrolar, KPSS şartları ve son başvuru tarihleri.", v, gez), encoding="utf-8")
        url_listesi.append((f"{base}/{yol}", None)); kurum_link.append((ad, yol, len(v)))
    # Tüm ilanlar sayfasına unvan ve kurum dizini ekle
    dizin = ("<div class='kutu'><b>Kuruma göre</b><div class='etiket'>" + "".join(f"<a href='../{y}'>{e(a)} ({n})</a>" for a, y, n in kurum_link[:40]) + "</div></div>") if kurum_link else ""
    idx = site / "ilanlar/index.html"
    idx.write_text(idx.read_text(encoding="utf-8").replace("<ul class='l'>", dizin + "<ul class='l'>", 1), encoding="utf-8")
    bugun = date.today().isoformat()
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "\n".join(f"<url><loc>{e(u)}</loc><lastmod>{m or bugun}</lastmod></url>" for u, m in url_listesi) + "\n</urlset>\n", encoding="utf-8")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"SEO: {len(aktif)} ilan sayfası ({jp} JobPosting), {len(il_say)} il, {len(tur_say)} tür, {len(ANAHTAR)} unvan, {len(kurum_link)} kurum, {len(url_listesi)} URL")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
