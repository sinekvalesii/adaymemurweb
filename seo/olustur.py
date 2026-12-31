"""Arama motorları için statik sayfalar üretir.

_site/data/ilanlar.json'dan:
  ilan/<id>.html        her ilan için okunabilir sayfa (+ JobPosting, uygunsa)
  ilanlar/index.html    tüm aktif ilanlar
  ilanlar/<il>.html     il başına liste ("İstanbul memur alımı ilanları")
  ilanlar/<tur>.html    kadro türü başına liste
  sitemap.xml, robots.txt
Kullanım: python seo/olustur.py _site https://kullanici.github.io/depo
"""
import base64, hashlib, html, json, re, sys, unicodedata
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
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
    ("vhki-veri-hazirlama-alimi", "VHKİ veri hazırlama ve kontrol işletmeni alımı", r"veri hazirlama|vhki"),
    ("buro-personeli-alimi", "Büro personeli alımı", r"buro personel|buro memuru|sekreter"),
    ("temizlik-personeli-alimi", "Temizlik personeli alımı", r"temizlik"),
    ("saglik-personeli-alimi", "Sağlık personeli alımı: hemşire, ebe, tekniker", r"hemsire|ebe\b|saglik personel|saglik teknik|saglik memuru|tibbi|eczaci|hekim|fizyoterapist|diyetisyen|ebe "),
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
    ("hemsire-alimi", "Hemşire ve ebe alımı", r"hemsire|\bebe\b"),
    ("ogretmen-alimi", "Öğretmen alımı", r"ogretmen"),
    ("infaz-koruma-memuru-alimi", "İnfaz ve koruma memuru alımı", r"infaz"),
    ("polis-alimi", "Polis alımı", r"\bpolis"),
    ("jandarma-astsubay-uzman-erbas-alimi", "Jandarma, astsubay ve uzman erbaş alımı", r"jandarma|astsubay|uzman erbas|sahil guvenlik"),
    ("adliye-personeli-alimi", "Zabıt kâtibi, mübaşir, adliye personeli alımı", r"zabit katibi|mubasir|adliye|icra katibi|adalet bakanligi"),
    ("psikolog-sosyal-calismaci-alimi", "Psikolog ve sosyal çalışmacı alımı", r"psikolog|sosyal calismaci|cocuk gelisimci"),
    ("asci-garson-alimi", "Aşçı ve garson alımı", r"asci|garson|bulasik"),
    ("bekci-alimi", "Bekçi ve çarşı-mahalle bekçisi alımı", r"bekci"),
]
e = lambda s: html.escape(str(s or ""), quote=True)
NOINDEX = '<meta name="robots" content="noindex, follow">'
# İlan sayfalarından il, kurum ve tür sayfalarına iç bağlantı için (main() doldurur)
BAG = {"il": set(), "kurum": {}}
# Rehber sayfalarının içeriğinin son değiştiği gün (site haritasında lastmod; her yayında bugünün tarihi verilmez)
from rehber_ek import EK_REHBERLER, EK_TARIH
from rehber_ek2 import EK_REHBERLER2, EK2_TARIH
from rehber_ek3 import EK_REHBERLER3, EK3_TARIH
from rehber_ek4 import EK_REHBERLER4, EK4_TARIH
from rehber_ek5 import EK_REHBERLER5, EK5_TARIH
from hesaplama import HESAPLAYICILAR, HESAP_TARIH, HESAP_CSS, _uygulama, _anahtar

REHBER_TARIH = {"aday-memur-nedir.html": "2026-12-26", "memur-olma-sartlari.html": "2026-12-30", "4a-4b-4c-4d-nedir.html": "2026-12-27",
                "kariyer-kapisi-basvuru-nasil-yapilir.html": "2026-12-23", "kpss-puan-turleri.html": "2026-12-28",
                "kpss-tercih-nasil-yapilir.html": "2026-12-29", "kpss-olmadan-memur-olunur-mu.html": "2026-12-31",
                "sozlesmeli-personel-4b-nedir.html": "2026-12-27", **EK_TARIH, **EK2_TARIH, **EK3_TARIH, **EK4_TARIH, **EK5_TARIH, **HESAP_TARIH,
                "memur-disiplin-cezalari.html": "2026-12-28", "memurluktan-istifa.html": "2026-12-28", "memur-maasi-nasil-hesaplanir.html": "2026-12-31"}
# Article şeması için ilk yayın günleri (SEO_LOG.md). EK3/EK4 rehberleri Article şemasını kendisi ekler.
YAYIN = {"aday-memur-nedir.html": "2026-12-15", "memur-olma-sartlari.html": "2026-12-23", "4a-4b-4c-4d-nedir.html": "2026-12-23",
         "kariyer-kapisi-basvuru-nasil-yapilir.html": "2026-12-23", "kpss-puan-turleri.html": "2026-12-24", "kpss-tercih-nasil-yapilir.html": "2026-12-24",
         "kpss-olmadan-memur-olunur-mu.html": "2026-12-25", "sozlesmeli-personel-4b-nedir.html": "2026-12-27", **EK_TARIH, **EK2_TARIH}
# Başlık 60 karakteri geçerse arama sonucunda kesilmesin diye marka eki düşer
MARKA = " | Aday Memur"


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


# Durağan sayfalar sitenin kendi style.css dosyasını kullanır (aynı üst menü, alt sekme, kart, renk ve koyu tema).
# Buradakiler yalnızca bu sayfalara özgü ekler; renkler hep style.css değişkenlerinden gelir.
CSS = """main .kutu{background:var(--sheet);border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0;box-shadow:var(--golge);overflow-wrap:anywhere}
main{min-height:60vh}main p.kurum{font-size:15px;margin:0 0 14px}.kutu.bilgi{display:grid}.b1{background:var(--marker);color:#1B1E23;border-color:var(--marker)}.b2{background:var(--sheet);color:var(--ink);border-color:var(--ink)}
main .btn{min-height:46px;margin:4px 6px 4px 0;font-size:15px;padding:0 16px}ul.l{list-style:none;padding:0;margin:0}ul.l li{margin:0}.kutu ul.l .kart{box-shadow:none}
main .etiket{display:flex;flex-wrap:wrap;gap:8px;padding:0;border-radius:0;font-size:14px;margin-top:8px}.etiket a{background:var(--chip);border-radius:999px;padding:7px 14px;text-decoration:none;color:var(--ink);font-weight:600}
.kutu table{overflow-wrap:normal;min-width:440px}.kutu h2{margin:0 0 8px;font-size:18px}.kutu h3{margin:14px 0 4px;font-size:16px}.kutu p{margin:6px 0}.iz{font-size:13px;color:var(--ink3);margin:0 0 8px}.iz a{color:var(--ink2)}.uyari{border-left:4px solid var(--no)!important}
#kategori{scroll-margin-top:70px}#ub{display:none;position:fixed;left:10px;right:10px;bottom:10px;z-index:9;background:var(--ink);color:var(--paper);border-radius:14px;padding:10px 12px;gap:10px;align-items:center;box-shadow:0 6px 24px rgba(0,0,0,.25);font-size:14px}@media(max-width:760px){#ub{bottom:calc(72px + env(safe-area-inset-bottom))}}"""
SEKME = [("#/", "liste", "İlanlar"), ("#/uygun", "uygun", "Bana Uygun"), ("#/kayitli", "kayit", "Panelim"), ("#/tercih", "tercih", "Tercih"), ("#/gundem", "gundem", "Gündem"), ("#/profil", "hesap", "Hesabım")]
try:
    STIL_V = hashlib.md5((Path(__file__).parent.parent / "site" / "style.css").read_bytes()).hexdigest()[:8]
except Exception:
    STIL_V = "1"


def ik(ad, kok="../"):
    return f'<svg class="ik" aria-hidden="true"><use href="{kok}ikon.svg#{ad}"/></svg>'


def ust_menu(kok):
    k = kok or "./"
    return (f'<header class="ust"><a class="marka" href="{k}#/"><img src="{kok}favicon.svg" alt=""><b>Aday Memur</b></a><nav>'
            + "".join(f'<a href="{k}{h}"{" class=on" if n == 0 else ""}><i>{ik(i, kok)}</i><span>{ad}</span></a>' for n, (h, i, ad) in enumerate(SEKME))
            + f'</nav><a id="hesap" class="hesap" href="{k}#/giris">Giriş yap</a><button id="tema" aria-label="Tema">{ik("tema", kok)}</button></header>')


def ld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def sayfa(base, yol, baslik, aciklama, govde, ek_head="", iz=None):
    """iz: [(ad, yol), ...] ana sayfadan bu sayfaya kırıntı yolu (son öğe bu sayfa)."""
    url = f"{base}/{yol}"
    kok = "../" if "/" in yol else ""
    if len(baslik) > 60 and baslik.endswith(MARKA):
        baslik = baslik[:-len(MARKA)]
    if yol in YAYIN and '"@type": "Article"' not in ek_head:
        ek_head += ld({"@context": "https://schema.org", "@type": "Article", "headline": baslik.split(" | ")[0], "description": aciklama,
                       "inLanguage": "tr", "datePublished": YAYIN[yol], "dateModified": REHBER_TARIH.get(yol) or YAYIN[yol],
                       "mainEntityOfPage": url, "image": f"{base}/og.png", "author": {"@type": "Organization", "name": "Aday Memur", "url": f"{base}/"},
                       "publisher": {"@type": "Organization", "name": "Aday Memur", "url": f"{base}/"}})
    makale = '"@type": "Article"' in ek_head
    og_tur = ("article" + (f'"><meta property="article:modified_time" content="{e(REHBER_TARIH[yol])}' if yol in REHBER_TARIH else "")) if makale else "website"
    kirinti = ""
    if iz:
        adimlar = [("Ana sayfa", "")] + list(iz)
        ek_head += ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": n + 1, "name": ad, "item": f"{base}/{y}"} for n, (ad, y) in enumerate(adimlar)]})
        kirinti = "<div class='iz' role='navigation' aria-label='Konum'>" + " › ".join(
            (f"<a href='{kok}{e(y) or './'}'>{e(ad)}</a>" if n < len(adimlar) - 1 else f"<span>{e(ad)}</span>")
            for n, (ad, y) in enumerate(adimlar)) + "</div>"
    return f"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title><meta name="description" content="{e(aciklama)}"><link rel="canonical" href="{e(url)}">
<meta property="og:type" content="{og_tur}"><meta property="og:site_name" content="Aday Memur"><meta property="og:title" content="{e(baslik)}">
<meta property="og:description" content="{e(aciklama)}"><meta property="og:url" content="{e(url)}"><meta property="og:image" content="{e(base)}/og.png">
<meta property="og:locale" content="tr_TR"><meta name="twitter:card" content="summary_large_image"><link rel="icon" href="{kok}favicon.svg"><meta name="theme-color" content="#F4F6F9">
<link rel="alternate" type="application/rss+xml" title="Aday Memur ilanları" href="{e(base)}/rss.xml"><link rel="stylesheet" href="{kok}style.css?v={STIL_V}"><style>{CSS}</style>
<script>try{{var t=JSON.parse(localStorage.getItem("am_tema"));if(t===null)t=matchMedia("(prefers-color-scheme: dark)").matches;document.documentElement.classList.toggle("koyu",t);document.querySelector("meta[name=theme-color]").content=t?"#0F1115":"#F4F6F9"}}catch(e){{}}</script>{ek_head}</head><body>{ust_menu(kok)}<main>{kirinti}{govde}</main>
<footer>Aday Memur bağımsız bir uygulamadır; hiçbir kamu kurumuyla bağlantısı yoktur ve başvuru almaz. Bilgiler resmî kaynaklardan derlenir; başvurmadan önce resmî ilanı oku.<br>
<a href="{kok}ilanlar/">Tüm ilanlar</a> · <a href="{kok}ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="{kok}ilanlar/kpss-sartsiz-alimlar.html">KPSS şartsız alımlar</a> · <a href="{kok}kpss-takvimi.html">KPSS takvimi</a> · <a href="{kok}kpss-taban-puanlari.html">KPSS taban puanları</a> · <a href="{kok}kpss-puan-hesaplama.html">KPSS puan hesaplama</a> · <a href="{kok}memur-olma-sartlari.html">Memur olma şartları</a> · <a href="{kok}memur-maasi-nasil-hesaplanir.html">Memur maaşı hesaplama</a> · <a href="{kok}rehberler.html"><b>Tüm rehberler</b></a> · <a href="{PLAY}">Android uygulaması</a> · Yapım: selcukyus</footer><div id="ub"><b style="flex:1">Bu ilanları uygulamada takip et, yeni ilan çıkınca bildirim al</b><a id="ub-a" style="background:#ffd60a;color:#15181d;padding:8px 12px;border-radius:10px;font-weight:700;text-decoration:none">Aç</a><button id="ub-x" aria-label="Kapat" style="background:none;border:0;color:inherit;font-size:18px">×</button></div>
<script>(function(){{try{{if(!/Android/i.test(navigator.userAgent)||/; wv\\)/.test(navigator.userAgent)||localStorage.getItem("am_ub"))return;var b=document.getElementById("ub"),a=document.getElementById("ub-a");a.href="intent://"+location.host+location.pathname+"#Intent;scheme=https;package=com.selcukyus.adaymemur;S.browser_fallback_url="+encodeURIComponent("{PLAY}&referrer=utm_source%3Dsite%26utm_medium%3Dbanner")+";end";b.style.display="flex";document.getElementById("ub-x").onclick=function(){{b.style.display="none";try{{localStorage.setItem("am_ub","1")}}catch(e){{}}}};}}catch(e){{}}}})();</script>
<script>(function(){{var h=document.documentElement;document.getElementById("tema").onclick=function(){{var k=h.classList.toggle("koyu");try{{localStorage.setItem("am_tema",JSON.stringify(k))}}catch(e){{}}}};try{{if(Object.keys(localStorage).some(function(k){{return/^sb-.*-auth-token$/.test(k)}}))document.getElementById("hesap").textContent="Hesabım"}}catch(e){{}}}})();</script>
<script data-goatcounter="https://adaymemur.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script></body></html>"""


def iller(i):
    return ", ".join(IL.get(x, x) for x in (i.get("iller") or [])) or "Türkiye geneli"


def satir(i, kok):
    """Ana sayfadaki ilan kartıyla aynı görünüm."""
    k = kalan(i.get("sonBasvuru"))
    son = "" if k is None else "Süresi doldu" if k < 0 else "Son gün bugün" if k == 0 else f"{k} gün kaldı"
    bas = "".join(w[0] for w in [w for w in (i.get("kurum") or i["baslik"]).split() if len(w) > 2][:2]).replace("i", "İ").upper()
    yer = i.get("iller") or []
    yer = ", ".join(IL.get(x, x) for x in yer[:3]) + ("…" if len(yer) > 3 else "") if yer else "Türkiye geneli"
    tur = TUR.get(i.get("tur") or "diger", TUR["diger"])[0] if i.get("tur") != "diger" else ""
    cip = [tur, f"{i['kadro']} kadro" if i.get("kadro") else ""] + [f"{x['tur']} ≥ {x['min']}" if x.get("min") else x["tur"] for x in (i.get("kpss") or []) if x.get("tur")] + [EG.get(x, x) for x in (i.get("egitim") or [])]
    return (f'<li><a class="kart" href="{kok}ilan/{e(i["id"])}.html"><div class="ust1"><div class="logo">{e(bas)}</div><div><div class="kurum">{e(i.get("kurum"))}</div><div class="kurum">{e(yer)}</div></div></div>'
            f'<div class="bas">{e(i["baslik"])}</div><div class="cipler">{"".join(f"<span class=cip>{e(c)}</span>" for c in cip if c)}</div>'
            f'<div class="alt1"><span class="son{" acil" if k is not None and k <= 2 else ""}">{son}</span><span class="son">{("Son başvuru " + e(tarih(i["sonBasvuru"]))) if i.get("sonBasvuru") else ""}</span></div></a></li>')


JP_NEDEN = defaultdict(int)


def jp_neden(i, metin):
    """Bir ilana JobPosting eklenmeme nedeni (yalnızca günlük için)."""
    unv = set(u for u in (i.get("unvanlar") or []) if u)
    if i.get("duyuru"): return "duyuru"
    if not i.get("kurum"): return "kurum yok"
    if not unv: return "unvan yok"
    if len(unv) > 1: return "çok unvan"
    if len(metin) < 200: return "metin kısa, alan bilgisi yetersiz"
    return "süresi dolmuş"


def jp_aciklama(i, metin):
    """JobPosting açıklaması: ilan metni yeterince uzunsa o; değilse ilanın sayfada da görünen gerçek alanlarından kurulur.
    Hiçbir alan uydurulmaz; kurum, unvan ve son başvuru dışında en az iki bilgi yoksa boş döner."""
    if len(metin) >= 200:
        return "<p>" + html.escape(metin).replace("\n\n", "</p><p>").replace("\n", "<br>") + "</p>"
    unv = next(u for u in i["unvanlar"] if u)
    kpss = ", ".join(f"{x['tur']} en az {x['min']}" if x.get("min") else x["tur"] for x in (i.get("kpss") or []) if x.get("tur"))
    eg = ", ".join(EG.get(x, x) for x in (i.get("egitim") or []))
    satirlar = [("Kadro yeri", iller(i) if i.get("iller") else ""), ("Kadro türü", TUR.get(i.get("tur"), ("",))[0] if i.get("tur") in TUR and i.get("tur") != "diger" else ""),
                ("Kadro sayısı", i.get("kadro")), ("Öğrenim şartı", eg), ("KPSS şartı", kpss or ("KPSS puanı gerekli" if i.get("kpssGerekli") else ""))]
    satirlar = [(a, b) for a, b in satirlar if b]
    if len(satirlar) < 2:
        return ""
    gir = f"{i['kurum']} {unv} alımı yapıyor." + (f" Son başvuru tarihi {tarih(i['sonBasvuru'])}." if i.get("sonBasvuru") else "")
    ek = f"<p>{html.escape(metin or i.get('ozet') or '')}</p>" if (metin or i.get("ozet")) else ""
    return (f"<p>{html.escape(gir)}</p><ul>" + "".join(f"<li>{html.escape(a)}: {html.escape(str(b))}</li>" for a, b in satirlar) + "</ul>" + ek
            + "<p>Başvuru, ilanı veren kurumun resmî ilanında belirtilen yolla yapılır.</p>")


def jobposting(i, metin):
    unv = [u for u in (i.get("unvanlar") or []) if u]
    if i.get("duyuru") or len(set(unv)) != 1 or not i.get("kurum"):
        return ""
    k = kalan(i.get("sonBasvuru"))
    if k is not None and k < 0:
        return ""
    if len(metin) < 200 and not i.get("sonBasvuru"):
        return ""
    aciklama = jp_aciklama(i, metin)
    if not aciklama:
        return ""
    def yer(kod=None):
        adr = {"@type": "PostalAddress", "addressCountry": "TR"}
        if kod and IL.get(kod):
            adr["addressRegion"] = IL[kod]; adr["addressLocality"] = IL[kod]
        return {"@type": "Place", "address": adr}
    il_ = [x for x in (i.get("iller") or []) if x in IL]
    konum = [yer(x) for x in il_] if il_ else yer()
    if isinstance(konum, list) and len(konum) == 1:
        konum = konum[0]
    d = {"@context": "https://schema.org/", "@type": "JobPosting", "title": unv[0],
         "description": aciklama,
         "datePosted": str(i.get("yayin") or i.get("eklenme") or date.today())[:10],
         "hiringOrganization": {"@type": "Organization", "name": i["kurum"]},
         "jobLocation": konum, "directApply": False, "identifier": {"@type": "PropertyValue", "name": "Aday Memur", "value": i["id"]},
         "employmentType": "FULL_TIME" if i.get("tur") in ("memur", "akademik", "kolluk") else "OTHER"}
    if i.get("sonBasvuru"):
        d["validThrough"] = str(i["sonBasvuru"])[:10] + "T23:59:00+03:00"
    if isinstance(i.get("kadro"), int) and i["kadro"] > 0:
        d["totalJobOpenings"] = i["kadro"]
    eg = [EG_SCHEMA[x] for x in (i.get("egitim") or []) if x in EG_SCHEMA]
    if eg:
        d["educationRequirements"] = {"@type": "EducationalOccupationalCredential", "credentialCategory": eg[0]}
    return '<script type="application/ld+json">' + json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def ilan_basligi(i, k):
    b = re.sub(r"\s+", " ", i["baslik"]).strip()
    if not re.search(r"20\d\d", b) and i.get("sonBasvuru"):
        b += " " + str(i["sonBasvuru"])[:4]
    ek = (" – Son Başvuru " + tarih(i["sonBasvuru"])) if i.get("sonBasvuru") and (k is None or k >= 0) else ""
    if len(b) + len(ek) > 72:
        ek = " – Şartlar ve Başvuru" if len(b) <= 60 else ""
    return f"{b}{ek} | Aday Memur"


def ilan_sayfasi(i, metin, base, benzer=()):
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
{''.join(f'<div class="kutu" style="border-left:4px solid var(--no)"><b>{"Bu ilanla ilgili iptal duyurusu yayımlandı" if d.get("tip") == "iptal" else "Bu ilan için düzeltme duyurusu yayımlandı"}</b> ({e(tarih(d.get("tarih")))}). Duyuru ilanın tamamını ya da bazı kadroları kapsayabilir. <a href="{e(d.get("url"))}" rel="nofollow noopener" target="_blank">Duyuruyu aç {ik("dis")}</a></div>' for d in (i.get("duyurular") or []))}
{'<div class="kutu"><b>Bu bir duyurudur.</b> Yeni bir başvuru ilanı değildir; kurumun daha önce yayımladığı bir ilanla ilgilidir.</div>' if i.get("duyuru") else ''}
<div class="kutu bilgi">{''.join(f'<div><span>{e(a)}</span><b>{e(b)}</b></div>' for a, b in bilgi if b)}</div>
<p><a class="btn b1" href="{e(i.get('url'))}" rel="nofollow noopener" target="_blank">Resmî ilanı aç {ik("dis")}</a>
<a class="btn b2" href="../#/ilan/{e(i['id'])}">Uygun muyum? Kontrol et</a></p>
{f'<div class="kutu"><h2>Unvanlar</h2><p>{e(", ".join(unv[:40]))}{"…" if len(unv) > 40 else ""}</p></div>' if unv else ''}
<div class="kutu"><h2>İlan özeti</h2><div class="metin">{e(metin or i.get('ozet') or 'Ayrıntılar resmî ilan metnindedir.')}</div>
<p class="not">Özet resmî metinden otomatik çıkarılmıştır ve hata içerebilir. Başvurmadan önce şartları kurumun resmî ilanından doğrula.</p></div>
{ilgili_html(i)}
<div class="kutu"><b>Bu tür ilanları kaçırma.</b> KPSS puanına ve öğrenimine uygun yeni ilanlar çıktığında bildirim al.<br>
<a class="btn b1" href="{PLAY}">Google Play'den indir</a> <a class="btn b2" href="../#/kayit">Sitede ücretsiz hesap aç</a></div>
{f'<div class="kutu"><h2>Benzer güncel ilanlar</h2><ul class="l">{"".join(satir(x, "../") for x in benzer)}</ul></div>' if benzer else ''}"""
    if k is not None and k < 0:
        govde = f'<div class="kutu uyari"><b>Bu ilanın başvuru süresi {e(tarih(i["sonBasvuru"]))} tarihinde doldu.</b> Aşağıda başvurusu devam eden benzer ilanlar var; <a href="../ilanlar/">tüm güncel ilanlar</a>.</div>' + govde
    t_ad, t_slug = TUR.get(i.get("tur") or "diger", TUR["diger"])
    iz = [("Tüm ilanlar", "ilanlar/"), (f"{t_ad} alımı", f"ilanlar/{t_slug}.html"), (i["baslik"][:70], f"ilan/{i['id']}.html")]
    kurum_ = i.get('kurum') or ''
    if kurum_ and katla(kurum_) in katla(i['baslik']):
        kurum_ = ""  # başlık kurumu zaten içeriyorsa açıklamada iki kez yazılmasın
    ozet = re.sub(r"\s+", " ", f"{kurum_} {iller(i)} {i['baslik']}. Son başvuru: {son}. KPSS: {kpss}. Öğrenim: {eg}.").strip()
    # Süresi dolan ilan dizinden çıkar (Google süresi geçmiş iş ilanlarının kaldırılmasını ister); sayfa 30 gün durur, bağlantıları izlenir.
    return sayfa(base, f"ilan/{i['id']}.html", ilan_basligi(i, k), ozet[:158], govde, NOINDEX if (k is not None and k < 0) else jobposting(i, metin), iz)


def ilgili_html(i):
    """İlanın il, kurum, kadro türü ve öğrenim sayfalarına bağlantılar (yalnızca var olan sayfalar)."""
    l = []
    t = i.get("tur") or "diger"
    if t in TUR and t in BAG.get("tur", ()):
        l.append((f"../ilanlar/{TUR[t][1]}.html", f"{TUR[t][0]} alımı ilanları"))
    for x in (i.get("iller") or [])[:6]:
        if x in BAG["il"] and x in IL:
            l.append((f"../ilanlar/{slug(IL[x])}-memur-alimi.html", f"{IL[x]} memur alımı"))
    ky = BAG["kurum"].get((i.get("kurum") or "").strip())
    if ky:
        l.append((f"../{ky}", f"{i['kurum']} ilanları"))
    for x in (i.get("egitim") or []):
        y = {"ortaogretim": "lise-mezunu-memur-alimi", "onlisans": "onlisans-mezunu-memur-alimi", "lisans": "lisans-mezunu-memur-alimi"}.get(x)
        if y and BAG.get("egitim_" + x):
            l.append((f"../ilanlar/{y}.html", f"{EG[x]} mezunu alımları"))
    return ("<div class='kutu'><h2>Bu ilanla ilgili</h2><div class='etiket'>" + "".join(f"<a href='{a}'>{e(b)}</a>" for a, b in dict.fromkeys(l)) + "</div></div>") if l else ""


def sss_html(sss):
    return ("<div class='kutu'><h2>Sık sorulan sorular</h2>" + "".join(f"<h3>{e(q)}</h3><p>{a}</p>" for q, a in sss) + "</div>") if sss else ""


def liste_sayfasi(base, yol, h1, aciklama, ilanlar, gezinti, giris="", sss=(), baslik=None):
    kok = "../" if "/" in yol else ""
    giris = f"<div class='kutu'>{giris}</div>" if giris else ""
    # Önce ilanlar, sonra kategori gezintisi: ziyaretçi listeyi görmek için etiket yığınını geçmek zorunda kalmasın
    ust = f"<p><a class='btn b1' href='{kok or './'}#/'>{ik("ara", kok)} Ara ve filtrele</a><a class='btn b2' href='#kategori'>Kategoriler {ik("asagi", kok)}</a></p>"
    govde = f"<h1>{e(h1)}</h1><p class='kurum'>{e(aciklama)}</p>{ust}<h2>Başvurusu açık ilanlar ({len(ilanlar)})</h2><ul class='l'>{''.join(satir(i, kok) for i in ilanlar)}</ul>{giris}<div id='kategori'></div>{gezinti}{sss_html(sss)}" if ilanlar else \
        f"<h1>{e(h1)}</h1><p>Şu an bu başlıkta başvurusu açık ilan yok. Yeni ilan çıkınca haber almak için <a href='{PLAY}'>uygulamayı indir</a> ya da <a href='{kok}ilanlar/'>tüm güncel ilanlara</a> bak.</p>{giris}{gezinti}{sss_html(sss)}"
    iz = [("Tüm ilanlar", "ilanlar/")] + ([(h1, yol)] if yol != "ilanlar/" else [])
    # Açık ilanı olmayan liste sayfası boş/ince içerik sayılır: dizine eklenmez ama bağlantıları izlenir.
    return sayfa(base, yol, baslik or f"{h1} | Aday Memur", aciklama[:158], govde, "" if ilanlar else NOINDEX, iz=iz)


# Arama hacmi yüksek konu sayfaları: (yol, h1, sayfa başlığı, açıklama, giriş metni, SSS, süzgeç)
def _kpssli(i):
    return bool(i.get("kpssGerekli") or i.get("kpss"))


def _egitimli(dz):
    return lambda i: dz in (i.get("egitim") or [])


KPSS_SSS = [
    ("KPSS puanı ne kadar süre geçerlidir?",
     "KPSS puanları genellikle sonuçların açıklandığı tarihten itibaren iki yıl geçerlidir. Her ilan hangi yılın puanını kabul ettiğini metninde yazar; başvurmadan önce resmî ilandaki puan yılına bak."),
    ("Hangi KPSS puan türü istenir?",
     "Lise mezunları için P94, önlisans mezunları için P93, lisans mezunları için çoğunlukla P3 puan türü istenir. Bazı kadrolar farklı puan türü (ör. P1, P2, P10) ister; ilan sayfalarında puan türü ve en düşük puan ayrı ayrı yazılıdır. Ayrıntı için <a href='../kpss-puan-turleri.html'>KPSS puan türleri</a> rehberine bak."),
]
LANDING = [
    ("ilanlar/kpss-ilanlari.html", "KPSS ilanları", "KPSS İlanları {yil}: KPSS Puanıyla Alım Yapan Güncel İlanlar | Aday Memur",
     "KPSS puanıyla personel alan {n} güncel kamu ilanı. Puan türü, en düşük puan, kadro yeri ve son başvuru tarihleriyle.",
     "<p>Bu sayfada KPSS puanıyla başvuru alınan, başvurusu devam eden kamu ilanları bulunur. Her ilanın altında hangi puan türünün (P3, P93, P94 vb.) istendiği ve varsa en düşük puan yazar. Liste Cumhurbaşkanlığı Kariyer Kapısı, ilan.gov.tr ve İŞKUR'dan otomatik derlenir.</p><p>Puanını ve öğrenim düzeyini girersen hangi ilanlara başvurabileceğini <a href='../#/uygun'>Bana Uygun</a> bölümünde şart şart görebilirsin.</p>",
     KPSS_SSS, _kpssli),
    ("ilanlar/kpss-sartsiz-alimlar.html", "KPSS şartsız kamu personel alımları", "KPSS Şartsız Kamu Personel Alımları {yil} | Aday Memur",
     "KPSS puanı istenmeyen {n} güncel kamu ilanı: işçi, sözleşmeli ve akademik alımlar. Kurum, kadro yeri ve son başvuru tarihleriyle.",
     "<p>KPSS şartı aranmayan ilanlar çoğunlukla İŞKUR üzerinden yapılan sürekli işçi alımları, bazı sözleşmeli personel alımları ve akademik kadrolardır. Bu alımlarda seçim genellikle kura, sözlü sınav ya da uygulamalı sınavla yapılır.</p><p>Bir ilanın KPSS istemediğini ilan metninden çıkarıyoruz; yine de başvurmadan önce resmî ilandaki şartları kontrol et.</p>",
     [("KPSS şartsız memur alımı olur mu?", "Kadrolu memurluk için kurumlar çoğunlukla KPSS puanı ister. KPSS şartı olmayan ilanlar daha çok işçi kadroları, bazı sözleşmeli pozisyonlar, akademik kadrolar ve kendi sınavını yapan kurumların alımlarıdır. Ayrıntı için <a href='../kpss-olmadan-memur-olunur-mu.html'>KPSS olmadan memur olunur mu?</a> rehberine bak."),
      ("KPSS şartsız alımlara nereden başvurulur?", "İşçi alımları genellikle İŞKUR üzerinden, diğerleri kurumun kendi sitesi ya da Kariyer Kapısı üzerinden yapılır. Her ilan sayfasında resmî ilan bağlantısı var.")],
     lambda i: not _kpssli(i)),
    ("ilanlar/lise-mezunu-memur-alimi.html", "Lise mezunu memur ve personel alımı", "Lise Mezunu Memur Alımı {yil}: Ortaöğretim (P94) İlanları | Aday Memur",
     "Lise (ortaöğretim) mezunlarının başvurabileceği {n} güncel kamu ilanı. KPSS P94 şartları, kadro yerleri ve son başvuru tarihleri.",
     "<p>Lise mezunları kamuya KPSS ortaöğretim (P94) puanıyla memur ya da sözleşmeli personel olarak, KPSS şartı olmayan ilanlarda da işçi olarak başvurabilir. Ortaöğretim KPSS oturumu çift yıllarda yapılır; puanın geçerlilik süresine dikkat et.</p>",
     KPSS_SSS, _egitimli("ortaogretim")),
    ("ilanlar/onlisans-mezunu-memur-alimi.html", "Önlisans mezunu memur ve personel alımı", "Önlisans Mezunu Memur Alımı {yil}: P93 İlanları | Aday Memur",
     "Önlisans mezunlarının başvurabileceği {n} güncel kamu ilanı. KPSS P93 şartları, bölüm şartları, kadro yerleri ve son başvuru tarihleri.",
     "<p>Önlisans mezunu memur alımlarında çoğunlukla KPSS P93 puanı ve belirli bölümlerden mezuniyet istenir. Bölüm şartı olan ilanlarda kabul edilen bölümler ilan sayfasında yazar.</p>",
     KPSS_SSS, _egitimli("onlisans")),
    ("ilanlar/lisans-mezunu-memur-alimi.html", "Lisans mezunu memur ve personel alımı", "Lisans Mezunu Memur Alımı {yil}: P3 İlanları | Aday Memur",
     "Lisans (üniversite) mezunlarının başvurabileceği {n} güncel kamu ilanı. KPSS P3 ve diğer puan şartları, kadro yerleri ve son başvuru tarihleri.",
     "<p>Lisans mezunları için ilanlar KPSS P3 ile alınan memur ve sözleşmeli kadrolardan, KPSS A grubu puanıyla alınan uzman yardımcılığı ve müfettiş yardımcılığı kadrolarına kadar uzanır.</p>",
     KPSS_SSS, _egitimli("lisans")),
    ("ilanlar/son-gunu-yaklasan-ilanlar.html", "Son başvuru tarihi yaklaşan kamu ilanları", "Son Başvurusu Yaklaşan Kamu İlanları: 7 Gün İçinde Kapananlar | Aday Memur",
     "Başvurusu 7 gün içinde kapanacak {n} kamu ilanı. Kaçırmadan başvurmak için son başvuru tarihine göre sıralı liste.",
     "<p>Bu listede başvuru süresi önümüzdeki 7 gün içinde biten ilanlar, en yakın tarihten başlayarak sıralanır.</p>",
     (), lambda i: (kalan(i.get("sonBasvuru")) is not None and 0 <= kalan(i.get("sonBasvuru")) <= 7)),
    ("ilanlar/yeni-eklenen-ilanlar.html", "Bugün ve son 3 günde eklenen kamu ilanları", "Yeni Kamu İlanları: Son 3 Günde Yayımlanan Memur Alımları | Aday Memur",
     "Son 3 günde yayımlanan {n} yeni kamu personel alımı ilanı. Memur, sözleşmeli, işçi ve akademik alımlar.",
     "<p>Resmî kaynaklarda son 3 gün içinde yayımlanan ilanlar, en yeniden eskiye doğru sıralanır. Liste gün içinde düzenli olarak güncellenir.</p>",
     (), lambda i: str(i.get("eklenme") or "")[:10] >= (date.today() - timedelta(days=3)).isoformat()),
    ("ilanlar/engelli-memur-alimi.html", "Engelli memur alımı (EKPSS) ilanları", "Engelli Memur Alımı ve EKPSS İlanları {yil} | Aday Memur",
     "Engelli adaylara yönelik {n} güncel kamu ilanı: EKPSS ile memur alımları ve engelli işçi alımları.",
     "<p>Engelli memur alımları EKPSS puanıyla, engelli işçi alımları çoğunlukla İŞKUR üzerinden yapılır. Bu sayfa başlığında ya da metninde engelli kontenjanı geçen ilanları toplar. EKPSS ve kura yolunun özeti için <a href='../kpss-olmadan-memur-olunur-mu.html'>KPSS olmadan memur olunur mu?</a> rehberine bak.</p>",
     (), lambda i: bool(re.search(r"engelli|ekpss", katla(" ".join([i["baslik"], i.get("ozet") or ""]))))),
]

KISA = {"ilanlar/kpss-ilanlari.html": "KPSS ilanları", "ilanlar/kpss-sartsiz-alimlar.html": "KPSS şartsız", "ilanlar/lise-mezunu-memur-alimi.html": "Lise mezunu",
        "ilanlar/onlisans-mezunu-memur-alimi.html": "Önlisans mezunu", "ilanlar/lisans-mezunu-memur-alimi.html": "Lisans mezunu",
        "ilanlar/son-gunu-yaklasan-ilanlar.html": "Son günü yaklaşanlar", "ilanlar/yeni-eklenen-ilanlar.html": "Yeni eklenenler", "ilanlar/engelli-memur-alimi.html": "Engelli (EKPSS)"}

ADAY_MEMUR = """<h1>Aday memur nedir? Adaylık süresi, temel eğitim, hazırlayıcı eğitim, staj ve asli memurluk</h1>
<p class="kurum">657 sayılı Devlet Memurları Kanunu ve 19 Mart 2026'da yürürlüğe giren Memurların Yetiştirilmeleri ve Eğitimleri Hakkında Genel Yönetmelik'e göre rehber</p>
<div class="kutu"><h2>Aday memur kime denir?</h2>
<p>Devlet memurluğuna ilk kez atanan kişi önce <b>aday memur</b> olarak atanır (657 sayılı Kanun, madde 54). Aday memur, adaylık süresi içinde temel eğitim, hazırlayıcı eğitim ve stajın her birinde başarılı olursa <b>asli memur</b> olarak atanır. Uygulamada asli memurluğa geçişe <b>asalet tasdiki</b> denir.</p></div>
<div class="kutu"><h2>Adaylık süresi ne kadar?</h2>
<p>657 sayılı Kanun'un 54. maddesine göre adaylık süresi <b>bir yıldan az, iki yıldan çok olamaz</b>. Aynı maddeye göre adaylık süresi içinde aday memurun <b>başka kurumlara nakli yapılamaz</b>.</p></div>
<div class="kutu"><h2>2026'da ne değişti?</h2>
<p>Aday memur eğitimleri 1983'ten beri Aday Memurların Yetiştirilmelerine İlişkin Genel Yönetmelik ile yürütülüyordu. Bu yönetmelik, 19 Mart 2026 tarihli ve 33201 sayılı Resmî Gazete'de yayımlanan <b>Memurların Yetiştirilmeleri ve Eğitimleri Hakkında Genel Yönetmelik</b> (karar sayısı 11105) ile yürürlükten kaldırıldı (madde 37). Yeni yönetmelik yayımı tarihinde yürürlüğe girdi. Kurumlara kendi aday memur eğitim yönetmeliklerini altı ay içinde uyumlu hâle getirme görevi verildi; uyum sağlanana kadar kurumların mevcut düzenlemeleri uygulanır (madde 36 ve geçici madde 1).</p></div>
<div class="kutu"><h2>Aday memur eğitimi: üç aşama</h2>
<p>Eğitimler sırayla yapılır: önce temel eğitim, sonra hazırlayıcı eğitim, en son staj (Genel Yönetmelik, madde 6). Eğitimler aday memurun öğrenim düzeyine göre hazırlanır ve kurumun sorumluluğunda yürütülür. Sınavlar eğitim süresine dahildir.</p>
<ol>
<li><b>Temel eğitim:</b> Bütün memurların ortak nitelikleriyle ilgili eğitimdir. Süresi <b>on günden az, iki aydan fazla olamaz</b>.</li>
<li><b>Hazırlayıcı eğitim:</b> Atandığın kurum, hizmet sınıfın ve görevinle ilgili eğitimdir. Süresi <b>bir aydan az, altı aydan fazla olamaz</b>. Temel eğitimin yapıldığı kurumda yapılır (657 sayılı Kanun, madde 55).</li>
<li><b>Staj:</b> Görevinle ilgili uygulamalı eğitimdir. <b>En az iki ay</b> sürer ve adaylık süresi içinde tamamlanır. Görevle ilgili başka bir kurumda da yapılabilir.</li>
</ol></div>
<div class="kutu"><h2>Temel eğitimde hangi konular var?</h2>
<p>Genel Yönetmelik'in 14. maddesine göre temel eğitimin konuları şunlardır: Atatürk ilkeleri, İnkılap Tarihi, T.C. Anayasası, genel olarak Devlet teşkilatı, 657 sayılı Devlet Memurları Kanunu (ödev ve sorumluluklar, haklar, yasaklar, disiplin), belge yönetimi, resmî yazışma usul ve esasları, gizlilik dereceli bilgi ve belgeler, arşivleme, Devlet malını koruma ve tasarruf tedbirleri, kamu yönetiminde bilişim ve e-Devlet uygulamaları, halkla ilişkiler, Millî Güvenlik Bilgileri, iletişim ve protokol kuralları, Türkçe dilbilgisi kuralları, insan hakları ve kamu etiği, kişisel verilerin korunması, iş sağlığı ve güvenliği.</p>
<p>Hazırlayıcı eğitimde kurumun tanıtımı, görevleri, teşkilatı, mevzuatı ve görevine ait konular işlenir. Staj konularını kadroya ve göreve göre kurum belirler.</p></div>
<div class="kutu"><h2>Aday memur sınavları ve geçme notu</h2>
<ul>
<li>Temel eğitim sınav sorularını Merkez Eğitim Kurulu hazırlar (en az 100 soru); kurumlar bu sorular arasından seçer. Hazırlayıcı eğitim ve staj sorularını kurum hazırlar.</li>
<li>Sınavlar çoktan seçmeli, klasik yazılı, uygulamalı ya da bunların birlikte kullanıldığı biçimde yapılabilir. Sınav tarihi <b>en az 15 gün önceden</b> duyurulur. Hazırlayıcı eğitim ve stajda ara sınav yapılabilir.</li>
<li>Değerlendirme 100 tam puan üzerinden yapılır; <b>60 ve üzeri puan alanlar başarılı</b> sayılır. Başarısız olanların kâğıtları bir kez daha okunur.</li>
<li>Staj, staj değerlendirme belgesiyle ya da sınavla değerlendirilir.</li>
<li>Sağlık ya da başka bir mücbir sebep dışında sınava girmeyen aday başarısız sayılır. Mazereti olanın sınavı adaylık süresi içinde uygun bir zamanda yapılır.</li>
</ul></div>
<div class="kutu"><h2>Sonuçlar ve itiraz</h2>
<p>Sınav sonuçları sınavdan sonraki günden başlayarak en geç <b>beş iş günü</b> içinde ilan edilir ve başarısız olanlara yazıyla bildirilir. Başarısız olan aday, bildirimden itibaren <b>üç iş günü</b> içinde itiraz edebilir; itiraz <b>on iş günü</b> içinde kesin olarak karara bağlanır. İtiraz sonuçlanana kadar aday eğitime devam eder (Genel Yönetmelik, madde 20).</p></div>
<div class="kutu"><h2>Başarısız olursan ne olur?</h2>
<p>Aday memur eğitimini başarıyla tamamlayamayan aday asli memurluğa atanamaz (madde 6). 657 sayılı Kanun'un 56. maddesine göre temel eğitim, hazırlayıcı eğitim ya da stajda başarısız olanların, ayrıca adaylık süresinde hâl ve hareketleri memuriyetle bağdaşmayan ya da göreve devamsızlığı tespit edilenlerin, disiplin amirinin teklifi ve atamaya yetkili amirin onayıyla memurlukla ilişiği kesilir. Kanunun 57. maddesine göre adaylık süresinde <b>aylıktan kesme</b> ya da <b>kademe ilerlemesinin durdurulması</b> cezası alanların da ilişiği kesilir.</p>
<p>Eğitimin herhangi bir aşamasında başarısız olduğu için görevine son verilenler <b>üç yıl</b> Devlet memurluğuna alınmaz. Sağlık sebebiyle ilişiği kesilenler bu kuralın dışındadır (Genel Yönetmelik, madde 25).</p></div>
<div class="kutu"><h2>Askerliğe giden aday memur</h2>
<p>Adaylık süresinde askerlik hizmeti 7179 sayılı Askeralma Kanunu'na göre yürütülür; ayrıntıları kurum belirler (Genel Yönetmelik, madde 24).</p></div>
<div class="kutu"><h2>Aday memur olmak için ne yapmalı?</h2>
<p>Önce <a href="memur-olma-sartlari.html">memur olma şartlarını</a> taşıman ve bir kamu kurumunun memur alımına girmen gerekir. Alımların çoğu KPSS puanıyla yapılır: ÖSYM'nin merkezi yerleştirmesi (<a href="kpss-tercih-nasil-yapilir.html">KPSS tercihi</a>) ya da kurumların kendi ilanları. Lise mezunları için P94, önlisans için P93, lisans için çoğunlukla P3 istenir (<a href="kpss-puan-turleri.html">KPSS puan türleri</a>). Kadrolu memurluk 4/A kadrosudur; farkları için <a href="4a-4b-4c-4d-nedir.html">4/A, 4/B, 4/C, 4/D nedir?</a> rehberine bak.</p>
<p><a href="ilanlar/">Güncel memur alımı ilanları</a> · <a href="ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="ilanlar/lise-mezunu-memur-alimi.html">Lise mezunu alımları</a> · <a href="ilanlar/onlisans-mezunu-memur-alimi.html">Önlisans mezunu alımları</a> · <a href="ilanlar/lisans-mezunu-memur-alimi.html">Lisans mezunu alımları</a> · <a href="kpss-takvimi.html">KPSS takvimi</a> · <a href="kariyer-kapisi-basvuru-nasil-yapilir.html">Kariyer Kapısı başvuru rehberi</a></p></div>
<p class="not">Kaynaklar: 657 sayılı Devlet Memurları Kanunu madde 54-57; Memurların Yetiştirilmeleri ve Eğitimleri Hakkında Genel Yönetmelik (Resmî Gazete, 19.03.2026, sayı 33201). Bu sayfa genel bilgi verir, hukuki danışmanlık değildir. Kurumların kendi aday memur yönetmelikleri ayrıntıları farklı düzenleyebilir; kesin metin için mevzuat.gov.tr'yi ve kurumunun yönetmeliğini oku.</p>"""
ADAY_MEMUR_SSS = [
    ("Aday memurluk kaç yıl sürer?", "657 sayılı Kanun'un 54. maddesine göre adaylık süresi en az bir, en çok iki yıldır. Bu süre içinde temel eğitim, hazırlayıcı eğitim ve staj tamamlanır."),
    ("Aday memur tayin isteyebilir mi?", "Hayır. 657 sayılı Kanun'un 54. maddesine göre adaylık süresi içinde aday memurun başka kurumlara nakli yapılamaz."),
    ("Aday memur sınavında kaç puan almak gerekir?", "Genel Yönetmelik'e göre sınavlar 100 tam puan üzerinden değerlendirilir ve 60 ve üzeri puan alanlar başarılı sayılır."),
    ("Aday memurluk sınavında başarısız olan ne olur?", "Asli memurluğa atanamaz ve memurlukla ilişiği kesilir. Başarısızlık sebebiyle görevine son verilenler üç yıl Devlet memurluğuna alınmaz; sağlık sebebiyle ilişiği kesilenler bunun dışındadır. Sonuca bildirimden itibaren üç iş günü içinde itiraz edilebilir."),
    ("Asalet tasdiki ne zaman yapılır?", "Adaylık süresi içinde temel eğitim, hazırlayıcı eğitim ve stajın her birinde başarılı olan aday, asli memurluğa atanır. Bu işleme uygulamada asalet tasdiki denir; adaylık süresi bir yıldan az, iki yıldan çok olamaz."),
]


MEMUR_SARTLARI = """<h1>Memur olma şartları: 657 sayılı Kanun'a göre genel ve özel şartlar</h1>
<p class="kurum">Devlet memurluğuna başvurmadan önce bilmen gerekenler</p>
<div class="kutu"><h2>Genel şartlar (657 sayılı Kanun, madde 48/A)</h2>
<p>Devlet memurluğuna alınacaklarda aranan genel şartlar şunlardır:</p>
<ol>
<li><b>Türk vatandaşı olmak.</b></li>
<li><b>Yaş şartı:</b> Kanunun 40. maddesine göre 18 yaşını doldurmuş olmak. Üst yaş sınırını kurumlar kendi mevzuatında ve ilanında belirtir.</li>
<li><b>Öğrenim şartı:</b> Kanunun 41. maddesinde belirtilen öğrenim şartlarını taşımak.</li>
<li><b>Kamu haklarından mahrum bulunmamak.</b></li>
<li><b>Adli sicil:</b> Kasten işlenen bir suçtan bir yıl veya daha fazla hapis cezasına ya da affa uğramış olsa bile devletin güvenliğine karşı suçlar, Anayasal düzene ve bu düzenin işleyişine karşı suçlar, zimmet, irtikâp, rüşvet, hırsızlık, dolandırıcılık, sahtecilik, güveni kötüye kullanma, hileli iflas, ihaleye fesat karıştırma, edimin ifasına fesat karıştırma, suçtan kaynaklanan malvarlığı değerlerini aklama veya kaçakçılık suçlarından mahkûm olmamak.</li>
<li><b>Askerlik durumu:</b> Askerlikle ilgisi bulunmamak, askerlik çağına gelmemiş olmak ya da askerlik çağına gelmişse muvazzaf askerliğini yapmış, ertelenmiş veya yedek sınıfa geçirilmiş olmak.</li>
<li><b>Sağlık:</b> Görevini devamlı yapmasına engel olabilecek akıl hastalığı bulunmamak (53. madde hükümleri saklıdır).</li>
<li><b>Güvenlik soruşturması ve arşiv araştırması:</b> Atamadan önce 7315 sayılı Güvenlik Soruşturması ve Arşiv Araştırması Kanunu'na göre yapılır. Nelere bakıldığı ve kaç günde sonuçlandığı için <a href="guvenlik-sorusturmasi-ve-arsiv-arastirmasi.html">güvenlik soruşturması ve arşiv araştırması</a> rehberine bak.</li>
</ol></div>
<div class="kutu"><h2>Özel şartlar (madde 48/B)</h2>
<p>Hizmet edilecek sınıf için gereken okullardan birinden diploma almış olmak ve kurumun kendi özel kanununda ya da yönetmeliğinde aranan şartları taşımak. Örneğin polis, infaz koruma memuru veya zabıta alımlarında boy, kilo, sürücü belgesi, fiziki yeterlik gibi ek şartlar aranabilir. Bu şartlar her ilanın metninde yazar.</p></div>
<div class="kutu"><h2>Memur olmak için hangi sınav gerekir?</h2>
<p>Memurluğa giriş çoğunlukla KPSS puanıyla olur: lise mezunları için P94, önlisans mezunları için P93, lisans mezunları için çoğunlukla P3. KPSS puanıyla iki yol vardır: ÖSYM'nin merkezi yerleştirmesi (tercih) ve kurumların kendi yayımladığı ilanlar. Bazı kurumlar KPSS'nin yanında kendi sözlü ya da yazılı sınavını yapar. KPSS'siz kamu işi yolları (İŞKUR, EKPSS, ALES) için <a href="kpss-olmadan-memur-olunur-mu.html">KPSS olmadan memur olunur mu?</a> rehberine bak. İlk atanan kişi önce <a href="aday-memur-nedir.html">aday memur</a> olur.</p>
<p><a href="ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="ilanlar/lise-mezunu-memur-alimi.html">Lise mezunu memur alımı</a> · <a href="ilanlar/onlisans-mezunu-memur-alimi.html">Önlisans mezunu memur alımı</a> · <a href="ilanlar/lisans-mezunu-memur-alimi.html">Lisans mezunu memur alımı</a> · <a href="kpss-taban-puanlari.html">KPSS taban puanları</a> · <a href="kpss-takvimi.html">KPSS takvimi</a></p></div>
<p class="not">Bu sayfa genel bilgi verir, hukuki danışmanlık değildir. Kesin ve güncel metin için 657 sayılı Devlet Memurları Kanunu'nun mevzuat.gov.tr'deki hâlini ve başvuracağın ilanın şartlarını oku.</p>"""
MEMUR_SARTLARI_SSS = [
    ("Memur olmak için yaş sınırı var mı?", "Kanuna göre 18 yaşını doldurmuş olmak gerekir. Genel bir üst yaş sınırı yoktur; bazı kurumlar (ör. polis, bekçi, uzman yardımcılığı) kendi mevzuatına göre üst yaş sınırı koyar ve bunu ilanında yazar. Örnekler: <a href='polis-olma-sartlari.html'>polis olma şartları</a>, <a href='bekci-olma-sartlari.html'>bekçi olma şartları</a>, <a href='zabita-memuru-olma-sartlari.html'>zabıta memuru olma şartları</a>."),
    ("Sabıka kaydı olan memur olabilir mi?", "Kanunda sayılan suçlardan mahkûmiyeti olanlar ile kasten işlenen bir suçtan bir yıl veya daha uzun hapis cezası alanlar memur olamaz. Bunların dışındaki durumlar ilanın ve kurumun değerlendirmesine bağlıdır."),
    ("Askerliğini yapmayan erkek memur olabilir mi?", "Askerlik çağına gelmiş erkek adayların askerliğini yapmış, ertelemiş ya da yedek sınıfa geçirilmiş olması gerekir. Askerlik çağına gelmemiş olanlar bu şartı karşılar."),
]


KADRO_TURLERI = """<h1>4/A, 4/B, 4/C ve 4/D nedir? Memur, sözleşmeli personel, geçici personel ve işçi farkı</h1>
<p class="kurum">657 sayılı Devlet Memurları Kanunu'nun 4. maddesine göre kamu personeli türleri</p>
<div class="kutu"><p>Kamu ilanlarında sık geçen "4/A", "4/B", "4/C" ve "4/D" ifadeleri, 657 sayılı Devlet Memurları Kanunu'nun 4. maddesindeki istihdam şekillerini gösterir. Bu madde kamu hizmetlerinin memurlar, sözleşmeli personel, geçici personel ve işçiler eliyle yürütüleceğini söyler.</p></div>
<div class="kutu"><h2>4/A: Devlet memuru (kadrolu)</h2>
<p>Asli ve sürekli kamu görevlerini yürüten kadrolu memurlardır. Memurluğa ilk atananlar önce <a href="aday-memur-nedir.html">aday memur</a> olur, adaylığı tamamlayınca asli memurluğa geçer. Başvuru için <a href="memur-olma-sartlari.html">memur olma şartları</a> aranır; alım çoğunlukla KPSS puanıyla yapılır.</p>
<p><a href="ilanlar/memur-alimi.html">Güncel memur alımı ilanları</a></p></div>
<div class="kutu"><h2>4/B: Sözleşmeli personel</h2>
<p>Zorunlu durumlarda, özel uzmanlık isteyen ya da belirli süreli işlerde kurumların sözleşmeyle çalıştırdığı personeldir. Sözleşmeli personel işçi sayılmaz. Alımlar çoğunlukla KPSS puanıyla yapılır. 7433 sayılı Kanun'la Cumhurbaşkanınca belirlenen unvanlarda aynı kurumda 3 yılını dolduranlar talep ederse memur kadrosuna atanır. Kadroya geçiş, fesih, 1 yıl bekleme kuralı ve tayin için <a href="sozlesmeli-personel-4b-nedir.html">Sözleşmeli personel (4/B) nedir?</a> rehberine bak.</p>
<p><a href="ilanlar/sozlesmeli-personel-alimi.html">Güncel sözleşmeli personel alımı ilanları</a></p></div>
<div class="kutu"><h2>4/C: Geçici personel</h2>
<p>Bir yıldan az süren ya da mevsimlik hizmetlerde çalıştırılan geçici personeldir. Geçici personel de işçi sayılmaz. Bu statüye bugün dışarıdan yeni alım çok nadir yapılır.</p></div>
<div class="kutu"><h2>4/D: Kamu işçisi</h2>
<p>İş Kanunu'na tabi olarak çalışan sürekli ve geçici işçilerdir. Kamu işçi alımlarında çoğunlukla KPSS şartı aranmaz; alımlar genellikle İŞKUR üzerinden yapılır ve seçim kura, sözlü ya da uygulamalı sınavla olabilir.</p>
<p><a href="ilanlar/isci-alimi.html">Güncel işçi alımı ilanları</a> · <a href="ilanlar/kpss-sartsiz-alimlar.html">KPSS şartsız alımlar</a> · <a href="kpss-olmadan-memur-olunur-mu.html">KPSS olmadan memur olunur mu?</a></p></div>
<p class="not">Bu sayfa genel bilgi verir, hukuki danışmanlık değildir. Kesin ve güncel metin için 657 sayılı Kanun'un mevzuat.gov.tr'deki hâlini ve başvuracağın ilanı oku.</p>"""
KADRO_TURLERI_SSS = [
    ("4/A ile 4/B arasındaki fark nedir?", "4/A kadrolu devlet memurudur; 4/B ise kurumla sözleşme imzalayarak çalışan sözleşmeli personeldir. İkisi de işçi sayılmaz. Hakların ve çalışma koşullarının ayrıntısı her statünün kendi mevzuatında düzenlenir; 4/B için <a href='sozlesmeli-personel-4b-nedir.html'>Sözleşmeli personel (4/B) nedir?</a> rehberine bak."),
    ("4/D işçi memur sayılır mı?", "Hayır. 4/D kapsamındaki kamu işçileri İş Kanunu'na tabidir; memur değildir."),
    ("Hangi kadrolar için KPSS gerekir?", "4/A memur ve 4/B sözleşmeli personel alımlarında çoğunlukla KPSS puanı istenir. 4/D işçi alımlarında genellikle KPSS aranmaz. Kesin şart her ilanın metnindedir."),
]

SOZLESMELI_REHBER = """<h1>Sözleşmeli personel (4/B) nedir? Kadroya geçiş, 3 yıl kuralı, fesih ve yeniden atanma</h1>
<p class="kurum">657 sayılı Devlet Memurları Kanunu'nun 4/B fıkrası ve Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar'a göre rehber</p>
<div class="kutu"><h2>4/B sözleşmeli personel kimdir?</h2>
<p>657 sayılı Kanun'un 4. maddesinin (B) fıkrasına göre sözleşmeli personel, Cumhurbaşkanınca belirlenen esas ve usullere göre ihdas edilen pozisyonlarda, <b>mali yılla sınırlı</b> sözleşmeyle çalıştırılan ve <b>işçi sayılmayan</b> kamu hizmeti görevlileridir. Çalışma koşullarını 1978'de yürürlüğe giren <b>Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar</b> düzenler; bu metnin son değişikliği 14 Kasım 2026 tarihli Resmî Gazete'de yayımlanan 11982 sayılı Cumhurbaşkanı Kararı'dır.</p>
<p>Alımlar çoğunlukla KPSS puanıyla ve Kariyer Kapısı üzerinden yapılır. Kadrolu memurlukla (4/A), geçici personelle (4/C) ve işçilikle (4/D) farkı için <a href="4a-4b-4c-4d-nedir.html">4/A, 4/B, 4/C, 4/D nedir?</a> rehberine bak.</p></div>
<div class="kutu"><h2>4/B'den kadroya geçiş: 3 yıl kuralı</h2>
<p>19 Ocak 2023 tarihli 7433 sayılı Kanun (Resmî Gazete, 26 Ocak 2023) 4/B fıkrasına yeni hükümler ekledi. Buna göre <b>Cumhurbaşkanınca belirlenen pozisyon unvanlarında</b>, işin geçici olması şartı aranmadan sözleşmeli personel çalıştırılabilir. Bu personel için kurallar şöyledir:</p>
<ol>
<li><b>Aynı kurumda 3 yıl:</b> Aynı kurumda üç yıllık çalışmasını tamamlayan personel, bu sürenin bitiminden itibaren <b>30 gün içinde talepte bulunursa</b> bulunduğu yerde aynı unvanlı memur kadrosuna atanır. Kadroya geçiş kendiliğinden olmaz, talep gerekir.</li>
<li><b>Aynı unvanlı kadro yoksa:</b> Atanılacak kadroyu Cumhurbaşkanı belirler.</li>
<li><b>Kadroya geçtikten sonra 1 yıl:</b> Memur kadrosuna atananlar aynı yerde en az bir yıl daha görev yapar.</li>
<li><b>3 yıl başka yere atanamama:</b> Bu personel, can güvenliği ve sağlık sebepleri dışında üç yıl süreyle başka bir yere atanamaz. Esaslar'a göre üç yıl dolana kadar kurum içi yer değiştirme yalnızca sağlık ve can güvenliği ya da eşin vefatı hâllerinde yapılabilir.</li>
<li><b>Eğitim:</b> Bu kapsamda çalışanların temel eğitim, hazırlayıcı eğitim ve stajı istihdam eden kurumca yapılır. Bu dönemlerden birinde başarısız olmak sözleşmenin feshi sebebidir; eğitimi tamamlayıp kadroya atananlar yeniden eğitime alınmaz. Aday memurluktaki eğitim dönemleri için <a href="aday-memur-nedir.html">Aday memur nedir?</a> rehberine bak.</li>
<li><b>İş sonu tazminatı:</b> Memur kadrosuna atananlara iş sonu tazminatı ödenmez.</li>
</ol>
<p>Hangi unvanların bu kapsamda olduğu ilanlarda yazar. Bir 4/B ilanına başvurmadan önce ilan metninde kadroya geçişle ilgili ifadeyi kontrol et.</p></div>
<div class="kutu"><h2>2023'teki tek seferlik kadroya geçiş</h2>
<p>7433 sayılı Kanun'la 657 sayılı Kanun'a eklenen geçici 48. madde, o tarihte çalışan sözleşmelilere bir defaya mahsus kadro verdi. Cumhurbaşkanlığı İdari İşler Başkanlığı'nın uygulama yazısına göre:</p>
<ul>
<li>Kapsam, <b>28 Kasım 2022'de çalışan</b> ve 26 Ocak 2023'te aynı kurumda, aynı unvanda sözleşmesi devam edenlerdi. 29 Kasım 2022 ve sonrasında başlayanlar, yurt dışı teşkilatı, bir yıldan kısa ya da kısmi zamanlı çalışanlar ve belediye ile il özel idarelerinde başka mevzuata göre çalışanlar kapsam dışındaydı.</li>
<li>Başvurular 31 Mart 2023 mesai bitiminde sona erdi; askerlik, doğum gibi nedenlerle sonradan göreve dönenler döndükleri tarihten itibaren 30 gün içinde başvurabildi.</li>
<li>Bu yolla atananlara adaylık uygulanmadı ve iş sonu tazminatı ödenmedi. Atananlar sözleşmeli süreleri dahil <b>dört yıl</b> kurumlar arası nakil ya da kurum içi yer değiştirmeyle başka yere atanamaz (ÖSYM yerleştirmesi, kurum sınavı ve görevde yükselme sınavı gibi istisnalar dışında).</li>
</ul>
<p>Bu geçiş süresi doldu. Bugün sözleşmeli olarak işe başlayanlar için kadroya geçiş yolu yukarıdaki 3 yıl kuralıdır.</p></div>
<div class="kutu"><h2>Sözleşmenin feshi ve 1 yıl bekleme kuralı</h2>
<p>Esaslar'a göre sözleşmeli personel, <b>bir ay önceden haber vererek</b> sözleşmesini tek taraflı feshedebilir. Kurum ise sözleşmeyi şu hâllerde feshedebilir: işe alınma niteliklerinden birinin sonradan anlaşılması ya da kaybedilmesi, zorlayıcı sebep olmadan süresinde işe başlanmaması, disiplin kurulu kararıyla kademe ilerlemesinin durdurulmasını ya da daha ağır cezayı gerektiren fiil, pozisyon ihtiyacının kalmaması, projenin erken bitmesi, terör örgütleriyle iltisak ve temel eğitim, hazırlayıcı eğitim ya da stajda başarısızlık.</p>
<p><b>1 yıl kuralı:</b> 657 sayılı Kanun'un 4/B fıkrasına ve Esaslar'ın ek 1. maddesine göre sözleşmesi hizmet sözleşmesi esaslarına aykırı davrandığı için kurumca feshedilenler ya da sözleşme süresi içinde sözleşmeyi tek taraflı feshedenler, <b>fesih tarihinden itibaren bir yıl geçmedikçe</b> kamu kurumlarının sözleşmeli personel pozisyonlarında yeniden çalıştırılamaz. Sözleşmesini yenilemeyenlerde bu süre sözleşmenin bitiminden başlar.</p>
<p>Esaslar bu kurala şu istisnaları tanır: kısmi zamanlı ya da proje süreli çalışanlar, öğrenim durumuna göre unvan değişikliği yapanlar ve eş durumu ya da sağlık nedeniyle yer değiştirme isteyip boş pozisyon veya bir yıllık çalışma şartı yüzünden bunu yapamayanlar. Bu kişiler de yeniden işe girerken ilk defa işe alınma usulüne uyar.</p></div>
<div class="kutu"><h2>Yeniden hizmete alınma</h2>
<p>Esaslar'ın ek 1. maddesine göre doğum, evlat edinme, eşin yurt dışı görevi ya da askerlik nedeniyle sözleşmesi feshedilenlerin pozisyonu saklı tutulur ve isterlerse eski kurumlarına dönebilirler (iş sonu tazminatı almamış olmak şartıyla):</p>
<ul>
<li><b>Doğum ya da evlat edinme:</b> iznin bitiminden itibaren en geç iki yıl içinde yazılı başvuru.</li>
<li><b>Eşin yurt dışı görevi:</b> eşin görevinin bitiminden itibaren en geç iki yıl içinde.</li>
<li><b>Askerlik:</b> terhis tarihinden itibaren en geç 30 gün içinde.</li>
</ul>
<p>Kurum, başvuruyu izleyen en geç 30 gün içinde ilgiliyi yeniden çalıştırır; yeni sözleşme eskisinin devamı sayılır.</p></div>
<div class="kutu"><h2>Tayin, izin ve iş sonu tazminatı</h2>
<ul>
<li><b>Tayin:</b> Sözleşmeli personelin <b>kurumlar arası yer değiştirmesi yapılamaz</b>. Kurum içinde karşılıklı yer değiştirme (en az bir yıl çalışmış olmak), eş durumu, sağlık, şehit eşi, can güvenliği ve en az üç yıl hizmeti olanların yılda bir yapabildiği talepler mümkündür.</li>
<li><b>Yıllık izin:</b> Bir ile on yıl arası hizmette 20 gün, on yıldan fazla hizmette 30 gün. Evlilik ve yakın aile ölümünde 7 gün, eşin doğumunda 10 gün mazeret izni vardır.</li>
<li><b>İş sonu tazminatı:</b> Kesintisiz en az iki hizmet yılını tamamlayanlara, sayılan ayrılış hâllerinde her tam yıl için ayrılış tarihindeki aylık brüt ücret tutarında ödenir (emsal memurun emekli ikramiyesiyle sınırlı). Kendi isteğiyle ayrılanlara, aykırılık nedeniyle sözleşmesi feshedilenlere ve memur kadrosuna atananlara ödenmez.</li>
</ul>
<p><a href="ilanlar/sozlesmeli-personel-alimi.html">Güncel sözleşmeli personel alımı ilanları</a> · <a href="4a-4b-4c-4d-nedir.html">4/A, 4/B, 4/C, 4/D nedir?</a> · <a href="memur-olma-sartlari.html">Memur olma şartları</a> · <a href="kariyer-kapisi-basvuru-nasil-yapilir.html">Kariyer Kapısı başvuru rehberi</a> · <a href="kpss-puan-turleri.html">KPSS puan türleri</a></p></div>
<p class="not">Kaynaklar: 657 sayılı Devlet Memurları Kanunu madde 4/B ve geçici madde 48 (7433 sayılı Kanunla değişik); Sözleşmeli Personel Çalıştırılmasına İlişkin Esaslar (6/6/1978 tarihli ve 7/15754 sayılı Karar, 11982 sayılı Cumhurbaşkanı Kararıyla değişik hâli); Cumhurbaşkanlığı İdari İşler Başkanlığı'nın geçici 48. madde uygulama yazısı. Bu sayfa genel bilgi verir, hukuki danışmanlık değildir. Ücret tutarları ve hangi unvanların 3 yıl kuralı kapsamında olduğu bu sayfada yer almaz; kendi durumun için kurumunun insan kaynakları birimine ve başvuracağın ilanın metnine bak.</p>"""
SOZLESMELI_SSS = [
    ("4/B sözleşmeli personel kaç yılda kadroya geçer?", "7433 sayılı Kanun'la gelen kurala göre Cumhurbaşkanınca belirlenen pozisyon unvanlarında çalışanlar, aynı kurumda üç yılı tamamladıktan sonra 30 gün içinde talep ederse bulundukları yerde aynı unvanlı memur kadrosuna atanır. Kadroya geçen kişi aynı yerde en az bir yıl daha görev yapar."),
    ("4/B'den istifa edersem ne olur?", "Sözleşmeyi bir ay önceden haber vererek feshedebilirsin. Sözleşme süresi içinde tek taraflı feshedenler, fesih tarihinden itibaren bir yıl geçmedikçe kamu kurumlarının sözleşmeli pozisyonlarında çalıştırılamaz. Kısmi zamanlı ya da proje süreli çalışanlar gibi Esaslar'da sayılan istisnalar vardır. Kendi isteğiyle ayrılana iş sonu tazminatı ödenmez."),
    ("Sözleşmeli personel tayin isteyebilir mi?", "Kurumlar arası yer değiştirme yapılamaz. Kurum içinde karşılıklı yer değiştirme, eş durumu, sağlık, şehit eşi, can güvenliği ve en az üç yıl hizmeti olanların yıllık talebi gibi hâllerde yer değiştirme mümkündür. 3 yıl kuralına tabi personel üç yıl dolmadan yalnızca sağlık ve can güvenliği ya da eşin vefatı hâllerinde yer değiştirebilir."),
    ("Sözleşmeli personel memur sayılır mı?", "4/B sözleşmeli personel işçi sayılmaz, kamu hizmeti görevlisidir; ancak kadrolu memur (4/A) da değildir. Memur kadrosuna atandığında 4/A memur olur."),
]


BASVURU_REHBERI = """<h1>Kariyer Kapısı ve e-Devlet üzerinden kamu ilanına başvuru nasıl yapılır?</h1>
<p class="kurum">Memur ve sözleşmeli personel ilanlarına başvurmadan önce adım adım kontrol listesi</p>
<div class="kutu"><h2>Başvurular nereden yapılır?</h2>
<p>Kamu kurumlarının personel alımlarının büyük kısmı Cumhurbaşkanlığı İnsan Kaynakları Ofisi'nin <b>Kariyer Kapısı Kamu İşe Alım</b> sistemi üzerinden, e-Devlet ile giriş yapılarak alınır. İşçi alımları çoğunlukla İŞKUR üzerinden yapılır. Bazı kurumlar (örneğin üniversiteler) kendi sitelerinden ya da elden başvuru alabilir. <b>Doğru başvuru yolu her zaman ilanın kendi metninde yazar.</b></p></div>
<div class="kutu"><h2>Adım adım başvuru</h2>
<ol>
<li><b>İlanı oku:</b> Kadro, öğrenim, bölüm, KPSS puan türü ve en düşük puan, yaş ve diğer şartları resmî ilandan kontrol et. Aday Memur'daki her ilan sayfasında resmî ilan bağlantısı var.</li>
<li><b>e-Devlet şifreni hazırla:</b> Kariyer Kapısı başvuruları e-Devlet girişiyle yapılır.</li>
<li><b>İlanı veren kurumun başvuru hizmetini aç:</b> e-Devlet'te "Kariyer Kapısı" ve kurumun adını aratarak o kurumun "Kamu İşe Alım" hizmetine gir. Başvuru her zaman ilanı veren kurumun hizmetinden yapılır.</li>
<li><b>Yeni başvuru oluştur:</b> Hizmet sayfasında daha önceki başvuruların listelenir; yeni başvuru düğmesiyle adımları tamamla, istenen bilgileri ve belgeleri ekle.</li>
<li><b>Başvuruyu son günden önce tamamla:</b> Son gün yoğunluk olabilir. Başvurunun tamamlandığını hizmet sayfasındaki listeden kontrol et.</li>
<li><b>Sonucu takip et:</b> Sonuçlar ve sınav ya da mülakat duyuruları aynı hizmetten ve kurumun sitesinden yayımlanır; itiraz süreleri ilanda yazar.</li>
</ol></div>
<div class="kutu"><h2>Başvurmadan önce sık yapılan hatalar</h2>
<ul>
<li>KPSS puanının geçerlilik yılını ve istenen puan türünü (P3, P93, P94 vb.) kontrol etmemek.</li>
<li>Bölüm şartı olan ilanlarda diplomadaki bölüm adının ilandaki adla uyuşup uyuşmadığına bakmamak.</li>
<li>Aynı ilanda birden fazla kadroya başvurulamayan durumlarda birden fazla tercih yapmak.</li>
<li>Kurumu taklit eden ya da ücret isteyen sahte başvuru sayfalarına güvenmek. Resmî başvurular ücretsizdir ve e-Devlet ya da kurumun kendi sitesi üzerinden yapılır.</li>
</ul>
<p><a href="ilanlar/">Güncel kamu ilanları</a> · <a href="ilanlar/son-gunu-yaklasan-ilanlar.html">Son günü yaklaşan ilanlar</a> · <a href="memur-olma-sartlari.html">Memur olma şartları</a> · <a href="kpss-taban-puanlari.html">KPSS taban puanları</a></p></div>
<p class="not">Aday Memur başvuru almaz ve hiçbir kamu kurumuyla bağlantısı yoktur. Ekran adları ve adımlar zamanla değişebilir; başvurmadan önce resmî ilanı ve e-Devlet'teki güncel hizmeti esas al.</p>"""
BASVURU_SSS = [
    ("Kariyer Kapısı başvurusu ücretli mi?", "Hayır. Kamu ilanlarına başvuru ücretsizdir. Başvuru için ücret isteyen sayfalara itibar etme."),
    ("Başvurumun alındığını nasıl anlarım?", "e-Devlet'te ilanı veren kurumun Kariyer Kapısı hizmetini açtığında yaptığın başvurular listelenir. Başvurun orada görünmüyorsa tamamlanmamış olabilir."),
    ("Her ilana Kariyer Kapısı'ndan mı başvurulur?", "Hayır. İşçi alımları çoğunlukla İŞKUR'dan, bazı akademik ve kurum ilanları kurumun kendi sitesinden yapılır. Doğru yol ilanın metninde yazar."),
]


PUAN_TURLERI = """<h1>KPSS puan türleri: P3, P93 ve P94 nedir, hangi alımlarda kullanılır?</h1>
<p class="kurum">ÖSYM'nin 2026-KPSS Lisans Kılavuzu'na göre kısa rehber</p>
<div class="kutu"><h2>Öğrenim düzeyine göre ana puan türleri</h2>
<p>ÖSYM'nin 2026-KPSS kılavuzuna göre B grubu kadrolara KPSS sonucuyla alım yapan kurumlar şu puan türlerini kullanır:</p>
<ul>
<li><b>KPSS P3:</b> lisans (üniversite) mezunları</li>
<li><b>KPSS P93:</b> önlisans mezunları</li>
<li><b>KPSS P94:</b> ortaöğretim (lise) mezunları</li>
</ul>
<p>Bu puanlar Genel Yetenek ve Genel Kültür testlerinden hesaplanır. ÖSYM'nin merkezi yerleştirmelerinde (KPSS tercihleri) de memur kadroları bu puan türleriyle doldurulur. Önceki yerleştirmelerde hangi puanla hangi kadroya yerleşildiğini <a href="kpss-taban-puanlari.html">KPSS taban puanları</a> sayfasında görebilirsin.</p></div>
<div class="kutu"><h2>Lisans KPSS'de hangi oturumlar var?</h2>
<p>2026-KPSS Lisans kılavuzuna göre sınav şu oturumlardan oluşur:</p>
<ul>
<li><b>Genel Yetenek - Genel Kültür:</b> 60 Genel Yetenek, 60 Genel Kültür sorusu. Lisans düzeyinde başvuran herkes bu oturuma girer.</li>
<li><b>Alan Bilgisi:</b> Kamu Yönetimi, Uluslararası İlişkiler, Çalışma Ekonomisi ve Endüstri İlişkileri, Hukuk, İktisat, Maliye, İşletme, Muhasebe ve İstatistik testleri (her biri 40 soru). A grubu kadrolara (uzman yardımcılığı, müfettiş yardımcılığı gibi) girmek isteyenler bu testleri seçer.</li>
<li><b>DHBT:</b> yalnızca Diyanet İşleri Başkanlığı'nın din hizmetleri kadrolarına başvuracak adaylar için.</li>
</ul>
<p>A grubu kadrolarda hangi puan türünün kullanılacağını kurumlar kendi ilanlarında duyurur. Lisans düzeyinde Genel Yetenek ve Genel Kültür testlerinin farklı ağırlıklarla birleştirildiği başka puan türleri de (ör. P1, P2) hesaplanır; hangi ilanın hangi puanı istediği ilan metninde yazar.</p></div>
<div class="kutu"><h2>Puan nasıl hesaplanır?</h2>
<p>ÖSYM her testteki doğru ve yanlış sayısından net ve standart puan hesaplar. Bu standart puanlar kılavuzdaki puan türleri tablosunda (Tablo-2) belirtilen ağırlıklarla birleştirilir ve 100 üzerinden KPSS puanına dönüştürülür. Bir puan türünün hesaplanabilmesi için o puana katılan her testte en az bir net gerekir. Netlerinle tahmini puanını <a href="kpss-puan-hesaplama.html">KPSS puan hesaplama</a> sayfasında görebilirsin.</p></div>
<div class="kutu"><h2>KPSS puanı kaç yıl geçerli?</h2>
<p>2026-KPSS kılavuzuna göre sonuçlar, açıklandığı tarihten itibaren <b>iki yıl</b> geçerlidir. Bu süre içinde yeni sınav yapılmazsa sonuçlar bir sonraki sınavın sonuçları açıklanana kadar geçerli kalır. Ortaöğretim ve önlisans KPSS oturumları çift yıllarda yapıldığı için bu düzeylerde bir puan iki yıl boyunca kullanılır.</p>
<p><a href="ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="ilanlar/lise-mezunu-memur-alimi.html">Lise mezunu (P94) alımları</a> · <a href="ilanlar/onlisans-mezunu-memur-alimi.html">Önlisans mezunu (P93) alımları</a> · <a href="ilanlar/lisans-mezunu-memur-alimi.html">Lisans mezunu (P3) alımları</a> · <a href="kpss-takvimi.html">KPSS takvimi</a> · <a href="memur-olma-sartlari.html">Memur olma şartları</a></p></div>
<p class="not">Kaynak: ÖSYM, 2026-KPSS Lisans Kılavuzu. Bu sayfa genel bilgi verir; puan türü ağırlıkları ve kesin kurallar için ÖSYM'nin güncel kılavuzunu, başvuracağın kadro için de resmî ilanı esas al.</p>"""
PUAN_TURLERI_SSS = [
    ("Lise mezunu hangi KPSS puanıyla memur olur?", "Lise (ortaöğretim) mezunları KPSS P94 puanıyla başvurur. Ortaöğretim KPSS'si çift yıllarda yapılır."),
    ("Önlisans mezunları hangi puan türünü kullanır?", "Önlisans mezunları KPSS P93 puanını kullanır. Bölüm şartı olan kadrolarda ayrıca diplomadaki bölüm ilanla uyuşmalıdır."),
    ("P3 ile A grubu kadrolara girilir mi?", "P3, B grubu kadrolarda kullanılan lisans puanıdır. A grubu kadrolarda kurumlar alan bilgisi testlerini içeren puan türlerini kullanır ve hangi puanı istediklerini ilanda yazar."),
]


TERCIH_REHBERI = """<h1>KPSS tercihi nasıl yapılır? Nitelik kodları, 30 tercih ve yerleştirme kuralları</h1>
<p class="kurum">ÖSYM'nin KPSS-2026/2 Tercih Kılavuzu'na göre merkezi yerleştirme rehberi</p>
<div class="kutu"><h2>KPSS tercihi (merkezi yerleştirme) nedir?</h2>
<p>ÖSYM, kamu kurumlarının boş kadrolarını yılda genellikle birkaç kez <b>merkezi yerleştirme</b> ile doldurur. Kurumların kadroları tercih kılavuzundaki tablolarda yayımlanır; adaylar bu kadrolardan tercih yapar ve ÖSYM yerleştirmeyi KPSS puanına ve tercih sırasına göre yapar. Yerleşen adaylar kurumlarca ayrıca sınav ya da mülakat yapılmadan atanır; atama için istenen belgeleri süresi içinde kuruma teslim etmek gerekir. Belgeler, tebliğ ve göreve başlama süresi için <a href="kpss-ile-yerlestikten-sonra-ne-yapilir.html">KPSS ile yerleştikten sonra ne yapılır?</a> rehberine bak.</p>
<p>Puan türü öğrenim düzeyine göre belirlenir: ortaöğretim (lise) mezunları için <b>KPSS P94</b>, önlisans mezunları için <b>KPSS P93</b>, lisans mezunları için <b>KPSS P3</b>. Ayrıntı için <a href="kpss-puan-turleri.html">KPSS puan türleri</a> rehberine bak.</p></div>
<div class="kutu"><h2>Adım adım tercih</h2>
<ol>
<li><b>Kılavuzu indir:</b> Tercih kılavuzu ve kadro tabloları ÖSYM'nin sitesinde yayımlanır. Tablo-1 ortaöğretim, Tablo-2 önlisans, Tablo-3 lisans mezunlarının tercih edebileceği kadroları gösterir.</li>
<li><b>Mezun olduğun alanı ya da programı bul:</b> Yerleştirme unvana göre değil, ÖSYM kayıtlarındaki mezun olunan alan, dal ya da programa göre yapılır.</li>
<li><b>Nitelik kodlarını kontrol et:</b> Her kadronun yanında "Aranan Nitelik Kodları" yazar. Bu kodların ne anlama geldiği kılavuzun nitelik kodları bölümündedir. Kadronun istediği kodların hepsini karşılamıyorsan o kadro tercih edilemez ya da tercih iptal olur.</li>
<li><b>En fazla 30 tercihini sırala:</b> Kılavuza göre tercihler 30'u geçmemek üzere istek sırasına göre yazılır. En çok istediğin kadroyu en üste koy; yerleştirme sırası tercih sırana göre işler.</li>
<li><b>ÖSYM AİS'ten tercihleri gir ve onayla:</b> Tercihler ais.osym.gov.tr adresinden T.C. kimlik numarası ve ÖSYM aday şifresiyle, "Tercih Bildir" bölümünden yapılır. Kâğıtla ya da elden verilen tercihler işleme alınmaz.</li>
<li><b>Onay yazısını kontrol et:</b> Ekranda "Tercihleriniz ... tarihinde ÖSYM'ye bildirilmiştir" yazısını görmeden tercih tamamlanmış sayılmaz. Bu çıktıyı sakla.</li>
</ol></div>
<div class="kutu"><h2>Yerleştirme nasıl yapılır?</h2>
<ul>
<li>ÖSYM adayları puan üstünlüğüne göre, her adayın tercih sırasını dikkate alarak yerleştirir. Daha yüksek puanlı bir aday aynı kadroyu tercih ettiyse sen bir sonraki tercihine geçersin.</li>
<li><b>Puanlar eşitse</b> önce mezuniyet tarihi daha eski olana, o da aynıysa yaşı büyük olana öncelik verilir.</li>
<li>Tercih süresi bitene kadar tercihlerini değiştirebilirsin; süre bittikten sonra değişiklik ve iptal yapılamaz.</li>
<li>Yerleşip ilk kez memur olarak atanan kişi önce <a href="aday-memur-nedir.html">aday memur</a> olur; adaylık bir ile iki yıl sürer.</li>
<li>B grubu bir kadroya yerleşenler, sonraki personel alımlarına yerleşmelerine esas alınan aynı puanla başvuramaz.</li>
<li>Sonuçlar ÖSYM'nin sitesinden T.C. kimlik numarası ve şifreyle öğrenilir. Kılavuza göre sonuçlara itiraz, açıklanmasından itibaren en geç 10 gün içinde ÖSYM'ye yapılır.</li>
</ul>
<p>Önceki dönemlerde hangi unvanın hangi puanla dolduğunu <a href="kpss-taban-puanlari.html">KPSS taban puanları</a> sayfasında, kendi puanınla yerleşebileceğin kadroları <a href="./#/tercih">KPSS tercih asistanında</a> görebilirsin.</p>
<p><a href="ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="ilanlar/lise-mezunu-memur-alimi.html">Lise mezunu (P94) alımları</a> · <a href="ilanlar/onlisans-mezunu-memur-alimi.html">Önlisans mezunu (P93) alımları</a> · <a href="ilanlar/lisans-mezunu-memur-alimi.html">Lisans mezunu (P3) alımları</a> · <a href="kpss-takvimi.html">KPSS takvimi</a> · <a href="memur-olma-sartlari.html">Memur olma şartları</a></p></div>
<p class="not">Kaynak: ÖSYM, KPSS-2026/2 Tercih Kılavuzu (Genel Bilgiler). Tarihler, kadrolar ve kurallar her tercih döneminde yeniden yayımlanır; tercih yapmadan önce o dönemin ÖSYM kılavuzunu esas al. Aday Memur ÖSYM ile bağlantılı değildir ve tercih almaz.</p>"""
TERCIH_SSS = [
    ("KPSS tercihinde kaç tercih yapılır?", "ÖSYM'nin KPSS-2026/2 Tercih Kılavuzu'na göre en fazla 30 kadro, istek sırasına göre tercih edilebilir."),
    ("Nitelik kodu ne demek?", "Nitelik kodu, kurumun bir kadro için aradığı şartı (bölüm, sertifika, cinsiyet, yaş gibi) gösteren numaradır. Kodların açıklamaları her dönemin tercih kılavuzundaki nitelik kodları bölümünde yazar; kadronun istediği tüm kodları karşılaman gerekir."),
    ("Tercih yaptıktan sonra değiştirebilir miyim?", "Tercih süresi bitene kadar evet. Süre bittikten sonra tercihlerde değişiklik ya da iptal yapılamaz."),
    ("KPSS tercihleri e-Devlet'ten mi yapılır?", "Hayır. Merkezi yerleştirme tercihleri ÖSYM Aday İşlemleri Sistemi'nden (ais.osym.gov.tr), T.C. kimlik numarası ve ÖSYM şifresiyle yapılır. Kurumların kendi ilanlarına başvuru ise çoğunlukla e-Devlet'teki Kariyer Kapısı'ndan yapılır."),
]


KPSSSIZ_REHBER = """<h1>KPSS olmadan memur olunur mu? KPSS'siz kamu işi yolları: İŞKUR, EKPSS ve kendi sınavını yapan kurumlar</h1>
<p class="kurum">İlgili yönetmelikler ve ÖSYM kılavuzlarına göre kısa rehber</p>
<div class="kutu"><h2>Kısa cevap</h2>
<p><b>Kadrolu devlet memurluğuna (4/A) ilk atamada kural olarak KPSS gerekir.</b> Kamu Görevlerine İlk Defa Atanacaklar İçin Yapılacak Sınavlar Hakkında Genel Yönetmelik'e göre (B) grubu kadrolara yerleştirme KPSS puanıyla yapılır; müfettiş ve uzman yardımcılığı gibi (A) grubu kadrolarda ise KPSS'de kurumun belirlediği puanı geçenler kurumun kendi giriş sınavına katılır. Yönetmelik bazı kurum ve kadroları kapsamı dışında tutar; bunlar kendi mevzuatlarına göre alım yapar.</p>
<p>Yine de kamuda KPSS'ye girmeden iş bulmanın yolları var. Bunların çoğu memurluk değil, <a href="4a-4b-4c-4d-nedir.html">işçi (4/D)</a>, akademik ya da askerî statüdür. Engelli adaylar için de KPSS yerine EKPSS kullanılır.</p></div>
<div class="kutu"><h2>1. İŞKUR üzerinden kamu işçi alımları (4/D)</h2>
<p>Kamu kurumlarına sürekli ve geçici işçi alımları, Kamu Kurum ve Kuruluşlarına İşçi Alınmasında Uygulanacak Usul ve Esaslar Hakkında Yönetmelik'e göre <b>İŞKUR</b> üzerinden yapılır. Kurum talebini İŞKUR'a bildirir, ilan İŞKUR'un internet sayfasında yayımlanır ve adaylara en az on günlük başvuru süresi verilir.</p>
<ul>
<li><b>İlköğretim ve daha alt düzeydeki alımlar:</b> Yönetmeliğe göre adaylar <b>noter huzurunda kura</b> ile belirlenir; KPSS aranmaz.</li>
<li><b>Ortaöğretim (lise) ve daha yüksek düzeydeki alımlar:</b> Yönetmeliğin genel kuralına göre KPSS puanıyla karşılanır ve ilgili puan türünden en az 60 puan gerekir.</li>
<li><b>İstisna:</b> Bazı kurumlar yönetmeliğin geçici maddelerine dayanarak lise ve üstü mezunları da KPSS istemeden doğrudan noter kurasıyla alabilir. Örneğin Sağlık Bakanlığı'nın İŞKUR üzerinden yaptığı bir sürekli işçi alımı ilanında adaylar sınavsız, noter kurasıyla belirlenmiştir. Bu yüzden KPSS'nin istenip istenmediği her ilanın kendi metninde yazar.</li>
<li><b>Engelli kontenjanı:</b> Engellilere ayrılan ortaöğretim ve üstü işçi alımlarında EKPSS'ye girmiş olmak yeterlidir; puan eşiği aranmaz.</li>
</ul>
<p>Kamu işçileri İş Kanunu'na tabidir; memur sayılmaz. <a href="ilanlar/isci-alimi.html">Güncel işçi alımı ilanları</a> · <a href="ilanlar/kpss-sartsiz-alimlar.html">KPSS şartsız alımlar</a></p></div>
<div class="kutu"><h2>2. Engelli adaylar: KPSS yerine EKPSS</h2>
<p>Engelli adayların devlet memurluğuna alınması, Engelli Kamu Personel Seçme Sınavı ve Engellilerin Devlet Memurluğuna Alınmaları Hakkında Yönetmelik'e göre <b>EKPSS</b> ile yapılır. ÖSYM'nin 2026-EKPSS Kılavuzu'na göre:</p>
<ul>
<li>Sınava sağlık kurulu raporuyla <b>en az %40 engelli</b> olduğunu belgeleyenler başvurabilir.</li>
<li>Ortaöğretim, önlisans ve lisans mezunları sınava girer. <b>İlkokul, ortaokul ve ilköğretim mezunları</b> ise sınava girmeden <b>kura</b> yöntemiyle yerleşmek için başvurur; kura kayıtları iki yılda bir alınır.</li>
<li>EKPSS sonuçları sınav tarihinden itibaren <b>dört yıl</b> geçerlidir.</li>
<li>Yerleştirme, sonuçlar açıklandıktan sonra yayımlanan tercih kılavuzuna göre adayların tercihleriyle yapılır.</li>
</ul>
<p><a href="ilanlar/engelli-memur-alimi.html">Engelli memur alımı ve EKPSS ilanları</a> · <a href="ekpss-tercih-nasil-yapilir.html">EKPSS tercihi nasıl yapılır?</a></p></div>
<div class="kutu"><h2>3. Kendi sınavını yapan kurumlar ve kadrolar</h2>
<p>Bazı kamu kadrolarına KPSS yerine başka bir merkezi sınavla ve kurumun kendi giriş sınavıyla girilir:</p>
<ul>
<li><b>Üniversitelerde öğretim görevlisi ve araştırma görevlisi:</b> Öğretim Üyesi Dışındaki Öğretim Elemanı Kadrolarına Yapılacak Atamalarda Uygulanacak Merkezi Sınav ile Giriş Sınavlarına İlişkin Usul ve Esaslar Hakkında Yönetmelik'e göre ALES'ten en az 70 puan ve kabul edilen bir yabancı dil sınavından en az 50 puan istenir; yönetmelikte KPSS şartı yoktur. Öğretim görevlisi için en az tezli yüksek lisans, araştırma görevlisi için lisansüstü programa kayıtlı olmak gerekir.</li>
<li><b>Harp okulları ve astsubay meslek yüksekokulları:</b> ÖSYM'nin 2026-MSÜ Kılavuzu'na göre askerî öğrenci adayları MSÜ sınavıyla belirlenir ve adaylardan YKS'ye de girmeleri istenir. Lise son sınıf öğrencileri ve lise mezunları başvurabilir; KPSS istenmez. Bu yol devlet memurluğu değil, askerî personel olmaya gider. Tarihler ve adımlar için <a href="msu-basvurusu-nasil-yapilir.html">MSÜ başvurusu nasıl yapılır?</a>, uzman erbaşlık için <a href="uzman-erbas-olma-sartlari.html">uzman erbaş olma şartları</a> rehberine bak.</li>
</ul>
<p><b>Kendi sınavını yapan her kurum KPSS'siz değildir.</b> Örneğin Polis Akademisi'nin 33. Dönem POMEM giriş sınavı duyurusunda lisans mezunlarından KPSS P3, önlisans mezunlarından KPSS P93 puanı istenmiştir (ayrıntı: <a href="polis-olma-sartlari.html">polis olma şartları</a>). Çarşı ve mahalle bekçiliğinde ise KPSS aranmaz; adaylar Polis Akademisi ya da Jandarma ve Sahil Güvenlik Akademisi'nin yaptığı ayrı bir giriş sınavına girer (<a href="bekci-olma-sartlari.html">bekçi olma şartları</a>). (A) grubu uzman ve müfettiş yardımcılığı sınavlarında da önce KPSS barajı aranır.</p></div>
<div class="kutu"><h2>Hangi yol bana uygun?</h2>
<ul>
<li><b>İlkokul veya ortaokul mezunuysan:</b> İŞKUR'daki kuralı işçi alımlarına bak; engelliysen EKPSS kurasına kayıt ol.</li>
<li><b>Lise mezunuysan:</b> Memurluk için <a href="kpss-puan-turleri.html">KPSS P94</a> gerekir. KPSS'siz seçenek, ilanında KPSS istemeyen İŞKUR işçi alımları ile MSÜ gibi askerî okul sınavlarıdır.</li>
<li><b>Önlisans veya lisans mezunuysan:</b> Memurluk için KPSS P93 ya da P3 gerekir. Yüksek lisans yapıyorsan ALES ile akademik kadrolar da bir seçenektir.</li>
</ul>
<p>Memurluğun genel şartları için <a href="memur-olma-sartlari.html">memur olma şartları</a>, KPSS ile yerleştirme için <a href="kpss-tercih-nasil-yapilir.html">KPSS tercihi nasıl yapılır?</a> rehberine bak.</p>
<p><a href="ilanlar/kpss-sartsiz-alimlar.html">KPSS şartsız alımlar</a> · <a href="ilanlar/isci-alimi.html">İşçi alımları</a> · <a href="ilanlar/engelli-memur-alimi.html">Engelli (EKPSS) alımları</a> · <a href="ilanlar/kpss-ilanlari.html">KPSS ilanları</a> · <a href="kpss-takvimi.html">KPSS takvimi</a></p></div>
<p class="not">Kaynaklar: Kamu Görevlerine İlk Defa Atanacaklar İçin Yapılacak Sınavlar Hakkında Genel Yönetmelik; Kamu Kurum ve Kuruluşlarına İşçi Alınmasında Uygulanacak Usul ve Esaslar Hakkında Yönetmelik (Resmî Gazete 9.8.2009); Sağlık Bakanlığı sürekli işçi alım ilanı; ÖSYM 2026-EKPSS Kılavuzu; Öğretim Üyesi Dışındaki Öğretim Elemanı Kadrolarına Yapılacak Atamalarda Uygulanacak Merkezi Sınav ile Giriş Sınavlarına İlişkin Usul ve Esaslar Hakkında Yönetmelik (Resmî Gazete 9.11.2018); ÖSYM 2026-MSÜ Kılavuzu; Polis Akademisi 33. Dönem POMEM duyurusu. Bu sayfa genel bilgi verir, hukuki danışmanlık değildir. Kurallar değişebilir; başvurmadan önce mevzuat.gov.tr'deki güncel metni ve ilanın kendi şartlarını oku.</p>"""
KPSSSIZ_SSS = [
    ("KPSS'siz memur olunur mu?", "Kadrolu devlet memurluğuna ilk atamada kural olarak KPSS gerekir; engelli adaylar için KPSS yerine EKPSS kullanılır. KPSS'siz kamu işleri çoğunlukla memurluk değil; İŞKUR üzerinden yapılan işçi alımları, ALES ile alınan akademik kadrolar ve askerî okullardır."),
    ("KPSS'siz devlet kurumunda işçi olunur mu?", "Evet. İlköğretim ve altı düzeydeki kamu işçi alımlarında adaylar İŞKUR üzerinden başvurur ve noter kurasıyla belirlenir. Lise ve üstü alımlarda genel kural KPSS olsa da bazı ilanlar KPSS istemeden kura ile alım yapar; şart ilanın metninde yazar."),
    ("EKPSS'ye kimler girebilir?", "ÖSYM'nin 2026-EKPSS Kılavuzu'na göre sağlık kurulu raporuyla en az %40 engelli olanlar. İlkokul, ortaokul ve ilköğretim mezunları sınava girmeden kura ile yerleşmek için başvurur."),
    ("Lise mezunu KPSS'siz kamuda çalışabilir mi?", "Memur olarak genellikle hayır, KPSS P94 gerekir. KPSS istemeyen İŞKUR işçi ilanlarına ya da MSÜ sınavıyla astsubay meslek yüksekokullarına başvurabilir."),
]


def trbaslik(s):
    """Türkçe büyük harfli unvanı 'İcra Memuru' biçimine çevirir (Python'un title() İ/I harflerini bozar)."""
    def kelime(w):
        if not w: return w
        alt = w[1:].replace("I", "ı").replace("İ", "i").lower()
        return w[0] + alt
    return re.sub(r"[^\s()/-]+", lambda m: kelime(m.group(0)), s)


def taban_sayfasi(site, base):
    p = site / "tercih.json"
    if not p.exists():
        return None
    t = json.loads(p.read_text(encoding="utf-8"))
    K = [k for k in t.get("kadrolar", []) if k.get("min")]
    donemler = [d for d in t.get("donemler", []) if any(k["donem"] == d for k in K)]
    if not K or not donemler:
        return None
    son = donemler[-1]; onceki = donemler[-2] if len(donemler) > 1 else None
    ad = {"ort": "Lise (ortaöğretim)", "onl": "Önlisans", "lis": "Lisans"}
    pt = t.get("puanTuru", {"ort": "P94", "onl": "P93", "lis": "P3"})
    fmt = lambda x: f"{x:.2f}".replace(".", ",")
    bolumler = []; ozet = []
    for d in ("ort", "onl", "lis"):
        g = defaultdict(list); go = defaultdict(list)
        for k in K:
            if k["d"] == d and k["donem"] == son: g[k["unvan"]].append(k)
            if k["d"] == d and k["donem"] == onceki: go[k["unvan"]].append(k)
        if not g: continue
        hepsi = [k["min"] for v in g.values() for k in v]
        ozet.append(f"{ {'ort': 'lise', 'onl': 'önlisans', 'lis': 'lisans'}[d]} ({pt.get(d)}) {fmt(min(hepsi))}")
        satirlar = "".join(
            f"<tr><td>{e(trbaslik(u))}</td><td>{len(v)}</td><td>{fmt(min(k['min'] for k in v))}</td><td>{fmt(max(k['max'] for k in v))}</td>"
            + ((f"<td>{fmt(min(k['min'] for k in go[u]))}</td>" if go.get(u) else "<td>–</td>") if onceki else "") + "</tr>"
            for u, v in sorted(g.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:25])
        bolumler.append(f"<div class='kutu'><h2>{e(ad[d])} KPSS {e(son)} taban puanları ({e(pt.get(d))})</h2>"
            f"<p>{e(son)} merkezi yerleştirmesinde {len(hepsi)} kadroya yerleştirme yapıldı. En çok kadro açılan unvanlar:</p>"
            "<div style='overflow-x:auto'><table style='width:100%;border-collapse:collapse;font-size:.92rem'><thead><tr style='text-align:left'>"
            f"<th>Unvan</th><th>Kadro</th><th>En düşük taban</th><th>En yüksek tavan</th>{f'<th>{e(onceki)} en düşük</th>' if onceki else ''}</tr></thead>"
            f"<tbody>{satirlar}</tbody></table></div></div>")
    if not bolumler:
        return None
    donem_yazi = f"{son} ve {onceki}" if onceki else son
    govde = (f"<h1>KPSS taban puanları {e(son)}: lise, önlisans ve lisans (P94, P93, P3)</h1>"
             f"<p class='kurum'>ÖSYM'nin {e(donem_yazi)} merkezi yerleştirme sonuçlarına göre unvan bazında en düşük ve en yüksek puanlar</p>"
             "<div class='kutu'><p>Taban puan, bir kadroya yerleşen son adayın puanıdır; tavan puan ise yerleşen en yüksek puandır. "
             "Aynı unvan farklı kurum ve illerde çok farklı puanlarla dolabilir; tablodaki en düşük taban, o unvanın en kolay dolduğu kadroyu gösterir. "
             "Puanınla tek tek hangi kadrolara yerleşebileceğini görmek için <a href='./#/tercih'>KPSS tercih asistanını</a> kullan. Puan türlerinin ne anlama geldiği <a href='kpss-puan-turleri.html'>KPSS puan türleri</a> rehberinde. Netlerinden tahmini puanını bulmak için <a href='kpss-puan-hesaplama.html'>KPSS puan hesaplama</a> sayfasını kullan.</p></div>"
             + "".join(bolumler) +
             "<style>table th,table td{padding:6px 8px;border-bottom:1px solid var(--line)}</style>"
             + sss_html([("KPSS taban puanları her dönem aynı mı?", "Hayır. Taban puanlar her tercih döneminde kontenjana, aday sayısına ve tercihlere göre değişir. Önceki dönemin puanları yalnızca fikir verir, yerleşmeyi garanti etmez."),
                         ("Taban puanlar nereden alınıyor?", f"ÖSYM'nin her KPSS yerleştirmesinden sonra yayımladığı 'en küçük ve en büyük puanlar' tablolarından. Bu sayfa {e(donem_yazi)} tablolarından otomatik üretilir."),
                         ("Taban puanım yetiyorsa nereden tercih yaparım?", "Merkezi yerleştirme tercihleri ÖSYM'nin tercih kılavuzu yayımlandıktan sonra ÖSYM AİS üzerinden yapılır. Adım adım anlatım için <a href='kpss-tercih-nasil-yapilir.html'>KPSS tercihi nasıl yapılır?</a> rehberine bak. Kurumların kendi ilanları için <a href='ilanlar/kpss-ilanlari.html'>KPSS ilanları</a> sayfasına bak.")])
             + "<p class='not'>Veriler ÖSYM yerleştirme sonuçlarından otomatik çıkarılır ve hata içerebilir. Tercih yapmadan önce ÖSYM'nin resmî tablolarını ve güncel tercih kılavuzunu kontrol et.</p>")
    return sayfa(base, "kpss-taban-puanlari.html", f"KPSS Taban Puanları {son}: Lise, Önlisans, Lisans | Aday Memur",
                 (f"KPSS {son} en düşük taban puanları: " + ", ".join(ozet) + ". Unvan bazında taban ve tavan puan tablosu, ÖSYM verisiyle.")[:158],
                 govde, iz=[("KPSS taban puanları", "kpss-taban-puanlari.html")])


TAKVIM_TARIH = [None]


def takvim_sayfasi(site, base):
    p = site / "data/takvim.json"
    if not p.exists():
        p = Path(__file__).resolve().parent.parent / "content/takvim.json"
    if not p.exists():
        return None
    t = json.loads(p.read_text(encoding="utf-8"))
    TAKVIM_TARIH[0] = str(t.get("guncelleme") or "")[:10] or None
    bugun = date.today().isoformat()
    og = [o for o in t.get("ogeler", []) if (o.get("bitis") or o.get("tarih") or "") >= bugun]
    yillar = sorted({str(o.get("tarih", ""))[:4] for o in og if o.get("tarih")}) or [str(date.today().year)]
    yil = yillar[-1]
    def satir_t(o):
        z = tarih(o.get("tarih")) + (f" – {tarih(o['bitis'])}" if o.get("bitis") else "")
        return f"<li><b>{e(o.get('baslik'))}</b><small>{e(z)}</small></li>"
    kpss = [o for o in og if "KPSS" in str(o.get("sinav", ""))]
    diger = [o for o in og if o not in kpss]
    govde = (f"<h1>KPSS {yil} tarihleri ve ÖSYM sınav takvimi</h1><p class='kurum'>KPSS başvuru, sınav ve sonuç tarihleri; diğer ÖSYM sınavlarıyla birlikte. 2027'de hangi KPSS oturumlarının yapılacağı ve 2026 puanlarının geçerliliği için <a href='kpss-2027-hangi-sinavlar-var.html'>2027'de hangi KPSS sınavları var?</a> rehberine bak.</p>"
             + (f"<div class='kutu'><h2>KPSS {yil} tarihleri</h2><ul class='l'>{''.join(satir_t(o) for o in kpss)}</ul></div>" if kpss else "")
             + (f"<div class='kutu'><h2>Diğer sınavlar</h2><ul class='l'>{''.join(satir_t(o) for o in diger)}</ul></div>" if diger else "")
             + f"<p class='not'>{e(t.get('uyari'))} Kaynak: {e(t.get('kaynak'))}.</p>"
             + sss_html([("KPSS her yıl yapılır mı?", "Lisans düzeyi KPSS (A grubu dahil) her yıl yapılır. Önlisans ve ortaöğretim KPSS oturumları çift yıllarda yapılır; bu yıllarda B grubu yerleştirmelerinde geçerlilik süresi dolmamış puanlar kullanılır."),
                         ("KPSS puanımla şu an hangi ilanlara başvurabilirim?", "Başvurusu açık KPSS ilanlarını <a href='ilanlar/kpss-ilanlari.html'>KPSS ilanları</a> sayfasında görebilirsin. Puanını girersen sana uygun olanları <a href='./#/uygun'>Bana Uygun</a> bölümü süzer.")]))
    return sayfa(base, "kpss-takvimi.html", f"KPSS {yil} Tarihleri: Başvuru, Sınav ve Sonuç Takvimi | Aday Memur",
                 f"KPSS {yil} başvuru, sınav ve sonuç tarihleri ile ÖSYM {yil} sınav takvimi. ÖSYM'nin yayımladığı takvime göre güncellenir.",
                 govde, iz=[("KPSS takvimi", "kpss-takvimi.html")])


REHBER_KATEGORI = ["Memur olmak: şartlar, kadro türleri ve başvuru", "KPSS: başvuru, puan ve tercih", "Kurumlara ve mesleklere göre alım şartları",
                   "Memurluk: maaş, izin, tayin ve özlük hakları", "Puan hesaplama araçları"]
_MEMUR_OLMAK = {"memur-olma-sartlari.html", "aday-memur-nedir.html", "4a-4b-4c-4d-nedir.html", "sozlesmeli-personel-4b-nedir.html",
                "kariyer-kapisi-basvuru-nasil-yapilir.html", "guvenlik-sorusturmasi-ve-arsiv-arastirmasi.html", "kpss-olmadan-memur-olunur-mu.html",
                "ekpss-tercih-nasil-yapilir.html", "msu-basvurusu-nasil-yapilir.html"}


def rehber_kategori(y):
    """Yeni rehberler adlarına göre kendiliğinden bir başlığa girer."""
    if y in _MEMUR_OLMAK: return REHBER_KATEGORI[0]
    if "hesaplama" in y and "maas" not in y: return REHBER_KATEGORI[4]
    if y.startswith("kpss-"): return REHBER_KATEGORI[1]
    if y.endswith(("-alimi-sartlari.html", "-olma-sartlari.html")): return REHBER_KATEGORI[2]
    return REHBER_KATEGORI[3]


def rehber_dizini(site, base, url_listesi):
    """rehberler.html: tüm rehberlerin tek sayfalık dizini; her rehbere aynı başlıktaki rehberlerin kutusu eklenir."""
    adlar = {}
    for y in list(REHBER_TARIH) + ["kpss-takvimi.html", "kpss-taban-puanlari.html"]:
        p = site / y
        if not p.exists():
            continue
        m = re.search(r"<div class='iz'[^>]*>.*?<span>(.*?)</span></div>", p.read_text(encoding="utf-8"), re.S)
        if m:
            adlar[y] = html.unescape(m.group(1))
    gruplar = {k: [] for k in REHBER_KATEGORI}
    for y, ad in adlar.items():
        gruplar[rehber_kategori(y)].append((y, ad))
    govde = ("<h1>Memur ve KPSS rehberleri</h1><p class='kurum'>Memur olma şartlarından KPSS tercihine, maaş ve izinlerden kurumların alım şartlarına kadar "
             f"Aday Memur'daki {len(adlar)} rehber. Her rehber resmî mevzuat ve kılavuzlara dayanır.</p>")
    for k, v in gruplar.items():
        if v:
            govde += f"<div class='kutu'><h2>{e(k)}</h2><ul>" + "".join(f"<li><a href='{e(y)}'>{e(ad)}</a></li>" for y, ad in v) + "</ul></div>"
    sira = [y for v in gruplar.values() for y, _ in v]
    ek = ld({"@context": "https://schema.org", "@type": "ItemList", "name": "Memur ve KPSS rehberleri", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "url": f"{base}/{y}", "name": adlar[y]} for n, y in enumerate(sira)]})
    (site / "rehberler.html").write_text(sayfa(base, "rehberler.html", "Memur ve KPSS Rehberleri: Tüm Konular | Aday Memur",
        f"Memur olma şartları, KPSS başvurusu ve tercihi, maaş, izin, tayin, emeklilik ve kurum alım şartları: {len(adlar)} rehber tek sayfada.",
        govde, ek, iz=[("Rehberler", "rehberler.html")]), encoding="utf-8")
    url_listesi.append((f"{base}/rehberler.html", max(REHBER_TARIH.values())))
    for k, v in gruplar.items():
        for y, _ in v:
            digerleri = [(y2, a2) for y2, a2 in v if y2 != y][:8]
            if not digerleri:
                continue
            kutu = (f"<div class='kutu'><b>{e(k)}</b><div class='etiket'>" + "".join(f"<a href='{e(y2)}'>{e(a2)}</a>" for y2, a2 in digerleri)
                    + "<a href='rehberler.html'><b>Tüm rehberler</b></a></div></div>")
            p = site / y
            p.write_text(p.read_text(encoding="utf-8").replace("</main>", kutu + "</main>", 1), encoding="utf-8")


def ana_sayfa(site, base, aktif, yil):
    """index.html: adresleri base'e çevirir, başlığı yılla günceller, JS'siz okunan son ilanlar bloğunu ekler."""
    p = site / "index.html"
    if not p.exists():
        return
    s = p.read_text(encoding="utf-8")
    s = s.replace("https://sinekvalesii.github.io/adaymemurweb", base)
    s = re.sub(r"<title>.*?</title>", f"<title>Memur İlanları ve KPSS İlanları {yil} | Aday Memur</title>", s, count=1, flags=re.S)
    n = len(aktif)
    s = re.sub(r'<meta name="description" content="[^"]*">',
               f'<meta name="description" content="Güncel memur ve KPSS ilanları: başvurusu açık {n} kamu personel alımı resmî kaynaklardan. KPSS puanına göre filtre ve yeni ilan bildirimi. Ücretsiz.">', s, count=1)
    son = sorted(aktif, key=lambda i: (str(i.get("eklenme") or ""), str(i.get("yayin") or "")), reverse=True)[:25]
    aylar_ = "".join(f" · <a href='{y}'>{e(a)} memur alımları ({n})</a>" for a, y, n in BAG.get("aylar", []))
    blok = (f"<section class='seo-blok' aria-label='Son eklenen ilanlar'><h1>Güncel memur ilanları ve KPSS ilanları {yil}</h1>"
            f"<p>Başvurusu devam eden {n} kamu personel alımı ilanı; Kariyer Kapısı, ilan.gov.tr, İŞKUR ve ÖSYM kaynaklarından her 15 dakikada bir güncellenir.{aylar_}</p>"
            "<h2>Son eklenen memur ve KPSS ilanları</h2><ul>"
            + "".join(f"<li><a href='ilan/{e(i['id'])}.html'>{e(i['baslik'])}</a> <small>{e(i.get('kurum') or '')}"
                      + (f" · son başvuru {e(tarih(i['sonBasvuru']))}" if i.get("sonBasvuru") else "") + "</small></li>" for i in son)
            + f"</ul><p><a href='ilanlar/'>Başvurusu devam eden {n} ilanın tamamı →</a></p>"
            "<h2>Aday Memur nedir?</h2><p>Aday Memur, kamu kurumlarının personel alım ilanlarını Cumhurbaşkanlığı Kariyer Kapısı, ilan.gov.tr, İŞKUR ve ÖSYM gibi resmî kaynaklardan düzenli olarak toplayan ücretsiz bir sitedir. "
            "Memur, sözleşmeli personel, işçi, polis ve akademik alımları KPSS puan türü, öğrenim düzeyi ve il bazında süzebilir; puanına uygun yeni ilan çıktığında e-posta ve anlık bildirim alabilirsin. "
            "Devlet memurluğuna ilk kez atananlara verilen unvanı merak ediyorsan <a href='aday-memur-nedir.html'>aday memur nedir</a> rehberine bak.</p></section>")
    if "rss.xml" not in s:
        s = s.replace("</head>", f'<link rel="alternate" type="application/rss+xml" title="Aday Memur ilanları" href="{base}/rss.xml">\n</head>', 1)
    if "class='seo-blok'" not in s:
        s = s.replace("<footer>", blok + "\n<footer>", 1)
    p.write_text(s, encoding="utf-8")


def benzerleri(i, havuz, adet=6):
    iller_ = set(i.get("iller") or [])
    aday = [x for x in havuz if x["id"] != i["id"] and not x.get("duyuru")]
    puan = lambda x: (x.get("tur") == i.get("tur")) * 2 + bool(iller_ & set(x.get("iller") or [])) + (x.get("kurum") == i.get("kurum"))
    return sorted([x for x in aday if puan(x) >= 2], key=lambda x: -puan(x))[:adet]


def main(site, base):
    site = Path(site); base = base.rstrip("/")
    d = json.loads((site / "data/ilanlar.json").read_text(encoding="utf-8"))
    aktif = [i for i in d["ilanlar"] if (kalan(i.get("sonBasvuru")) is None or kalan(i.get("sonBasvuru")) >= 0)]
    yil = date.today().year
    (site / "ilan").mkdir(exist_ok=True); (site / "ilanlar").mkdir(exist_ok=True)
    son = lambda v: max((str(i.get("eklenme") or "")[:10] for i in v), default="") or None
    url_listesi = [(f"{base}/", son(aktif)), (f"{base}/ilanlar/", son(aktif))]
    jp = 0
    ilan_aktif = [i for i in aktif if not i.get("duyuru")]
    BAG["il"] = {x for i in aktif for x in (i.get("iller") or [])}
    BAG["tur"] = {i.get("tur") or "diger" for i in aktif}
    for x in ("ortaogretim", "onlisans", "lisans"):
        BAG["egitim_" + x] = any(x in (i.get("egitim") or []) for i in ilan_aktif)
    _k = defaultdict(int)
    for i in ilan_aktif:
        if i.get("kurum"): _k[i["kurum"].strip()] += 1
    BAG["kurum"] = {a: f"kurum/{slug(a)[:80]}.html" for a, n in _k.items() if n >= 2 and slug(a)}
    # Süresi dolan ilanların sayfaları da 30 gün kalır (sitemap'e girmez, noindex); aranırsa benzer güncel ilanlara yönlendirir.
    for i in d["ilanlar"]:
        p = site / "data/ilan" / f"{i['id']}.json"
        metin = json.loads(p.read_text(encoding="utf-8")).get("metin", "") if p.exists() else ""
        s = ilan_sayfasi(i, metin, base, benzerleri(i, ilan_aktif)); jp += "JobPosting" in s
        if i in aktif and "JobPosting" not in s:
            JP_NEDEN[jp_neden(i, metin)] += 1
        (site / "ilan" / f"{i['id']}.html").write_text(s, encoding="utf-8")
        if i in aktif:
            url_listesi.append((f"{base}/ilan/{i['id']}.html", str(i.get("eklenme") or "")[:10]))
    il_say = {}
    for i in aktif:
        for x in i.get("iller") or []:
            il_say.setdefault(x, []).append(i)
    tur_say = {}
    for i in aktif:
        tur_say.setdefault(i.get("tur") or "diger", []).append(i)
    gez = ("<div class='kutu'><b>Öğrenime ve KPSS'ye göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/{y}'>{e(KISA.get(y, h1))}</a>" for y, h1, *_ in LANDING) +
        f"<a href='{base}/rehberler.html'><b>Tüm rehberler</b></a><a href='{base}/kpss-takvimi.html'>KPSS takvimi</a><a href='{base}/kpss-taban-puanlari.html'>KPSS taban puanları</a><a href='{base}/kpss-puan-turleri.html'>KPSS puan türleri</a><a href='{base}/kpss-puan-hesaplama.html'>KPSS puan hesaplama</a><a href='{base}/sinav-puan-hesaplama.html'>YKS, ALES, DGS puan hesaplama</a><a href='{base}/kpss-basvurusu-nasil-yapilir.html'>KPSS başvurusu</a><a href='{base}/kpss-tercih-nasil-yapilir.html'>KPSS tercihi</a><a href='{base}/kpss-ile-yerlestikten-sonra-ne-yapilir.html'>Yerleştikten sonra</a><a href='{base}/kpss-olmadan-memur-olunur-mu.html'>KPSS'siz memurluk</a><a href='{base}/memur-olma-sartlari.html'>Memur olma şartları</a><a href='{base}/4a-4b-4c-4d-nedir.html'>4/A, 4/B, 4/C, 4/D</a><a href='{base}/sozlesmeli-personel-4b-nedir.html'>Sözleşmeli personel (4/B)</a><a href='{base}/memur-izinleri.html'>Memur izinleri</a><a href='{base}/memurluktan-istifa.html'>Memurluktan istifa</a><a href='{base}/memur-disiplin-cezalari.html'>Disiplin cezaları</a><a href='{base}/guvenlik-sorusturmasi-ve-arsiv-arastirmasi.html'>Güvenlik soruşturması</a><a href='{base}/memur-maasi-nasil-hesaplanir.html'>Memur maaşı hesaplama</a><a href='{base}/memur-derece-ve-kademe-nedir.html'>Derece ve kademe</a><a href='{base}/memur-tayini-nasil-yapilir.html'>Memur tayini</a><a href='{base}/memurlar-ek-is-yapabilir-mi.html'>Memur ek iş yasağı</a><a href='{base}/gorevde-yukselme-ve-unvan-degisikligi-sinavi.html'>Görevde yükselme</a><a href='{base}/memur-emekliligi.html'>Memur emekliliği</a><a href='{base}/memur-sendikalari.html'>Memur sendikaları</a><a href='{base}/adalet-bakanligi-personel-alimi-sartlari.html'>Adalet Bakanlığı alım şartları</a><a href='{base}/zabita-memuru-olma-sartlari.html'>Zabıta memuru olma şartları</a><a href='{base}/saglik-bakanligi-personel-alimi-sartlari.html'>Sağlık Bakanlığı alım şartları</a><a href='{base}/bekci-olma-sartlari.html'>Bekçi olma şartları</a><a href='{base}/polis-olma-sartlari.html'>Polis olma şartları</a><a href='{base}/diyanet-personel-alimi-sartlari.html'>Diyanet personel alımı</a><a href='{base}/uzman-erbas-olma-sartlari.html'>Uzman erbaş olma şartları</a><a href='{base}/msu-basvurusu-nasil-yapilir.html'>MSÜ başvurusu</a><a href='{base}/ekpss-tercih-nasil-yapilir.html'>EKPSS tercihi</a><a href='{base}/memur-maas-zammi-2027.html'>Memur maaş zammı 2027</a><a href='{base}/kpss-2027-hangi-sinavlar-var.html'>2027 KPSS sınavları</a><a href='{base}/kariyer-kapisi-basvuru-nasil-yapilir.html'>Başvuru rehberi</a></div><br><b>Kadro türüne göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{TUR[t][1]}.html'>{e(TUR[t][0])} ({len(tur_say[t])})</a>" for t in TUR if t in tur_say) +
        "</div><br><b>İle göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{slug(IL[k])}-memur-alimi.html'>{e(IL[k])} ({len(v)})</a>" for k, v in sorted(il_say.items(), key=lambda kv: IL.get(kv[0], "")) if k in IL) + "</div><br><b>Unvana göre</b><div class='etiket'>" + "".join(
        f"<a href='{base}/ilanlar/{sl}.html'>{e(ad.split(' (')[0])}</a>" for sl, ad, _ in ANAHTAR) + "</div></div>")
    (site / "ilanlar/index.html").write_text(liste_sayfasi(base, "ilanlar/", f"Güncel memur ilanları ve kamu personel alımları {yil}",
        f"Başvurusu devam eden {len(aktif)} kamu ilanı: memur, sözleşmeli personel, işçi, polis ve akademik alımlar. KPSS şartları ve son başvuru tarihleriyle.", aktif, gez,
        sss=KPSS_SSS, baslik=f"Memur İlanları {yil}: Güncel Kamu Personel Alımları ({len(aktif)} ilan) | Aday Memur"), encoding="utf-8")
    for k, v in il_say.items():
        if k not in IL: continue
        ad = IL[k]; yol = f"ilanlar/{slug(ad)}-memur-alimi.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} memur ve personel alımı ilanları {yil}",
            f"{ad} kadrolu {len(v)} güncel kamu ilanı: memur, sözleşmeli, işçi alımları. KPSS şartları, son başvuru tarihleri ve resmî ilan bağlantıları.", v, gez), encoding="utf-8")
        if v: url_listesi.append((f"{base}/{yol}", son(v)))
    for t, v in tur_say.items():
        if t not in TUR: continue
        ad, s = TUR[t]; yol = f"ilanlar/{s}.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} alımı ilanları {yil}",
            f"Başvurusu devam eden {len(v)} {ad.lower()} alımı ilanı. KPSS puan şartları, kadro yerleri ve son başvuru tarihleri.", v, gez), encoding="utf-8")
        if v: url_listesi.append((f"{base}/{yol}", son(v)))
    # Konu sayfaları (KPSS ilanları, KPSS şartsız, öğrenim düzeyi, son gün, yeni, engelli) — her zaman üretilir
    for yol, h1, bas, acik, giris, sss, suz in LANDING:
        v = [i for i in ilan_aktif if suz(i)]
        if "son-gunu" in yol:
            v.sort(key=lambda i: str(i.get("sonBasvuru")))
        (site / yol).write_text(liste_sayfasi(base, yol, f"{h1} {yil}" if "{yil}" in bas else h1, acik.format(n=len(v), yil=yil), v, gez,
            giris=giris, sss=sss, baslik=bas.format(yil=yil)), encoding="utf-8")
        if v: url_listesi.append((f"{base}/{yol}", son(v)))
    # Unvan / alan sayfaları (her zaman üretilir; ana sayfadaki "popüler aramalar" bağlantıları bunlara gider)
    for sl, ad, rx in ANAHTAR:
        r_ = re.compile(rx)
        v = [i for i in ilan_aktif if r_.search(katla(" ".join([i["baslik"], i.get("kurum") or "", " ".join(i.get("unvanlar") or [])])))]
        yol = f"ilanlar/{sl}.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} ilanları {yil}",
            (f"Başvurusu devam eden {len(v)} {ad.lower()} ilanı: kurum, kadro yeri, KPSS şartı ve son başvuru tarihleriyle. Resmî kaynaklardan otomatik derlenir." if v else
             f"{ad} ilanları resmî kaynaklardan düzenli olarak taranır. Şu an açık ilan yoksa yeni ilan çıktığında bildirim almak için uygulamayı indir."), v, gez), encoding="utf-8")
        if v: url_listesi.append((f"{base}/{yol}", son(v)))
    # Aylık arşiv ("Aralık 2026 memur alımları" gibi aramalar): bu ay ve geçen ay yayımlanan ilanlar
    bugun_ = date.today()
    # Son 12 ay (site Kasım 2026'da başladı): eski ay sayfaları silinip 404 vermesin; açık ilanı kalmayan noindex olur
    aylar = [((bugun_.year * 12 + bugun_.month - 1 - n) // 12, (bugun_.month - 1 - n) % 12 + 1) for n in range(12)]
    aylar = [x for x in aylar if x >= (2026, 11)]
    ay_link = []
    for yy, aa in aylar:
        onek = f"{yy}-{aa:02d}"
        v = [i for i in ilan_aktif if str(i.get("yayin") or i.get("eklenme") or "")[:7] == onek]
        v.sort(key=lambda i: str(i.get("yayin") or i.get("eklenme") or ""), reverse=True)
        ad = f"{AY[aa]} {yy}"
        yol = f"ilanlar/{slug(AY[aa])}-{yy}-memur-alimlari.html"
        (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} memur alımları ve kamu personel ilanları",
            f"{ad} içinde yayımlanan ve başvurusu devam eden {len(v)} kamu ilanı: memur, sözleşmeli personel, işçi ve akademik alımlar; KPSS şartları ve son başvuru tarihleri.",
            v, gez, baslik=f"{ad} Memur Alımları: {len(v)} Güncel Kamu Personel İlanı | Aday Memur"), encoding="utf-8")
        if v:
            url_listesi.append((f"{base}/{yol}", son(v))); ay_link.append((ad, yol, len(v)))
    BAG["aylar"] = ay_link
    # RSS: son 50 ilan (okuyucular, toplayıcılar ve Telegram/Feedly gibi araçlar için)
    rss_ilan = sorted(ilan_aktif, key=lambda i: str(i.get("eklenme") or ""), reverse=True)[:50]
    def rfc(x):
        try:
            d_ = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
            if d_.tzinfo is None: d_ = d_.replace(tzinfo=timezone.utc)
            return format_datetime(d_)
        except Exception:
            return format_datetime(datetime.now(timezone.utc))
    (site / "rss.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
        f"<title>Aday Memur – Güncel memur ve KPSS ilanları</title><link>{base}/</link><description>Resmî kaynaklardan derlenen güncel kamu personel alımı ilanları</description><language>tr</language>"
        f'<atom:link href="{base}/rss.xml" rel="self" type="application/rss+xml"/>' + "".join(
        f"<item><title>{e(i['baslik'])}</title><link>{base}/ilan/{e(i['id'])}.html</link><guid isPermaLink=\"true\">{base}/ilan/{e(i['id'])}.html</guid>"
        f"<pubDate>{rfc(i.get('eklenme'))}</pubDate><description>{e((i.get('kurum') or '') + ' · ' + iller(i) + (' · Son başvuru ' + tarih(i['sonBasvuru']) if i.get('sonBasvuru') else ''))}</description></item>"
        for i in rss_ilan) + "</channel></rss>\n", encoding="utf-8")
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
        url_listesi.append((f"{base}/{yol}", son(v))); kurum_link.append((ad, yol, len(v)))
    # Eşiğin altına düşen kurum ve ilanı kalmayan il sayfaları silinmez: 404 yerine noindex sayfa kalır
    tum_kurum = defaultdict(int)
    for i in d["ilanlar"]:
        if i.get("kurum") and not i.get("duyuru"):
            tum_kurum[i["kurum"].strip()] += 1
    for ad, n in tum_kurum.items():
        yol = f"kurum/{slug(ad)[:80]}.html"
        if n < 2 or not slug(ad) or (site / yol).exists():
            continue
        h = liste_sayfasi(base, yol, f"{ad} personel alımı ilanları {yil}", f"{ad} tarafından yayımlanan güncel kamu ilanları.", kurumlar.get(ad, []), gez)
        (site / yol).write_text(h if NOINDEX in h else h.replace("</head>", NOINDEX + "</head>", 1), encoding="utf-8")
    for k, ad in IL.items():
        yol = f"ilanlar/{slug(ad)}-memur-alimi.html"
        if not (site / yol).exists():
            (site / yol).write_text(liste_sayfasi(base, yol, f"{ad} memur ve personel alımı ilanları {yil}", f"{ad} kadrolu güncel kamu ilanları.", [], gez), encoding="utf-8")
    # GitHub Pages bulunamayan adreslerde bunu 404 koduyla gösterir; her derinlikte çalışsın diye <base> kullanılır
    (site / "404.html").write_text(sayfa(base, "404.html", "Sayfa bulunamadı | Aday Memur", "Aradığın sayfa kaldırılmış ya da süresi dolmuş olabilir.",
        f"<h1>Bu sayfa artık yayında değil</h1><p>İlanın süresi dolmuş ve sayfası kaldırılmış olabilir. Güncel ilanlara aşağıdan ulaşabilirsin.</p><p><a href='{base}/ilanlar/'><b>Tüm güncel ilanlar ({len(ilan_aktif)})</b></a></p>"
        f"<h2>Son eklenen ilanlar</h2><ul class='l'>{''.join(satir(i, base + '/') for i in rss_ilan[:10])}</ul>{gez}",
        NOINDEX + f'<base href="{base}/">'), encoding="utf-8")
    # Tüm ilanlar sayfasına unvan ve kurum dizini ekle
    dizin = ("<div class='kutu'><b>Kuruma göre</b><div class='etiket'>" + "".join(f"<a href='../{y}'>{e(a)} ({n})</a>" for a, y, n in kurum_link) + "</div></div>") if kurum_link else ""
    if ay_link:
        dizin += "<div class='kutu'><b>Aya göre</b><div class='etiket'>" + "".join(f"<a href='../{y}'>{e(a)} ({n})</a>" for a, y, n in ay_link) + "</div></div>"
    idx = site / "ilanlar/index.html"
    idx.write_text(idx.read_text(encoding="utf-8").replace("<div id='kategori'></div>", "<div id='kategori'></div>" + dizin, 1), encoding="utf-8")
    # Rehber ve takvim sayfaları
    (site / "aday-memur-nedir.html").write_text(sayfa(base, "aday-memur-nedir.html", "Aday Memur Nedir? Adaylık Süresi, Eğitim ve Asalet Tasdiki",
        "Aday memur nedir, adaylık kaç yıl sürer? Temel eğitim, hazırlayıcı eğitim, staj, sınavlar, 60 geçme notu ve asalet tasdiki; 2026 yönetmeliğine göre.",
        ADAY_MEMUR + sss_html(ADAY_MEMUR_SSS), iz=[("Aday memur nedir?", "aday-memur-nedir.html")]), encoding="utf-8")
    url_listesi.append((f"{base}/aday-memur-nedir.html", REHBER_TARIH["aday-memur-nedir.html"]))
    (site / "memur-olma-sartlari.html").write_text(sayfa(base, "memur-olma-sartlari.html", "Memur Olma Şartları: 657 Sayılı Kanun Genel ve Özel Şartlar",
        "Memur olma şartları nelerdir? Yaş, öğrenim, adli sicil, askerlik ve güvenlik soruşturması; 657 sayılı Kanun madde 48'e göre özet ve güncel ilanlar.",
        MEMUR_SARTLARI + sss_html(MEMUR_SARTLARI_SSS), iz=[("Memur olma şartları", "memur-olma-sartlari.html")]), encoding="utf-8")
    url_listesi.append((f"{base}/memur-olma-sartlari.html", REHBER_TARIH["memur-olma-sartlari.html"]))
    for yol_, bas_, acik_, govde_, ad_ in [
        ("kpss-olmadan-memur-olunur-mu.html", "KPSS Olmadan Memur Olunur mu? İŞKUR, EKPSS ve Diğer Yollar",
         "KPSS'siz memur olunur mu? İŞKUR kuralı işçi alımları, engelliler için EKPSS, ALES ile akademik kadrolar ve kendi sınavını yapan kurumlar; resmî kaynaklı rehber.",
         KPSSSIZ_REHBER + sss_html(KPSSSIZ_SSS), "KPSS olmadan memur olunur mu?"),
        ("kpss-tercih-nasil-yapilir.html", "KPSS Tercihi Nasıl Yapılır? Nitelik Kodu ve 30 Tercih",
         "KPSS merkezi yerleştirme tercihi nasıl yapılır? ÖSYM AİS'te tercih, nitelik kodları, en fazla 30 tercih, eşit puan kuralı ve itiraz adım adım.",
         TERCIH_REHBERI + sss_html(TERCIH_SSS), "KPSS tercihi nasıl yapılır?"),
        ("kpss-puan-turleri.html", "KPSS Puan Türleri: P3, P93, P94 Nedir? | Aday Memur",
         "KPSS P3, P93 ve P94 puan türleri nedir, hangi öğrenim düzeyinde kullanılır, puan nasıl hesaplanır ve kaç yıl geçerlidir? ÖSYM 2026-KPSS kılavuzuna göre rehber.",
         PUAN_TURLERI + sss_html(PUAN_TURLERI_SSS), "KPSS puan türleri"),
        ("sozlesmeli-personel-4b-nedir.html", "Sözleşmeli Personel (4/B) Nedir? Kadroya Geçiş, 3 Yıl Kuralı",
         "4/B sözleşmeli personel nedir, kaç yılda kadroya geçer? 3 yıl kuralı, 2023 kadro düzenlemesi, istifa ve 1 yıl bekleme, yeniden atanma ve izinler.",
         SOZLESMELI_REHBER + sss_html(SOZLESMELI_SSS), "Sözleşmeli personel (4/B) nedir?"),
        ("4a-4b-4c-4d-nedir.html", "4/A, 4/B, 4/C, 4/D Nedir? Memur, Sözleşmeli ve İşçi Farkı",
         "4/A memur, 4/B sözleşmeli personel, 4/C geçici personel ve 4/D işçi nedir, farkları neler? 657 sayılı Kanun'un 4. maddesine göre kısa rehber ve güncel ilanlar.",
         KADRO_TURLERI + sss_html(KADRO_TURLERI_SSS), "4/A, 4/B, 4/C, 4/D nedir?"),
        ("kariyer-kapisi-basvuru-nasil-yapilir.html", "Kariyer Kapısı Başvuru Nasıl Yapılır? e-Devlet ile Adım Adım",
         "Kariyer Kapısı ve e-Devlet üzerinden memur ve sözleşmeli personel ilanlarına adım adım başvuru, başvuru takibi ve sık yapılan hatalar.",
         BASVURU_REHBERI + sss_html(BASVURU_SSS), "Kariyer Kapısı başvuru rehberi")]:
        (site / yol_).write_text(sayfa(base, yol_, bas_, acik_, govde_, iz=[(ad_, yol_)]), encoding="utf-8")
        url_listesi.append((f"{base}/{yol_}", REHBER_TARIH.get(yol_)))
    for yol_, bas_, acik_, govde_, sss_, ad_, uyg_ in HESAPLAYICILAR:
        _ek = (HESAP_CSS + ld(_uygulama(uyg_, f"{base}/{yol_}", acik_)) + f'<meta name="twitter:title" content="{e(bas_)}"><meta name="twitter:description" content="{e(acik_)}">'
               + f'<meta name="keywords" content="{e(_anahtar(uyg_))}">')
        if sss_:
            _ek += ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", c)}} for q, c in sss_]})
        (site / yol_).write_text(sayfa(base, yol_, bas_, acik_, govde_ + sss_html(sss_), _ek,
                                       iz=[(ad_, yol_)]), encoding="utf-8")
        url_listesi.append((f"{base}/{yol_}", REHBER_TARIH.get(yol_)))
    for yol_, bas_, acik_, govde_, sss_, ad_ in EK_REHBERLER + EK_REHBERLER2 + EK_REHBERLER3 + EK_REHBERLER4 + EK_REHBERLER5:
        _ek = ""
        _yayin = EK3_TARIH.get(yol_) or EK4_TARIH.get(yol_) or EK5_TARIH.get(yol_)
        if _yayin:  # 29 Aralık 2026 ve sonraki rehberler: Article ve FAQPage şeması
            _ek = ld({"@context": "https://schema.org", "@type": "Article", "headline": bas_.split(" | ")[0], "description": acik_,
                      "inLanguage": "tr", "datePublished": _yayin, "dateModified": REHBER_TARIH.get(yol_) or _yayin,
                      "mainEntityOfPage": f"{base}/{yol_}", "author": {"@type": "Organization", "name": "Aday Memur", "url": f"{base}/"},
                      "publisher": {"@type": "Organization", "name": "Aday Memur", "url": f"{base}/"}})
            if sss_:
                _ek += ld({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", c)}} for q, c in sss_]})
        (site / yol_).write_text(sayfa(base, yol_, bas_, acik_, govde_ + sss_html(sss_), _ek, iz=[(ad_, yol_)]), encoding="utf-8")
        url_listesi.append((f"{base}/{yol_}", REHBER_TARIH.get(yol_)))
    try:
        tb = taban_sayfasi(site, base)
    except Exception as ex:
        tb = None; print(f"SEO: taban puanları sayfası üretilemedi ({ex})")
    if tb:
        (site / "kpss-taban-puanlari.html").write_text(tb, encoding="utf-8")
        url_listesi.append((f"{base}/kpss-taban-puanlari.html", "2026-12-28"))
    tk = takvim_sayfasi(site, base)
    if tk:
        (site / "kpss-takvimi.html").write_text(tk, encoding="utf-8")
        url_listesi.append((f"{base}/kpss-takvimi.html", TAKVIM_TARIH[0]))
    rehber_dizini(site, base, url_listesi)
    ana_sayfa(site, base, aktif, yil)
    bugun = date.today().isoformat()
    (site / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
        "\n".join(f"<url><loc>{e(u)}</loc><lastmod>{m or bugun}</lastmod></url>" for u, m in url_listesi) + "\n</urlset>\n", encoding="utf-8")
    (site / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    print(f"SEO: {len(d['ilanlar'])} ilan sayfası ({len(aktif)} aktif, {jp} JobPosting), {len(il_say)} il, {len(tur_say)} tür, {len(LANDING)} konu, {len(ANAHTAR)} unvan, {len(kurum_link)} kurum, {len(url_listesi)} URL")
    bos = sum(1 for f in list((site / "ilanlar").glob("*.html")) + list((site / "kurum").glob("*.html")) if NOINDEX in f.read_text(encoding="utf-8"))
    print(f"SEO: noindex: süresi dolmuş {len(d['ilanlar']) - len(aktif)} ilan sayfası, açık ilanı olmayan {bos} liste sayfası")
    print("SEO: JobPosting eklenmeyen aktif ilanlar: " + ", ".join(f"{k} {v}" for k, v in sorted(JP_NEDEN.items(), key=lambda kv: -kv[1])))



def csp_ekle(site):
    """Her sayfaya İçerik Güvenlik Politikası: yalnızca sitenin kendi betikleri ve GoatCounter çalışır.
    Satır içi betiklere özetiyle (hash) izin verilir; sayfaya sızan başka bir betik tarayıcıda engellenir."""
    n = 0
    for f in Path(site).rglob("*.html"):
        s = f.read_text(encoding="utf-8")
        if "<head>" not in s or "Content-Security-Policy" in s:
            continue
        ozet = {"'sha256-" + base64.b64encode(hashlib.sha256(m[1].encode()).digest()).decode() + "'"
                for m in re.findall(r"<script\b([^>]*)>(.*?)</script>", s, re.S) if "src=" not in m[0] and "ld+json" not in m[0]}
        csp = ("default-src 'self'; script-src 'self' https://gc.zgo.at " + " ".join(sorted(ozet)) + "; style-src 'self' 'unsafe-inline'; font-src 'self'; "
               "img-src 'self' data: https://adaymemur.goatcounter.com; connect-src 'self' https://*.supabase.co wss://*.supabase.co https://adaymemur.goatcounter.com; "
               "object-src 'none'; base-uri 'self'; form-action 'self'")
        f.write_text(s.replace("<head>", f'<head><meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="strict-origin-when-cross-origin">', 1), encoding="utf-8")
        n += 1
    print(f"SEO: güvenlik politikası {n} sayfaya eklendi")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
    csp_ekle(sys.argv[1])
