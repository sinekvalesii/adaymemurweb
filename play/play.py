"""Google Play mağaza kaydı: oku (değişiklik yapmaz) | metin | guvenlik (Veri güvenliği formu) | uretim (dahili testteki sürüm, %20)."""
import json
import os
import pathlib
import sys

from google.auth.transport.requests import AuthorizedSession
from google.oauth2 import service_account

API = "https://androidpublisher.googleapis.com/androidpublisher/v3/applications/com.selcukyus.adaymemur"
ESKI = "Gizlilik: Üyelik yoktur. Profil bilgilerin yalnızca telefonunda saklanır."
YENI = ("Gizlilik: İlanlara bakmak için hesap gerekmez. Hesap açarsan profilin, kaydettiğin ilanlar ve başvuru durumların "
        "siteyle eşitlenmek üzere saklanır. Pro anlık bildirimlerini açarsan ilan eşleştirmesi için profil tercihlerin "
        "sunucuya gönderilir. Hesabını uygulama içinden istediğin zaman silebilirsin.")


def j(r, ne):
    if not r.ok:
        print(f"::error::{ne}: {r.status_code} {r.json().get('error', {}).get('message', '')[:400] if 'json' in r.headers.get('content-type', '') else ''}")
        sys.exit(1)
    return r.json() if r.content else {}


def main(mod):
    s = AuthorizedSession(service_account.Credentials.from_service_account_info(
        json.loads(os.environ["SA"]), scopes=["https://www.googleapis.com/auth/androidpublisher"]))
    if mod == "guvenlik":
        csv = (pathlib.Path(__file__).parent / "veri-guvenligi.csv").read_text(encoding="utf-8")
        j(s.post(f"{API}/dataSafety", json={"safetyLabels": csv}), "Veri güvenliği")
        print("KAYDEDILDI: veri güvenliği formu")
        return
    e = j(s.post(f"{API}/edits", json={}), "Play erişimi yok")["id"]
    if mod == "uretim":
        k = {t["track"]: t.get("releases", []) for t in j(s.get(f"{API}/edits/{e}/tracks"), "Kanallar").get("tracks", [])}
        yeni = next(r for r in k["internal"] if r["status"] == "completed")
        eski = next(r for r in k["production"] if r["status"] == "completed")
        if max(map(int, yeni["versionCodes"])) <= max(map(int, eski["versionCodes"])):
            sys.exit("::error::Dahili testteki sürüm üretimdekinden yeni değil")
        r = {"name": yeni.get("name"), "versionCodes": yeni["versionCodes"], "status": "inProgress", "userFraction": 0.2,
             "releaseNotes": yeni.get("releaseNotes", [])}
        j(s.put(f"{API}/edits/{e}/tracks/production", json={"track": "production", "releases": [r, eski]}), "Üretim")
        j(s.post(f"{API}/edits/{e}:commit"), "Kaydetme")
        print("KAYDEDILDI: üretim", r["name"], r["versionCodes"], "%20 | not:", bool(r["releaseNotes"]))
        return
    for t in j(s.get(f"{API}/edits/{e}/tracks"), "Kanallar").get("tracks", []):
        for r in t.get("releases", []):
            print("KANAL", t["track"], r.get("name"), r.get("versionCodes"), r.get("status"), r.get("userFraction", ""))
    L = j(s.get(f"{API}/edits/{e}/listings"), "Mağaza kaydı").get("listings", [])
    for x in L:
        print("DIL", x["language"], "| uzunluk", len(x.get("fullDescription", "")), "| eski cümle", ESKI in x.get("fullDescription", ""))
    if mod == "metin":
        n = 0
        for x in L:
            if ESKI in x.get("fullDescription", ""):
                m = x["fullDescription"].replace(ESKI, YENI)
                if len(m) > 4000:
                    sys.exit("::error::Açıklama 4000 karakteri aşıyor")
                j(s.patch(f"{API}/edits/{e}/listings/{x['language']}", json={"fullDescription": m}), "Metin")
                n += 1
        if n:
            j(s.post(f"{API}/edits/{e}:commit"), "Kaydetme")
            print(f"KAYDEDILDI: {n} dil")
            return
        print("Değişecek metin bulunamadı")
    s.delete(f"{API}/edits/{e}")


main(sys.argv[1])
