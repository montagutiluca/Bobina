"""Posizione della finestra e una sola Bobina aperta."""
import pytest

from bobina import finestra
SCHERMI = [(0, 0, 1920, 1040), (1920, 0, 2560, 1400)]


def dove(x, y, w=1400, h=900):
    return {"x": x, "y": y, "larghezza": w, "altezza": h, "massimizzata": False}


@pytest.mark.parametrize("d", [dove(100, 50), dove(-7, 0), dove(2500, 300), dove(1500, 900), dove(-1000, 100)])
def test_posizione_raggiungibile_non_cambia(d):
    assert finestra.sistema(d, SCHERMI) == d


def test_posizione_fuori_schermo_rientra():
    assert finestra.sistema(dove(2500, 300), SCHERMI[:1]) == dove(520, 140)        # secondo schermo staccato
    assert finestra.sistema(dove(100, -500), SCHERMI) == dove(100, 0)              # barra del titolo sopra lo schermo
    r = finestra.sistema(dove(5000, 5000, 3000, 2000), SCHERMI[:1])
    assert (r["x"], r["y"], r["larghezza"], r["altezza"]) == SCHERMI[0]


def test_posizione_su_file(tmp_path):
    f = tmp_path / "finestra.json"
    assert finestra.leggi(f) is None
    finestra.scrivi(f, dove(-1200, 40) | {"massimizzata": True})
    assert finestra.leggi(f) == dove(-1200, 40) | {"massimizzata": True}
    for rotto in ("", "[]", '{"x": 1}', '{"x": 1, "y": 1, "larghezza": 0, "altezza": 5}'):
        f.write_text(rotto)
        assert finestra.leggi(f) is None


def test_una_sola_aperta(tmp_path):
    assert not finestra.gia_aperta(tmp_path)
    primo = finestra._blocco
    assert finestra.gia_aperta(tmp_path) and not finestra.gia_aperta(tmp_path / "altra")
    assert primo
