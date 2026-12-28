"""Sınav puan hesaplama sayfaları (28 Aralık 2026): KPSS P94/P93/P3 tahmini puan, YDS ve YÖKDİL puanı.
Hesaplar site/hesap.js içinde tarayıcıda çalışır (CSP: yalnızca 'self' betik). KPSS yöntemi ve referans değerleri
ÖSYM belgelerinden alındı; doğrulanamayan değer yazılmadı, tahmin edilen her değer sayfada belirtildi (SEO_LOG.md)."""

HESAP_CSS = """<style>.hs .sekme{grid-template-columns:repeat(var(--n,3),1fr)}.hs .sekme button{font:600 15px Archivo,system-ui,sans-serif;text-align:center;padding:10px 6px;border-radius:9px;border:0;background:none;color:var(--ink2);cursor:pointer;min-height:44px}
.hs .sekme button.on{background:var(--ink);color:var(--paper)}.hs .izgara{grid-template-columns:repeat(2,1fr)}.hs .izgara label:nth-child(-n+2){grid-column:auto}
.hs fieldset{border:0;margin:0;padding:0;min-width:0}.hs legend{font-weight:700;font-size:15px;margin:4px 0 8px;padding:0}.hs .ikili{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.hs input[type=number]{width:100%;font-size:18px;font-weight:600}.sonuc{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin:16px 0 6px;padding:16px 18px;border-radius:14px;background:var(--paper);border:1px solid var(--line);border-left:4px solid var(--marker)}
.sonuc>div>span{display:block;font-size:13px;color:var(--ink2);font-weight:600}.sonuc .cip{font-size:13px;padding:5px 11px;white-space:nowrap}.sonuc b{display:block;font-size:40px;font-weight:800;line-height:1.1;letter-spacing:-.02em}.sonuc .cipler{justify-content:flex-end}
.hs .durum{color:var(--no);min-height:0;margin:6px 0 0}.hs .durum:empty{display:none}.hs details{margin-top:12px;border-top:1px solid var(--line);padding-top:10px}.hs summary{cursor:pointer;font-weight:600;color:var(--ink)}
.hs .r-izgara{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:10px}.hs .r-izgara input{font-size:16px;font-weight:400}.hs .metin-btn{width:auto;margin:10px 0 0;padding:0}
.etiket-t{display:inline-block;font-size:12px;font-weight:700;border-radius:999px;padding:3px 10px;background:var(--warnbg);color:var(--warn)}.etiket-t.kesin{background:var(--okbg);color:var(--ok)}
@media(max-width:760px){.hs .ikili{grid-template-columns:1fr}.hs .r-izgara{grid-template-columns:1fr 1fr}.sonuc b{font-size:34px}.hs .sekme button{font-size:14px;padding:10px 2px}}</style><script src="hesap.js" defer></script>"""

KPSS_HESAP = """<h1>KPSS puan hesaplama: lise (P94), önlisans (P93) ve lisans (P3)</h1>
<p class="kurum">Doğru ve yanlış sayını gir, ÖSYM'nin KPSS formülüyle tahmini puanını gör. Hesap cihazında yapılır, girdiğin sayılar hiçbir yere gönderilmez.</p>
<div class="kutu hs" id="kpss">
<div class="sekme" role="tablist" aria-label="Puan türü" style="--n:3"><button type="button" role="tab" aria-selected="true" class="on" data-tur="p94">Lise (P94)</button><button type="button" role="tab" aria-selected="false" data-tur="p93">Önlisans (P93)</button><button type="button" role="tab" aria-selected="false" data-tur="p3">Lisans (P3)</button></div>
<div class="ikili">
<fieldset><legend>Genel Yetenek (60 soru)</legend><div class="izgara"><label>Doğru<input id="gy-d" type="number" inputmode="numeric" min="0" max="60" step="1" value="30"></label><label>Yanlış<input id="gy-y" type="number" inputmode="numeric" min="0" max="60" step="1" value="10"></label></div></fieldset>
<fieldset><legend>Genel Kültür (60 soru)</legend><div class="izgara"><label>Doğru<input id="gk-d" type="number" inputmode="numeric" min="0" max="60" step="1" value="30"></label><label>Yanlış<input id="gk-y" type="number" inputmode="numeric" min="0" max="60" step="1" value="10"></label></div></fieldset>
</div>
<div class="sonuc" aria-live="polite"><div><span id="puan-ad">Tahmini KPSS P94 puanın</span><b id="puan">–</b><span id="ust-sinir"></span></div>
<div class="cipler"><span class="cip">GY net <span id="gy-net">0</span></span><span class="cip">GK net <span id="gk-net">0</span></span><span class="cip">Toplam net <span id="top-net">0</span></span></div></div>
<p class="durum" id="uyari"></p>
<p><span class="etiket-t">Tahmini sonuç</span></p>
<p class="not" id="referans"></p>
<p class="not" id="adim"></p>
<details><summary>Kendi referans değerlerinle hesapla</summary>
<p class="not">ÖSYM'nin açıkladığı daha yeni bir sınavın test ortalamalarını ve standart sapmalarını (net) biliyorsan buraya yaz. Bu durumda ASP dağılımının S ve B değerleri 2010 belgelerindeki oranlarla tahmin edilir.</p>
<div class="r-izgara"><label>GY ortalama<input id="r-gm" type="number" inputmode="decimal" step="0.001"></label><label>GY std. sapma<input id="r-gs" type="number" inputmode="decimal" step="0.001"></label><label>GK ortalama<input id="r-km" type="number" inputmode="decimal" step="0.001"></label><label>GK std. sapma<input id="r-ks" type="number" inputmode="decimal" step="0.001"></label></div>
<button type="button" class="metin-btn" id="r-sifirla">Varsayılan değerlere dön</button></details>
<noscript><p class="durum">Hesaplayıcı JavaScript ile çalışır. Tarayıcında JavaScript kapalıysa aşağıdaki adımlarla elle hesaplayabilirsin.</p></noscript>
</div>
<div class="kutu"><h2>Bu sonuç neden "tahmini"?</h2>
<p>ÖSYM KPSS puanını her sınavda o sınava giren adayların test ortalaması ve standart sapmasıyla hesaplar. Aynı net, sınav zor geçtiğinde daha yüksek, kolay geçtiğinde daha düşük puan getirir. Gerçek puanın, sınavın kendi değerleri belli olunca kesinleşir.</p>
<ul>
<li><b>Lise (P94) ve önlisans (P93):</b> ÖSYM'nin bütün hesap değerlerini (test ortalamaları, standart sapmalar, X, S, B) yayımladığı ve okuyabildiğimiz en yeni belgeler 2010 sınavına ait. Hesap bu değerlerle yapılır; daha yeni sınavlarda puanın birkaç puan farklı çıkabilir.</li>
<li><b>Lisans (P3):</b> Test ortalamaları ve standart sapmalar ÖSYM'nin 2024 KPSS Lisans sayısal bilgilerinden alınır. ÖSYM ASP dağılımının S ve B değerlerini açıklamadığı için bu ikisi 2010 belgelerindeki oranlarla tahmin edilir. Genel Yetenek ve Genel Kültür'ün P3'te eşit (0,5) ağırlıkla birleştiği varsayılır; 2026 Lisans kılavuzundaki puan türleri tablosu metin olarak okunamadı.</li>
</ul>
<p>Hesaplayıcıyı tercih yaparken kendi durumunu kabaca görmek için kullan; kesin puanın için ÖSYM sonuç belgen esastır.</p></div>
<div class="kutu"><h2>KPSS puanı nasıl hesaplanır?</h2>
<ol>
<li><b>Ham puan (net):</b> Her testte doğru sayısından yanlış sayısının dörtte biri çıkarılır. Yani 4 yanlış 1 doğruyu götürür; boş bırakılan soru puanı düşürmez.</li>
<li><b>Standart puan:</b> Her testin neti, o testin ortalaması ve standart sapmasıyla ortalaması 50, standart sapması 10 olan standart puana çevrilir: 50 + 10 × (net − ortalama) ÷ standart sapma.</li>
<li><b>Ağırlıklı standart puan (ASP):</b> Genel Yetenek ve Genel Kültür standart puanlarının her biri 0,5 ile çarpılıp toplanır.</li>
<li><b>KPSS puanı:</b> 70 + 30 × [2 × (ASP − X) − S] ÷ [2 × (B − X) − S]. Burada X tüm adayların ASP ortalaması, S standart sapması, B en yüksek ASP'dir. En yüksek ASP'ye sahip aday 100 alır.</li>
</ol>
<p>Bir puanın hesaplanabilmesi için iki testten de <b>en az 1 net</b> gerekir. Puan türlerinin hangi kadrolarda kullanıldığını <a href="kpss-puan-turleri.html">KPSS puan türleri</a> rehberinde, önceki yerleştirmelerin taban puanlarını <a href="kpss-taban-puanlari.html">KPSS taban puanları</a> sayfasında görebilirsin. Puanını bulduktan sonra <a href="kpss-tercih-nasil-yapilir.html">KPSS tercihi nasıl yapılır?</a> rehberine ve <a href="ilanlar/kpss-ilanlari.html">güncel KPSS ilanlarına</a> bak. Dil sınavı puanın için <a href="yds-yokdil-puan-hesaplama.html">YDS ve YÖKDİL puan hesaplama</a> sayfasını kullan.</p></div>
<div class="kutu"><h2>Kaynaklar</h2><ul>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2024/KPSS/ORTAOGRETIM/kilavuz18072024.pdf" rel="nofollow noopener">ÖSYM, 2024-KPSS Ortaöğretim Kılavuzu</a>: net kuralı, 0,5 ağırlıklar, en az 1 net şartı ve KPSS puanı formülü</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2026/KPSS/LISANS/kilavuz_Ld01072026.pdf" rel="nofollow noopener">ÖSYM, 2026-KPSS Lisans Kılavuzu</a>: lisans için aynı net kuralı ve formül</li>
<li><a href="https://www.osym.gov.tr/Eklenti/1831,2010kpss94hesplamapdf.pdf" rel="nofollow noopener">ÖSYM, 2010 KPSS P94 puanının hesaplanması</a> ve <a href="https://www.osym.gov.tr/Eklenti/1830,2010kpssp93hesplamapdf.pdf" rel="nofollow noopener">2010 KPSS P93 puanının hesaplanması</a>: test ortalamaları, standart sapmalar, X, S, B ve çözümlü örnekler</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2024/KPSS/LISANS/sayisalbilgiler_kid23082024.pdf" rel="nofollow noopener">ÖSYM, 2024-KPSS Lisans sınav sonuçlarına ilişkin sayısal bilgiler</a>: Genel Yetenek ve Genel Kültür net ortalamaları ve standart sapmaları</li>
</ul><p class="not">Aday Memur bağımsız bir sitedir; ÖSYM ile bağlantısı yoktur. Hesaplayıcının sonucu resmî puan yerine geçmez.</p></div>"""

KPSS_SSS = [
    ("KPSS'de 4 yanlış 1 doğruyu götürür mü?", "Evet. ÖSYM kılavuzuna göre ham puan, doğru sayısından yanlış sayısının dörtte biri çıkarılarak bulunur. Boş bırakılan sorular puanı düşürmez."),
    ("Bu hesaplayıcının sonucu kesin mi?", "Hayır, tahminidir. ÖSYM puanı o sınavın test ortalamaları ve standart sapmasıyla hesaplar. Sayfada hangi yılın değerlerinin kullanıldığı yazar; kesin puan ÖSYM sonuç belgesindeki puandır."),
    ("Puanım neden hesaplanmadı?", "KPSS puanı hesaplanabilmesi için Genel Yetenek ve Genel Kültür testlerinin ikisinden de en az 1 net yapmak gerekir. Netlerden biri 1'in altındaysa ÖSYM o adayın puanını hesaplamaz."),
    ("P94, P93 ve P3 arasındaki fark ne?", "P94 lise (ortaöğretim), P93 önlisans, P3 lisans mezunlarının Genel Yetenek ve Genel Kültür testlerinden aldığı puandır. Her biri kendi sınavına giren adayların sonuçlarıyla hesaplanır. Ayrıntı <a href='kpss-puan-turleri.html'>KPSS puan türleri</a> rehberinde."),
    ("Kaç net kaç puan eder?", "Sabit bir karşılığı yoktur; aynı net her sınavda farklı puan getirir. Hesaplayıcıya netini gir, seçili referans sınava göre tahmini karşılığını görürsün."),
]

DIL_HESAP = """<h1>YDS ve YÖKDİL puan hesaplama</h1>
<p class="kurum">Doğru sayını gir, ÖSYM'nin kuralıyla 100 üzerinden puanını gör. Hesap cihazında yapılır, girdiğin sayılar hiçbir yere gönderilmez.</p>
<div class="kutu hs" id="dil">
<div class="sekme" role="tablist" aria-label="Sınav" style="--n:2"><button type="button" role="tab" aria-selected="true" class="on" data-tur="yds">YDS</button><button type="button" role="tab" aria-selected="false" data-tur="yokdil">YÖKDİL</button></div>
<div class="ikili"><label>Doğru sayısı (80 soru)<input id="d-d" type="number" inputmode="numeric" min="0" max="80" step="1" value="60"></label>
<label>İptal edilen soru sayısı<input id="d-i" type="number" inputmode="numeric" min="0" max="79" step="1" value="0"></label></div>
<div class="sonuc" aria-live="polite"><div><span id="d-ad">YDS puanın</span><b id="d-puan">–</b></div><div class="cipler"><span class="cip" id="d-deger"></span></div></div>
<p class="durum" id="d-uyari"></p>
<p><span class="etiket-t kesin">ÖSYM kuralıyla hesap</span></p>
<p class="not">Yanlış cevaplar puanı düşürmez. ÖSYM sınavdan sonra bir soruyu iptal ederse o soru değerlendirme dışı kalır ve geçerli soruların puan değeri yeniden belirlenir; bu yüzden iptal edilen soru sayısını da girebilirsin. Cevap anahtarı değişirse puanın değişen anahtara göre hesaplanır.</p>
<noscript><p class="durum">Hesaplayıcı JavaScript ile çalışır. Elle hesap: puan = doğru sayısı × 100 ÷ geçerli soru sayısı.</p></noscript>
</div>
<div class="kutu"><h2>YDS ve YÖKDİL puanı nasıl hesaplanır?</h2>
<ul>
<li>İki sınavda da <b>80</b> çoktan seçmeli soru vardır ve sınav <b>180 dakika</b> sürer.</li>
<li>Değerlendirmede <b>yalnız doğru cevaplar</b> sayılır; yanlış cevaplar doğruları götürmez.</li>
<li>Doğru cevap sayısı 100 üzerinden puana çevrilir. Hiç soru iptal edilmediğinde bir doğru <b>1,25 puan</b> eder; örneğin 60 doğru 75 puandır.</li>
<li>YÖKDİL Fen Bilimleri, Sağlık Bilimleri ve Sosyal Bilimler alanlarında yapılır; puan hesabı her alanda aynıdır.</li>
</ul>
<p>Bu kural kâğıt üzerinde yapılan YDS ve YÖKDİL içindir. Elektronik sınavların (e-YDS, e-YDTS) kendi kılavuzları vardır. Dil puanı isteyen kamu ilanları için <a href="ilanlar/">güncel ilanlara</a>, KPSS netlerin için <a href="kpss-puan-hesaplama.html">KPSS puan hesaplama</a> sayfasına bak.</p></div>
<div class="kutu"><h2>Kaynaklar</h2><ul>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2026/YDS-1/kilavuz_yd1d18022026.pdf" rel="nofollow noopener">ÖSYM, 2026-YDS/1 Kılavuzu</a>, değerlendirme bölümü</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2026/YOKDIL-2/kilavuz_ykdl2d16062026.pdf" rel="nofollow noopener">ÖSYM, 2026-YÖKDİL/2 Kılavuzu</a>, değerlendirme bölümü</li>
</ul><p class="not">Aday Memur bağımsız bir sitedir; ÖSYM ile bağlantısı yoktur. Kesin puanın ÖSYM sonuç belgendeki puandır.</p></div>"""

DIL_SSS = [
    ("YDS'de yanlışlar doğruyu götürür mü?", "Hayır. ÖSYM'nin YDS ve YÖKDİL kılavuzlarına göre değerlendirmede yalnız doğru cevaplar dikkate alınır, yanlış cevaplar puanı düşürmez."),
    ("YDS'de bir doğru kaç puan?", "Sınavda 80 soru vardır ve puan 100 üzerinden hesaplanır. Hiç soru iptal edilmediğinde bir doğru 1,25 puandır."),
    ("Soru iptal edilirse puan nasıl hesaplanır?", "İptal edilen soru değerlendirme dışı bırakılır ve kalan geçerli soruların puan değeri yeniden belirlenir. Örneğin 1 soru iptal edilirse bir doğru 100 ÷ 79 puan eder."),
]

HESAP_TARIH = {"kpss-puan-hesaplama.html": "2026-12-28", "yds-yokdil-puan-hesaplama.html": "2026-12-28"}


def _uygulama(ad, url, aciklama):
    return {"@context": "https://schema.org", "@type": "WebApplication", "name": ad, "url": url, "description": aciklama,
            "applicationCategory": "EducationalApplication", "operatingSystem": "Web", "inLanguage": "tr",
            "offers": {"@type": "Offer", "price": "0", "priceCurrency": "TRY"}}


# (yol, başlık, açıklama, gövde, SSS, kırıntı adı, WebApplication adı)
HESAPLAYICILAR = [
    ("kpss-puan-hesaplama.html", "KPSS Puan Hesaplama 2026: P94, P93 ve P3 Tahmini Puan (ÖSYM Formülü) | Aday Memur",
     "KPSS puan hesaplama: Genel Yetenek ve Genel Kültür doğru-yanlış sayını gir, ÖSYM formülüyle lise (P94), önlisans (P93) ve lisans (P3) tahmini puanını gör. Ücretsiz, kayıt gerekmez.",
     KPSS_HESAP, KPSS_SSS, "KPSS puan hesaplama", "KPSS puan hesaplama"),
    ("yds-yokdil-puan-hesaplama.html", "YDS ve YÖKDİL Puan Hesaplama: Doğru Sayısından 100 Üzerinden Puan | Aday Memur",
     "YDS ve YÖKDİL puan hesaplama: doğru sayını gir, ÖSYM kuralıyla 100 üzerinden puanını gör. Yanlışlar götürmez, bir doğru 1,25 puan; iptal edilen soruları da hesaba katar.",
     DIL_HESAP, DIL_SSS, "YDS ve YÖKDİL puan hesaplama", "YDS ve YÖKDİL puan hesaplama"),
]
