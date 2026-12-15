"""İlan yaşam döngüsü: süre uzatımı ve iptal duyurularını tespit edip asıl ilana işler.

Kurumlar süre uzatımını ya aynı ilanın metnini güncelleyerek ya da ayrı bir "Süre Uzatımı" /
"İptal" duyurusu yayımlayarak bildirir. İkinci durumda duyuru ayrı bir ilan gibi görünür ve asıl
ilan "süresi doldu" ya da "açık" diye yanlış gösterilir. Bu modül duyuruyu asıl ilanla eşleştirir:
  - uzatma: asıl ilanın sonBasvuru'su yeni tarihe çekilir, eski tarih "uzatma" alanında saklanır;
  - iptal: asıl ilan yayından kaldırılır ve "iptaller" listesine yazılır.
Duyurunun kendisi ayrı ilan olarak yayımlanmaz (eşleşme bulunamazsa uzatma duyurusu kendi
başına kalır; iptal duyurusu açık ilan gibi gösterilmesin diye her durumda yayından çıkar).
"""
from __future__ import annotations

import re
from datetime import date

from .text import fold

_UZATMA = re.compile(r"sure(si|sinin)?\s*(uzatim|uzatil)|uzatilmistir|uzatildi|basvuru\s*sure\w*\s*uzat|sure\s*uzatimi")
_IPTAL = re.compile(r"\biptal(i|edil|edilmistir|ilani|ine)?\b")
_BOS = {"ilan", "ilani", "ilanı", "alim", "alimi", "personel", "basvuru", "suresi", "sure", "uzatimi", "uzatilmistir",
        "iptal", "iptali", "hakkinda", "duyuru", "duyurusu", "ve", "ile", "icin", "kadrolu", "sozlesmeli", "surekli",
        "isci", "memur", "baskanligi", "mudurlugu", "universitesi", "rektorlugu", "genel"}


_DUZELTME = re.compile(r"\bduzeltme\b")


def tur(baslik: str, metin: str) -> str | None:
    b = fold(baslik)
    bas = fold((metin or "")[:240])
    if _UZATMA.search(b) or (_UZATMA.search(bas) and "uzat" in bas[:160]):
        return "uzatma"
    # iptal yalnız başlıkta ya da metnin ilk cümlesinde aranır ("başvurusu iptal edilir" gibi şart cümlelerine takılmasın)
    if _IPTAL.search(b) or re.search(r"^.{0,140}\biptal edil(mistir|di)", bas):
        return "iptal"
    if _DUZELTME.search(b):
        return "duzeltme"
    return None


def _kelimeler(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", fold(s)) if w not in _BOS}


def _kurum(s: str) -> str:
    return fold(s or "")[:40]


def eslestir(d: dict, adaylar: list[dict], esik: float = 0.2) -> dict | None:
    """Duyurunun ait olduğu asıl ilanı bulur: aynı kurum + başlık benzerliği, duyurudan önce eklenmiş."""
    k = _kurum(d.get("kurum"))
    if not k:
        return None
    ayni = [a for a in adaylar if a["id"] != d["id"] and _kurum(a.get("kurum")) == k and a["eklenme"] <= d["eklenme"]]
    if not ayni:
        return None
    w = _kelimeler(d["baslik"])
    def puan(a):
        wa = _kelimeler(a["baslik"]) | {fold(u) for u in a.get("unvanlar") or []}
        j = len(w & wa) / max(1, len(w | wa))
        return j
    sirali = sorted(ayni, key=lambda a: (puan(a), a["eklenme"]), reverse=True)
    en = sirali[0]
    if len(ayni) == 1:
        return en
    # birden çok aday varsa en iyisi eşiği geçmeli ve ikinciden açıkça ayrışmalı
    if puan(en) >= esik and puan(en) > puan(sirali[1]):
        return en
    return None


def uygula(items: list[dict], today: date) -> tuple[list[dict], list[dict], dict]:
    """(yayımlanacak ilanlar, eklenen duyurular [{id, tip, ...}], rapor).

    Uzatma: asıl ilanın tarihi güncellenir, duyuru ayrıca gösterilmez.
    İptal / düzeltme: kısmi olabilir (çoğu zaman yalnızca bir kadro), bu yüzden asıl ilan kaldırılmaz;
    duyuru asıl ilana uyarı olarak eklenir. Eşleşmeyen duyurular "duyuru" etiketiyle kendi başına kalır.
    """
    duyurular, asil = [], []
    for it in items:
        t = it.get("_duyuru") or tur(it["baslik"], it.get("_metin", ""))
        (duyurular if t else asil).append((it, t) if t else it)
    ekler, rapor = [], {"uzatma": 0, "iptal": 0, "duzeltme": 0, "eslesmeyen": 0, "detay": []}
    gizle: set[str] = set()
    adaylar = list(asil)  # yalnız gerçek ilanlar; duyuru başka bir duyuruyla eşleşmesin
    for d, t in duyurular:
        o = eslestir(d, adaylar, 0.2 if t == "uzatma" else 0.34)
        rapor["detay"].append(f"{t}: [{d['id']}] {d['baslik'][:70]} -> " + (f"[{o['id']}] {o['baslik'][:70]}" if o else "eşleşmedi"))
        if not o:
            d["duyuru"] = t
            rapor["eslesmeyen"] += 1
            asil.append(d)
            continue
        gizle.add(d["id"])
        if t == "uzatma":
            yeni = d.get("sonBasvuru")
            if yeni and (not o.get("sonBasvuru") or yeni > o["sonBasvuru"]):
                o["uzatma"] = {"eski": o.get("sonBasvuru"), "yeni": yeni, "url": d["url"]}
                o["sonBasvuru"] = yeni
                rapor["uzatma"] += 1
        else:
            ek = {"tip": t, "url": d["url"], "baslik": d["baslik"], "tarih": d.get("yayin") or d["eklenme"][:10]}
            o["duyurular"] = [x for x in (o.get("duyurular") or []) if x["url"] != ek["url"]] + [ek]
            ekler.append({"id": o["id"], **ek})
            rapor[t] += 1
    return [a for a in asil if a["id"] not in gizle], ekler, rapor
