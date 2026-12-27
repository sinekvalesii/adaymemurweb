import sys
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "notify"))
import saglik as s

T = datetime(2026, 12, 28, 12, tzinfo=s.TR)
IYI = {"iskur": {"ok": True, "adet": 5}}
KOTU = {"iskur": {"ok": False, "hata": "timeout"}}


def test_akis():
    d, m = s.isle({}, IYI, T); assert m == []
    d, m = s.isle(d, KOTU, T + timedelta(hours=5)); assert m == []
    d, m = s.isle(d, KOTU, T + timedelta(hours=6.5)); assert len(m) == 1 and "İŞKUR" in m[0]
    d, m = s.isle(d, KOTU, T + timedelta(hours=7)); assert m == []
    d, m = s.isle(d, KOTU, T + timedelta(hours=31)); assert len(m) == 1
    d, m = s.isle(d, IYI, T + timedelta(hours=32)); assert "yeniden" in m[0]
    d, m = s.isle(d, IYI, T + timedelta(hours=33)); assert m == []


def test_sifir_ilan_arizadir():
    d, _ = s.isle({}, IYI, T)
    assert s.isle(d, {"iskur": {"ok": True, "adet": 0}}, T + timedelta(hours=7))[1]


def test_site():
    g = T.isoformat()
    assert not s.site_uyarisi(g, T + timedelta(hours=1))
    assert s.site_uyarisi(g, T + timedelta(hours=3.1))
    assert not s.site_uyarisi(g, T + timedelta(hours=5))
