/* Aday Memur sınav puan hesaplayıcıları (KPSS P94/P93/P3, YDS, YÖKDİL). Tarayıcıda çalışır, hiçbir veri gönderilmez.
   KPSS: ÖSYM kılavuzlarındaki yöntem. Ham puan = doğru - yanlış/4; standart puan = 50 + 10 x (ham - ortalama) / standart sapma;
   ASP = 0,5 x SP(Genel Yetenek) + 0,5 x SP(Genel Kültür); KPSS puanı = 70 + 30 x [2(ASP - X) - S] / [2(B - X) - S].
   Referans değerleri: seo/hesaplama.py içindeki kaynak listesi ve SEO_LOG.md (2026-12-28). */
(function () {
  "use strict";
  var KPSS = {
    p94: { ad: "KPSS P94", duzey: "Lise (ortaöğretim)", gm: 22.278, gs: 12.075, km: 17.968, ks: 9.555, X: 50.000, S: 8.754, B: 86.960,
      ref: "Referans: ÖSYM'nin 2010 KPSS P94 hesaplama belgesindeki test ortalamaları ve dağılım değerleri (X, S, B). ÖSYM ortaöğretim için daha yeni test istatistiklerini bu sayfada kullanılabilecek biçimde yayımlamadığından sonuç eski bir sınavın dağılımına göredir." },
    p93: { ad: "KPSS P93", duzey: "Önlisans", gm: 21.965, gs: 10.501, km: 15.169, ks: 9.723, X: 49.992, S: 8.525, B: 86.150,
      ref: "Referans: ÖSYM'nin 2010 KPSS P93 hesaplama belgesindeki test ortalamaları ve dağılım değerleri (X, S, B). ÖSYM önlisans için daha yeni test istatistiklerini bu sayfada kullanılabilecek biçimde yayımlamadığından sonuç eski bir sınavın dağılımına göredir." },
    p3: { ad: "KPSS P3", duzey: "Lisans", gm: 16.730, gs: 9.098, km: 18.861, ks: 10.517, X: 50, S: null, B: null,
      ref: "Referans: ÖSYM'nin 2024 KPSS Lisans sayısal bilgilerindeki net ortalamaları ve standart sapmaları. ÖSYM ASP dağılımının S ve B değerlerini açıklamadığı için bunlar 2010 belgelerindeki oranlarla tahmin edildi." }
  };
  // 2010 P94 ve P93 belgelerinden: S = 10 x kök((1 + r) / 2) ile iki test arasındaki ilişki (r) ve en yüksek ASP'nin ortalamadan uzaklığı (B - X) / S.
  var R2010 = ((2 * Math.pow(0.8754, 2) - 1) + (2 * Math.pow(0.8525, 2) - 1)) / 2;
  var K2010 = ((86.960 - 50.000) / 8.754 + (86.150 - 49.992) / 8.525) / 2;
  function tahminiSB() { var S = 10 * Math.sqrt((1 + R2010) / 2); return { X: 50, S: S, B: 50 + K2010 * S }; }

  function sayi(el) { var v = parseFloat(String(el.value).replace(",", ".")); return isFinite(v) ? v : 0; }
  function tr(x, h) { return x.toLocaleString("tr-TR", { minimumFractionDigits: h, maximumFractionDigits: h }); }
  function $(id) { return document.getElementById(id); }

  function kpss() {
    var kok = $("kpss"); if (!kok) return;
    var tur = "p94", ozel = false;
    var alan = ["gy-d", "gy-y", "gk-d", "gk-y"].map($);
    var refAlan = ["r-gm", "r-gs", "r-km", "r-ks"].map($);
    function refYaz() { var t = KPSS[tur]; [t.gm, t.gs, t.km, t.ks].forEach(function (v, i) { refAlan[i].value = v; }); ozel = false; }
    function hesapla() {
      var t = KPSS[tur], d1 = sayi(alan[0]), y1 = sayi(alan[1]), d2 = sayi(alan[2]), y2 = sayi(alan[3]);
      var n1 = d1 - y1 / 4, n2 = d2 - y2 / 4, uyari = "";
      $("gy-net").textContent = tr(n1, 2); $("gk-net").textContent = tr(n2, 2); $("top-net").textContent = tr(n1 + n2, 2);
      $("puan-ad").textContent = "Tahmini " + t.ad + " puanın";
      if ([d1, y1, d2, y2].some(function (v) { return v < 0 || v % 1; })) uyari = "Doğru ve yanlış sayısı 0 veya pozitif tam sayı olmalı.";
      else if (d1 + y1 > 60 || d2 + y2 > 60) uyari = "Her testte 60 soru var; doğru ve yanlış toplamı 60'ı geçemez.";
      else if (n1 < 1 || n2 < 1) uyari = "ÖSYM kuralına göre iki testten de en az 1 net yapmayanın KPSS puanı hesaplanmaz.";
      var c = ozel ? { gm: sayi(refAlan[0]), gs: sayi(refAlan[1]), km: sayi(refAlan[2]), ks: sayi(refAlan[3]) } : t;
      if (!uyari && (c.gs <= 0 || c.ks <= 0)) uyari = "Standart sapma 0'dan büyük olmalı.";
      $("uyari").textContent = uyari;
      if (uyari) { $("puan").textContent = "–"; return; }
      var sb = (!ozel && t.S) ? t : tahminiSB();
      var sp1 = 50 + 10 * (n1 - c.gm) / c.gs, sp2 = 50 + 10 * (n2 - c.km) / c.ks, asp = 0.5 * sp1 + 0.5 * sp2;
      var p = 70 + 30 * (2 * (asp - sb.X) - sb.S) / (2 * (sb.B - sb.X) - sb.S);
      $("puan").textContent = p >= 100 ? "100" : tr(Math.max(p, 0), 3);
      $("ust-sinir").textContent = p >= 100 ? "Bu netler referans sınavda en yüksek puana (100) denk geliyor." : "";
      $("adim").textContent = "Standart puanlar: Genel Yetenek " + tr(sp1, 3) + ", Genel Kültür " + tr(sp2, 3) + " · Ağırlıklı standart puan (ASP): " + tr(asp, 3);
    }
    kok.querySelectorAll("[data-tur]").forEach(function (b) {
      b.addEventListener("click", function () {
        tur = b.getAttribute("data-tur");
        kok.querySelectorAll("[data-tur]").forEach(function (x) { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        $("referans").textContent = KPSS[tur].ref; refYaz(); hesapla();
      });
    });
    alan.forEach(function (a) { a.addEventListener("input", hesapla); });
    refAlan.forEach(function (a) { a.addEventListener("input", function () { ozel = true; hesapla(); }); });
    $("r-sifirla").addEventListener("click", function () { refYaz(); hesapla(); });
    $("referans").textContent = KPSS[tur].ref; refYaz(); hesapla();
  }

  function dil() {
    var kok = $("dil"); if (!kok) return;
    var ad = { yds: "YDS", yokdil: "YÖKDİL" }, tur = "yds";
    function hesapla() {
      var d = sayi($("d-d")), i = sayi($("d-i")), gecerli = 80 - i, u = "";
      if (d < 0 || i < 0 || d % 1 || i % 1) u = "Sayılar 0 veya pozitif tam sayı olmalı.";
      else if (gecerli < 1) u = "İptal edilen soru sayısı 80'den az olmalı.";
      else if (d > gecerli) u = "Doğru sayısı geçerli soru sayısını (" + gecerli + ") geçemez.";
      $("d-uyari").textContent = u;
      $("d-ad").textContent = ad[tur] + " puanın";
      if (u) { $("d-puan").textContent = "–"; $("d-deger").textContent = ""; return; }
      $("d-puan").textContent = tr(d * 100 / gecerli, 2);
      $("d-deger").textContent = "Bir doğru " + (100 / gecerli).toLocaleString("tr-TR", { maximumFractionDigits: 3 }) + " puan · Geçerli soru " + gecerli;
    }
    kok.querySelectorAll("[data-tur]").forEach(function (b) {
      b.addEventListener("click", function () {
        tur = b.getAttribute("data-tur");
        kok.querySelectorAll("[data-tur]").forEach(function (x) { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        hesapla();
      });
    });
    ["d-d", "d-i"].forEach(function (id) { $(id).addEventListener("input", hesapla); });
    hesapla();
  }

  kpss(); dil();
})();
