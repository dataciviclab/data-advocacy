"""Test per registro.py — log condiviso delle richieste FOIA.

Contratto protetto: forma del record, scadenza a 30gg, registro derivato,
regola di escalation sulle richieste scadute non esitate.
"""

import argparse
import importlib.util
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location("registro", REPO / "registro.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


registro = _load()


def _nuovo(*args, **kwargs):
    """Scorciatoia: i test che non esercitano `tipo_atto` usano `accesso` per default."""
    kwargs.setdefault("tipo_atto", ["accesso"])
    return registro.record_nuovo(*args, **kwargs)


@pytest.mark.contract
def test_nuova_crea_record(tmp_path):
    p = _nuovo(
        "ART D15", issue=19, richiedente="01", data_invio="2026-11-03", base=tmp_path
    )
    assert p.exists()
    rec = json.loads(p.read_text())
    assert rec["target"] == "art_d15"
    assert rec["issue"] == 19
    assert rec["esito"] is None
    assert rec["escalation"] == "none"
    assert rec["scadenza"] == "2026-12-03"  # data invio + 30gg


@pytest.mark.policy
def test_nuova_rifiuta_duplicato(tmp_path):
    _nuovo("art_d15", data_invio="2026-11-03", base=tmp_path)
    with pytest.raises(FileExistsError):
        _nuovo("art_d15", data_invio="2026-11-03", base=tmp_path)


@pytest.mark.contract
def test_aggiorna_record_esito(tmp_path):
    p = _nuovo("art_d15", data_invio="2026-11-03", base=tmp_path)
    registro.aggiorna_record(p, esito="rifiutata", protocollo="0053634/2026")
    rec = json.loads(p.read_text())
    assert rec["esito"] == "rifiutata"
    assert rec["protocollo"] == "0053634/2026"


@pytest.mark.contract
def test_build_registro_contiene_target(tmp_path):
    _nuovo("art_d15", issue=19, data_invio="2026-11-03", base=tmp_path)
    md = registro.build_registro(tmp_path)
    assert "art_d15" in md
    assert "#19" in md
    assert "Inviate" in md


@pytest.mark.policy
def test_scadenze_rileva_non_esitate(tmp_path):
    vecchia = (date.today() - timedelta(days=40)).isoformat()
    _nuovo("scaduto", data_invio=vecchia, base=tmp_path)
    _nuovo("recente", data_invio=date.today().isoformat(), base=tmp_path)
    scad = registro.scadenze(registro.carica_tutti(tmp_path))
    assert len(scad) == 1
    assert scad[0][1]["target"] == "scaduto"


@pytest.mark.policy
def test_scadenze_ignora_esitate_e_escalate(tmp_path):
    vecchia = (date.today() - timedelta(days=40)).isoformat()
    p = _nuovo("risposta", data_invio=vecchia, base=tmp_path)
    registro.aggiorna_record(p, esito="ok")
    q = _nuovo("escalata", data_invio=vecchia, base=tmp_path)
    registro.aggiorna_record(q, escalation="rpct")
    assert registro.scadenze(registro.carica_tutti(tmp_path)) == []


@pytest.mark.pure_unit
def test_slug_target():
    assert registro.slug_target("ART D15") == "art_d15"
    assert registro.slug_target("  Ministero del Lavoro ") == "ministero_del_lavoro"


@pytest.mark.contract
def test_record_shape_contratto():
    """Tutti i record in richieste/ rispettano la forma del contratto."""
    keys = {
        "target", "issue", "richiedente", "data_invio", "scadenza",
        "protocollo", "data_risposta", "esito", "escalation", "note",
        "tipo_atto",
    }
    optional = {"norma", "tipo_risposta", "verificato_il", "closure_reason"}  # retro-compatibile
    files = list((REPO / "richieste").glob("*/*.json"))
    assert files, "nessun record da validare"
    for p in files:
        rec = json.loads(p.read_text())
        assert keys <= set(rec), f"{p.name}: chiavi mancanti {keys - set(rec)}"
        assert set(rec) <= keys | optional, f"{p.name}: chiavi inattese {set(rec) - keys - optional}"
        assert isinstance(rec.get("norma", []), list), p.name
        assert rec["tipo_atto"], f"{p.name}: tipo_atto vuoto"
        assert set(rec["tipo_atto"]) <= set(registro.TIPI_ATTO), f"{p.name}: tipo_atto ignoto"
        assert rec.get("tipo_risposta") in (
            None, "nessuna", "interlocutoria", "negativa_motivata", "documentazione", "impegno",
        ), p.name
        assert rec["escalation"] in ("none", "rpct", "anac"), p.name
        assert rec["esito"] in (None, "ok", "parziale", "rifiutata", "ignorata"), p.name
        assert rec.get("closure_reason") in (
            None, "fuori_perimetro", "limite_rpct", "rinuncia",
        ), p.name


@pytest.mark.policy
def test_norma_dei_record_esiste_negli_obblighi():
    """Ogni id in `norma` deve esistere in obblighi/obblighi.yaml."""
    import yaml

    obblighi = {o["id"] for o in yaml.safe_load((REPO / "obblighi" / "obblighi.yaml").read_text())}
    for p in (REPO / "richieste").glob("*/*.json"):
        rec = json.loads(p.read_text())
        for nid in rec.get("norma", []):
            assert nid in obblighi, f"{p.name}: norma '{nid}' non esiste negli obblighi"


@pytest.mark.contract
def test_aggiorna_nota(tmp_path):
    p = _nuovo("art_d15", data_invio="2026-11-03", base=tmp_path)
    registro.aggiorna_record(p, note="protocollata 04/11/2026")
    assert json.loads(p.read_text())["note"] == "protocollata 04/11/2026"


@pytest.mark.contract
def test_build_registro_data_dai_dati(tmp_path):
    """L'intestazione porta la data più recente fra invii e risposte."""
    _nuovo("a", data_invio="2026-11-03", base=tmp_path)
    p = _nuovo("b", data_invio="2026-11-10", base=tmp_path)
    registro.aggiorna_record(p, data_risposta="2026-11-26")
    md = registro.build_registro(tmp_path)
    assert "_Ultimo atto registrato: 2026-11-26 · 2 richieste_" in md


@pytest.mark.policy
def test_build_registro_non_dipende_dall_orologio(tmp_path, monkeypatch):
    """Regressione: una data da `date.today()` faceva fallire la CI a ogni push.

    Il registro è derivato dai record, quindi due build sullo stesso stato devono
    dare lo stesso byte anche se l'orologio cambia.
    """
    _nuovo("a", data_invio="2026-11-03", base=tmp_path)
    prima = registro.build_registro(tmp_path)

    class _FakeDate(date):
        @classmethod
        def today(cls):
            return date(2030, 1, 1)

    monkeypatch.setattr(registro, "date", _FakeDate)
    assert registro.build_registro(tmp_path) == prima



@pytest.mark.policy
def test_cmd_nota_append(tmp_path, monkeypatch):
    """--append preserva la nota esistente (le note legali non si sovrascrivono)."""
    p = _nuovo("art_d15", data_invio="2026-11-03", base=tmp_path)
    registro.aggiorna_record(p, note="prima")
    monkeypatch.setattr(registro, "RICHIESTE", tmp_path)
    registro.cmd_nota(
        argparse.Namespace(
            arg="art_d15/2026-11-03_01.json",
            note="seconda",
            arg2=None,
            append=True,
        )
    )
    assert json.loads(p.read_text())["note"] == "prima\nseconda"


@pytest.mark.contract
def test_senza_issue_segnala_le_inviate_ma_non_quelle_di_oggi(tmp_path):
    """Regressione dell'audit 13/12/2026: 5 richieste inviate senza Issue collegata.

    La regola è: oltre la tolleranza, una richiesta inviata deve avere una Issue.
    """
    oggi = date(2026, 12, 13)
    records = [
        (tmp_path / "a.json", {"target": "vecchia_senza_issue", "data_invio": "2026-11-01"}),
        (tmp_path / "b.json", {"target": "vecchia_con_issue", "data_invio": "2026-11-01", "issue": 42}),
        (tmp_path / "c.json", {"target": "inviata_oggi", "data_invio": "2026-12-13"}),
    ]
    out = registro.senza_issue(records, oggi=oggi)
    assert [r["target"] for _, r in out] == ["vecchia_senza_issue"]


@pytest.mark.contract
def test_collegamento_imposta_issue_su_record_esistente(tmp_path, monkeypatch):
    """Un record creato senza --issue deve poter essere collegato dopo, senza riscriverlo."""
    base = tmp_path / "richieste"
    monkeypatch.setattr(registro, "RICHIESTE", base)
    path = registro.percorso_record("prova_collegamento", "2026-12-01", "01", base=base)
    path.parent.mkdir(parents=True)
    registro.salva_record(
        path,
        {
            "target": "prova_collegamento",
            "data_invio": "2026-12-01",
            "scadenza": "2026-12-31",
            "issue": None,
            "tipo_atto": ["accesso"],
        },
    )
    args = argparse.Namespace(arg=f"prova_collegamento/{path.name}", arg2="77", issue=None)
    registro.cmd_collegamento(args)
    assert registro.carica_record(path)["issue"] == 77


@pytest.mark.contract
def test_avvisi_separa_scadute_scadenze_e_termini(tmp_path):
    """Il promemoria deve vedere tre cose: amministrative scadute, in scadenza, termini legali.

    Regressione del 13/12/2026: il vecchio workflow stampava solo `scadenze()` in un log di
    Actions, e i termini TAR/RPCT (che non stanno nel record) non li vedeva nessuno.
    """
    oggi = date(2026, 12, 13)
    records = [
        (tmp_path / "a.json", {"target": "scaduta", "data_invio": "2026-11-01",
                               "scadenza": "2026-12-05", "escalation": "none", "issue": 1}),
        (tmp_path / "b.json", {"target": "oggi", "data_invio": "2026-11-13",
                               "scadenza": "2026-12-13", "escalation": "none", "issue": 2}),
        (tmp_path / "c.json", {"target": "escalata", "data_invio": "2026-11-05",
                               "scadenza": "2026-12-05", "escalation": "rpct", "issue": 3}),
        (tmp_path / "d.json", {"target": "risposta", "data_invio": "2026-11-01",
                               "scadenza": "2026-12-01", "esito": "ok", "escalation": "none"}),
    ]
    termini = [
        {"caso": "enea", "tipo": "tar", "data": "2026-12-17", "nota": "termine TAR"},
        {"caso": "lontana", "tipo": "tar", "data": "2027-06-01", "nota": "fuori orizzonte"},
    ]
    a = registro.avvisi(records, termini, oggi=oggi)
    assert [v["target"] for v in a["scadute"]] == ["scaduta"]
    assert [v["target"] for v in a["in_scadenza"]] == ["oggi"]
    assert [v["caso"] for v in a["legali"]] == ["enea"]
    assert a["urgente"] is True


@pytest.mark.contract
def test_avvisi_non_urgente_senza_scadenze(tmp_path):
    oggi = date(2026, 12, 13)
    records = [(tmp_path / "a.json", {"target": "tranquilla", "data_invio": "2026-12-10",
                                      "scadenza": "2027-01-09", "escalation": "none", "issue": 1})]
    a = registro.avvisi(records, [], oggi=oggi)
    assert a["urgente"] is False
    assert a["scadute"] == [] and a["in_scadenza"] == []


@pytest.mark.contract
def test_chiusura_fuori_perimetro_non_e_scadenza(tmp_path):
    """Una richiesta chiusa con un motivo dichiarato non deve restare 'scaduta' per sempre.

    Caso reale (13/12/2026): la Camera dei Deputati non rientra tra i destinatari del D.Lgs.
    33/2013 (FAQ ANAC sull'art. 2-bis). La richiesta va chiusa, non escalata.
    """
    oggi = date(2026, 12, 13)
    records = [(tmp_path / "a.json", {"target": "camera", "data_invio": "2026-11-11",
                                      "scadenza": "2026-12-11", "escalation": "none",
                                      "closure_reason": "fuori_perimetro", "issue": 35})]
    assert registro.scadenze(records, oggi=oggi) == []
    a = registro.avvisi(records, [], oggi=oggi)
    assert a["scadute"] == [] and a["in_scadenza"] == [] and a["urgente"] is False


@pytest.mark.contract
def test_termine_chiuso_non_compare_negli_avvisi(tmp_path):
    """Un termine legale deciso e non impugnato non deve continuare a suonare.

    Caso reale: ENEA, termine TAR del 17/12/2026, chiuso il 15/12 con la scelta di non ricorrere.
    Senza questo, l'avviso avrebbe segnalato per sempre un termine "scaduto".
    """
    oggi = date(2026, 12, 15)
    termini = [
        {"caso": "enea", "tipo": "tar", "data": "2026-12-17", "chiuso": True},
        {"caso": "art", "tipo": "tar", "data": "2026-12-23"},
    ]
    a = registro.avvisi([], termini, oggi=oggi)
    assert [v["caso"] for v in a["legali"]] == ["art"]


@pytest.mark.contract
def test_statistiche_tengono_i_due_assi_separati():
    """Regressione del 16/12/2026: il registro sommava esiti e natura della risposta.

    Fino a quella data l'intestazione stampava "4 consegne · 3 rigetti · 4 interlocutorie"
    accanto a "12 risposte" — cioè 11 — perché contava `esito` e `tipo_risposta` insieme.
    Un inoltro è una risposta ricevuta che non ha ancora un esito: i due assi non si sommano.
    """
    records = [
        (Path("a.json"), {"target": "accolta", "data_invio": "2026-11-01",
                          "data_risposta": "2026-11-11", "esito": "ok",
                          "tipo_risposta": "documentazione", "escalation": "none"}),
        (Path("b.json"), {"target": "inoltro", "data_invio": "2026-11-02",
                          "data_risposta": "2026-11-20", "esito": None,
                          "tipo_risposta": "interlocutoria", "escalation": "rpct"}),
        (Path("c.json"), {"target": "muta", "data_invio": "2026-11-03", "escalation": "none"}),
    ]
    s = registro.statistiche(records)
    assert s["totale"] == 3
    assert s["risposte"] == 2  # due risposte datate
    assert s["classificate"] == 1  # una sola con esito
    assert s["esiti"]["ok"] == 1
    assert sum(s["esiti"].values()) == 1
    assert s["natura"]["interlocutoria"] == 1
    assert s["senza_risposta"] == 1  # la terza non ha ricevuto nulla
    assert s["escalation"] == 1
    assert s["tempi"] == {"n": 2, "mediana": 14.0, "min": 10, "max": 18}


@pytest.mark.contract
def test_registro_dichiara_i_due_assi(tmp_path):
    """Il registro pubblico nomina i due assi; i numeri sono verificati altrove."""
    p = _nuovo("a", data_invio="2026-11-03", base=tmp_path)
    registro.aggiorna_record(
        p, esito="parziale", tipo_risposta="interlocutoria", data_risposta="2026-11-20"
    )
    md = registro.build_registro(tmp_path)
    for etichetta in (
        "Risposte ricevute",
        "Esiti",
        "Natura della risposta",
        "Tempi di risposta",
    ):
        assert etichetta in md


@pytest.mark.contract
def test_natura_non_ripete_l_etichetta_nessuna(tmp_path):
    """`nessuna` è assenza di risposta, non una natura: non deve comparire due volte."""
    p = _nuovo("a", data_invio="2026-11-03", base=tmp_path)
    registro.aggiorna_record(p, tipo_risposta="nessuna")
    md = registro.build_registro(tmp_path)
    assert "nessuna 1" not in md  # la voce duplicata che il review ha riprodotto
    assert "senza risposta 1" in md


@pytest.mark.contract
def test_registro_senza_risposte_datate_non_stampa_vuoti(tmp_path):
    """Regressione: con n=0 la riga dei tempi stampava "mediana — ... (min None, max None)"
    e i separatori restavano appesi."""
    _nuovo("unico", data_invio="2026-11-03", base=tmp_path)
    md = registro.build_registro(tmp_path)
    assert "None" not in md
    assert "nessuna risposta datata" in md
    assert "  " not in md


@pytest.mark.contract
def test_segnalazione_non_ha_termine_e_l_istanza_lo_ha(tmp_path):
    """`tipo_atto` e `scadenza` non possono contraddirsi.

    La segnalazione al RPCT (art. 43 D.Lgs. 33/2013) non ha termine di decadenza; l'istanza
    di accesso sì. Prima del 16/12/2026 il registro dava invio+30 a ogni record, quindi una
    segnalazione comparve fra le richieste in ritardo.
    """
    seg = _nuovo(
        "segnalazione", data_invio="2026-11-23", tipo_atto=["segnalazione"], base=tmp_path
    )
    assert json.loads(seg.read_text())["scadenza"] is None
    with pytest.raises(ValueError, match="non ha termine"):
        registro.aggiorna_record(seg, scadenza="2026-12-23")

    ist = _nuovo(
        "istanza", data_invio="2026-11-23", tipo_atto=["accesso"], base=tmp_path
    )
    assert json.loads(ist.read_text())["scadenza"] == "2026-12-23"
    with pytest.raises(ValueError, match="non può essere null"):
        registro.aggiorna_record(ist, scadenza=None)


@pytest.mark.contract
def test_statistiche_dichiarano_la_popolazione_dei_tempi():
    """La mediana su tutte le risposte e quella sulle sole istanze di accesso non coincidono:
    il registro deve poter dire su quale popolazione sta contando."""
    records = [
        (Path("a.json"), {"target": "acc", "tipo_atto": ["accesso"],
                          "data_invio": "2026-11-01", "data_risposta": "2026-11-21"}),
        (Path("b.json"), {"target": "acc2", "tipo_atto": ["accesso", "riutilizzo"],
                          "data_invio": "2026-11-01", "data_risposta": "2026-12-04"}),
        (Path("c.json"), {"target": "seg", "tipo_atto": ["segnalazione"],
                          "data_invio": "2026-11-23", "data_risposta": "2026-11-26"}),
    ]
    s = registro.statistiche(records)
    assert s["tempi"] == {"n": 3, "mediana": 20.0, "min": 3, "max": 33}
    assert s["tempi_per_atto"]["accesso"] == {"n": 2, "mediana": 26.5, "min": 20, "max": 33}
    assert s["tempi_per_atto"]["segnalazione"] == {"n": 1, "mediana": 3.0, "min": 3, "max": 3}


@pytest.mark.contract
def test_registro_dichiara_la_popolazione_nel_tempo_di_risposta(tmp_path):
    """Se la popolazione di accesso differisce dal totale, il registro pubblica entrambe."""
    for target, tipo, risposta in (
        ("acc", ["accesso"], "2026-11-21"),
        ("seg", ["segnalazione"], "2026-11-26"),
    ):
        p = _nuovo(target, data_invio="2026-11-01" if target == "acc" else "2026-11-23",
                                  tipo_atto=tipo, base=tmp_path)
        registro.aggiorna_record(p, data_risposta=risposta)
    md = registro.build_registro(tmp_path)
    assert "Tempi di risposta" in md
    assert "atti con `accesso`" in md


@pytest.mark.contract
def test_record_senza_termine_non_e_una_scadenza(tmp_path):
    """Una segnalazione al RPCT (art. 43) non ha termine di 30 giorni: `scadenza: null`.

    Regressione del 16/12/2026: il registro assegnava invio+30 a ogni record, quindi la
    segnalazione al MIT risultava "in scadenza" il 23/12 pur non avendo alcun termine.
    """
    oggi = date(2026, 12, 16)
    records = [
        (tmp_path / "a.json", {"target": "segnalazione", "data_invio": "2026-11-23",
                               "scadenza": None, "escalation": "none", "issue": 44}),
    ]
    assert registro.scadenze(records, oggi=oggi) == []
    a = registro.avvisi(records, [], oggi=oggi)
    assert a["scadute"] == [] and a["in_scadenza"] == []
    riga = registro._riga_registro(records[0][1])
    assert "None" not in riga
    assert "—" in riga


@pytest.mark.contract
def test_tipo_atto_e_obbligatorio(tmp_path):
    """Un record senza tipo_atto esce in silenzio dalle statistiche per popolazione:
    la scrittura deve fallire subito, non passare per essere preso dopo dal test di contratto."""
    with pytest.raises(ValueError, match="obbligatorio"):
        registro.record_nuovo(
            "senza_tipo", data_invio="2026-11-03", tipo_atto=[], base=tmp_path
        )
    with pytest.raises(ValueError, match="obbligatorio"):
        registro.controlla_coerenza({"target": "x", "tipo_atto": [], "scadenza": "2026-12-03"})


@pytest.mark.contract
def test_registro_dichiara_la_sovrapposizione_delle_popolazioni(tmp_path):
    """I doppi (`accesso` + `riutilizzo`) contano in entrambe le popolazioni: il registro
    lo dice, altrimenti 19 + 10 non fa 28 e chi somma i conteggi pensa a un errore."""
    p = registro.record_nuovo(
        "doppio", data_invio="2026-11-03", tipo_atto=["accesso", "riutilizzo"], base=tmp_path
    )
    registro.aggiorna_record(p, data_risposta="2026-11-20")
    md = registro.build_registro(tmp_path)
    assert "si sovrappongono" in md
    assert "1 record con più di un tipo" in md
