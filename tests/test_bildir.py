import json, sys, types
from datetime import date, timedelta
from pathlib import Path
try:
    import pywebpush  # noqa: F401
except ImportError:
    m = types.ModuleType("pywebpush"); m.webpush = lambda **k: None; m.WebPushException = type("E", (Exception,), {}); sys.modules["pywebpush"] = m
sys.path.insert(0, str(Path(__file__).parent.parent / "notify"))
import bildir as b

I = {"id": "x", "baslik": "Zabıta Memuru <Alımı>", "kurum": "Van Belediyesi", "egitim": ["lisans"], "kpss": [{"tur": "P3", "min": 70}],
     "kpssGerekli": True, "bolumSarti": "yok", "unvanlar": ["Zabıta Memuru"], "iller": ["65"], "yasUst": 30}


def test_uygunluk():
    assert b.uygun(I, {"egitim": "lisans", "puanlar": {"P3": 80}}) == "UYGUN"
    assert b.uygun(I, {"egitim": "lisans", "puanlar": {"P3": 60}}) is None
    assert b.uygun(I, {"egitim": "lisans", "puanlar": {"P3": 80}, "dogumYili": 1980}) is None
    assert b.uygun(I, {"kurumlar": ["Van Belediyesi"]}) == "TAKIP"
    assert b.uygun(dict(I, duyuru="iptal"), {"egitim": "lisans", "puanlar": {"P3": 80}}) is None


def _calistir(tmp_path, monkeypatch, profil):
    son = (date.today() + timedelta(days=9)).isoformat()
    (tmp_path / "e.json").write_text(json.dumps({"ilanlar": [], "guncelleme": "2026-01-01T10:00:00+03:00"}))
    (tmp_path / "y.json").write_text(json.dumps({"ilanlar": [dict(I, sonBasvuru=son)]}))
    giden = []

    class R:
        ok = True; status_code = 200; text = ""
        def __init__(s, j): s._j = j
        def json(s): return s._j
    monkeypatch.setattr(b, "SB", "https://x"); monkeypatch.setattr(b, "SBK", "k"); monkeypatch.setattr(b, "BREVO", "k")
    monkeypatch.setattr(b, "sb", lambda m, y, **k: R([{"id": 1, "eposta": "a@b.c", "token": "t", "profil": profil}] if y.startswith("profiller") else []))
    monkeypatch.setattr(b.requests, "post", lambda u, **k: giden.append(k["json"]) or R({}))
    monkeypatch.delenv("FCM_SA", raising=False)
    b.main(str(tmp_path / "e.json"), str(tmp_path / "y.json"))
    return giden


def test_bos_profile_eposta_gitmez(tmp_path, monkeypatch):
    assert _calistir(tmp_path, monkeypatch, {"egitim": "", "puanlar": {}, "iller": []}) == []


def test_takip_uygunsun_denmez_ve_html_kacar(tmp_path, monkeypatch):
    g = _calistir(tmp_path, monkeypatch, {"kurumlar": ["Van Belediyesi"]})
    assert len(g) == 1 and "sana uygun" not in g[0]["subject"]
    assert "Uygunsun" not in g[0]["htmlContent"] and "&lt;Alımı&gt;" in g[0]["htmlContent"]


def test_basliklar_emojisiz_ve_duzgun(tmp_path, monkeypatch):
    g = _calistir(tmp_path, monkeypatch, {"egitim": "lisans", "puanlar": {"P3": 80}})
    assert g[0]["subject"] == "Sana uygun yeni ilan: Zabıta Memuru <Alımı>"
    assert not any(ord(c) > 0x2300 for c in g[0]["subject"] + g[0]["htmlContent"])
    assert b.kisa("Adalet Bakanlığı Sözleşmeli Personel Alımı", 20) == "Adalet Bakanlığı…"
    assert b.tarih("2027-01-05") == "5 Ocak 2027"
