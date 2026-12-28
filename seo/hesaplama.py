"""Sınav puan hesaplama sayfaları (28 Aralık 2026): KPSS P94/P93/P3 tahmini puan, YDS ve YÖKDİL puanı.
Hesaplar site/hesap.js içinde tarayıcıda çalışır (CSP: yalnızca 'self' betik). KPSS yöntemi ve referans değerleri
ÖSYM belgelerinden alındı; doğrulanamayan değer yazılmadı, tahmin edilen her değer sayfada belirtildi (SEO_LOG.md)."""

HESAP_CSS = """<style>.hs .sekme{grid-template-columns:repeat(var(--n,3),1fr)}.hs .sekme button{font:600 15px Archivo,system-ui,sans-serif;text-align:center;padding:10px 6px;border-radius:9px;border:0;background:none;color:var(--ink2);cursor:pointer;min-height:44px}
.hs .sekme button.on{background:var(--ink);color:var(--paper)}.hs .izgara{grid-template-columns:repeat(2,1fr)}.hs .izgara label:nth-child(-n+2){grid-column:auto}
.hs [hidden]{display:none!important}.hs fieldset{border:0;margin:0 0 12px;padding:0;min-width:0}.hs .ikili+.ikili,.hs fieldset+.ikili{margin-top:4px}.hs legend{font-weight:700;font-size:15px;margin:4px 0 8px;padding:0}.hs .ikili{display:grid;grid-template-columns:1fr 1fr;gap:14px}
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

def _dy(on, ad, soru):
    """Doğru/yanlış giriş grubu."""
    return (f'<fieldset><legend>{ad} ({soru} soru)</legend><div class="izgara"><label>Doğru<input id="{on}d" type="number" inputmode="numeric" min="0" max="{soru}" step="1" value="25"></label>'
            f'<label>Yanlış<input id="{on}y" type="number" inputmode="numeric" min="0" max="{soru}" step="1" value="8"></label></div></fieldset>')


def _sekme(etiket, secenek):
    return (f'<div class="sekme" role="tablist" aria-label="{etiket}" style="--n:{len(secenek)}">' + "".join(
        f'<button type="button" role="tab" aria-selected="{"true" if n == 0 else "false"}"{" class=on" if n == 0 else ""} data-tur="{k}">{a}</button>'
        for n, (k, a) in enumerate(secenek)) + "</div>")


DIGER = ('<div class="kutu"><h2>Diğer puan hesaplayıcıları</h2><div class="etiket"><a href="kpss-puan-hesaplama.html">KPSS</a><a href="yks-puan-hesaplama.html">YKS (TYT, AYT)</a>'
         '<a href="ales-puan-hesaplama.html">ALES</a><a href="dgs-puan-hesaplama.html">DGS</a><a href="yds-yokdil-puan-hesaplama.html">YDS ve YÖKDİL</a>'
         '<a href="sinav-puan-hesaplama.html">Tüm hesaplayıcılar</a></div></div>')
OSYM_NOT = '<p class="not">Aday Memur bağımsız bir sitedir; ÖSYM ile bağlantısı yoktur. Hesaplayıcının sonucu resmî puan yerine geçmez; kesin puanın ÖSYM sonuç belgendeki puandır.</p>'

ALES_HESAP = ("""<h1>ALES puan hesaplama: sayısal, sözel ve eşit ağırlık</h1>
<p class="kurum">Sayısal ve sözel testteki doğru ve yanlış sayını gir, ÖSYM'nin ALES formülüyle tahmini puanını gör. Hesap cihazında yapılır.</p>
<div class="kutu hs" id="ales">""" + _sekme("Puan türü", [("say", "Sayısal"), ("ea", "Eşit ağırlık"), ("soz", "Sözel")]) + """
<div class="ikili">""" + _dy("a-s", "Sayısal test", 50) + _dy("a-z", "Sözel test", 50) + """</div>
<div class="sonuc" aria-live="polite"><div><span id="a-ad">Tahmini ALES puanın</span><b id="a-puan">–</b></div>
<div class="cipler"><span class="cip">Sayısal net <span id="a-n1">0</span></span><span class="cip">Sözel net <span id="a-n2">0</span></span></div></div>
<p class="durum" id="a-uyari"></p><p><span class="etiket-t">Tahmini sonuç</span></p>
<p class="not">Referans: ÖSYM'nin 2018-ALES/2 Değerlendirme Raporu'ndaki net ortalamaları ve standart sapmaları (sayısal 19,07 ve 13,03; sözel 28,85 ve 9,97). ÖSYM ağırlıklı puan dağılımının S ve B değerlerini açıklamadığı için S, KPSS 2010 belgelerinden çıkan testler arası ilişkiyle; B ise iki testi tam net yapan adayın puanıyla tahmin edildi.</p>
<noscript><p class="durum">Hesaplayıcı JavaScript ile çalışır.</p></noscript></div>
<div class="kutu"><h2>ALES puanı nasıl hesaplanır?</h2><ol>
<li><b>Net:</b> Sayısal ve sözel testte (50'şer soru) doğru sayısından yanlış sayısının dörtte biri çıkarılır.</li>
<li><b>Standart puan:</b> Her testin neti, ortalaması 50 ve standart sapması 10 olan standart puana çevrilir.</li>
<li><b>Ağırlıklı puan:</b> Sayısal puanda sayısal %75 ve sözel %25; sözel puanda sayısal %25 ve sözel %75; eşit ağırlık puanında ikisi %50 ağırlık alır.</li>
<li><b>ALES puanı:</b> 70 + 30 × [2 × (AP − X) − S] ÷ [2 × (B − X) − S]. X tüm adayların ağırlıklı puan ortalaması, S standart sapması, B en yüksek ağırlıklı puandır.</li></ol>
<p>ÖSYM kılavuzuna göre akademik kadrolar için ilgili puan türünde 70, lisansüstü programlar için en az 55 puan aranır; tezsiz yüksek lisansta üniversite daha düşük, lisans mezunlarının doktorasında en az 80 ister. Üniversiteler daha yüksek puan isteyebilir. Akademik ilanlar için <a href="ilanlar/">güncel ilanlara</a> bak.</p></div>
<div class="kutu"><h2>Kaynaklar</h2><ul>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2025/ALES-3/kilavuz_al3d07102025.pdf" rel="nofollow noopener">ÖSYM, 2025-ALES/3 Kılavuzu</a>: net kuralı, puan türü ağırlıkları, formül ve geçerli puanlar</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2018/GENEL/ales2degrapor24122018.pdf" rel="nofollow noopener">ÖSYM, 2018-ALES/2 Değerlendirme Raporu</a>: test ortalamaları ve standart sapmalar</li>
</ul>""" + OSYM_NOT + "</div>" + DIGER)

ALES_SSS = [
    ("ALES'te 4 yanlış 1 doğruyu götürür mü?", "Evet. ÖSYM kılavuzuna göre ham puan, doğru sayısından yanlış sayısının dörtte biri çıkarılarak bulunur."),
    ("ALES'te kaç puan gerekir?", "ÖSYM kılavuzuna göre akademik kadrolar için ilgili puan türünde 70, lisansüstü programlar için en az 55 puan gerekir; üniversiteler daha yüksek puan isteyebilir."),
    ("Bu hesaplayıcının sonucu kesin mi?", "Hayır. ALES puanı her oturumda o oturuma giren adayların sonuçlarına göre hesaplanır. Sayfada kullanılan referans değerler ve tahmin edilen kısımlar yazılıdır."),
]

DGS_HESAP = ("""<h1>DGS puan hesaplama: sayısal, sözel ve eşit ağırlık</h1>
<p class="kurum">Doğru ve yanlış sayını, önlisans not ortalamanı gir, ÖSYM katsayılarıyla tahmini DGS puanını gör. Hesap cihazında yapılır.</p>
<div class="kutu hs" id="dgs">""" + _sekme("Puan türü", [("say", "Sayısal"), ("ea", "Eşit ağırlık"), ("soz", "Sözel")]) + """
<div class="ikili">""" + _dy("g-s", "Sayısal bölüm", 50) + _dy("g-z", "Sözel bölüm", 50) + """</div>
<div class="ikili"><label>Önlisans not ortalaman (100 üzerinden)<input id="g-not" type="number" inputmode="decimal" min="0" max="100" step="0.01" value="75"></label>
<label class="satir"><input id="g-once" type="checkbox"> 2025-DGS ile bir programa yerleştim</label></div>
<div class="sonuc" aria-live="polite"><div><span id="g-ad">Tahmini DGS puanın</span><b id="g-puan">–</b></div>
<div class="cipler"><span class="cip">Sayısal net <span id="g-n1">0</span></span><span class="cip">Sözel net <span id="g-n2">0</span></span><span class="cip">ÖBP <span id="g-obp">0</span></span></div></div>
<p class="durum" id="g-uyari"></p><p><span class="etiket-t">Tahmini sonuç</span></p>
<p class="not">Referans: ÖSYM'nin 2017-DGS Değerlendirme Raporu'ndaki net ortalamaları ve standart sapmaları (sayısal 7,58 ve 9,45; sözel 23,91 ve 13,59) ve aynı rapordaki katsayılar. 2017'de bölümler 60'ar soruydu, 2026'da 50'şer soru; ÖSYM daha yeni test istatistiklerini okuyabildiğimiz bir belgede yayımlamadığı için sonuç kaba bir tahmindir. ÖBP hesabı kesindir.</p>
<noscript><p class="durum">Hesaplayıcı JavaScript ile çalışır.</p></noscript></div>
<div class="kutu"><h2>DGS puanı nasıl hesaplanır?</h2><ol>
<li><b>Net:</b> Sayısal ve sözel bölümde doğru sayısından yanlış sayısının dörtte biri çıkarılır. İki bölümden de en az 1 ham puanı olmayanın puanı hesaplanmaz.</li>
<li><b>Standart puan:</b> Her bölümün neti, ortalaması 50 ve standart sapması 10 olan standart puana çevrilir.</li>
<li><b>Önlisans Başarı Puanı (ÖBP):</b> 100'lük not ortalaması 0,8 ile çarpılır. 50'nin altındaki notlar 50 sayılır; ÖBP 40 ile 80 arasındadır.</li>
<li><b>DGS puanı:</b> Sayısal puan = 3 × sayısal SP + 0,6 × sözel SP + 0,6 × ÖBP. Eşit ağırlık = 1,8 × sayısal SP + 1,8 × sözel SP + 0,6 × ÖBP. Sözel puan = 0,6 × sayısal SP + 3 × sözel SP + 0,6 × ÖBP. Önceki yılın DGS'siyle bir programa yerleşenlerde ÖBP katsayısı 0,45'tir.</li></ol>
<p>Önlisans mezunuysan kamu ilanlarında <a href="kpss-puan-hesaplama.html">KPSS P93 puanın</a> da kullanılır; <a href="ilanlar/onlisans-mezunu-memur-alimi.html">önlisans mezunu memur alımlarına</a> bak.</p></div>
<div class="kutu"><h2>Kaynaklar</h2><ul>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2026/DGS/kilavuz_dgsd15052026.pdf" rel="nofollow noopener">ÖSYM, 2026-DGS Kılavuzu</a>: soru sayısı, net kuralı, ÖBP, en az 1 ham puan şartı ve 0,45 katsayısı</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2018/GENEL/DGSRaporu26032018.pdf" rel="nofollow noopener">ÖSYM, 2017-DGS Değerlendirme Raporu</a>: puan türü katsayıları (Tablo 1), test ortalamaları ve standart sapmalar (Tablo 4)</li>
</ul>""" + OSYM_NOT + "</div>" + DIGER)

DGS_SSS = [
    ("DGS'de 4 yanlış 1 doğruyu götürür mü?", "Evet. ÖSYM kılavuzuna göre ham puan, doğru sayısından yanlış sayısının dörtte biri çıkarılarak bulunur."),
    ("ÖBP nasıl hesaplanır?", "Önlisans not ortalaması 100'lük sistemde 0,8 ile çarpılır. 50'nin altındaki notlar 50 kabul edilir, bu yüzden ÖBP 40 ile 80 arasındadır."),
    ("Geçen yıl DGS ile yerleştiysem puanım düşer mi?", "Evet. ÖSYM kılavuzuna göre bir önceki yılın DGS'siyle bir programa yerleşenlerin ÖBP'si 0,6 yerine 0,45 ile çarpılır."),
]

_YTEST = [("tr", "Türkçe", 40), ("sos", "Sosyal Bilimler", 20), ("mat", "Temel Matematik", 40), ("fen", "Fen Bilimleri", 20),
          ("ede", "Türk Dili ve Edebiyatı", 24), ("t1", "Tarih-1", 10), ("c1", "Coğrafya-1", 6), ("t2", "Tarih-2", 11), ("c2", "Coğrafya-2", 11),
          ("fel", "Felsefe Grubu", 12), ("din", "Din Kültürü veya Ek Felsefe", 6), ("amat", "Matematik", 40), ("fiz", "Fizik", 14),
          ("kim", "Kimya", 13), ("biy", "Biyoloji", 13), ("ydt", "Yabancı Dil (YDT)", 80)]
_VARS = {"tr": 25, "sos": 12, "mat": 15, "fen": 6}


def _ynet(k, ad, n, tyt):
    v = _VARS.get(k, 0)
    return f'<label data-test="{k}"{"" if tyt else " hidden"}>{ad} ({n})<input id="y-{k}" type="number" inputmode="decimal" min="{-n/4:g}" max="{n}" step="0.25" value="{v}"></label>'


YKS_HESAP = ("""<h1>YKS puan hesaplama: TYT, SAY, EA, SÖZ ve DİL</h1>
<p class="kurum">Testlerdeki netlerini gir, ÖSYM'nin 2026 test istatistikleri ve puan ağırlıklarıyla tahmini YKS puanını ve diploma notunla yerleştirme puanını gör. Hesap cihazında yapılır.</p>
<div class="kutu hs" id="yks">""" + _sekme("Puan türü", [("tyt", "TYT"), ("say", "SAY"), ("ea", "EA"), ("soz", "SÖZ"), ("dil", "DİL")]) + """
<p class="not">Net = doğru − yanlış ÷ 4. Örneğin 30 doğru 8 yanlış 28 nettir.</p>
<fieldset><legend>TYT</legend><div class="r-izgara">""" + "".join(_ynet(k, a, n, True) for k, a, n in _YTEST[:4]) + """</div></fieldset>
<fieldset id="y-ayt" hidden><legend>AYT / YDT</legend><div class="r-izgara">""" + "".join(_ynet(k, a, n, False) for k, a, n in _YTEST[4:]) + """
<label id="y-dil-l" hidden>Dil<select id="y-dil"><option value="ing">İngilizce</option><option value="alm">Almanca</option><option value="ara">Arapça</option><option value="fra">Fransızca</option><option value="rus">Rusça</option></select></label></div></fieldset>
<div class="ikili"><label>Diploma notun (100 üzerinden)<input id="y-not" type="number" inputmode="decimal" min="0" max="100" step="0.01" value="80"></label>
<label class="satir"><input id="y-once" type="checkbox"> 2025-YKS ile bir programa yerleştim</label></div>
<div class="sonuc" aria-live="polite"><div><span id="y-ad">Tahmini TYT puanın</span><b id="y-puan">–</b></div>
<div class="cipler"><span class="cip">Toplam net <span id="y-top">0</span></span><span class="cip">Yerleştirme puanı <span id="y-yer">–</span></span></div></div>
<p class="durum" id="y-uyari"></p><p><span class="etiket-t">Tahmini sonuç</span></p>
<p class="not">Referans: ÖSYM'nin 2026-YKS Sayısal Bilgiler'indeki test ortalamaları ve standart sapmaları (tüm adaylar) ve 2020-YKS Değerlendirme Raporu'ndaki ağırlıklar. ÖSYM ağırlıklı puanları en küçüğü 100, en büyüğü 500 olacak biçimde dönüştürür; bu sayfa dönüşümü raporda belirtilen 150 ve 170 noktası ile tam netlerin 500 aldığı nokta arasında doğrusal kabul eder.</p>
<noscript><p class="durum">Hesaplayıcı JavaScript ile çalışır.</p></noscript></div>
<div class="kutu"><h2>YKS puanı nasıl hesaplanır?</h2><ol>
<li><b>Net:</b> Her testte doğru sayısından yanlış sayısının dörtte biri çıkarılır.</li>
<li><b>Standart puan:</b> Her testin neti, ortalaması 50 ve standart sapması 10 olan standart puana çevrilir.</li>
<li><b>TYT puanı:</b> Türkçe %33, Sosyal Bilimler %17, Temel Matematik %33, Fen Bilimleri %17 ağırlıkla birleştirilir. Türkçe ve Temel Matematik'ten 5'er, diğer iki testten 2,5'er net alan aday 150 puan alır.</li>
<li><b>SAY, EA, SÖZ, DİL:</b> TYT %40 ağırlıkla katılır. SAY'da AYT Matematik %30, Fizik, Kimya ve Biyoloji %10'ar; EA'da Edebiyat %18, Tarih-1 %7, Coğrafya-1 %5, Matematik %30; SÖZ'de Edebiyat %18, Tarih-1 %7, Coğrafya-1 %5, Tarih-2 %8, Coğrafya-2 %8, Felsefe Grubu %9, Din Kültürü veya Ek Felsefe %5; DİL'de YDT %60. Her testte soru sayısının %20'si kadar net alan aday 170 puan alır.</li>
<li><b>Yerleştirme puanı:</b> Diploma notu 5 ile çarpılarak Ortaöğretim Başarı Puanı (OBP, 250-500) bulunur ve 0,12 ile çarpılıp puana eklenir. 2025-YKS ile bir programa yerleşenlerde bu katsayı yarıya iner.</li></ol>
<p>TYT puanı için Türkçe veya Temel Matematik'ten en az 0,5 net, diğer puan türleri için ayrıca o türdeki AYT ya da YDT testlerinden birinde en az 0,5 net gerekir. Lise mezunu olarak kamu ilanlarında kullanılan puan <a href="kpss-puan-hesaplama.html">KPSS P94</a>'tür; <a href="ilanlar/lise-mezunu-memur-alimi.html">lise mezunu memur alımlarına</a> bak.</p></div>
<div class="kutu"><h2>Kaynaklar</h2><ul>
<li><a href="https://cdn.osym.gov.tr/pdfdokuman/2026/YKS/SB/sayisal_ykdd21072026.pdf" rel="nofollow noopener">ÖSYM, 2026-YKS Sayısal Bilgiler</a>: test ortalamaları ve standart sapmalar</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2020/GENEL/yksdegraporweb27112020.pdf" rel="nofollow noopener">ÖSYM, 2020-YKS Değerlendirme Raporu</a>: puan ağırlıkları, 100-500 dönüşümü, 150 ve 170 noktaları</li>
<li><a href="https://dokuman.osym.gov.tr/pdfdokuman/2026/YKS/sss_yksd19022026.pdf" rel="nofollow noopener">ÖSYM, 2026-YKS Sık Sorulan Sorular</a>: net kuralı, en az 0,5 net şartı, OBP ve 0,12 katsayısı</li>
</ul>""" + OSYM_NOT + "</div>" + DIGER)

YKS_SSS = [
    ("YKS'de 4 yanlış 1 doğruyu götürür mü?", "Evet. ÖSYM'ye göre ham puan, doğru sayısından yanlış sayısının dörtte biri çıkarılarak bulunur."),
    ("OBP yerleştirme puanına nasıl eklenir?", "Diploma notu 5 ile çarpılarak OBP bulunur (50'nin altı 50 sayılır, OBP 250-500 arasıdır) ve 0,12 ile çarpılıp sınav puanına eklenir. Önceki yıl bir programa yerleşenlerde katsayı yarıya iner."),
    ("Bu hesaplayıcının sonucu kesin mi?", "Hayır. ÖSYM puanı o yılın en düşük ve en yüksek ağırlıklı puanlarına göre 100-500 aralığına çevirir. Sayfa bu dönüşümü ÖSYM'nin açıkladığı 150 ve 170 noktalarından tahmin eder."),
]

TUM_HESAP = ("""<h1>Sınav puan hesaplama: KPSS, YKS, ALES, DGS, YDS ve YÖKDİL</h1>
<p class="kurum">ÖSYM sınavları için tahmini puan hesaplayıcıları. Hepsi ücretsizdir, kayıt istemez ve hesap cihazında yapılır.</p>
<div class="kutu"><ul class="l">
<li><a class="kart" href="kpss-puan-hesaplama.html"><div class="bas">KPSS puan hesaplama</div><div class="kurum">Lise (P94), önlisans (P93) ve lisans (P3) tahmini puan</div></a></li>
<li><a class="kart" href="yks-puan-hesaplama.html"><div class="bas">YKS puan hesaplama</div><div class="kurum">TYT, SAY, EA, SÖZ, DİL ve OBP ile yerleştirme puanı</div></a></li>
<li><a class="kart" href="ales-puan-hesaplama.html"><div class="bas">ALES puan hesaplama</div><div class="kurum">Sayısal, sözel ve eşit ağırlık tahmini puan</div></a></li>
<li><a class="kart" href="dgs-puan-hesaplama.html"><div class="bas">DGS puan hesaplama</div><div class="kurum">Sayısal, sözel, eşit ağırlık ve ÖBP</div></a></li>
<li><a class="kart" href="yds-yokdil-puan-hesaplama.html"><div class="bas">YDS ve YÖKDİL puan hesaplama</div><div class="kurum">Doğru sayısından 100 üzerinden puan, ÖSYM kuralıyla</div></a></li>
</ul></div>
<div class="kutu"><h2>Hangi sonuç kesin, hangisi tahmini?</h2>
<p>YDS ve YÖKDİL puanı yalnız doğru sayısına bağlıdır, bu yüzden hesap kesindir. KPSS, YKS, ALES ve DGS puanlarını ÖSYM o sınava giren adayların ortalaması ve standart sapmasıyla hesaplar; bu sayfalar ÖSYM'nin yayımladığı en yakın yılın değerlerini kullanır ve sonucu "tahmini" olarak gösterir. Her sayfada hangi yılın verisinin kullanıldığı ve kaynaklar yazılıdır.</p>""" + OSYM_NOT + "</div>")

KPSS_HESAP += DIGER
DIL_HESAP += DIGER

HESAP_TARIH = {x: "2026-12-28" for x in ("kpss-puan-hesaplama.html", "yds-yokdil-puan-hesaplama.html", "yks-puan-hesaplama.html", "ales-puan-hesaplama.html", "dgs-puan-hesaplama.html", "sinav-puan-hesaplama.html")}


ANAHTAR_K = {"KPSS puan hesaplama": "kpss puan hesaplama, kpss p94 hesaplama, kpss p93 hesaplama, kpss p3 hesaplama, kpss net hesaplama, kpss kaç net kaç puan",
             "YDS ve YÖKDİL puan hesaplama": "yds puan hesaplama, yökdil puan hesaplama, yds bir doğru kaç puan, yds net hesaplama",
             "YKS puan hesaplama": "yks puan hesaplama, tyt puan hesaplama, ayt puan hesaplama, say puan hesaplama, ea puan hesaplama, söz puan hesaplama, obp hesaplama",
             "ALES puan hesaplama": "ales puan hesaplama, ales sayısal puan, ales eşit ağırlık puan, ales sözel puan, ales net hesaplama",
             "DGS puan hesaplama": "dgs puan hesaplama, dgs sayısal puan, dgs eşit ağırlık, dgs sözel puan, öbp hesaplama",
             "Sınav puan hesaplama": "sınav puan hesaplama, ösym puan hesaplama, kpss yks ales dgs yds puan hesaplama"}


def _anahtar(ad):
    return ANAHTAR_K.get(ad, ad.lower())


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
    ("yks-puan-hesaplama.html", "YKS Puan Hesaplama 2026: TYT, SAY, EA, SÖZ, DİL ve OBP ile Yerleştirme Puanı | Aday Memur",
     "YKS puan hesaplama: TYT ve AYT netlerini gir, ÖSYM'nin 2026 test istatistikleri ve puan ağırlıklarıyla tahmini TYT, SAY, EA, SÖZ, DİL puanını ve OBP ile yerleştirme puanını gör.",
     YKS_HESAP, YKS_SSS, "YKS puan hesaplama", "YKS puan hesaplama"),
    ("ales-puan-hesaplama.html", "ALES Puan Hesaplama: Sayısal, Sözel ve Eşit Ağırlık Tahmini Puan (ÖSYM Formülü) | Aday Memur",
     "ALES puan hesaplama: sayısal ve sözel testteki doğru-yanlış sayını gir, ÖSYM formülüyle tahmini ALES sayısal, sözel ve eşit ağırlık puanını gör. Ücretsiz, kayıt gerekmez.",
     ALES_HESAP, ALES_SSS, "ALES puan hesaplama", "ALES puan hesaplama"),
    ("dgs-puan-hesaplama.html", "DGS Puan Hesaplama: Sayısal, Sözel, Eşit Ağırlık ve ÖBP | Aday Memur",
     "DGS puan hesaplama: doğru-yanlış sayını ve önlisans not ortalamanı gir, ÖSYM katsayılarıyla tahmini DGS sayısal, sözel ve eşit ağırlık puanını ve ÖBP'ni gör.",
     DGS_HESAP, DGS_SSS, "DGS puan hesaplama", "DGS puan hesaplama"),
    ("sinav-puan-hesaplama.html", "Sınav Puan Hesaplama: KPSS, YKS, ALES, DGS, YDS ve YÖKDİL | Aday Memur",
     "ÖSYM sınavları için ücretsiz puan hesaplayıcıları: KPSS P94, P93, P3; YKS TYT ve AYT; ALES; DGS; YDS ve YÖKDİL. Hangi sonucun kesin, hangisinin tahmini olduğu kaynaklarıyla.",
     TUM_HESAP, [], "Sınav puan hesaplama", "Sınav puan hesaplama"),
]
