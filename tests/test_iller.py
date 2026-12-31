import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "pipeline"))
from adaymemur.sources.iskur import calisma_ili, parse_page
from adaymemur.text import universite_ili


def test_iskur_calisma_ili():
    assert calisma_ili("İl Geneli Başvuru  (İSTANBUL / İSTANBUL MERKEZ) ") == "34"
    assert calisma_ili("Ülke Geneli Başvuru  (EDİRNE / EDİRNE MERKEZ) ") == "22"
    assert calisma_ili("İlçe Geneli Başvuru (ŞANLIURFA / SİVEREK)") == "63"
    assert calisma_ili("(IĞDIR / TUZLUCA)") == "76"
    assert calisma_ili("ANKARA") == "06"
    assert calisma_ili("Ülke Geneli Başvuru") is None
    assert calisma_ili(None) is None


def test_iskur_satir():
    h = parse_page('<table><tr><td><span id="x_ctlIsverenDL">TCDD</span><a data-ilanno="1" data-meslekler="Tren Makinisti" '
                   'data-acikissayi="8" data-sontarih="04.01.2027" data-il="İl Geneli Başvuru  (ESKİŞEHİR / ESKİŞEHİR MERKEZ) ">x</a></td></tr></table>')[0]
    assert (h.il, h.adet, h.son_basvuru) == ("26", 8, "2027-01-04")


def test_universite_ili():
    assert universite_ili("İnönü Üniversitesi Rektörlüğü") == "44"
    assert universite_ili("Ege Üniversitesi Rektörlüğü") == "35"
    assert universite_ili("Danıştay Başkanlığı") is None


def _i(id, kaynak, kadro, il):
    return {"id": id, "kaynak": kaynak, "kurum": "TCDD Taşımacılık", "sonBasvuru": "2027-01-04", "kadro": kadro, "iller": il,
            "detay": False, "logo": None, "kaynaklar": [{"kaynak": kaynak, "url": id}]}


def test_ayni_kaynak_birlesmez_farkli_kaynak_birlesir():
    from adaymemur.build import dedupe
    s = dedupe([_i("is-1", "iskur", 4, ["34"]), _i("is-2", "iskur", 4, ["22"])])
    assert {x["id"] for x in s} == {"is-1", "is-2"}
    s = dedupe([_i("is-1", "iskur", 4, ["34"]), _i("ig-1", "ilangov", 4, [])])
    assert [x["id"] for x in s] == ["ig-1"] and s[0]["ayni"] == ["is-1"]
