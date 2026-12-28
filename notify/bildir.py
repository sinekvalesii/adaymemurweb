"""Yeni ilanları abonelerin profiline göre eşleştirir; e-posta (Brevo) ve web push gönderir."""
import json, math, os, re, sys, unicodedata
from html import escape
from datetime import date, datetime, timedelta, timezone
import requests
from pywebpush import webpush, WebPushException

SITE = os.environ.get("SITE_URL", "https://sinekvalesii.github.io/adaymemurweb").rstrip("/")
SB = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
if SB and not SB.startswith("http"):
    SB = f"https://{SB}.supabase.co"
SBK = os.environ.get("SUPABASE_SERVICE_KEY", "")
BREVO = os.environ.get("BREVO_API_KEY", "")
VAPID = os.environ.get("VAPID_PRIVATE", "")
GONDEREN = os.environ.get("GONDEREN", "selcukyuss@gmail.com")
EG = {"ilkogretim": "İlköğretim", "ortaogretim": "Ortaöğretim", "onlisans": "Önlisans", "lisans": "Lisans", "yukseklisans": "Yüksek lisans", "doktora": "Doktora"}
SIRA = list(EG)
BOS = {"ve", "bolumu", "bolum", "programi", "lisans", "onlisans", "fakultesi", "mezun", "bilimi", "bilimleri"}
TR = str.maketrans("İIıîÎŞşĞğÜüûÛÖöÇçÂâ", "iiiiissgguuuuoocc" + "aa")


def katla(s):
    return re.sub(r"\s+", " ", (s or "").translate(TR).lower()).strip()


def anahtar(b):
    k = re.sub(r"\s+", " ", re.sub(r"[^a-z\s]", " ", katla(b))).strip()
    if not k:
        return []
    if k.endswith("muhendisligi"):
        return [k]
    kel = [w for w in k.split() if len(w) > 3 and w not in BOS]
    return [" ".join(kel), kel[0]] if kel else [k]


def takip_eslesir(t, i, iller):
    metin = katla(" ".join((i.get("unvanlar") or []) + [i.get("baslik") or ""]))
    if not any(katla(u) and katla(u) in metin for u in t.get("unvanlar") or []):
        return False
    if t.get("kurum") and katla(t["kurum"]) not in katla(i.get("kurum")):
        return False
    if t.get("profilIlleri", True) and iller and i.get("iller") and not set(i["iller"]) & set(iller):
        return False
    return True


def uygun(i, p):
    if i.get("duyuru"):
        return None
    takip = p.get("takip") or []
    if any(takip_eslesir(t, i, p.get("iller") or []) for t in takip):
        return "TAKIP"
    if any(katla(k) and katla(k) in katla(i.get("kurum")) for k in p.get("kurumlar") or []):
        return "TAKIP"
    if p.get("dogumYili") and i.get("yasUst") and datetime.now().year - int(p["dogumYili"]) > i["yasUst"]:
        return None
    if takip and not p.get("egitim") and not p.get("puanlar"):
        return None
    g = []
    pu = p.get("puanlar") or {}
    if p.get("egitim"):
        e = i.get("egitim") or []
        if not e:
            g.append("B")
        elif p["egitim"] in e:
            g.append("E")
        elif SIRA.index(p["egitim"]) > max(SIRA.index(x) for x in e if x in SIRA):
            g.append("B")
        else:
            g.append("H")
    k = i.get("kpss") or []
    if i.get("kpssGerekli") is False:
        g.append("E")
    elif k:
        es = [x for x in k if pu.get(x["tur"]) is not None]
        if not es:
            g.append("H")
        else:
            g.append("E" if any(x.get("min") is None or pu[x["tur"]] >= x["min"] for x in es) else "H")
    else:
        g.append("B")
    if i.get("bolumSarti") == "yok":
        g.append("E")
    elif p.get("bolum"):
        m = katla(" ".join([i.get("ozet") or "", " ".join(i.get("bolumler") or []), " ".join(i.get("unvanlar") or [])]))
        g.append("E" if any(a in m for a in anahtar(p["bolum"])) else "B")
    iller = p.get("iller") or []
    if iller:
        g.append("E" if not i.get("iller") or set(i["iller"]) & set(iller) else "H")
    return None if "H" in g else ("UYGUN" if "B" not in g else "KONTROL")


def sb(method, yol, **kw):
    return requests.request(method, f"{SB}/rest/v1/{yol}", headers={"apikey": SBK, "Authorization": f"Bearer {SBK}"} if not SBK.startswith("sb_") else {"apikey": SBK}, timeout=30, **kw)


AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
ETIKET = {"SON": "Son gün bugün", "UC": "Son başvuruya 3 gün", "UYGUN": "Sana uygun", "TAKIP": "Takip ettiğin kurum veya unvan"}


def tarih(s):
    try:
        return f"{int(s[8:10])} {AYLAR[int(s[5:7]) - 1]} {s[:4]}"
    except Exception:
        return s or ""


def kisa(s, n=60):
    """Kelimeyi ortadan bölmeden kısaltır."""
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0].rstrip(" ,.;:-") + "…"


def gonder(a, eslesen, onek, baslik_html, ilanli=True):
    """Bir aboneye e-posta ve push gönderir. (eposta_ok, push_ok) döner.
    onek: kısa başlık (push başlığı). ilanli ise e-posta konusuna ilk ilanın adı da eklenir."""
    fazla = len(eslesen) - 1
    konu = f"{onek}: {kisa(eslesen[0][0]['baslik'])}" + (f" ve {fazla} ilan daha" if fazla else "") if ilanli else onek
    iptal = f"{SITE}/?iptal={a['token']}"
    e_ok = p_ok = False
    if a.get("eposta") and BREVO:
        satir = "".join(
            f'<tr><td style="padding:12px 0;border-bottom:1px solid #E1E5EB"><div style="font-size:13px;color:#4A505B">{escape(i.get("kurum") or "")}</div>'
            f'<a href="{SITE}/#/ilan/{i["id"]}" style="font-size:16px;font-weight:600;color:#1B1E23;text-decoration:none">{escape(i["baslik"])}</a>'
            f'<div style="font-size:13px;color:#4A505B">{ETIKET.get(d, "Şartları kontrol et")}'
            f'{" · " + str(i["kadro"]) + " kadro" if i.get("kadro") else ""}{" · Son başvuru " + tarih(i["sonBasvuru"]) if i.get("sonBasvuru") else ""}</div></td></tr>'
            for i, d in eslesen[:25])
        html = (f'<div style="font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#1B1E23"><h2 style="margin:0 0 4px">{baslik_html}</h2>'
                f'<p style="color:#4A505B;margin:0 0 8px">Profiline ve takiplerine göre seçildi. Başvurmadan önce şartları resmî ilan metninden doğrula.</p><table width="100%">{satir}</table>'
                f'<p style="margin-top:16px"><a href="{SITE}/#/uygun" style="background:#1B1E23;color:#fff;padding:10px 16px;border-radius:8px;text-decoration:none">Tümünü gör</a></p>'
                f'<p style="font-size:12px;color:#767D89">Aday Memur bağımsız bir sitedir, kamu kurumlarıyla bağlantısı yoktur. <a href="{iptal}">Abonelikten çık</a> · Yapım: selcukyus</p></div>')
        rr = requests.post("https://api.brevo.com/v3/smtp/email", timeout=30, headers={"api-key": BREVO}, json={
            "sender": {"name": "Aday Memur", "email": GONDEREN}, "to": [{"email": a["eposta"]}],
            "subject": konu, "htmlContent": html, "headers": {"List-Unsubscribe": f"<{iptal}>"}})
        e_ok = rr.ok
        if not rr.ok:
            print("Brevo hata:", rr.status_code, rr.text[:300])
    if a.get("push") and VAPID:
        i0 = eslesen[0][0]
        try:
            webpush(subscription_info=a["push"], vapid_private_key=VAPID, vapid_claims={"sub": f"mailto:{GONDEREN}"}, ttl=86400,
                    data=json.dumps({"title": onek[:60], "body": kisa(i0["baslik"], 90) + (f" ve {fazla} ilan daha" if fazla else f" · {i0['kurum']}" if i0.get("kurum") else ""),
                                     "url": f"{SITE}/#/" + ("uygun" if len(eslesen) > 1 else f"ilan/{i0['id']}")}))
            p_ok = True
        except WebPushException as e:
            if e.response is not None and e.response.status_code in (404, 410):
                sb("PATCH", f"{a.get('_tablo', 'aboneler')}?id=eq.{a['id']}", json={"push": None})
            print("Push hata:", e)
    return e_ok, p_ok


def main(eski_yol, yeni_yol):
    yeni = json.load(open(yeni_yol, encoding="utf-8"))["ilanlar"]
    bugun = (datetime.now(timezone.utc) + timedelta(hours=3)).date().isoformat()
    aktif = [i for i in yeni if (i.get("sonBasvuru") or "9999") >= bugun]
    try:
        eski = {x["id"] for x in json.load(open(eski_yol, encoding="utf-8"))["ilanlar"]}
    except Exception:
        eski = None
    try:
        eski_zaman = json.load(open(eski_yol, encoding="utf-8")).get("guncelleme", "")[:10]
    except Exception:
        eski_zaman = bugun
    acilan = [i for i in aktif if i.get("basvuruBaslangic") and eski_zaman < i["basvuruBaslangic"] <= bugun]
    taze = [] if eski is None else [i for i in aktif if i["id"] not in eski and not any(x in eski for x in i.get("ayni") or [])]
    print(f"Yeni ilan: {len(taze)}")
    if not SB or not SBK:
        print("Supabase ayarı eksik.")
        return
    liste = []
    for tablo, filtre in (("profiller", "&bildirim=eq.true"), ("aboneler", "")):
        r = sb("GET", f"{tablo}?select=*&order=olusturma.desc{filtre}")
        if r.ok:
            liste += [dict(x, _tablo=tablo) for x in r.json()]
        else:
            print(f"Supabase okuma hatası ({tablo}):", r.status_code, r.text[:200])
    gorulen, sayac = set(), [0, 0, 0]
    simdi = datetime.now(timezone(timedelta(hours=3)))
    # Hatırlatma günde bir kez: 09:00'dan sonraki ilk yayında (önceki yayın 09:00'dan önceyse)
    try:
        onceki = datetime.fromisoformat(json.load(open(eski_yol, encoding="utf-8")).get("guncelleme")).astimezone(timezone(timedelta(hours=3)))
    except Exception:
        onceki = None
    dokuz = simdi.replace(hour=9, minute=0, second=0, microsecond=0)
    sabah = (simdi >= dokuz and onceki is not None and onceki < dokuz) or os.environ.get("HATIRLATMA_TEST") == "1"
    uc_gun = (simdi.date() + timedelta(days=3)).isoformat()
    for a in liste:
        anah = a.get("eposta") or (a.get("push") or {}).get("endpoint")
        if not anah or anah in gorulen:
            continue
        gorulen.add(anah)
        profil = a.get("profil") or {}
        # Profili tamamen boş hesaba her yeni ilanı "sana uygun" diye gönderme
        bos = not any(profil.get(k) for k in ("egitim", "bolum", "puanlar", "iller", "takip", "kurumlar"))
        if a.get("hosgeldin") is False:
            # Yeni abone: bildirimlerin çalıştığını göstermek için güncel uygun ilanları gönder
            es = [] if bos else [(i, d) for i in aktif if (d := uygun(i, profil))]
            es.sort(key=lambda x: (x[1] == "KONTROL", x[0].get("sonBasvuru") or "9999"))
            if es:
                ok = gonder(a, es, f"Bildirimler açık: senin için {len(es)} güncel ilan", f"Bildirimler açık. Şu an bakabileceğin {len(es)} ilan var", False)
            else:
                ok = gonder(a, [(aktif[0], "KONTROL")] if aktif else [], "Aday Memur bildirimleri açık", "Bildirimler açık. " + ("Sana uygun ilanları gönderebilmemiz için sitede profilini doldur" if bos else "Sana uygun yeni ilan çıktığında haber vereceğiz"), False) if aktif else (False, False)
            sb("PATCH", f"{a['_tablo']}?id=eq.{a['id']}", json={"hosgeldin": True})
            sayac[2] += 1
            continue
        if sabah and a.get("_tablo") == "profiller":
            bas = profil.get("basvuru") or {}
            izle = set(a.get("kayit") or []) | {k for k, v in bas.items() if (v or {}).get("d") == "plan"}
            izle -= {k for k, v in bas.items() if (v or {}).get("d") in ("basvurdum", "sonuc", "kazandim", "olmadi")}
            hat = [(i, "SON" if i["sonBasvuru"] == bugun else "UC") for i in aktif if i["id"] in izle and i.get("sonBasvuru") in (bugun, uc_gun)]
            if hat:
                hat.sort(key=lambda x: x[1] != "SON")
                gonder(a, hat, "Son başvuru bugün" if hat[0][1] == "SON" else "Son başvuruya 3 gün kaldı", "Kaydettiğin ilanlarda son başvuru yaklaşıyor")
                sayac[2] += 1
        ac = [(i, d) for i in acilan if (d := (None if bos else uygun(i, profil)) or ("KONTROL" if i["id"] in (profil.get("acilis") or []) else None))]
        if ac:
            gonder(a, ac, "Başvurular açıldı", f"{len(ac)} ilanda başvurular açıldı")
        es = [] if bos else [(i, d) for i in taze if (d := uygun(i, profil))]
        if not es:
            continue
        es.sort(key=lambda x: x[1] == "KONTROL")
        tam = all(d == "UYGUN" for _, d in es)
        e_ok, p_ok = gonder(a, es, ("Sana uygun yeni ilan" if tam else "Yeni ilan") if len(es) == 1 else f"{'Sana uygun ' if tam else ''}{len(es)} yeni ilan", f"{'Sana uygun' if tam else 'Senin için'} {len(es)} yeni kamu ilanı")
        sayac[0] += e_ok
        sayac[1] += p_ok
    print(f"E-posta: {sayac[0]}, push: {sayac[1]}, hoş geldin/hatırlatma: {sayac[2]}")
    try:
        uygulama_bildirimleri(taze, acilan)
    except Exception as e:
        print("FCM hatası:", e)


def fcm_erisim():
    """FCM HTTP v1 erişim anahtarı (GitHub secret FCM_SA: Firebase hizmet hesabı JSON)."""
    sa = os.environ.get("FCM_SA")
    if not sa:
        return None, None
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    bilgi = json.loads(sa)
    c = service_account.Credentials.from_service_account_info(bilgi, scopes=["https://www.googleapis.com/auth/firebase.messaging"])
    c.refresh(Request())
    return c.token, bilgi["project_id"]


def fcm_gonder(erisim, proje, token, baslik, metin, ilan_id):
    r = requests.post(f"https://fcm.googleapis.com/v1/projects/{proje}/messages:send",
        headers={"Authorization": f"Bearer {erisim}"},
        json={"message": {"token": token, "android": {"priority": "high"},
              "data": {"baslik": baslik[:120], "metin": metin[:240], "ilanId": ilan_id or ""}}}, timeout=20)
    if r.status_code in (404, 400) and ("UNREGISTERED" in r.text or "INVALID_ARGUMENT" in r.text):
        sb("DELETE", f"cihazlar?token=eq.{token}")
    return r.ok


def uygulama_bildirimleri(taze, acilan):
    """Android uygulamasındaki Pro kullanıcılara anında bildirim (Firebase Cloud Messaging)."""
    erisim, proje = fcm_erisim()
    if not erisim or not (taze or acilan):
        return
    cihazlar = sb("GET", "cihazlar?select=token,profil,pro&pro=eq.true").json()
    n = 0
    for c in cihazlar:
        p = c.get("profil") or {}
        ac = [i for i in acilan if i["id"] in (p.get("acilis") or [])]
        for i in ac[:3]:
            n += fcm_gonder(erisim, proje, c["token"], "Başvurular açıldı", f"{kisa(i['baslik'], 100)} · {i.get('kurum', '')}".rstrip(" ·"), i["id"])
        es = [(i, d) for i in taze if (d := uygun(i, p))]
        es.sort(key=lambda x: x[1] == "KONTROL")
        for i, d in es[:3]:
            n += fcm_gonder(erisim, proje, c["token"], "Sana uygun yeni ilan" if d == "UYGUN" else "Takip ettiğin yeni ilan" if d == "TAKIP" else "Yeni ilan",
                            " · ".join(x for x in [kisa(i["baslik"], 100), i.get("kurum"), f"Son başvuru {tarih(i['sonBasvuru'])}" if i.get("sonBasvuru") else ""] if x), i["id"])
        if len(es) > 3:
            n += fcm_gonder(erisim, proje, c["token"], f"{len(es)} yeni ilan var", "Tümünü görmek için dokun", "")
    print(f"Uygulama bildirimi: {n}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
