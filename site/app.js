"use strict";
const IL = {"01":"Adana","02":"Adıyaman","03":"Afyonkarahisar","04":"Ağrı","05":"Amasya","06":"Ankara","07":"Antalya","08":"Artvin","09":"Aydın","10":"Balıkesir","11":"Bilecik","12":"Bingöl","13":"Bitlis","14":"Bolu","15":"Burdur","16":"Bursa","17":"Çanakkale","18":"Çankırı","19":"Çorum","20":"Denizli","21":"Diyarbakır","22":"Edirne","23":"Elazığ","24":"Erzincan","25":"Erzurum","26":"Eskişehir","27":"Gaziantep","28":"Giresun","29":"Gümüşhane","30":"Hakkari","31":"Hatay","32":"Isparta","33":"Mersin","34":"İstanbul","35":"İzmir","36":"Kars","37":"Kastamonu","38":"Kayseri","39":"Kırklareli","40":"Kırşehir","41":"Kocaeli","42":"Konya","43":"Kütahya","44":"Malatya","45":"Manisa","46":"Kahramanmaraş","47":"Mardin","48":"Muğla","49":"Muş","50":"Nevşehir","51":"Niğde","52":"Ordu","53":"Rize","54":"Sakarya","55":"Samsun","56":"Siirt","57":"Sinop","58":"Sivas","59":"Tekirdağ","60":"Tokat","61":"Trabzon","62":"Tunceli","63":"Şanlıurfa","64":"Uşak","65":"Van","66":"Yozgat","67":"Zonguldak","68":"Aksaray","69":"Bayburt","70":"Karaman","71":"Kırıkkale","72":"Batman","73":"Şırnak","74":"Bartın","75":"Ardahan","76":"Iğdır","77":"Yalova","78":"Karabük","79":"Kilis","80":"Osmaniye","81":"Düzce"};
const TUR = {memur:"Memur",sozlesmeli:"Sözleşmeli",isci:"İşçi",akademik:"Akademik",kolluk:"Askerî / Kolluk",diger:"Diğer"};
const EG_SIRA = ["ilkogretim","ortaogretim","onlisans","lisans","yukseklisans","doktora"];
const EG = {ilkogretim:"İlköğretim",ortaogretim:"Ortaöğretim",onlisans:"Önlisans",lisans:"Lisans",yukseklisans:"Yüksek lisans",doktora:"Doktora"};
const PUAN = ["P94","P93","P3"];
const $ = s => document.querySelector(s);
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const katla = s => (s||"").replace(/[İIıîÎ]/g,"i").replace(/[Şş]/g,"s").replace(/[Ğğ]/g,"g").replace(/[ÜüûÛ]/g,"u").replace(/[Öö]/g,"o").replace(/[Çç]/g,"c").replace(/[Ââ]/g,"a").toLowerCase().replace(/\s+/g," ").trim();
const oku = (k, v) => { try { return JSON.parse(localStorage.getItem(k)) ?? v; } catch { return v; } };
const yaz = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const kalan = s => { if (!s) return null; const d = new Date(s + "T23:59:59+03:00"); return Math.floor((d - Date.now()) / 864e5); };
const tarih = s => s ? new Date(s).toLocaleDateString("tr-TR", {day:"numeric", month:"long", year:"numeric"}) : "";

let ILANLAR = [], IPTALLER = [], GUNCEL = "", profil = Object.assign({egitim:"", bolum:"", puanlar:{}, iller:[]}, oku("am_profil", {})), kayit = oku("am_kayit", []);
let filtre = {arama:"", tur:"", egitim:"", puanTuru:"", puan:"", il:"", siralama:"yeni"};

// ---- Uygunluk (Android uygulamasıyla aynı mantık) ----
const BOS = new Set(["ve","bolumu","bolum","programi","lisans","onlisans","fakultesi","mezun","bilimi","bilimleri"]);
function bolumAnahtar(b) {
  const k = katla(b).replace(/[^a-z\s]/g," ").replace(/\s+/g," ").trim();
  if (!k) return []; if (k.endsWith("muhendisligi")) return [k];
  const kel = k.split(" ").filter(w => w.length > 3 && !BOS.has(w));
  return kel.length ? [kel.join(" "), kel[0]] : [k];
}
function uygunluk(i, p, detay) {
  const g = []; const E = (s, m) => g.push([s, m]);
  const kg = kalan(i.sonBasvuru); if (kg !== null && kg < 0) E("H", "Başvuru süresi doldu");
  if (p.egitim) {
    if (!i.egitim.length) E("B", "Öğrenim şartı ilan metninde");
    else if (i.egitim.includes(p.egitim)) E("E", `${EG[p.egitim]} mezunları başvurabilir`);
    else if (EG_SIRA.indexOf(p.egitim) > Math.max(...i.egitim.map(e => EG_SIRA.indexOf(e)))) E("B", `Kadrolar ${i.egitim.map(e=>EG[e]).join(", ")} düzeyinde`);
    else E("H", `İstenen: ${i.egitim.map(e=>EG[e]).join(", ")}`);
  }
  const pu = p.puanlar || {};
  if (i.kpssGerekli === false) E("E", "KPSS şartı yok");
  else if (i.kpss.length) {
    const es = i.kpss.filter(k => pu[k.tur] != null);
    if (!es.length) E("H", `İstenen puan türü: ${i.kpss.map(k=>k.tur).join(", ")}`);
    else { const y = es.find(k => k.min == null || pu[k.tur] >= k.min);
      if (y) E("E", y.min != null ? `KPSS ${y.tur}: ${pu[y.tur]} ≥ ${y.min} taban` : `KPSS ${y.tur} puanınla başvurabilirsin`);
      else E("H", `KPSS ${es[0].tur}: ${pu[es[0].tur]} < ${es[0].min} taban`); }
  } else if (i.kpssGerekli === true) E("B", "KPSS istenir; puan türü ilan metninde");
  else E("B", "KPSS şartını ilan metninden kontrol et");
  if (i.bolumSarti === "yok") E("E", "Bölüm şartı yok");
  else if (p.bolum) {
    const m = katla([detay||"", i.ozet, (i.bolumler||[]).join(" "), (i.unvanlar||[]).join(" ")].join(" "));
    if (bolumAnahtar(p.bolum).some(a => m.includes(a))) E("E", `${p.bolum} ilanda geçiyor`);
    else E("B", "Bölüm şartını ilan metninden kontrol et");
  }
  const yas = p.dogumYili ? new Date().getFullYear() - +p.dogumYili : null;
  if (yas && i.yasUst) {
    if (yas > i.yasUst) E("H", `Yaş sınırı: ${i.yasUst} yaşını doldurmamış olmak (sen ~${yas})`);
    else if (yas >= i.yasUst - 1) E("B", `${i.yasUst} yaş sınırına çok yakınsın; doğum gününe göre kontrol et`);
    else E("E", `Yaş sınırı ${i.yasUst} · sen ~${yas}`);
  }
  if (yas && i.yasAlt && yas < i.yasAlt) E("H", `En az ${i.yasAlt} yaşını doldurmuş olmak gerekiyor`);
  if ((i.ehliyet||[]).length && Array.isArray(p.ehliyet)) {
    if (p.ehliyet.some(e => i.ehliyet.includes(e))) E("E", `${i.ehliyet.filter(e => p.ehliyet.includes(e)).join(", ")} sınıfı sürücü belgen var`);
    else E("B", `İlanda ${i.ehliyet.join(", ")} sınıfı sürücü belgesi geçiyor`);
  }
  if (p.kpssYili && (i.kpssYil||[]).length && i.kpssGerekli !== false) {
    if (i.kpssYil.includes(+p.kpssYili)) E("E", `${p.kpssYili} KPSS puanı geçerli`);
    else E("B", `İlan ${i.kpssYil.join(" / ")} KPSS puanı istiyor; seninki ${p.kpssYili}`);
  }
  const ser = (p.sertifikalar||"").split(",").map(x => x.trim()).filter(x => x.length > 2);
  if (ser.length && detay) { const m = katla(detay); ser.filter(x => m.includes(katla(x))).forEach(x => E("E", `“${x}” ilanda geçiyor`)); }
  if ((p.iller||[]).length) {
    if (!i.iller.length) E("E", "Türkiye geneli / çok ilde kadro");
    else if (i.iller.some(x => p.iller.includes(x))) E("E", i.iller.map(x=>IL[x]).join(", "));
    else E("H", `Kadro yeri: ${i.iller.map(x=>IL[x]).join(", ")}`);
  }
  const h = g.filter(x=>x[0]==="H").length, b = g.filter(x=>x[0]==="B").length, e = g.length - h - b;
  return {durum: h ? "DEGIL" : b ? "KONTROL" : "UYGUN", puan: e*10 - b*3 - h*50 + (i.kadro ? Math.min(10, Math.log10(i.kadro+1)*3) : 0), g};
}
const DURUM = {plan:"Başvuracağım", basvurdum:"Başvurdum", sonuc:"Sonuç bekleniyor", kazandim:"Kazandım", olmadi:"Olmadı"};
const basvuru = id => (profil.basvuru||{})[id]?.d || "";
async function durumYaz(id, d) {
  const b = {...(profil.basvuru||{})}; if (d) b[id] = {d, t: BUGUN()}; else delete b[id];
  profil.basvuru = b; if (d && !kayit.includes(id)) { kayit = [...kayit, id]; yaz("am_kayit", kayit); hesapGuncelle({kayit}); }
  return profilKaydet();
}
let KARS = oku("am_kars", []);
function icsIndir(list, ad = "aday-memur-basvurular.ics") {
  const z = s => s.replace(/-/g, ""), kac = s => String(s||"").replace(/[\\,;]/g, m => "\\" + m).replace(/\n/g, " ");
  const ev = list.filter(i => i.sonBasvuru).map(i => { const g = new Date(i.sonBasvuru + "T12:00:00Z"); g.setUTCDate(g.getUTCDate() + 1);
    return ["BEGIN:VEVENT", `UID:${i.id}@adaymemur.com.tr`, `DTSTAMP:${new Date().toISOString().replace(/[-:]/g,"").slice(0,15)}Z`, `DTSTART;VALUE=DATE:${z(i.sonBasvuru)}`, `DTEND;VALUE=DATE:${g.toISOString().slice(0,10).replace(/-/g,"")}`,
      `SUMMARY:Son başvuru: ${kac(i.baslik)}`, `DESCRIPTION:${kac(i.kurum)} · ${SITE}ilan/${i.id}.html`, `URL:${i.url}`,
      "BEGIN:VALARM", "TRIGGER:-P3D", "ACTION:DISPLAY", "DESCRIPTION:3 gün kaldı", "END:VALARM",
      "BEGIN:VALARM", "TRIGGER:-PT15H", "ACTION:DISPLAY", "DESCRIPTION:Son gün", "END:VALARM", "END:VEVENT"].join("\r\n"); });
  const b = new Blob(["BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Aday Memur//TR\r\nCALSCALE:GREGORIAN\r\n" + ev.join("\r\n") + "\r\nEND:VCALENDAR\r\n"], {type: "text/calendar"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = ad; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000);
}
const profilVar = () => profil.egitim || Object.keys(profil.puanlar||{}).length || profil.bolum;
const D_AD = {iptal:"İptal duyurusu", duzeltme:"Düzeltme duyurusu", uzatma:"Süre uzatımı duyurusu"};
const BUGUN = () => new Date(Date.now() + 3*36e5).toISOString().slice(0,10);
const ertesi = s => new Date(Date.parse(s + "T12:00:00Z") + 864e5).toISOString().slice(0,10).replace(/-/g,"");
/** Tek çizgi ikon seti (ikon.svg). Emoji kullanılmaz: her cihazda farklı çizilir. */
const ik = ad => `<svg class="ik" aria-hidden="true"><use href="ikon.svg#${ad}"/></svg>`;
const acilmadi = i => !!i.basvuruBaslangic && i.basvuruBaslangic > BUGUN();
const kisaT = s => new Date(s).toLocaleDateString("tr-TR", {day:"numeric", month:"short"});
const aktifler = () => ILANLAR.filter(i => { const k = kalan(i.sonBasvuru); return k === null || k >= 0; });
const uygunlar = () => aktifler().filter(i => !i.duyuru).map(i => [i, uygunluk(i, profil)]).filter(x => x[1].durum !== "DEGIL").sort((a,b) => (a[1].durum===b[1].durum ? 0 : a[1].durum==="UYGUN" ? -1 : 1) || b[1].puan - a[1].puan);
function sayac() { const el = $("#uy-say"); if (!el) return; const n = profilVar() ? uygunlar().filter(x=>x[1].durum==="UYGUN").length : 0; el.textContent = n ? (n > 99 ? "99+" : n) : ""; }
function toast(b, m) {
  let t = document.querySelector(".yakinda");
  if (!t) { t = document.createElement("div"); t.className = "yakinda"; document.body.appendChild(t); }
  t.innerHTML = `<b>${esc(b)}</b><span>${esc(m)}</span>`;
  t.classList.add("acik"); clearTimeout(t._z); t._z = setTimeout(() => t.classList.remove("acik"), 3500);
}
const BOLGE = {"Marmara":"10 11 16 17 22 34 39 41 54 59 77","Ege":"03 09 20 35 43 45 48 64","İç Anadolu":"06 18 26 38 40 42 50 51 58 66 68 70 71","Akdeniz":"01 07 15 31 32 33 46 80","Karadeniz":"05 08 14 19 28 29 37 52 53 55 57 60 61 67 69 74 78 81","Doğu Anadolu":"04 12 13 23 24 25 30 36 44 49 62 65 75 76","Güneydoğu":"02 21 27 47 56 63 72 73 79"};
async function profilKaydet() { yaz("am_profil", profil); sayac(); return hesapGuncelle({profil}); }

// ---- Görünümler ----
function kart(i, u) {
  const k = kalan(i.sonBasvuru);
  const son = k === null ? "" : k < 0 ? "Süresi doldu" : k === 0 ? "Son gün bugün" : `${k} gün kaldı`;
  const bas = (i.kurum||i.baslik).split(/\s+/).filter(w=>w.length>2).slice(0,2).map(w=>w[0]).join("").toLocaleUpperCase("tr");
  const cip = [TUR[i.tur], i.kadro ? `${i.kadro} kadro` : "", ...i.kpss.map(x => x.min ? `${x.tur} ≥ ${x.min}` : x.tur), ...i.egitim.map(e=>EG[e])].filter(Boolean);
  const etk = u ? `<span class="etiket e-${u.durum}">${{UYGUN:ik("tik") + " Uygunsun",KONTROL:"Kontrol et",DEGIL:"Uygun değil"}[u.durum]}</span>` : "";
  if (acilmadi(i)) cip.unshift(`Başvuru açılışı: ${kisaT(i.basvuruBaslangic)}`);
  if (i.uzatma) cip.unshift(`Süre uzatıldı: ${kisaT(i.uzatma.yeni)}`);
  if (i.duyurular?.length) cip.unshift([...new Set(i.duyurular.map(d => d.tip === "iptal" ? ik("uyari") + " İptal duyurusu var" : "Düzeltme duyurusu var"))].join(" · "));
  if (i.duyuru) cip.unshift(D_AD[i.duyuru] || "Duyuru");
  return `<a class="kart ${u?.durum==="UYGUN"?"k-uygun":""}" href="#/ilan/${encodeURIComponent(i.id)}"><div class="ust1"><div class="logo">${esc(bas)}</div><div><div class="kurum">${esc(i.kurum)}</div><div class="kurum">${esc(i.iller.length ? i.iller.slice(0,3).map(x=>IL[x]).join(", ") + (i.iller.length>3?"…":"") : "Türkiye geneli")}</div></div></div>
  <div class="bas">${esc(i.baslik)}</div><div class="cipler">${cip.map(c=>`<span class="cip ${c.startsWith("Başvuru ")?"c-yakin":""}">${esc(c)}</span>`).join("")}</div>
  <div class="alt1"><span class="son ${k!==null&&k<=2?"acil":""}">${son}</span>${etk}</div></a>`;
}
function filtrele(list) {
  const t = katla(filtre.arama).split(" ").filter(Boolean);
  let o = list.filter(i => {
    const k = kalan(i.sonBasvuru); if (k !== null && k < 0) return false;
    if (filtre.tur && i.tur !== filtre.tur) return false;
    if (filtre.egitim && i.egitim.length && !i.egitim.includes(filtre.egitim)) return false;
    if (filtre.il && i.iller.length && !i.iller.includes(filtre.il)) return false;
    if (filtre.puanTuru && i.kpssGerekli !== false) { const x = i.kpss.find(k => k.tur === filtre.puanTuru); if (!x) return false; if (filtre.puan && x.min && x.min > +filtre.puan) return false; }
    else if (filtre.puan && i.kpssGerekli !== false && i.kpss.length && i.kpss.every(x => x.min && x.min > +filtre.puan)) return false;
    if (t.length) { const h = katla([i.baslik, i.kurum, (i.unvanlar||[]).join(" "), i.iller.map(x=>IL[x]).join(" "), TUR[i.tur], i.ozet].join(" ")); if (!t.every(w => h.includes(w))) return false; }
    return true;
  });
  if (filtre.siralama === "sonGun") o.sort((a,b) => (a.sonBasvuru||"9").localeCompare(b.sonBasvuru||"9"));
  if (filtre.siralama === "kadro") o.sort((a,b) => (b.kadro||0) - (a.kadro||0));
  return o;
}
const secenek = (obj, sec, bos) => `<option value="">${bos}</option>` + Object.entries(obj).map(([k,v]) => `<option value="${k}" ${k===sec?"selected":""}>${esc(v)}</option>`).join("");
const ilSirali = () => Object.entries(IL).sort((a,b)=>a[1].localeCompare(b[1],"tr"));

function vIlanlar() {
  const ilObj = Object.fromEntries(ilSirali());
  $("#ana").innerHTML = `<h1>Memur ve KPSS ilanları, <span class="vurgu">tek yerde.</span></h1><p class="alt">${aktifler().filter(i => !i.duyuru).length} açık ilan · resmî kaynaklardan otomatik derlenir · ${GUNCEL ? "güncelleme " + new Date(GUNCEL).toLocaleString("tr-TR",{hour:"2-digit",minute:"2-digit",day:"numeric",month:"short"}) : ""}</p>
  <span class="ara-sar">${ik("ara")}<input type="search" id="f-arama" class="ara" placeholder="Kurum, unvan, il ara…" value="${esc(filtre.arama)}"></span><div class="arac filtreler">
  <select id="f-tur">${secenek(TUR, filtre.tur, "Tüm kadrolar")}</select>
  <select id="f-egitim">${secenek(EG, filtre.egitim, "Tüm öğrenim")}</select>
  <select id="f-il">${secenek(ilObj, filtre.il, "Tüm iller")}</select>
  <select id="f-puanTuru">${secenek(Object.fromEntries(PUAN.map(p=>[p,"KPSS "+p])), filtre.puanTuru, "Puan türü")}</select>
  <input id="f-puan" type="number" inputmode="decimal" step="0.01" placeholder="Puanın" style="width:110px" value="${esc(filtre.puan)}">
  <select id="f-siralama">${secenek({sonGun:"Son başvurusu yakın",kadro:"En çok kadro"}, filtre.siralama, "En yeni")}</select></div>${banner()}<a class="banner tercih-b" href="#/tercih"><span class="b-ikon">${ik("tercih")}</span><div><b>KPSS tercih asistanı</b><small>Puanınla yerleşebileceğin kadroları gör, tercih listeni hazırla</small></div><em>Aç ${ik("sag")}</em></a><div id="liste"></div>`;
  let adet = 60;
  const ciz = () => { const l = filtrele(ILANLAR);
    $("#liste").innerHTML = l.length ? l.slice(0, adet).map(i => kart(i, profilVar() ? uygunluk(i, profil) : null)).join("") + (l.length > adet ? `<button class="b genis" id="daha">Daha fazla göster (${l.length - adet} ilan)</button>` : "") : `<p class="bos">Bu filtrelere uyan ilan yok.</p>`;
    const d = $("#daha"); if (d) d.onclick = () => { adet += 60; ciz(); }; };
  for (const k of Object.keys(filtre)) { const el = $("#f-" + k); if (el) el.addEventListener("input", () => { filtre[k] = el.value; adet = 60; ciz(); }); }
  ciz();
}
function banner() {
  if (!KULLANICI) return `<a class="banner" href="#/kayit"><span class="b-ikon">${ik("zil")}</span><div><b>Sana uygun ilanı ilk sen öğren</b><small>Ücretsiz hesap aç · e-posta ve anlık bildirim</small></div><em>Başla ${ik("sag")}</em></a>`;
  if (!profilVar()) return `<a class="banner" href="#/profil"><span class="b-ikon">${ik("tik")}</span><div><b>Profilini 1 dakikada doldur</b><small>Öğrenim, KPSS puanı ve iller · sana uygun ilanları eşleştirelim</small></div><em>Doldur ${ik("sag")}</em></a>`;
  const n = uygunlar().filter(x=>x[1].durum==="UYGUN").length;
  return `<a class="banner" href="#/uygun"><span class="b-ikon">${n}</span><div><b>Sana uygun ${n} ilan var</b><small>Profiline göre şart şart eşleştirildi</small></div><em>Gör ${ik("sag")}</em></a>`;
}
function profilOzet() {
  const p = profil, c = [p.egitim && EG[p.egitim], p.bolum, ...Object.entries(p.puanlar||{}).map(([k,v]) => `${k}: ${v}`), p.iller?.length ? (p.iller.length > 2 ? `${IL[p.iller[0]]} +${p.iller.length-1} il` : p.iller.map(x=>IL[x]).join(", ")) : "Tüm Türkiye"].filter(Boolean);
  return `<div class="ozet-kart"><div class="cipler">${c.map(x=>`<span class="cip">${esc(x)}</span>`).join("")}</div><a class="b kucuk" href="#/profil">Düzenle</a></div>`;
}
/** Eşleştirmeyi doğrudan etkileyen bilgilerin ne kadarı dolu. Belgesi olmayan olabileceği için ehliyet ve sertifika sayılmaz. */
function dolulukKarti() {
  const p = profil, a = [["Öğrenim düzeyi", p.egitim], ["Bölüm", p.bolum], ["KPSS puanı", Object.keys(p.puanlar||{}).length], ["KPSS sınav yılı", p.kpssYili], ["Doğum yılı", p.dogumYili]];
  const dolu = a.filter(x => x[1]).length, eksik = a.filter(x => !x[1]).map(x => x[0]);
  if (!eksik.length) return "";
  return `<a class="panel doluluk" href="#/profil"><span class="d-ust"><b>Profil bilgilerin</b><small>${dolu}/${a.length}</small></span><span class="d-cizgi">${a.map((_, n) => `<i class="${n < dolu ? "on" : ""}"></i>`).join("")}</span><span class="d-alt">Eksik: ${eksik.join(", ")} ${ik("sag")}</span></a>`;
}
function vUygun() {
  if (!profilVar()) { $("#ana").innerHTML = `<h1>Sana <span class="vurgu">uygun</span> ilanlar</h1><div class="panel bos-panel"><div class="b-ikon buyuk">${ik("tik")}</div><h2>Kişisel ilan listen</h2><p>Öğrenim düzeyini, bölümünü, KPSS puanını ve çalışmak istediğin illeri gir. Başvurabileceğin ilanları şart şart karşılaştırır, yenileri çıktığında anında haber veririz.</p><a class="btn birincil genis" href="${KULLANICI ? "#/profil" : "#/kayit"}">${KULLANICI ? "Profilimi doldur" : "Ücretsiz hesap oluştur"}</a></div>`; return; }
  const r = uygunlar(), uy = r.filter(x=>x[1].durum==="UYGUN"), ko = r.filter(x=>x[1].durum!=="UYGUN");
  $("#ana").innerHTML = `<h1>Sana <span class="vurgu">uygun</span> ilanlar</h1>${profilOzet()}${dolulukKarti()}${pushKarti()}
  <div class="istat"><div><b>${uy.length}</b><span>Doğrudan uygun</span></div><div><b>${ko.length}</b><span>Şartı kontrol et</span></div><div><b>${(profil.takip||[]).length + (profil.acilis||[]).length}</b><span>Takip</span></div></div>
  ${uy.length ? `<h2 class="bolum-bas">${ik("tik")} Başvurabilirsin</h2>` + uy.map(x => kart(x[0], x[1])).join("") : ""}
  ${ko.length ? `<h2 class="bolum-bas">Şartlarını kontrol et</h2>` + ko.map(x => kart(x[0], x[1])).join("") : ""}
  ${r.length ? "" : `<p class="bos">Şu an profiline uyan ilan yok. Yeni ilan çıktığında e-posta ve bildirimle haber vereceğiz.</p>`}`;
  pushBagla();
}
function vKayitli() {
  const by = id => ILANLAR.find(x => x.id === id), b = profil.basvuru || {};
  const ids = [...new Set([...kayit, ...Object.keys(b)])], hepsi = ids.map(by).filter(Boolean), ip = IPTALLER.filter(x => kayit.includes(x.id));
  const yakin = hepsi.filter(i => { const k = kalan(i.sonBasvuru); return k !== null && k >= 0 && !["basvurdum","sonuc","kazandim","olmadi"].includes(basvuru(i.id)); }).sort((a, c) => a.sonBasvuru.localeCompare(c.sonBasvuru));
  const grup = d => hepsi.filter(i => basvuru(i.id) === d);
  const satir = i => { const k = kalan(i.sonBasvuru);
    return `<a class="t-satir" href="#/ilan/${encodeURIComponent(i.id)}"><span class="t-tarih ${k!==null&&k<=3?"acil":""}"><b>${k===0?"Bugün":k}</b>${k===0?"":"gün"}</span><span class="t-ic"><b>${esc(i.baslik)}</b><small>${esc(i.kurum)} · ${tarih(i.sonBasvuru)}${basvuru(i.id) ? " · " + DURUM[basvuru(i.id)] : ""}</small></span></a>`; };
  const kurumlar = profil.kurumlar || [];
  $("#ana").innerHTML = `<h1>Başvuru <span class="vurgu">panelim</span></h1><p class="alt">Kaydettiğin ve başvurduğun ilanlar, son başvuru takvimin ve takip ettiğin kurumlar.</p>
  <div class="istat">${[["Takipte", yakin.length], ["Başvurdum", grup("basvurdum").length + grup("sonuc").length], ["Kazandım", grup("kazandim").length]].map(([a, n]) => `<div><b>${n}</b><span>${a}</span></div>`).join("")}</div>
  <div class="panel"><h2>${ik("takvim")} Yaklaşan son başvurular</h2>${yakin.length ? yakin.map(satir).join("") + `<div class="arac"><button class="b ana" id="ics">${ik("takvim")} Hepsini telefon takvimime ekle</button></div><p class="not">Takvim dosyası her ilan için 3 gün önce ve son gün sabahı hatırlatma kurar.${KULLANICI ? " Ayrıca 3 gün kala ve son gün e-posta hatırlatması gönderiyoruz." : ""}</p>` : `<p class="not">Kaydettiğin açık ilan yok. İlan detayında “Kaydet”e ya da “Başvuracağım”a bas.</p>`}</div>
  ${KARS.length ? `<a class="banner" href="#/karsilastir"><span class="b-ikon">${ik("karsilastir")}</span><div><b>${KARS.length} ilan karşılaştırmada</b><small>Şartları yan yana gör</small></div><em>Aç ${ik("sag")}</em></a>` : ""}
  ${["basvurdum","sonuc","kazandim","olmadi"].map(d => grup(d).length ? `<div class="panel"><h2>${DURUM[d]}</h2>${grup(d).map(i => `<a class="t-satir" href="#/ilan/${encodeURIComponent(i.id)}"><span class="t-ic"><b>${esc(i.baslik)}</b><small>${esc(i.kurum)} · ${tarih(b[i.id]?.t)}</small></span></a>`).join("")}</div>` : "").join("")}
  <div class="panel"><h2>${ik("kurum")} Takip ettiğim kurumlar</h2>${kurumlar.length ? `<ul class="takip-liste">${kurumlar.map(k => `<li><div><b>${esc(k)}</b><small>${aktifler().filter(i => katla(i.kurum).includes(katla(k))).length} açık ilan</small></div><button class="sil" data-k="${esc(k)}" aria-label="Kaldır">${ik("kapat")}</button></li>`).join("")}</ul>` : `<p class="not">İlan detayında “Kurumu takip et”e bas; kurumun yeni ilanları sana bildirilsin.</p>`}</div>
  <h2 class="bolum-bas">Kayıtlı ilanlar</h2>` + ip.map(x => `<a class="kart iptal-kart" href="#/ilan/${encodeURIComponent(x.id)}"><div class="kurum">${esc(x.kurum || "")}</div><div class="bas">${esc(x.baslik)}</div><div class="alt1"><span class="son acil">İptal edildi · ${tarih(x.tarih)}</span></div></a>`).join("") + (hepsi.length ? hepsi.filter(i => kayit.includes(i.id)).map(i => kart(i, profilVar() ? uygunluk(i, profil) : null)).join("") : ip.length ? "" : `<p class="bos">Henüz ilan kaydetmedin.</p>`);
  const ic = $("#ics"); if (ic) ic.onclick = () => icsIndir(yakin);
  document.querySelectorAll("[data-k]").forEach(x => x.onclick = async () => { profil.kurumlar = kurumlar.filter(k => k !== x.dataset.k); await profilKaydet(); vKayitli(); });
}
function vKarsilastir() {
  const l = KARS.map(id => ILANLAR.find(x => x.id === id)).filter(Boolean);
  if (!l.length) { $("#ana").innerHTML = `<h1>Karşılaştır</h1><p class="bos">Karşılaştırmak için ilan detayında “Karşılaştır”a bas (en fazla 3 ilan).</p>`; return; }
  const u = l.map(i => profilVar() ? uygunluk(i, profil) : null);
  const sat = [["Kurum", i => esc(i.kurum)], ["Kadro yeri", i => esc(i.iller.length ? i.iller.map(x=>IL[x]).join(", ") : "Türkiye geneli")], ["Tür", i => TUR[i.tur] || ""],
    ["Kadro", i => i.kadro ?? "—"], ["Öğrenim", i => i.egitim.map(e=>EG[e]).join(", ") || "Metinde"], ["KPSS", i => i.kpssGerekli===false ? "Şart yok" : i.kpss.map(x=>x.min?`${x.tur} ≥ ${x.min}`:x.tur).join(", ") || "Metinde"],
    ["KPSS yılı", i => (i.kpssYil||[]).join(", ") || "—"], ["Yaş sınırı", i => i.yasUst ? `${i.yasUst} yaşından küçük` : "—"], ["Sürücü belgesi", i => (i.ehliyet||[]).join(", ") || "—"],
    ["Son başvuru", i => i.sonBasvuru ? `${tarih(i.sonBasvuru)} (${kalan(i.sonBasvuru)} gün)` : "Metinde"]];
  $("#ana").innerHTML = `<h1>İlanları <span class="vurgu">karşılaştır</span></h1><div class="kars-sar"><table class="kars"><thead><tr><th></th>${l.map(i => `<th><a href="#/ilan/${encodeURIComponent(i.id)}">${esc(i.baslik)}</a><button class="sil" data-x="${esc(i.id)}" aria-label="Çıkar">${ik("kapat")}</button></th>`).join("")}</tr></thead><tbody>
  ${u[0] ? `<tr><td>Sana uygunluk</td>${u.map(x => `<td><span class="etiket e-${x.durum}">${{UYGUN:ik("tik") + " Uygunsun",KONTROL:"Kontrol et",DEGIL:"Uygun değil"}[x.durum]}</span></td>`).join("")}</tr>` : ""}
  ${sat.map(([a, f]) => `<tr><td>${a}</td>${l.map(i => `<td>${f(i)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
  <div class="arac"><button class="b" id="k-temizle">Listeyi temizle</button></div>`;
  document.querySelectorAll("[data-x]").forEach(b => b.onclick = () => { KARS = KARS.filter(x => x !== b.dataset.x); yaz("am_kars", KARS); vKarsilastir(); });
  $("#k-temizle").onclick = () => { KARS = []; yaz("am_kars", KARS); vKarsilastir(); };
}
async function vIlan(id) {
  const i = ILANLAR.find(x => x.id === id);
  if (!i) { const ip = IPTALLER.find(x => x.id === id);
    $("#ana").innerHTML = ip ? `<a class="geri" href="#/">${ik("sol")} İlanlar</a><div class="panel uyari-kart iptal"><b>Bu ilan iptal edildi</b><p>${esc(ip.kurum || "")} “${esc(ip.baslik)}” ilanını ${tarih(ip.tarih)} tarihinde iptal etti. Başvuru yapılamaz.</p><a href="${esc(ip.url)}" target="_blank" rel="noopener">İptal duyurusu ${ik("dis")}</a></div>`
      : `<p class="bos">Bu ilan artık yayında değil. <a href="#/">Güncel ilanlar</a></p>`; return; }
  const k = kalan(i.sonBasvuru);
  const unv = [...new Set((i.unvanlar||[]).length ? i.unvanlar : [i.baslik])].slice(0, 25);
  let tk = (profil.takip||[]).find(t => t.id === i.id), tKurum = tk ? !!tk.kurum : false, tIl = tk ? tk.profilIlleri !== false : true;
  let belgeler = [];
  const girisGerek = () => { if (KULLANICI) return false; toast("Ücretsiz hesap gerekli", "Bildirim gönderebilmemiz için hesap oluştur."); setTimeout(() => location.hash = "#/kayit", 900); return true; };
  const izinIste = async () => { if (HESAP?.push) return; try { const s = await pushAboneligi(); if (s) await hesapGuncelle({push:s.toJSON()}); } catch {} };
  const ciz = (detay) => {
    const u = profilVar() ? uygunluk(i, profil, detay) : null, kayitli = kayit.includes(i.id), takipte = (profil.acilis||[]).includes(i.id);
    tk = (profil.takip||[]).find(t => t.id === i.id);
    const son = i.sonBasvuru ? `${tarih(i.sonBasvuru)}${k!==null ? ` · ${k<0?"süresi doldu":k===0?"son gün bugün":k+" gün kaldı"}` : ""}` : "İlan metninde";
    $("#ana").innerHTML = `<a class="geri" href="#/">${ik("sol")} İlanlar</a>
    <div class="panel hero"><div class="kurum">${esc(i.kurum)}</div><h1 class="ilan-bas">${esc(i.baslik)}</h1>
    <div class="cipler">${[TUR[i.tur], i.kadro?`${i.kadro} kadro`:"", ...i.egitim.map(e=>EG[e])].filter(Boolean).map(c=>`<span class="cip">${esc(c)}</span>`).join("")}${u ? `<span class="etiket e-${u.durum}">${{UYGUN:ik("tik") + " Uygunsun",KONTROL:"Kontrol et",DEGIL:"Uygun değil"}[u.durum]}</span>` : ""}</div>
    <div class="bilgi"><div class="${k!==null&&k<=2&&k>=0?"acil":""}"><span>Son başvuru</span><b>${son}</b></div>
    ${i.basvuruBaslangic ? `<div><span>Başvuru başlangıcı</span><b>${tarih(i.basvuruBaslangic)}</b></div>` : ""}
    <div><span>KPSS</span><b>${i.kpssGerekli===false ? "Şart yok" : i.kpss.length ? i.kpss.map(x=>x.min?`${x.tur} ≥ ${x.min}`:x.tur).join(", ") : "İlan metninde"}</b></div>
    <div><span>Kadro yeri</span><b>${i.iller.length ? esc(i.iller.map(x=>IL[x]).join(", ")) : "Türkiye geneli"}</b></div>
    ${i.yasUst ? `<div><span>Yaş sınırı</span><b>${i.yasUst} yaşını doldurmamış</b></div>` : ""}
    ${(i.ehliyet||[]).length ? `<div><span>Sürücü belgesi</span><b>${esc(i.ehliyet.join(", "))} sınıfı</b></div>` : ""}
    ${(i.kpssYil||[]).length ? `<div><span>KPSS yılı</span><b>${i.kpssYil.join(" / ")}</b></div>` : ""}</div>
    ${i.unvanlar?.length ? `<p class="not"><b>Unvanlar:</b> ${esc(i.unvanlar.slice(0,12).join(", "))}${i.unvanlar.length>12?"…":""}</p>` : ""}
    <div class="eylem"><a class="btn birincil" href="${esc(i.url)}" target="_blank" rel="noopener">${i.duyuru ? "Resmî duyuruyu aç " + ik("dis") : acilmadi(i) ? "Resmî ilanı aç " + ik("dis") : "Başvur · Resmî ilan " + ik("dis")}</a>
    <button class="btn ikincil ${kayitli?"secili":""}" id="kaydet" aria-pressed="${kayitli}">${kayitli ? ik("kayit") + " Kayıtlı" : ik("kayit") + " Kaydet"}</button><button class="btn ikincil paylas-btn" id="paylas" aria-label="Paylaş" title="Paylaş">${ik("paylas")}</button></div>
    ${i.duyuru ? "" : `<div class="durum-sec"><span>Başvuru durumum</span><select id="d-sec"><option value="">—</option>${Object.entries(DURUM).map(([v, a]) => `<option value="${v}" ${basvuru(i.id)===v?"selected":""}>${a}</option>`).join("")}</select></div>
    <div class="arac ikili"><button class="b ${(profil.kurumlar||[]).includes(i.kurum)?"":"ana"}" id="kurum-t">${(profil.kurumlar||[]).includes(i.kurum) ? ik("tik") + " Kurum takipte" : ik("kurum") + " Kurumu takip et"}</button><button class="b" id="kars">${KARS.includes(i.id) ? ik("tik") + " Karşılaştırmada" : ik("karsilastir") + " Karşılaştır"}</button></div>`}
    ${i.sonBasvuru ? `<a class="takvim" target="_blank" rel="noopener" href="https://calendar.google.com/calendar/render?action=TEMPLATE&text=${encodeURIComponent("Son başvuru: " + i.baslik)}&dates=${i.sonBasvuru.replace(/-/g,"")}/${ertesi(i.sonBasvuru)}">${ik("takvim")} Son başvuruyu takvime ekle</a>` : ""}</div>
    ${i.uzatma ? `<div class="panel uyari-kart uzatma"><b>Başvuru süresi uzatıldı</b><p>Son başvuru ${i.uzatma.eski ? tarih(i.uzatma.eski) + " yerine " : ""}<b>${tarih(i.uzatma.yeni)}</b> oldu.${i.uzatma.url ? ` <a href="${esc(i.uzatma.url)}" target="_blank" rel="noopener">Uzatma duyurusu ${ik("dis")}</a>` : ""}</p></div>` : ""}
    ${i.duyuru ? `<div class="panel uyari-kart"><b>Bu bir ${esc((D_AD[i.duyuru] || "duyuru").toLocaleLowerCase("tr"))}</b><p>Yeni bir başvuru ilanı değildir; kurumun daha önce yayımladığı bir ilanla ilgilidir. Ayrıntılar için resmî duyuruyu oku.</p></div>` : ""}
    ${(i.duyurular || []).map(d => `<div class="panel uyari-kart ${d.tip === "iptal" ? "iptal" : ""}"><b>${d.tip === "iptal" ? ik("uyari") + " Bu ilanla ilgili iptal duyurusu yayımlandı" : "Bu ilan için düzeltme duyurusu yayımlandı"}</b><p>${tarih(d.tarih)} tarihli duyuru${d.tip === "iptal" ? " ilanın tamamını ya da yalnızca bazı kadroları kapsayabilir" : " şartları veya kadroları değiştirmiş olabilir"}. Başvurmadan önce mutlaka oku. <a href="${esc(d.url)}" target="_blank" rel="noopener">Duyuruyu aç ${ik("dis")}</a></p></div>`).join("")}
    ${k !== null && k < 0 ? `<div class="panel uyari-kart iptal"><b>Başvuru süresi doldu</b><p>Bu ilanın son başvuru tarihi ${tarih(i.sonBasvuru)} idi. Kurum süreyi uzatırsa burada otomatik güncellenir.</p></div>` : ""}
    ${acilmadi(i) ? `<div class="panel acilis-kart"><div class="a-ikon">${ik("saat")}</div><div class="a-metin"><b>Başvurular ${tarih(i.basvuruBaslangic)} tarihinde açılıyor</b><span>Açıldığı anda e-posta ve anlık bildirim gönderelim.</span></div><button class="btn ${takipte?"ikincil secili":"birincil"}" id="acilis">${takipte ? ik("tik") + " Haber verilecek" : "Açılınca haber ver"}</button></div>` : ""}
    ${i.duyuru ? "" : u ? `<div class="panel"><h2>Sana uygun mu?</h2><ul class="gerekce">${u.g.map(([s,m]) => `<li class="g-${s}"><i>${s==="E"?ik("tik"):s==="H"?ik("kapat"):"!"}</i>${esc(m)}</li>`).join("")}</ul></div>` : `<a class="banner" href="${KULLANICI?"#/profil":"#/kayit"}"><span class="b-ikon">${ik("tik")}</span><div><b>Bu ilana uygun musun?</b><small>Profilini doldur, şartları seninle karşılaştıralım</small></div><em>${ik("sag")}</em></a>`}
    ${i.duyuru ? "" : `<div class="panel takip-kart"><h2>${ik("zil")} Benzer ilanlar çıkınca haber al</h2><p class="not">Seçtiğin unvanda yeni ilan yayımlandığı anda e-posta ve bildirim gelir.</p>
     <label class="alan">Unvan<select id="t-unvan">${unv.map(x=>`<option ${tk?.unvanlar?.[0]===x?"selected":""}>${esc(x)}</option>`).join("")}</select></label>
     <div class="secim"><span>Kurum</span><div class="segment" id="s-kurum"><button data-v="1" class="${tKurum?"on":""}">Yalnız bu kurum</button><button data-v="0" class="${tKurum?"":"on"}">Tümü</button></div></div>
     <div class="secim"><span>İl</span><div class="segment" id="s-il"><button data-v="1" class="${tIl?"on":""}">Profilimdeki iller</button><button data-v="0" class="${tIl?"":"on"}">Tüm Türkiye</button></div></div>
     <button class="btn ${tk?"ikincil secili":"birincil"} genis" id="t-al">${tk ? ik("tik") + " Bildirim açık · güncelle" : ik("zil") + " Bildirim al"}</button>
     ${tk ? `<button class="metin-btn" id="t-sil">Takibi bırak</button>` : ""}<div class="durum" id="t-durum"></div></div>`}
    ${belgeler.length && !i.duyuru ? `<div class="panel"><h2>${ik("belge")} Başvuru hazırlık listesi</h2><p class="not">İlan metninden çıkarılan istenen belgeler. Hazırladıklarını işaretle.</p><ul class="hazirlik">${belgeler.map((b, n) => `<li><label><input type="checkbox" data-h="${n}" ${(oku("am_hz", {})[i.id]||[]).includes(n)?"checked":""}> ${esc(b)}</label></li>`).join("")}</ul></div>` : ""}
    <div class="panel"><h2>İlan özeti</h2><div class="metin">${esc(detay || i.ozet || "Ayrıntılar resmî ilan metnindedir.")}</div><p class="not">Özet resmî metinden otomatik çıkarılmıştır; başvurmadan önce resmî ilanı oku.</p></div>`;
    const ds = $("#d-sec"); if (ds) ds.onchange = async () => { if (!KULLANICI && ds.value) toast("Cihazına kaydedildi", "Hesap açarsan tüm cihazlarında görünür ve hatırlatma e-postası alırsın."); await durumYaz(i.id, ds.value); if (ds.value) olumlu(); };
    const kt = $("#kurum-t"); if (kt) kt.onclick = async () => { if (girisGerek()) return; const l = profil.kurumlar || [];
      profil.kurumlar = l.includes(i.kurum) ? l.filter(x => x !== i.kurum) : [...l, i.kurum]; const r = await profilKaydet(); if (r.error) return toast("Kaydedilemedi", r.error.message);
      if (profil.kurumlar.includes(i.kurum)) { await hesapGuncelle({bildirim:true}); toast("Kurum takipte", `${i.kurum} yeni ilan yayımladığında haber vereceğiz.`); izinIste(); olumlu(); } ciz(detay); };
    const ks = $("#kars"); if (ks) ks.onclick = () => { if (KARS.includes(i.id)) KARS = KARS.filter(x => x !== i.id); else { if (KARS.length >= 3) KARS = KARS.slice(1); KARS = [...KARS, i.id]; toast("Karşılaştırmaya eklendi", KARS.length > 1 ? "Panelim › Karşılaştır" : "Bir ilan daha ekle"); } yaz("am_kars", KARS); ciz(detay); };
    document.querySelectorAll("[data-h]").forEach(c => c.onchange = () => { const h = oku("am_hz", {}), l = new Set(h[i.id] || []); c.checked ? l.add(+c.dataset.h) : l.delete(+c.dataset.h); h[i.id] = [...l]; yaz("am_hz", h); });
    $("#paylas").onclick = () => paylas(i.baslik, `${i.baslik}${i.sonBasvuru ? " · son başvuru " + tarih(i.sonBasvuru) : ""}\nŞartlara uygun musun, Aday Memur'da kontrol et:`, `${SITE}ilan/${encodeURIComponent(i.id)}.html`);
    $("#kaydet").onclick = () => { kayit = kayit.includes(i.id) ? kayit.filter(x => x !== i.id) : [...kayit, i.id]; yaz("am_kayit", kayit); hesapGuncelle({kayit}); ciz(detay); if (kayit.includes(i.id)) olumlu(); toast(kayit.includes(i.id) ? "Kaydedildi" : "Kayıttan çıkarıldı", kayit.includes(i.id) ? "Panelim sekmesinde, son başvuru takviminde." : ""); };
    const ac = $("#acilis"); if (ac) ac.onclick = async () => { if (girisGerek()) return;
      const l = profil.acilis || []; profil.acilis = l.includes(i.id) ? l.filter(x => x !== i.id) : [...l, i.id];
      const r = await profilKaydet(); if (r.error) return toast("Kaydedilemedi", r.error.message);
      if (profil.acilis.includes(i.id)) { await hesapGuncelle({bildirim:true}); toast("Haber vereceğiz", `Başvurular ${tarih(i.basvuruBaslangic)} tarihinde açılınca e-posta ve bildirim gelecek.`); izinIste(); }
      ciz(detay); };
    if (!i.duyuru) for (const [sid, f] of [["#s-kurum", v => tKurum = v], ["#s-il", v => tIl = v]])
      $(sid).querySelectorAll("button").forEach(b => b.onclick = () => { f(b.dataset.v === "1"); $(sid).querySelectorAll("button").forEach(x => x.classList.toggle("on", x === b)); });
    if ($("#t-al")) $("#t-al").onclick = async () => { if (girisGerek()) return;
      const t = {id:i.id, unvanlar:[$("#t-unvan").value], kurum: tKurum ? i.kurum : "", profilIlleri: tIl};
      profil.takip = [...(profil.takip||[]).filter(x => x.id !== i.id), t];
      const r = await profilKaydet(); if (r.error) return toast("Kaydedilemedi", r.error.message);
      await hesapGuncelle({bildirim:true}); toast("Bildirim açık", `“${t.unvanlar[0]}” ilanı çıkınca anında haber vereceğiz.`); izinIste(); olumlu(); ciz(detay); };
    const ts = $("#t-sil"); if (ts) ts.onclick = async () => { profil.takip = (profil.takip||[]).filter(x => x.id !== i.id); await profilKaydet(); toast("Takip bırakıldı", ""); ciz(detay); };
  };
  ciz(null);
  try { const r = await fetch(`data/ilan/${encodeURIComponent(id)}.json`); if (r.ok) { const j = await r.json(); belgeler = j.belgeler || []; if (location.hash.includes(encodeURIComponent(id))) ciz(j.metin); } } catch {}
}
async function vGundem() {
  $("#ana").innerHTML = `<h1>KPSS <span class="vurgu">gündemi</span></h1><div id="g"><p class="bos">Yükleniyor…</p></div>`;
  let t = {ogeler:[]}, d = {duyurular:[]};
  try { [t, d] = await Promise.all([fetch("data/takvim.json").then(r=>r.json()), fetch("data/duyurular.json").then(r=>r.json())]); } catch {}
  const bugun = new Date().toISOString().slice(0,10);
  $("#g").innerHTML = (d.duyurular||[]).map(x => `<div class="panel"><div class="kurum">${tarih(x.tarih)}</div><h2>${esc(x.baslik)}</h2><p>${esc(x.metin)}</p>${x.url?`<a href="${esc(x.url)}" target="_blank" rel="noopener">Kaynak ${ik("dis")}</a>`:""}</div>`).join("")
    + `<div class="panel"><h2>Sınav ve başvuru takvimi</h2>${(t.ogeler||[]).filter(o => (o.bitis||o.tarih) >= bugun).map(o => `<p><b>${tarih(o.tarih)}${o.bitis?" – "+tarih(o.bitis):""}</b><br>${esc(o.baslik)}${o.not?`<br><span class="not">${esc(o.not)}</span>`:""}</p>`).join("") || "<p class='bos'>Yaklaşan tarih yok.</p>"}${t.kaynakUrl?`<p class="not">Kaynak: <a href="${esc(t.kaynakUrl)}" target="_blank" rel="noopener">${esc(t.kaynak||"ÖSYM")}</a></p>`:""}</div>`;
}

// ---- Hesap (Supabase Auth) ----
const hatirla = oku("am_hatirla", true);
const KURTARMA = /type=recovery/.test(location.hash), LINK_HATA = /error_code=|error=/.test(location.hash) ? new URLSearchParams(location.hash.slice(1)).get("error_description") : null;
const db = supabase.createClient(AM.SUPABASE_URL, AM.SUPABASE_KEY, {auth:{persistSession:true, storage: KURTARMA ? localStorage : hatirla ? localStorage : sessionStorage, detectSessionInUrl:true, flowType:"implicit"}});
db.auth.onAuthStateChange(ev => { if (ev === "PASSWORD_RECOVERY" && location.hash !== "#/sifre") location.hash = "#/sifre"; });
let KULLANICI = null, HESAP = null;
const sb = (yol, govde) => fetch(`${AM.SUPABASE_URL}/rest/v1/${yol}`, {method:"POST", headers:{apikey:AM.SUPABASE_KEY, "Content-Type":"application/json"}, body:JSON.stringify(govde)});
const telOk = t => /^(\+90|0)?5\d{9}$/.test(t.replace(/[\s()-]/g, ""));
const telDuz = t => "0" + t.replace(/[\s()-]/g, "").replace(/^(\+90|0)/, "");
function ustHesap() {
  const el = $("#hesap"); if (!el) return;
  el.textContent = KULLANICI ? (HESAP?.ad || "Hesabım") : "Giriş yap";
  el.href = KULLANICI ? "#/profil" : "#/giris";
}
/** Hesaptan çıkınca hesap verisinin bu cihazdaki kopyası silinir (ortak bilgisayarda başkasına kalmasın). */
function yerelTemizle() {
  KULLANICI = HESAP = null; kayit = []; KARS = []; profil = {egitim:"", bolum:"", puanlar:{}, iller:[]};
  ["am_profil", "am_kayit", "am_kars", "am_hz", "am_tercih", "am_sahip"].forEach(k => { try { localStorage.removeItem(k); } catch {} });
  tListe = []; tFiltre = null; sayac();
}
async function hesapYukle() {
  const {data:{user}} = await db.auth.getUser(); KULLANICI = user;
  if (!user) { HESAP = null; ustHesap(); return; }
  let {data} = await db.from("profiller").select("*").eq("id", user.id).maybeSingle();
  const yeniHesap = !data;
  if (!data) { // ilk giriş: kayıtta girilen bilgilerle hesabı oluştur
    const m = user.user_metadata || {};
    const satir = {id:user.id, ad:m.ad || "", soyad:m.soyad || "", telefon:m.telefon || "", eposta:user.email, profil, kayit};
    const r = await db.from("profiller").insert(satir).select().maybeSingle(); data = r.data;
  }
  HESAP = data;
  if (data) { const yerel = profil; profil = Object.assign({egitim:"", bolum:"", puanlar:{}, iller:[]}, data.profil || {}); const ykl = kayit, ybas = yerel.basvuru || {}; kayit = data.kayit || [];
    // Hesapsızken bu cihazda kaydedilen ilanlar ve başvuru durumları girişte kaybolmaz, hesaba eklenir
    if (!oku("am_sahip", "") && !yeniHesap && (ykl.some(x => !kayit.includes(x)) || Object.keys(ybas).some(x => !(profil.basvuru||{})[x]))) {
      kayit = [...new Set([...kayit, ...ykl])]; profil.basvuru = {...ybas, ...(profil.basvuru||{})}; await hesapGuncelle({kayit, profil}); }
    yaz("am_sahip", user.id); yaz("am_profil", profil); yaz("am_kayit", kayit); }
  ustHesap(); sayac();
}
const hesapGuncelle = alan => KULLANICI && HESAP ? db.from("profiller").update({...alan, guncelleme:new Date().toISOString()}).eq("id", KULLANICI.id).then(r => { if (!r.error) Object.assign(HESAP, alan); return r; }) : Promise.resolve({});

function vGiris(mod = "giris") {
  if (KULLANICI) { location.hash = "#/profil"; return; }
  $("#ana").innerHTML = `<div class="giris"><h1>${mod === "kayit" ? "Hesap <span class='vurgu'>oluştur</span>" : "Giriş <span class='vurgu'>yap</span>"}</h1>
  <p class="alt">İlanlara herkes hesapsız bakabilir. Hesapla profilin, tercihlerin ve kayıtlı ilanların saklanır; sana uygun yeni ilanlar e-posta ve bildirimle gelir.</p>
  <div class="sekme"><a href="#/giris" class="${mod==="giris"?"on":""}">Giriş</a><a href="#/kayit" class="${mod==="kayit"?"on":""}">Kayıt ol</a></div>
  <form class="panel" id="f" autocomplete="on">
   ${mod === "kayit" ? `<div class="izgara"><label>Ad *<input name="ad" required autocomplete="given-name"></label><label>Soyad *<input name="soyad" required autocomplete="family-name"></label></div>
   <label>Telefon (isteğe bağlı)<input name="tel" type="tel" inputmode="tel" autocomplete="tel" placeholder="05xx xxx xx xx"></label>` : ""}
   <label>E-posta *<input name="eposta" type="email" required autocomplete="email" inputmode="email"></label>
   <label>Şifre *<input name="sifre" type="password" required ${mod==="kayit"?'minlength="8"':""} autocomplete="${mod==="kayit"?"new-password":"current-password"}"></label>
   ${mod === "kayit" ? `<div aria-hidden="true" style="position:absolute;left:-9999px"><label>Bu alanı boş bırak<input name="website" tabindex="-1" autocomplete="off"></label></div>` : ""}
   <label class="satir"><input type="checkbox" name="hatirla" ${hatirla?"checked":""}> Beni hatırla</label>
   <button class="b ana genis" type="submit">${mod === "kayit" ? "Hesap oluştur" : "Giriş yap"}</button>
   ${mod === "giris" ? `<p class="not"><a href="#" id="unuttum">Şifremi unuttum</a></p>` : `<p class="not">Kayıt olarak <a href="#/gizlilik">gizlilik metnini</a> kabul etmiş olursun.</p>`}
   <div class="durum" id="g-durum"></div></form></div>`;
  const acilis = Date.now();
  const f = $("#f"), durum = (m, hata) => { const d = $("#g-durum"); d.textContent = m; d.classList.toggle("hata", !!hata); };
  f.onsubmit = async e => {
    e.preventDefault(); const v = Object.fromEntries(new FormData(f)); const btn = f.querySelector("button"); 
    yaz("am_hatirla", !!v.hatirla);
    if (mod === "kayit") {
      // Basit form botları: gizli alanı doldurur ya da formu anında gönderir
      if (v.website || Date.now() - acilis < 2500) return durum("Bir sorun oldu, birkaç saniye sonra tekrar dene.", 1);
      if (v.sifre.length < 8) return durum("Şifre en az 8 karakter olmalı.", 1);
      if (!v.ad.trim() || !v.soyad.trim()) return durum("Ad ve soyad zorunlu.", 1);
      if (v.tel.trim() && !telOk(v.tel)) return durum("Telefon numarasını 05xx xxx xx xx biçiminde yaz ya da boş bırak.", 1);
    }
    btn.disabled = true; durum("Bekleyin…");
    const r = mod === "kayit"
      ? await db.auth.signUp({email:v.eposta.trim(), password:v.sifre, options:{data:{ad:v.ad.trim(), soyad:v.soyad.trim(), telefon:v.tel.trim() ? telDuz(v.tel) : ""}, emailRedirectTo: location.origin + location.pathname + "#/profil"}})
      : await db.auth.signInWithPassword({email:v.eposta.trim(), password:v.sifre});
    btn.disabled = false;
    if (r.error) return durum(/password should be|weak/i.test(r.error.message) ? "Şifre çok zayıf: en az 8 karakterlik, tahmin edilmesi zor bir şifre seç." : ({"Invalid login credentials":"E-posta veya şifre hatalı.","User already registered":"Bu e-postayla zaten hesap var, giriş yap.","Email not confirmed":"E-postanı doğrulamadın. Gelen kutundaki bağlantıya tıkla.","Email signups are disabled":"Kayıtlar şu an kapalı, biraz sonra tekrar dene."})[r.error.message] || r.error.message, 1);
    if (mod === "kayit" && !r.data.session) return durum("Hesabın oluşturuldu. E-postana gelen doğrulama bağlantısına tıkla, sonra giriş yap.");
    if (hatirla !== !!v.hatirla) return location.reload();
    await hesapYukle(); location.hash = "#/profil";
  };
  const u = $("#unuttum"); if (u) u.onclick = async e => { e.preventDefault(); const ep = f.eposta.value.trim();
    if (!/^\S+@\S+\.\S+$/.test(ep)) { f.eposta.focus(); return durum("Önce hesabına ait e-posta adresini yaz, sonra “Şifremi unuttum”a bas.", 1); }
    u.style.pointerEvents = "none"; durum("Gönderiliyor…");
    const r = await db.auth.resetPasswordForEmail(ep, {redirectTo: location.origin + location.pathname});
    u.style.pointerEvents = "";
    if (r.error) { const m = r.error.message || ""; return durum(/rate limit|only request this after/i.test(m) ? "Çok sık istek gönderildi. Birkaç dakika sonra tekrar dene." : "Gönderilemedi: " + m, 1); }
    durum(`Şifre yenileme bağlantısı ${ep} adresine gönderildi. Gelen kutunu ve spam klasörünü kontrol et.`); };
}

const b64 = s => { const p = "=".repeat((4 - s.length % 4) % 4); const r = atob((s + p).replace(/-/g,"+").replace(/_/g,"/")); return Uint8Array.from(r, c => c.charCodeAt(0)); };
async function pushAboneligi() {
  if (!("serviceWorker" in navigator) || !("PushManager" in window) || Notification.permission === "denied") return null;
  if (await Notification.requestPermission() !== "granted") return null;
  const reg = await Promise.race([navigator.serviceWorker.ready, new Promise((_, r) => setTimeout(() => r(new Error("sw")), 8000))]);
  return (await reg.pushManager.getSubscription()) || reg.pushManager.subscribe({userVisibleOnly:true, applicationServerKey:b64(AM.VAPID_PUBLIC)});
}
function vProfil() {
  if (!KULLANICI) { vGiris("kayit"); return; }
  const H = HESAP || {}, pushVar = !!H.push;
  $("#ana").innerHTML = `<h1>Merhaba ${esc(H.ad || "")}</h1><p class="alt">${esc(H.eposta || KULLANICI.email)} · <a href="#" id="cikis">Çıkış yap</a></p>${dolulukKarti()}
  <div class="panel"><h2>Bildirimler</h2><p>Sana uygun yeni bir ilan yayımlandığı anda e-posta${pushVar ? " ve bu cihaza anlık bildirim" : ""} gönderilir.</p>
  <label class="satir"><input type="checkbox" id="b-eposta" ${H.bildirim !== false ? "checked" : ""}> Bildirimler açık: e-posta (${esc(H.eposta || "")}) ve anlık bildirim</label>
  <div class="arac"><button class="b ${pushVar ? "" : "ana"}" id="b-push">${pushVar ? "Anlık bildirim açık · yenile" : "Bu cihazda anlık bildirimi aç"}</button></div>
  <p class="not">iPhone'da anlık bildirim için siteyi önce Paylaş › “Ana Ekrana Ekle” ile kur.</p><div class="durum" id="b-durum"></div></div>
  <div class="panel"><h2>Profilim</h2><div class="izgara">
   <label>Öğrenim düzeyi<select id="p-egitim">${secenek(EG, profil.egitim, "Seç")}</select></label>
   <label>Bölüm (varsa)<input id="p-bolum" value="${esc(profil.bolum)}" placeholder="ör. Bilgisayar Mühendisliği"></label>
   ${PUAN.map(p => `<label>KPSS ${p}<input type="number" inputmode="decimal" step="0.001" data-puan="${p}" value="${profil.puanlar?.[p] ?? ""}" placeholder="yoksa boş"></label>`).join("")}
   <label>KPSS sınav yılı<select id="p-kyil"><option value="">Seç</option>${[0,1,2,3].map(n => new Date().getFullYear() - n).map(y => `<option ${+profil.kpssYili===y?"selected":""}>${y}</option>`).join("")}</select></label>
   <label>Doğum yılı<input id="p-dyil" type="number" inputmode="numeric" min="1950" max="2010" value="${esc(profil.dogumYili || "")}" placeholder="ör. 1999"></label>
  </div>
  <div class="ehl"><span>Sürücü belgem</span>${["A","B","C","CE","D","D1"].map(e => `<label class="cipsec"><input type="checkbox" data-ehl="${e}" ${(profil.ehliyet||[]).includes(e)?"checked":""}> ${e}</label>`).join("")}</div>
  <label>Sertifikalarım <input id="p-ser" value="${esc(profil.sertifikalar || "")}" placeholder="ör. SRC, Özel güvenlik kimlik kartı, ECDL (virgülle ayır)"></label>
  <p class="not">Yaş, sürücü belgesi, KPSS yılı ve sertifikalar ilan şartlarıyla karşılaştırılır. Doğum yılın sadece yaş sınırı kontrolü için kullanılır.</p><div class="ilsec" id="ilsec"></div>
  <div class="arac" style="margin-top:12px"><button class="b ana genis" id="p-kaydet">Profili kaydet</button></div><div class="durum" id="p-durum"></div></div>
  <div class="panel"><h2>${ik("zil")} Takiplerim</h2><div id="takipler"></div></div>
  <div class="panel"><h2>Hesap bilgileri</h2><div class="izgara"><label>Ad *<input id="h-ad" value="${esc(H.ad||"")}"></label><label>Soyad *<input id="h-soyad" value="${esc(H.soyad||"")}"></label></div>
  <label>Telefon (isteğe bağlı)<input id="h-tel" type="tel" inputmode="tel" value="${esc(H.telefon||"")}"></label><div class="arac" style="margin-top:10px"><button class="b" id="h-kaydet">Bilgileri güncelle</button></div><div class="durum" id="h-durum"></div>
  <button class="metin-btn" id="h-sil" style="color:var(--no)">Hesabımı kalıcı olarak sil</button></div>`;
  const yazD = (id, m, hata) => { const d = $(id); d.textContent = m; d.classList.toggle("hata", !!hata); };
  const secili = new Set(profil.iller || []); ilSecici($("#ilsec"), secili);
  const takipCiz = () => {
    const t = (profil.takip||[]).map(x => `<li><div><b>${esc(x.unvanlar?.[0]||"")}</b><small>${esc(x.kurum || "Tüm kurumlar")} · ${x.profilIlleri===false ? "Tüm Türkiye" : "Profilimdeki iller"}</small></div><button class="sil" data-t="${esc(x.id)}" aria-label="Kaldır">${ik("kapat")}</button></li>`);
    const a = (profil.acilis||[]).map(id => { const i = ILANLAR.find(x => x.id === id); return i ? `<li><div><b>${ik("saat")} ${esc(i.baslik)}</b><small>Başvuru açılınca haber · ${i.basvuruBaslangic ? tarih(i.basvuruBaslangic) : ""}</small></div><button class="sil" data-a="${esc(id)}" aria-label="Kaldır">${ik("kapat")}</button></li>` : ""; });
    $("#takipler").innerHTML = t.length + a.length ? `<ul class="takip-liste">${t.join("")}${a.join("")}</ul>` : `<p class="not">Henüz takip yok. İlan detayında “Bildirim al” ya da “Açılınca haber ver”e bas.</p>`;
    $("#takipler").querySelectorAll(".sil").forEach(b => b.onclick = async () => { if (b.dataset.t) profil.takip = profil.takip.filter(x => x.id !== b.dataset.t); else profil.acilis = profil.acilis.filter(x => x !== b.dataset.a); await profilKaydet(); takipCiz(); });
  };
  takipCiz();
  $("#cikis").onclick = async e => { e.preventDefault(); await db.auth.signOut(); yerelTemizle(); ustHesap(); location.hash = "#/"; };
  $("#p-kaydet").onclick = async () => {
    const p = {...profil, egitim:$("#p-egitim").value, bolum:$("#p-bolum").value.trim(), puanlar:{}, iller:[...secili],
      kpssYili: $("#p-kyil").value ? +$("#p-kyil").value : null, dogumYili: +$("#p-dyil").value || null, sertifikalar: $("#p-ser").value.trim(),
      ehliyet: [...document.querySelectorAll("[data-ehl]:checked")].map(x => x.dataset.ehl)};
    document.querySelectorAll("[data-puan]").forEach(x => { if (x.value) p.puanlar[x.dataset.puan] = +x.value; });
    profil = p; const r = await profilKaydet(); if (r.error) return yazD("#p-durum", "Kaydedilemedi: " + r.error.message, 1);
    yazD("#p-durum", "Profil kaydedildi."); setTimeout(() => location.hash = "#/uygun", 700);
  };
  $("#b-eposta").onchange = async e => { const r = await hesapGuncelle({bildirim:e.target.checked}); yazD("#b-durum", r.error ? r.error.message : e.target.checked ? "Bildirimler açık." : "E-posta ve anlık bildirimler kapatıldı.", !!r.error); };
  $("#b-push").onclick = async () => {
    if (!("PushManager" in window)) return yazD("#b-durum", /iphone|ipad/i.test(navigator.userAgent) ? "iPhone'da önce Paylaş › “Ana Ekrana Ekle” ile kur, sonra oradan açıp tekrar dene." : "Bu tarayıcı anlık bildirimi desteklemiyor.", 1);
    if (window.Notification?.permission === "denied") return yazD("#b-durum", "Bildirimler tarayıcıda engelli. Adres çubuğundaki kilit simgesinden izin ver.", 1);
    let s = null; try { s = await pushAboneligi(); } catch {}
    if (!s) return yazD("#b-durum", "Bildirim izni verilmedi.", 1);
    const r = await hesapGuncelle({push:s.toJSON()}); if (r.error) return yazD("#b-durum", r.error.message, 1);
    vProfil(); yazD("#b-durum", "Bu cihazda anlık bildirim açık.");
  };
  $("#h-sil").onclick = async () => {
    if (!confirm("Hesabın, profilin ve takiplerin kalıcı olarak silinecek. Emin misin?")) return;
    const r = await db.rpc("hesap_sil"); if (r.error) return yazD("#h-durum", "Silinemedi: " + r.error.message, 1);
    await db.auth.signOut(); yerelTemizle(); ustHesap(); location.hash = "#/"; toast("Hesabın silindi", "Tüm verilerin kaldırıldı.");
  };
  $("#h-kaydet").onclick = async () => {
    const ad = $("#h-ad").value.trim(), soyad = $("#h-soyad").value.trim(), tel = $("#h-tel").value;
    if (!ad || !soyad) return yazD("#h-durum", "Ad ve soyad zorunlu.", 1);
    if (tel.trim() && !telOk(tel)) return yazD("#h-durum", "Telefon numarasını 05xx xxx xx xx biçiminde yaz ya da boş bırak.", 1);
    const r = await hesapGuncelle({ad, soyad, telefon:tel.trim() ? telDuz(tel) : ""}); yazD("#h-durum", r.error ? r.error.message : "Güncellendi.", !!r.error); ustHesap();
  };
}
function ilSecici(kok, secili) {
  const sirali = ilSirali();
  kok.innerHTML = `<div class="ilsec-ust"><div><b>Çalışmak istediğin iller</b><small id="il-say"></small></div>
   <label class="anahtar"><input type="checkbox" id="il-tum"><span></span>Tüm Türkiye</label></div>
   <div id="il-govde"><div class="secililer" id="il-secili"></div>
   <input type="search" id="il-ara" class="il-ara" placeholder="İl ara… (ör. İzmir)" autocomplete="off">
   <div class="bolgeler">${Object.keys(BOLGE).map(b => `<button type="button" data-b="${b}">${b}</button>`).join("")}</div>
   <div class="il-liste" id="il-liste"></div></div>`;
  let ara = "";
  const ciz = () => {
    const tum = $("#il-tum").checked;
    $("#il-govde").hidden = tum;
    $("#il-say").textContent = tum || !secili.size ? "İl fark etmez · tüm ilanlar" : `${secili.size} il seçili`;
    $("#il-secili").innerHTML = [...secili].sort((a,b) => IL[a].localeCompare(IL[b],"tr")).map(k => `<button type="button" class="secili-cip" data-k="${k}">${IL[k]} <i>${ik("kapat")}</i></button>`).join("") || `<span class="not">Henüz il seçmedin. Aşağıdan dokunarak seç.</span>`;
    const a = katla(ara);
    $("#il-liste").innerHTML = sirali.filter(([,v]) => !a || katla(v).includes(a)).map(([k,v]) => `<button type="button" class="ilcip ${secili.has(k)?"on":""}" data-k="${k}">${secili.has(k)?"":""}${v}</button>`).join("") || `<span class="not">Eşleşen il yok.</span>`;
    kok.querySelectorAll(".bolgeler button").forEach(b => { const l = BOLGE[b.dataset.b].split(" "); b.classList.toggle("on", l.every(x => secili.has(x))); });
  };
  $("#il-tum").checked = !secili.size;
  $("#il-tum").onchange = e => { if (e.target.checked) secili.clear(); ciz(); };
  $("#il-ara").oninput = e => { ara = e.target.value; ciz(); };
  kok.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    if (b.dataset.k) { secili.has(b.dataset.k) ? secili.delete(b.dataset.k) : secili.add(b.dataset.k); }
    else if (b.dataset.b) { const l = BOLGE[b.dataset.b].split(" "); const hepsi = l.every(x => secili.has(x)); l.forEach(x => hepsi ? secili.delete(x) : secili.add(x)); }
    else return;
    if (secili.size) $("#il-tum").checked = false;
    ciz();
  });
  ciz();
}
async function vSifre() {
  const {data:{session}} = await db.auth.getSession();
  if (!session) { $("#ana").innerHTML = `<div class="giris"><h1>Şifre <span class="vurgu">yenile</span></h1><div class="panel"><p>Bağlantının süresi dolmuş ya da daha önce kullanılmış.</p><a class="btn birincil genis" href="#/giris">Yeni bağlantı iste</a></div></div>`; return; }
  $("#ana").innerHTML = `<div class="giris"><h1>Yeni <span class="vurgu">şifre</span></h1><p class="alt">${esc(session.user.email)} hesabı için yeni şifreni belirle.</p>
  <form class="panel" id="sf"><label>Yeni şifre *<input name="s1" type="password" minlength="8" required autocomplete="new-password"></label>
  <label>Yeni şifre (tekrar) *<input name="s2" type="password" minlength="8" required autocomplete="new-password"></label>
  <button class="btn birincil genis" type="submit" style="margin-top:14px">Şifreyi kaydet</button><div class="durum" id="sf-durum"></div></form></div>`;
  const f = $("#sf"), d = $("#sf-durum");
  f.onsubmit = async e => { e.preventDefault(); const v = Object.fromEntries(new FormData(f));
    const yazD = (m, h) => { d.textContent = m; d.classList.toggle("hata", !!h); };
    if (v.s1.length < 8) return yazD("Şifre en az 8 karakter olmalı.", 1);
    if (v.s1 !== v.s2) return yazD("Şifreler aynı değil.", 1);
    f.querySelector("button").disabled = true;
    const r = await db.auth.updateUser({password:v.s1}); f.querySelector("button").disabled = false;
    if (r.error) return yazD(/different from the old/i.test(r.error.message) ? "Yeni şifre eskisiyle aynı olamaz." : r.error.message, 1);
    yazD("Şifren güncellendi. Yönlendiriliyorsun…"); await hesapYukle(); setTimeout(() => location.hash = "#/profil", 900); };
}
function vGizlilik() {
  $("#ana").innerHTML = `<h1>Gizlilik ve <span class="vurgu">hesap silme</span></h1>
  <div class="panel"><h2>Aday Memur — toplanan veriler</h2><p>Bu metin Aday Memur internet sitesi (adaymemur.com.tr), Aday Memur Android uygulaması ve Aday Memur Telegram kanalı (geliştirici: selcukyus) için geçerlidir. Son güncelleme: 28 Aralık 2026.</p>
  <p><b>Hesapsız kullanım:</b> İlanlara hesapsız bakabilirsin. Profil bilgilerin, kayıtlı ilanların, başvuru durumların, karşılaştırma listen ve hazırlık listesi işaretlerin yalnızca kendi cihazında (tarayıcı belleği / uygulama verisi) tutulur, bize gönderilmez. <b>İstisna:</b> Android uygulaması, anlık bildirim gönderebilmek için cihazın bildirim adresini ve eşleştirme bilgilerini (öğrenim, bölüm, KPSS puanları, iller, takipler) hesap açmasan da sunucumuza kaydeder. 1.3.0 sürümünden itibaren bu yalnızca Pro kullanıcıda ve bildirimler açıkken yapılır. Bu kaydın silinmesini aşağıdaki e-posta adresinden isteyebilirsin.</p>
  <p><b>Hesap oluşturursan</b> şu bilgiler saklanır: ad, soyad, telefon, e-posta, şifre (şifrelenmiş); profil tercihlerin (öğrenim durumu, bölüm, KPSS puanları ve sınav yılı, doğum yılı, sürücü belgesi sınıfları, sertifikalar, iller); takip ettiğin unvan ve kurumlar; kayıtlı ilanların ve bu ilanlardaki başvuru durumların; bildirim izni verdiğin cihazın bildirim adresi. Doğum yılı yalnızca ilanlardaki yaş sınırıyla karşılaştırma için istenir; tam doğum tarihi istenmez. Ad, soyad, e-posta ve şifre hesap açmak için zorunludur; telefon ve diğer alanların hepsi isteğe bağlıdır. Telefonunu Hesabım sayfasından silebilirsin.</p>
  <p><b>Kullanım amacı:</b> Bu bilgiler yalnızca hesabını sunmak, ilan şartlarını profilinle karşılaştırmak, sana uygun yeni ilanları ve kaydettiğin ilanların son başvuru hatırlatmalarını e-posta (Brevo) ve anlık bildirimle iletmek için kullanılır. Satılmaz, reklam için paylaşılmaz, profil oluşturma veya otomatik karar için kullanılmaz. Telefon numarasına SMS gönderilmez. Veriler Supabase altyapısında saklanır.</p>
  <p><b>Ziyaret istatistiği:</b> Sitede, hangi sayfaların kaç kez görüntülendiğini saymak için GoatCounter kullanılır. Çerez kullanmaz, IP adresini saklamaz, seni tanımlayan bir bilgi toplamaz ve sitede başka analiz, izleme ya da reklam aracı yoktur. Android uygulamasında ücretsiz kullanıcılara Google AdMob reklamı gösterilir; AdMob, Google'ın politikalarına göre cihaz ve reklam tanımlayıcıları kullanabilir.</p>
  <p><b>Telegram kanalı:</b> Kanal yalnızca herkese açık ilan duyurularını paylaşır; kanal üyeleri hakkında veri toplamayız.</p>
  <p><b>Haklarınız (KVKK):</b> Verilerine erişme, düzeltme ve silinmesini isteme hakkın var. Profil bilgilerini Hesabım sayfasından düzenleyebilir, hesabını aşağıdaki yollarla tamamen silebilirsin. Sorular için: <a href="mailto:selcukyuss@gmail.com">selcukyuss@gmail.com</a>.</p></div>
  <div class="panel" id="hesap-silme"><h2>Hesabını ve verilerini silme</h2>
  <p><b>Uygulamada:</b> Aday Memur uygulaması → Hesap sekmesi → Hesabım → “Hesabımı sil” → “Kalıcı olarak sil”.</p>
  <p><b>Sitede:</b> Giriş yap → Hesabım → Hesap bilgileri → “Hesabımı kalıcı olarak sil”.</p>
  <p><b>E-postayla:</b> Kayıtlı e-posta adresinden <a href="mailto:selcukyuss@gmail.com?subject=Aday%20Memur%20hesap%20silme">selcukyuss@gmail.com</a> adresine “hesabımı sil” yaz; talep en geç 7 gün içinde işlenir.</p>
  <p><b>Silinen veriler:</b> ad, soyad, telefon, e-posta, şifre, profil tercihleri (doğum yılı, sürücü belgesi, sertifikalar dahil), takip edilen unvan ve kurumlar, kayıtlı ilanlar, başvuru durumları ve bildirim adresi. Silme anında ve kalıcıdır; yedeklerde veri tutulmaz. Google Play aboneliği ayrı yönetilir; aboneliği Google Play → Abonelikler bölümünden iptal etmelisin.</p>
  <p>E-posta bildirimini kapatmak için Hesabım sayfasındaki seçeneği ya da her e-postadaki bağlantıyı kullanabilirsin.</p></div>`;
}
async function iptal(t) {
  $("#ana").innerHTML = `<p class="bos">İşleniyor…</p>`;
  const r = await sb("rpc/abonelik_iptal", {t}).catch(() => null);
  $("#ana").innerHTML = `<div class="panel"><h1>${r && r.ok ? "Abonelikten çıktın" : "İşlem tamamlanamadı"}</h1><p>${r && r.ok ? "Artık e-posta ve bildirim almayacaksın. İstediğin zaman yeniden açabilirsin." : "Lütfen biraz sonra tekrar dene."}</p><a href="#/">İlanlara dön</a></div>`;
}

// ---- Paylaşım ve memnuniyet ----
const SITE = location.origin + location.pathname.replace(/index\.html$/, "");
async function paylas(baslik, metin, url) {
  try { if (navigator.share) { await navigator.share({title: baslik, text: metin, url}); olumlu(); return; } } catch (e) { if (e?.name === "AbortError") return; }
  try { await navigator.clipboard.writeText(`${metin}\n${url}`); toast("Bağlantı kopyalandı", "WhatsApp veya istediğin yere yapıştırabilirsin."); olumlu(); }
  catch { prompt("Bağlantıyı kopyala:", url); }
}
function olumlu() {
  const m = oku("am_olumlu", {gunler: [], sayi: 0, son: 0}), g = BUGUN();
  m.sayi++; if (!m.gunler.includes(g)) m.gunler = [...m.gunler, g].slice(-10); yaz("am_olumlu", m);
  if (m.sayi < 3 || m.gunler.length < 2 || Date.now() - m.son < 60 * 864e5 || $(".memnun")) return;
  m.son = Date.now(); m.sayi = 0; yaz("am_olumlu", m);
  const android = /android/i.test(navigator.userAgent), d = document.createElement("div"); d.className = "memnun";
  d.innerHTML = `<b>Aday Memur işine yarıyor mu?</b><span>${android ? "Google Play'de puan vermen uygulamanın daha çok adaya ulaşmasını sağlar." : "KPSS'ye hazırlanan bir arkadaşınla paylaşırsan çok seviniriz."}</span>
  <div><button class="btn birincil" id="m-evet">${android ? ik("yildiz") + " Puan ver" : ik("paylas") + " Paylaş"}</button><button class="metin-btn" id="m-hayir">Sonra</button></div>`;
  document.body.appendChild(d); setTimeout(() => d.classList.add("acik"), 3800);
  const kapat = () => { d.classList.remove("acik"); setTimeout(() => d.remove(), 300); };
  d.style.pointerEvents = "none"; setTimeout(() => d.style.pointerEvents = "", 3800);
  $("#m-hayir").onclick = kapat;
  $("#m-evet").onclick = () => { kapat(); android ? open(AM.PLAY_URL || "https://play.google.com/store/apps/details?id=com.selcukyus.adaymemur", "_blank") : paylas("Aday Memur", "Kamu ilanları tek yerde, KPSS puanına göre sana uygun olanlar ayrı. Ücretsiz:", SITE); };
}
function pushKarti() {
  if (!KULLANICI || HESAP?.push || !("PushManager" in window) || Notification.permission === "denied") return "";
  return `<div class="panel push-kart"><div class="a-ikon">${ik("zil")}</div><div class="a-metin"><b>Anlık bildirimi aç</b><span>Sana uygun ilan yayımlandığı anda bu cihaza bildirim gelsin.</span></div><button class="btn birincil" id="push-ac">Aç</button></div>`;
}
function pushBagla() {
  const b = $("#push-ac"); if (!b) return;
  b.onclick = async () => { let s = null; try { s = await pushAboneligi(); } catch {}
    if (!s) return toast("Bildirim açılamadı", /iphone|ipad/i.test(navigator.userAgent) ? "iPhone'da önce Paylaş › Ana Ekrana Ekle ile kur." : "Tarayıcı ayarlarından bildirim iznini kontrol et.");
    const r = await hesapGuncelle({push: s.toJSON()}); if (r?.error) return toast("Kaydedilemedi", r.error.message);
    $(".push-kart")?.remove(); toast("Anlık bildirim açık", "Uygun ilan çıktığında haber vereceğiz."); };
}

// ---- KPSS tercih asistanı ----
const T_PUAN = {ort: "P94", onl: "P93", lis: "P3"}, T_AD = {ort: "Ortaöğretim", onl: "Önlisans", lis: "Lisans"};
const SANS = {G: ["Güvenli", "s-g"], O: ["Olası", "s-o"], Z: ["Zor", "s-z"]};
let TERCIH = null, tFiltre = null;
const tDuzey = () => ({onlisans: "onl", lisans: "lis", yukseklisans: "lis", doktora: "lis"}[profil.egitim] || "ort");
function tSans(k, p) { if (k.min == null) return null; const mx = k.max ?? k.min; return p >= mx ? "G" : p >= k.min ? "O" : p >= k.min - 2 ? "Z" : null; }
let tListe = oku("am_tercih", []);
async function vTercih() {
  $("#ana").innerHTML = `<h1>KPSS <span class="vurgu">tercih asistanı</span></h1><p class="alt">Puanınla hangi kadrolara yerleşebileceğini ÖSYM'nin önceki yerleştirme sonuçlarına göre gör.</p><div id="tr"><p class="bos">Yükleniyor…</p></div>`;
  if (!TERCIH) try { TERCIH = await (await fetch("tercih.json", {cache: "no-cache"})).json(); } catch { $("#tr").innerHTML = `<p class="bos">Veri yüklenemedi. Bağlantını kontrol et.</p>`; return; }
  if (!tFiltre) { const d = tDuzey(); tFiltre = {d, puan: profil.puanlar?.[T_PUAN[d]] || "", il: "", ara: "", sans: ""}; }
  const iller = [...new Set(TERCIH.kadrolar.map(k => k.il).filter(Boolean))].sort((a, b) => a.localeCompare(b, "tr"));
  $("#tr").innerHTML = `<div class="panel"><div class="arac filtreler">
    <select id="t-d">${Object.entries(T_AD).map(([k, v]) => `<option value="${k}" ${k === tFiltre.d ? "selected" : ""}>${v} (${T_PUAN[k]})</option>`).join("")}</select>
    <input id="t-puan" type="number" inputmode="decimal" step="0.00001" placeholder="KPSS puanın" style="width:140px" value="${esc(tFiltre.puan)}">
    <select id="t-il"><option value="">Tüm iller</option>${iller.map(i => `<option ${i === tFiltre.il ? "selected" : ""}>${esc(i)}</option>`).join("")}</select>
    <select id="t-sans"><option value="">Tüm şanslar</option>${Object.entries(SANS).map(([k, v]) => `<option value="${k}" ${k === tFiltre.sans ? "selected" : ""}>${v[0]}</option>`).join("")}</select></div>
    <span class="ara-sar">${ik("ara")}<input type="search" id="t-ara" class="ara" placeholder="Unvan veya kurum ara (ör. memur, VHKİ, zabıta)…" value="${esc(tFiltre.ara)}"></span></div>
    <div id="t-liste-k"></div><div id="t-sonuc"></div>
    <p class="not">Taban (en düşük) ve tavan (en yüksek) puanlar ${esc(TERCIH.donemler.filter(d => TERCIH.kadrolar.some(k => k.donem === d)).join(" ve "))} yerleştirme sonuçlarından alınmıştır. Güvenli: puanın tavanın üstünde · Olası: taban ile tavan arasında · Zor: tabanın en fazla 2 puan altında. Puanlar her dönem değişir, sonuç garanti değildir. Tercihini ÖSYM'nin güncel tercih kılavuzundaki kadro kodlarıyla yap.</p>`;
  const ciz = () => {
    const p = parseFloat(String(tFiltre.puan).replace(",", ".")), q = katla(tFiltre.ara);
    tListeCiz();
    if (!(p > 0)) { $("#t-sonuc").innerHTML = `<p class="bos">Puanını gir, yerleşebileceğin kadroları listeleyelim.</p>`; return; }
    let r = TERCIH.kadrolar.filter(k => k.d === tFiltre.d && (!tFiltre.il || k.il === tFiltre.il) && (!q || katla(k.unvan + " " + k.kurum + " " + k.il + " " + k.yer).includes(q)))
      .map(k => [k, tSans(k, p)]).filter(x => x[1] && (!tFiltre.sans || x[1] === tFiltre.sans));
    const sira = {G: 0, O: 1, Z: 2}; r.sort((a, b) => sira[a[1]] - sira[b[1]] || (b[0].min || 0) - (a[0].min || 0));
    const say = {G: 0, O: 0, Z: 0}; r.forEach(x => say[x[1]]++);
    $("#t-sonuc").innerHTML = `<div class="istat"><div><b>${say.G}</b><span>Güvenli</span></div><div><b>${say.O}</b><span>Olası</span></div><div><b>${say.Z}</b><span>Zor</span></div></div>` +
      (r.length ? r.slice(0, 150).map(([k, s]) => { const ek = tListe.some(x => x.a === k.donem + "|" + k.k);
        return `<div class="t-kart"><div class="t-ust"><span class="sans ${SANS[s][1]}">${SANS[s][0]}</span><span class="t-kod">${esc(k.k)}</span></div><b>${esc(k.unvan)}</b><div class="kurum">${esc(k.kurum)} · ${esc([k.il, k.yer].filter(Boolean).join(" / "))}</div>
        <div class="t-alt"><span>Taban <b>${k.min?.toFixed(3) ?? "—"}</b> · Tavan <b>${(k.max ?? k.min)?.toFixed(3) ?? "—"}</b> · ${k.kont} kontenjan · ${esc(k.donem)}</span><button class="b kucuk ${ek ? "" : "ana"}" data-ek="${esc(k.donem + "|" + k.k)}">${ek ? ik("tik") + " Listede" : "+ Listeme ekle"}</button></div></div>`; }).join("") +
        (r.length > 150 ? `<p class="bos">İlk 150 sonuç gösteriliyor. İl veya unvan seçerek daralt.</p>` : "")
      : `<p class="bos">Bu puanla eşleşen kadro yok. Puan türünü ve filtreleri kontrol et.</p>`);
    document.querySelectorAll("[data-ek]").forEach(b => b.onclick = () => { const a = b.dataset.ek;
      if (tListe.some(x => x.a === a)) tListe = tListe.filter(x => x.a !== a);
      else { if (tListe.length >= 30) return toast("Liste dolu", "KPSS'de en fazla 30 tercih yapılabilir."); const k = TERCIH.kadrolar.find(x => x.donem + "|" + x.k === a); tListe = [...tListe, {a, k: k.k, unvan: k.unvan, kurum: k.kurum, il: k.il, min: k.min}]; olumlu(); }
      yaz("am_tercih", tListe); ciz(); });
  };
  for (const [id, key] of [["t-d", "d"], ["t-puan", "puan"], ["t-il", "il"], ["t-ara", "ara"], ["t-sans", "sans"]])
    $("#" + id).addEventListener("input", e => { tFiltre[key] = e.target.value; if (key === "d" && !tFiltre.puan) { tFiltre.puan = profil.puanlar?.[T_PUAN[tFiltre.d]] || ""; $("#t-puan").value = tFiltre.puan; } ciz(); });
  ciz();
}
function tListeCiz() {
  const el = $("#t-liste-k"); if (!el) return;
  if (!tListe.length) { el.innerHTML = ""; return; }
  el.innerHTML = `<div class="panel"><h2>Tercih listem (${tListe.length}/30)</h2><ol class="t-liste">${tListe.map((x, n) => `<li><div><b>${esc(x.unvan)}</b><small>${esc(x.kurum)} · ${esc(x.il)} · kod ${esc(x.k)}</small></div><span><button class="sil" data-y="${n}" aria-label="Yukarı">${ik("yukari")}</button><button class="sil" data-s="${n}" aria-label="Kaldır">${ik("kapat")}</button></span></li>`).join("")}</ol>
  <div class="arac"><button class="b ana" id="t-paylas">${ik("paylas")} Listemi paylaş</button><button class="b" id="t-temizle">Temizle</button></div></div>`;
  el.querySelectorAll("[data-s]").forEach(b => b.onclick = () => { tListe.splice(+b.dataset.s, 1); yaz("am_tercih", tListe); vTercihYenile(); });
  el.querySelectorAll("[data-y]").forEach(b => b.onclick = () => { const n = +b.dataset.y; if (n > 0) { [tListe[n - 1], tListe[n]] = [tListe[n], tListe[n - 1]]; yaz("am_tercih", tListe); tListeCiz(); } });
  $("#t-temizle").onclick = () => { if (confirm("Tercih listen silinsin mi?")) { tListe = []; yaz("am_tercih", tListe); vTercihYenile(); } };
  $("#t-paylas").onclick = () => paylas("KPSS tercih listem", "KPSS tercih listem:\n" + tListe.map((x, n) => `${n + 1}. ${x.k} · ${x.unvan} – ${x.kurum} (${x.il})`).join("\n") + "\n\nAday Memur tercih asistanıyla hazırlandı:", SITE + "#/tercih");
}
function vTercihYenile() { const p = $("#t-puan"); if (p) p.dispatchEvent(new Event("input")); else tListeCiz(); }


function yonlendir() {
  const h = location.hash.slice(2), [s, x] = h.split("/");
  document.querySelectorAll("nav a").forEach(a => a.classList.toggle("on", a.dataset.s === ({giris:"profil",kayit:"profil",ilan:"ilanlar",karsilastir:"kayitli"}[s] || s || "ilanlar")));
  window.scrollTo(0, 0);
  ({"":vIlanlar, uygun:vUygun, kayitli:vKayitli, karsilastir:vKarsilastir, gundem:vGundem, profil:vProfil, giris:() => vGiris("giris"), kayit:() => vGiris("kayit"), gizlilik:vGizlilik, tercih:vTercih, sifre:vSifre, ilan:() => vIlan(decodeURIComponent(x))}[s] || vIlanlar)();
}
const tema = () => { const k = oku("am_tema", matchMedia("(prefers-color-scheme: dark)").matches); document.documentElement.classList.toggle("koyu", k); document.querySelector("meta[name=theme-color]").content = k ? "#0F1115" : "#F4F6F9"; };
$("#tema").onclick = () => { yaz("am_tema", !document.documentElement.classList.contains("koyu")); tema(); };
tema();
if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
(async () => {
  const q = new URLSearchParams(location.search).get("iptal");
  if (q) history.replaceState(null, "", location.pathname + location.hash); // abonelik kodu adreste ve istatistikte kalmasın
  try { const d = await (await fetch("data/ilanlar.json", {cache:"no-cache"})).json(); ILANLAR = d.ilanlar; IPTALLER = d.iptaller || []; GUNCEL = d.guncelleme; }
  catch { $("#ana").innerHTML = `<p class="bos">İlanlar yüklenemedi. İnternet bağlantını kontrol et.</p>`; }
  try { await hesapYukle(); } catch {}
  if (KURTARMA) history.replaceState(null, "", location.pathname + "#/sifre");
  else if (LINK_HATA) { history.replaceState(null, "", location.pathname + "#/giris"); setTimeout(() => toast("Bağlantı geçersiz", "Şifre yenileme bağlantısının süresi dolmuş ya da kullanılmış. Yeniden iste."), 300); }
  sayac();
  if (q) return iptal(q);
  addEventListener("hashchange", yonlendir); yonlendir();
})();

// ---- Google Play ----
document.addEventListener("click", e => {
  const a = e.target.closest("[data-play]"); if (!a) return;
  if (AM.PLAY_URL) { a.href = AM.PLAY_URL; a.target = "_blank"; return; }
  e.preventDefault();
  let t = document.querySelector(".yakinda");
  if (!t) { t = document.createElement("div"); t.className = "yakinda"; document.body.appendChild(t); }
  t.innerHTML = `<b>Yakında Google Play'de</b><span>Aday Memur Android uygulaması inceleme aşamasında. Yayınlandığında bu düğmeden indirebileceksin.</span>`;
  t.classList.add("acik"); clearTimeout(t._z); t._z = setTimeout(() => t.classList.remove("acik"), 3500);
});
