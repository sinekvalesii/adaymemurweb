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

  function sekmeler(kok, fn) {
    kok.querySelectorAll("[data-tur]").forEach(function (b) {
      b.addEventListener("click", function () {
        kok.querySelectorAll("[data-tur]").forEach(function (x) { x.classList.toggle("on", x === b); x.setAttribute("aria-selected", x === b ? "true" : "false"); });
        fn(b.getAttribute("data-tur"));
      });
    });
  }
  function sp(net, o, s) { return 50 + 10 * (net - o) / s; }

  /* ALES: ÖSYM ALES kılavuzu. SP'ler 0,75/0,25 (SAY), 0,25/0,75 (SÖZ), 0,5/0,5 (EA) ağırlıklı; ALES = 70 + 30[2(AP-X)-S]/[2(B-X)-S].
     Test istatistikleri: ÖSYM 2018-ALES/2 Değerlendirme Raporu, Tablo 2 (Sayısal 19,07 / 13,03; Sözel 28,85 / 9,97; 50'şer soru).
     X = 50 (ağırlıklar toplamı 1). S iki test arasındaki ilişki için KPSS 2010 belgelerinden çıkan değerle (r), B tam netlerin AP'siyle tahmin edilir. */
  function ales() {
    var kok = $("ales"); if (!kok) return;
    var W = { say: [0.75, 0.25, "ALES Sayısal"], soz: [0.25, 0.75, "ALES Sözel"], ea: [0.5, 0.5, "ALES Eşit Ağırlık"] }, tur = "say";
    var T = { so: 19.07, ss: 13.03, zo: 28.85, zs: 9.97, n: 50 };
    function hesapla() {
      var d1 = sayi($("a-sd")), y1 = sayi($("a-sy")), d2 = sayi($("a-zd")), y2 = sayi($("a-zy")), u = "";
      var n1 = d1 - y1 / 4, n2 = d2 - y2 / 4, w = W[tur];
      $("a-n1").textContent = tr(n1, 2); $("a-n2").textContent = tr(n2, 2); $("a-ad").textContent = "Tahmini " + w[2] + " puanın";
      if ([d1, y1, d2, y2].some(function (v) { return v < 0 || v % 1; })) u = "Doğru ve yanlış sayısı 0 veya pozitif tam sayı olmalı.";
      else if (d1 + y1 > T.n || d2 + y2 > T.n) u = "Her testte 50 soru var; doğru ve yanlış toplamı 50'yi geçemez.";
      $("a-uyari").textContent = u;
      if (u) { $("a-puan").textContent = "–"; return; }
      var ap = w[0] * sp(n1, T.so, T.ss) + w[1] * sp(n2, T.zo, T.zs);
      var S = 10 * Math.sqrt(w[0] * w[0] + w[1] * w[1] + 2 * w[0] * w[1] * R2010);
      var B = w[0] * sp(T.n, T.so, T.ss) + w[1] * sp(T.n, T.zo, T.zs), X = 50;
      var p = 70 + 30 * (2 * (ap - X) - S) / (2 * (B - X) - S);
      $("a-puan").textContent = p >= 100 ? "100" : tr(Math.max(p, 0), 3);
    }
    sekmeler(kok, function (t) { tur = t; hesapla(); });
    ["a-sd", "a-sy", "a-zd", "a-zy"].forEach(function (id) { $(id).addEventListener("input", hesapla); });
    hesapla();
  }

  /* DGS: ÖSYM 2026-DGS kılavuzu (net, SP, ÖBP = not x 0,8, en az 1 ham puan) ve ÖSYM 2017-DGS Değerlendirme Raporu
     (Tablo 1 katsayıları: SAY 3 / 0,6 / 0,6; EA 1,8 / 1,8 / 0,6; SÖZ 0,6 / 3 / 0,6; Tablo 4 test istatistikleri: Sayısal 7,58 / 9,45; Sözel 23,91 / 13,59). */
  function dgs() {
    var kok = $("dgs"); if (!kok) return;
    var K = { say: [3, 0.6, "DGS Sayısal"], soz: [0.6, 3, "DGS Sözel"], ea: [1.8, 1.8, "DGS Eşit Ağırlık"] }, tur = "say";
    var T = { so: 7.58, ss: 9.45, zo: 23.91, zs: 13.59, n: 50 };
    function hesapla() {
      var d1 = sayi($("g-sd")), y1 = sayi($("g-sy")), d2 = sayi($("g-zd")), y2 = sayi($("g-zy")), not = sayi($("g-not")), u = "";
      var n1 = d1 - y1 / 4, n2 = d2 - y2 / 4, k = K[tur], obpK = $("g-once").checked ? 0.45 : 0.6;
      var obp = Math.max(Math.min(not, 100), 50) * 0.8;
      $("g-n1").textContent = tr(n1, 2); $("g-n2").textContent = tr(n2, 2); $("g-obp").textContent = tr(obp, 2); $("g-ad").textContent = "Tahmini " + k[2] + " puanın";
      if ([d1, y1, d2, y2].some(function (v) { return v < 0 || v % 1; })) u = "Doğru ve yanlış sayısı 0 veya pozitif tam sayı olmalı.";
      else if (d1 + y1 > T.n || d2 + y2 > T.n) u = "Her testte 50 soru var; doğru ve yanlış toplamı 50'yi geçemez.";
      else if (not < 0 || not > 100) u = "Önlisans not ortalaması 100'lük sistemde 0 ile 100 arasında olmalı.";
      else if (n1 < 1 || n2 < 1) u = "ÖSYM kuralına göre iki testten de en az 1 ham puanı olmayanın DGS puanı hesaplanmaz.";
      $("g-uyari").textContent = u;
      if (u) { $("g-puan").textContent = "–"; return; }
      var p = k[0] * sp(n1, T.so, T.ss) + k[1] * sp(n2, T.zo, T.zs) + obpK * obp;
      $("g-puan").textContent = tr(p, 3);
    }
    sekmeler(kok, function (t) { tur = t; hesapla(); });
    ["g-sd", "g-sy", "g-zd", "g-zy", "g-not", "g-once"].forEach(function (id) { $(id).addEventListener("input", hesapla); $(id).addEventListener("change", hesapla); });
    hesapla();
  }

  /* YKS: ÖSYM 2020-YKS Değerlendirme Raporu (Tablo 1 TYT ağırlıkları %33/17/33/17; Tablo 2 SAY/SÖZ/EA/DİL ağırlıkları;
     dönüşüm: en küçüğü 100, en büyüğü 500; TYT'de Türkçe ve Temel Matematik 5, diğerleri 2,5 net alan 150; diğer puan türlerinde
     her testte soru sayısının %20'si kadar net alan 170). Test ortalamaları: ÖSYM 2026-YKS Sayısal Bilgiler (tüm adaylar).
     Tahmin: dönüşüm 150/170 noktası ile tam netlerin (500) arasında doğrusal kabul edilir. OBP = diploma notu x 5, katsayı 0,12 (2026-YKS SSS). */
  var YT = {
    tr: ["Türkçe", 40, 20.1, 8.3], sos: ["Sosyal Bilimler", 20, 10.0, 4.0], mat: ["Temel Matematik", 40, 6.4, 7.5], fen: ["Fen Bilimleri", 20, 3.9, 5.0],
    ede: ["Türk Dili ve Edebiyatı", 24, 6.5, 5.4], t1: ["Tarih-1", 10, 2.9, 2.9], c1: ["Coğrafya-1", 6, 1.9, 1.8], t2: ["Tarih-2", 11, 1.9, 2.5],
    c2: ["Coğrafya-2", 11, 2.4, 2.7], fel: ["Felsefe Grubu", 12, 1.8, 2.2], din: ["Din Kültürü veya Ek Felsefe", 6, 2.0, 2.2],
    amat: ["Matematik (AYT)", 40, 7.1, 8.9], fiz: ["Fizik", 14, 2.6, 3.6], kim: ["Kimya", 13, 2.1, 3.6], biy: ["Biyoloji", 13, 3.0, 3.6],
    ydt: ["Yabancı Dil (YDT)", 80, 37.6, 21.4]
  };
  var YDIL = { ing: [37.6, 21.4, "İngilizce"], alm: [36.0, 23.4, "Almanca"], ara: [38.7, 22.4, "Arapça"], fra: [43.6, 20.3, "Fransızca"], rus: [51.0, 23.4, "Rusça"] };
  var YW = {
    tyt: { ad: "TYT", w: { tr: 0.33, sos: 0.17, mat: 0.33, fen: 0.17 } },
    say: { ad: "SAY", w: { tr: 0.132, sos: 0.068, mat: 0.132, fen: 0.068, amat: 0.30, fiz: 0.10, kim: 0.10, biy: 0.10 } },
    ea: { ad: "EA", w: { tr: 0.132, sos: 0.068, mat: 0.132, fen: 0.068, ede: 0.18, t1: 0.07, c1: 0.05, amat: 0.30 } },
    soz: { ad: "SÖZ", w: { tr: 0.132, sos: 0.068, mat: 0.132, fen: 0.068, ede: 0.18, t1: 0.07, c1: 0.05, t2: 0.08, c2: 0.08, fel: 0.09, din: 0.05 } },
    dil: { ad: "DİL", w: { tr: 0.132, sos: 0.068, mat: 0.132, fen: 0.068, ydt: 0.60 } }
  };
  function yks() {
    var kok = $("yks"); if (!kok) return;
    var tur = "tyt";
    function istat(k) { var t = YT[k]; if (k === "ydt") { var d = YDIL[$("y-dil").value]; return [t[1], d[0], d[1]]; } return [t[1], t[2], t[3]]; }
    function ap(w, netf) { var a = 0; for (var k in w) { var s = istat(k); a += w[k] * sp(netf(k, s[0]), s[1], s[2]); } return a; }
    function hesapla() {
      var w = YW[tur].w, u = "", top = 0;
      kok.querySelectorAll("[data-test]").forEach(function (el) { el.hidden = !(el.getAttribute("data-test") in w); });
      $("y-dil-l").hidden = !("ydt" in w); $("y-ayt").hidden = tur === "tyt";
      for (var k in w) {
        var v = sayi($("y-" + k)), n = YT[k][1];
        if (v < -n / 4 || v > n) u = YT[k][0] + " neti -" + tr(n / 4, 2) + " ile " + n + " arasında olmalı.";
        top += v;
      }
      if (!u && sayi($("y-tr")) < 0.5 && sayi($("y-mat")) < 0.5) u = "ÖSYM kuralına göre TYT puanı için Türkçe veya Temel Matematik testinden en az 0,5 net gerekir.";
      if (!u && tur !== "tyt" && !Object.keys(w).some(function (k) { return ["tr", "sos", "mat", "fen"].indexOf(k) < 0 && sayi($("y-" + k)) >= 0.5; }))
        u = "Bu puan türü için alan testlerinden en az birinde 0,5 net gerekir.";
      $("y-top").textContent = tr(top, 2); $("y-ad").textContent = "Tahmini " + YW[tur].ad + " puanın";
      var not = sayi($("y-not")); if (!u && $("y-not").value !== "" && (not < 0 || not > 100)) u = "Diploma notu 0 ile 100 arasında olmalı.";
      $("y-uyari").textContent = u;
      if (u) { $("y-puan").textContent = "–"; $("y-yer").textContent = "–"; return; }
      var a = ap(w, function (k) { return sayi($("y-" + k)); });
      var capa = ap(w, function (k, n) { return tur === "tyt" ? ((k === "tr" || k === "mat") ? 5 : 2.5) : 0.2 * n; });
      var tam = ap(w, function (k, n) { return n; }), alt = tur === "tyt" ? 150 : 170;
      var p = Math.min(500, Math.max(100, alt + (a - capa) * (500 - alt) / (tam - capa)));
      $("y-puan").textContent = tr(p, 3);
      if ($("y-not").value === "") { $("y-yer").textContent = "Diploma notunu gir"; return; }
      var obp = Math.max(not, 50) * 5, kat = $("y-once").checked ? 0.06 : 0.12;
      $("y-yer").textContent = tr(p + kat * obp, 3) + " (OBP " + tr(obp, 1) + ")";
    }
    sekmeler(kok, function (t) { tur = t; hesapla(); });
    kok.querySelectorAll("input,select").forEach(function (el) { el.addEventListener("input", hesapla); el.addEventListener("change", hesapla); });
    hesapla();
  }

  kpss(); dil(); ales(); dgs(); yks();
})();
