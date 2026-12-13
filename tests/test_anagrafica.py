"""Test dell'anagrafica anagrafica.

Contratto protetto: il destinatario di un atto si dichiara per identificativo e la sua PEC deve
appartenere all'ente. Nasce dall'errore del 13/12/2026 (PEC al MIMIT nominava la «Direzione
Generale Prezzi», inesistente: l'indirizzo era giusto e nessun controllo se ne accorgeva).
"""

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load(nome: str):
    spec = importlib.util.spec_from_file_location(nome, REPO / f"{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


anagrafica = _load("anagrafica")

MINIMO = {
    "entities": {
        "demo": {"name": "Ente Demo", "pec": "protocollo@pec.demo.it", "status": "active", "units": ["ufficio"]},
        "altro": {"name": "Altro Ente", "pec": "altro@pec.demo.it", "status": "active"},
    },
    "units": {
        "ufficio": {"entity_id": "demo", "name": "Ufficio Dati", "pec": "dati@pec.demo.it"},
    },
    "case_to_entity": {"caso_x": {"entity_id": "demo", "unit_id": "ufficio"}},
}


@pytest.mark.contract
def test_anagrafica_reale_valida():
    assert anagrafica.valida(anagrafica.carica()) == []


@pytest.mark.contract
def test_descrivi_ente_e_unita():
    assert anagrafica.descrivi(MINIMO, "demo")[0] == "Ente Demo"
    nome, pec, ident = anagrafica.descrivi(MINIMO, "demo/ufficio")
    assert (nome, pec, ident) == ("Ufficio Dati", "dati@pec.demo.it", "ufficio")


@pytest.mark.contract
def test_indirizzi_include_ente_e_unita():
    assert set(anagrafica.indirizzi(MINIMO, "demo")) == {"protocollo@pec.demo.it", "dati@pec.demo.it"}


@pytest.mark.contract
def test_unita_orfana_segnalata():
    rotto = {
        "entities": {"demo": {"name": "Ente Demo", "status": "active", "pec": "p@pec.demo.it",
                              "units": ["manca"]}},
        "units": {},
        "case_to_entity": {},
    }
    errori = anagrafica.valida(rotto)
    assert any("manca" in e for e in errori)


@pytest.mark.contract
def test_pec_duplicata_segnalata():
    rotto = {
        "entities": {
            "a": {"name": "A", "pec": "stessa@pec.demo.it", "status": "active"},
            "b": {"name": "B", "pec": "stessa@pec.demo.it", "status": "active"},
        },
        "units": {},
        "case_to_entity": {},
    }
    assert any("usata da" in e for e in anagrafica.valida(rotto))


@pytest.mark.contract
def test_bozza_rifiuta_pec_non_dell_ente(tmp_path):
    bozza = _load("bozza")
    meta = {"TO": "estraneo@pec.esempio.it", "ENTE": "demo"}
    with pytest.raises(SystemExit):
        bozza._verifica_destinatario(meta, "Testo senza intestazione.", "prova", MINIMO)


@pytest.mark.contract
def test_bozza_accetta_pec_dell_ente(capsys):
    bozza = _load("bozza")
    meta = {"TO": "dati@pec.demo.it", "ENTE": "demo"}
    bozza._verifica_destinatario(meta, "Al Ministero demo\nUfficio Dati", "prova", MINIMO)
    assert "Ente Demo" in capsys.readouterr().out
