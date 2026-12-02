"""Test del controllo citazioni normative.

Regressione protetta: la campagna ha citato «art. 7, comma 3» del D.Lgs. 33/2013,
comma inesistente (l'art. 7 ne ha uno solo). Il controllo deve intercettarlo.
"""

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_citazioni", REPO / "obblighi" / "check_citazioni.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cc = _load()

RIF = {
    "norme": {
        "33/2013": {
            "urn": "urn:nir:stato:decreto.legislativo:2013-03-14;33",
            "articoli": {"5": {"commi": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]},
                         "7": {"commi": [1]}},
        }
    }
}


def _verifica(tmp_path, testo):
    p = tmp_path / "atto.md"
    p.write_text(testo)
    return cc.verifica(RIF, p)


def test_comma_inesistente_segnalato(tmp_path):
    errori, _, _ = _verifica(tmp_path, "ai sensi dell'art. 7, comma 3, del D.Lgs. 33/2013")
    assert len(errori) == 1
    assert "art. 7, co. 3" in errori[0]


def test_comma_esistente_passa(tmp_path):
    errori, ignote, ok = _verifica(tmp_path, "ai sensi dell'art. 7, comma 1, del D.Lgs. 33/2013")
    assert errori == []
    assert ok == 1


def test_articolo_senza_comma_passa(tmp_path):
    errori, _, ok = _verifica(tmp_path, "l'art. 7 del D.Lgs. 33/2013 prescrive il formato aperto")
    assert errori == []
    assert ok == 1


def test_citazione_tra_caporali_ignorata(tmp_path):
    """Le note che spiegano l'errore citano la forma sbagliata: non sono errori."""
    testo = "la PEC cita «art. 7, comma 3» D.Lgs. 33/2013, comma inesistente"
    errori, _, ok = _verifica(tmp_path, testo)
    assert errori == []
    assert ok == 0


def test_articolo_fuori_tabella_e_ignoto(tmp_path):
    errori, ignote, _ = _verifica(tmp_path, "l'art. 99, comma 3, del D.Lgs. 33/2013")
    assert errori == []
    assert len(ignote) == 1


def test_repo_reale_pulito():
    """Il corpus del repo non deve contenere citazioni inesistenti."""
    riferimenti = cc.carica_riferimenti()
    assert riferimenti, "obblighi/riferimenti.yaml mancante"
    errori = []
    for p in cc._file_da_verificare():
        e, _i, _k = cc.verifica(riferimenti, p)
        errori += e
    assert errori == [], "\n".join(errori)


def _load_bozza():
    spec = importlib.util.spec_from_file_location("bozza", REPO / "bozza.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_bozza_blocca_citazione_errata():
    """Il generatore delle PEC non deve produrre un atto con una citazione inesistente."""
    import pytest

    bozza = _load_bozza()
    with pytest.raises(SystemExit):
        bozza._verifica_citazioni("ai sensi dell'art. 7, comma 3, del D.Lgs. 33/2013", "prova")


def test_bozza_accetta_citazione_corretta():
    bozza = _load_bozza()
    bozza._verifica_citazioni("ai sensi dell'art. 7, comma 1, del D.Lgs. 33/2013", "prova")
