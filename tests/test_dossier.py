"""Contratto dei dossier pubblici: una pagina per caso, derivata dal record.

Un dossier che cita un record inesistente, o un'Issue che non è quella del record, è una
pagina non verificabile. Qui si controlla il legame, non la prosa.
"""

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
DOSSIER = REPO / "dossier"

SEZIONI = [
    "## Cosa abbiamo chiesto",
    "## Cosa è arrivato",
    "## Cosa resta",
    "## Cosa non sosteniamo",
    "## Replica dell'ente",
]

INTESTAZIONE = re.compile(
    r"\*\*Caso\*\*:\s*(\S+)\s*·\s*\*\*Issue\*\*:\s*#(\d+)\s*·\s*\*\*Record\*\*:\s*`([^`]+)`"
)


def _dossier() -> list[Path]:
    return [p for p in sorted(DOSSIER.glob("*.md")) if p.name != "README.md"]


def test_ci_sono_i_tre_dossier():
    nomi = {p.stem for p in _dossier()}
    assert {"dgstat_modalita_definizione", "opencivitas_rdf2022_tot", "dap_detenuti_istituto"} <= nomi


@pytest.mark.contract
@pytest.mark.parametrize("percorso", _dossier(), ids=lambda p: p.stem)
def test_dossier_e_derivato_dal_record(percorso):
    testo = percorso.read_text()
    for sezione in SEZIONI:
        assert sezione in testo, f"{percorso.name}: manca «{sezione}»"
    m = INTESTAZIONE.search(testo)
    assert m, f"{percorso.name}: intestazione Caso/Issue/Record mancante o diversa dal template"
    caso, issue, record_rel = m.group(1), int(m.group(2)), m.group(3)
    assert caso == percorso.stem, f"{percorso.name}: il caso ({caso}) non è il nome del file"
    record = REPO / record_rel
    assert record.exists(), f"{percorso.name}: record inesistente {record_rel}"
    dati = json.loads(record.read_text())
    assert dati["target"] == caso, f"{percorso.name}: il record {record_rel} è di un altro target"
    assert dati.get("issue") == issue, f"{percorso.name}: Issue #{issue} non corrisponde al record (#{dati.get('issue')})"


@pytest.mark.contract
def test_indice_elenca_tutti_i_dossier():
    indice = (DOSSIER / "README.md").read_text()
    for p in _dossier():
        assert f"({p.name})" in indice, f"dossier/README.md non linka {p.name}"
