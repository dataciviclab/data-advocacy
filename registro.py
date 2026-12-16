#!/usr/bin/env python3
"""registro.py — log condiviso delle richieste FOIA (campagna Layer 2).

Modello (vedi README):
  Target     = Issue GitHub: il dataset individuato + l'evidenza del difetto.
  Richiesta  = un file JSON in richieste/<target>/<data_invio>_<richiedente>.json,
               un file per ogni PEC inviata (append-only, nessun conflitto).
  Registro   = REGISTRO.md, generato da questo script. Mai editato a mano.

L'identità del richiedente resta locale (richiedente.json, non versionato):
nel log pubblico compare solo un'etichetta anonima (es. "01").

Uso:
  python registro.py nuova <target> [--issue N] [--richiedente 01] [--data AAAA-MM-GG] [--norma ID]
  python registro.py risposta <target>/<file> --esito ok|parziale|rifiutata|ignorata [--tipo ...] [--verificato-il AAAA-MM-GG]
  python registro.py escalation <target>/<file> rpct|anac
  python registro.py nota <target>/<file> "testo nota" [--append]
  python registro.py norma <target>/<file> --norma <id> [--norma <id> ...]
  python registro.py verifica <target>/<file> --tipo ... [--verificato-il AAAA-MM-GG]
  python registro.py lista
  python registro.py mio <richiedente>
  python registro.py scadenze
  python registro.py build
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parent
RICHIESTE = REPO / "richieste"
TERMINI = REPO / "termini.json"
REGISTRO = REPO / "REGISTRO.md"
RICHIEDENTE_LOCALE = REPO / "richiedente.json"

TERMINE_RISPOSTA = 30
ESITI = ("ok", "parziale", "rifiutata", "ignorata")
ESCALATION = ("none", "rpct", "anac")
# Asse ortogonale all'esito: cosa è arrivato, non cosa ha risolto.
TIPI_RISPOSTA = ("nessuna", "interlocutoria", "negativa_motivata", "documentazione", "impegno")
# Strumenti con cui l'atto è stato presentato. Lista, non valore singolo: cinque atti
# dichiarano due strumenti nello stesso oggetto (accesso civico *e* istanza di riutilizzo).
TIPI_ATTO = ("accesso", "riutilizzo", "segnalazione", "chiarimento")


# ── Record ────────────────────────────────────────────────────────────────


def slug_target(nome: str) -> str:
    """Normalizza un target in uno slug usabile come nome di cartella."""
    s = nome.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_")


def percorso_record(
    target: str, data_invio: str, richiedente: str, base: Path = RICHIESTE
) -> Path:
    return base / slug_target(target) / f"{data_invio}_{richiedente}.json"


def record_nuovo(
    target: str,
    *,
    issue: int | None = None,
    richiedente: str = "01",
    data_invio: str | None = None,
    scadenza: str | None = None,
    norma: list[str] | None = None,
    tipo_atto: list[str] | None = None,
    base: Path = RICHIESTE,
) -> Path:
    """Crea un record per una PEC inviata. Rifiuta duplicati identici."""
    data_invio = data_invio or date.today().isoformat()
    tipi = list(tipo_atto or [])
    if scadenza is None and "segnalazione" not in tipi:
        scadenza = (
            date.fromisoformat(data_invio) + timedelta(days=TERMINE_RISPOSTA)
        ).isoformat()
    rec = {
        "target": slug_target(target),
        "issue": issue,
        "richiedente": richiedente,
        "data_invio": data_invio,
        "scadenza": scadenza,
        "protocollo": None,
        "data_risposta": None,
        "esito": None,
        "escalation": "none",
        "note": "",
        "norma": norma or [],
        "tipo_atto": tipi,
        "tipo_risposta": None,
        "verificato_il": None,
    }
    path = percorso_record(target, data_invio, richiedente, base)
    if path.exists():
        raise FileExistsError(f"Record già esistente: {path}")
    salva_record(path, rec)
    return path


def controlla_coerenza(rec: dict) -> None:
    """`tipo_atto` e `scadenza` non sono indipendenti: la segnalazione al RPCT non ha termine.

    Senza questo, il registro tollera due campi che si contraddicono e chi scrive un record
    sceglie a caso (è quello che è successo fino al 16/12/2026: una segnalazione con la
    scadenza inventata di invio+30 comparve fra le richieste in ritardo).
    """
    tipi = rec.get("tipo_atto") or []
    ignoti = [t for t in tipi if t not in TIPI_ATTO]
    if ignoti:
        raise ValueError(f"tipo_atto ignoto: {', '.join(ignoti)} (ammessi: {', '.join(TIPI_ATTO)})")
    if not tipi:
        raise ValueError(
            "tipo_atto è obbligatorio: un record senza tipo esce in silenzio dalle statistiche "
            f"per popolazione (ammessi: {', '.join(TIPI_ATTO)})"
        )
    segnalazione = "segnalazione" in tipi
    if segnalazione and rec.get("scadenza"):
        raise ValueError(
            "una segnalazione al RPCT non ha termine di decadenza: `scadenza` deve essere null"
        )
    if not segnalazione and not rec.get("scadenza"):
        raise ValueError(
            f"tipo_atto {tipi} ha un termine: `scadenza` non può essere null"
        )


def salva_record(path: Path, rec: dict) -> None:
    controlla_coerenza(rec)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n")


def carica_record(path: Path) -> dict:
    return json.loads(path.read_text())


def aggiorna_record(path: Path, **updates) -> dict:
    rec = carica_record(path)
    rec.update(updates)
    salva_record(path, rec)
    return rec


def risolvi_record(key: str, base: Path | None = None) -> Path:
    """Accetta un path, oppure 'target/file' (con o senza .json)."""
    base = base or RICHIESTE
    p = Path(key)
    if p.is_file():
        return p
    for cand in (base / key, base / f"{key}.json"):
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Record non trovato: {key}")


def carica_tutti(base: Path = RICHIESTE) -> list[tuple[Path, dict]]:
    """Tutti i record, ordinati per data invio (più recenti prima)."""
    out: list[tuple[Path, dict]] = []
    if not base.exists():
        return out
    for p in sorted(base.glob("*/*.json")):
        try:
            out.append((p, carica_record(p)))
        except json.JSONDecodeError:
            print(f"⚠️  Record illeggibile, saltato: {p}", file=sys.stderr)
    out.sort(
        key=lambda t: (t[1].get("data_invio") or "", t[1].get("target") or ""),
        reverse=True,
    )
    return out


# ── Statistiche e registro ─────────────────────────────────────────────────


def tempi_risposta(records: list[tuple[Path, dict]]) -> list[int]:
    """Giorni solari fra invio e risposta, solo per le richieste con entrambe le date."""
    giorni = []
    for _, r in records:
        if not (r.get("data_invio") and r.get("data_risposta")):
            continue
        try:
            invio = date.fromisoformat(str(r["data_invio"])[:10])
            risposta = date.fromisoformat(str(r["data_risposta"])[:10])
        except ValueError:
            continue
        giorni.append((risposta - invio).days)
    return sorted(giorni)


def _riassunto_tempi(giorni: list[int]) -> dict:
    return {
        "n": len(giorni),
        "mediana": _mediana(giorni),
        "min": giorni[0] if giorni else None,
        "max": giorni[-1] if giorni else None,
    }


def statistiche(records: list[tuple[Path, dict]]) -> dict:
    """Conteggi del registro, tenuti sui due assi separati.

    `esito` dice cosa abbiamo ottenuto, `tipo_risposta` dice cosa è arrivato: sono
    ortogonali (vedi TIPI_RISPOSTA). Sommarli produce numeri che non tornano — fino
    al 16/12/2026 il registro stampava "4 consegne + 3 rigetti + 4 interlocutorie"
    accanto a "12 risposte", cioè 11. `risposte` conta le risposte datate, non gli
    esiti registrati: un inoltro o una richiesta di chiarimenti è una risposta che
    non ha ancora un esito.
    """
    giorni = tempi_risposta(records)
    # `nessuna` non è una natura della risposta: è l'assenza di risposta. Resta fuori
    # dal conteggio per natura e finisce in `senza_risposta`, così l'etichetta non
    # compare due volte nella stessa riga.
    senza_risposta = sum(
        1
        for _, r in records
        if not r.get("data_risposta") or r.get("tipo_risposta") == "nessuna"
    )
    return {
        "totale": len(records),
        "risposte": sum(1 for _, r in records if r.get("data_risposta")),
        "classificate": sum(1 for _, r in records if r.get("esito")),
        "esiti": {e: sum(1 for _, r in records if r.get("esito") == e) for e in ESITI},
        "natura": {
            t: sum(1 for _, r in records if r.get("tipo_risposta") == t)
            for t in TIPI_RISPOSTA
            if t != "nessuna"
        },
        "senza_risposta": senza_risposta,
        "escalation": sum(
            1 for _, r in records if r.get("escalation") not in (None, "none")
        ),
        # "correzione verificata" = esito ok + data di verifica sul dato
        "verificate": sum(
            1 for _, r in records if r.get("esito") == "ok" and r.get("verificato_il")
        ),
        "tempi": _riassunto_tempi(giorni),
        # per popolazione: la mediana su tutte le risposte e quella sulle sole istanze di
        # accesso non coincidono (20 vs 23 giorni al 16/12/2026). Un numero pubblicato senza
        # la popolazione non si può ricontrollare.
        "tempi_per_atto": {
            t: _riassunto_tempi(
                tempi_risposta([(p, r) for p, r in records if t in (r.get("tipo_atto") or [])])
            )
            for t in TIPI_ATTO
        },
    }


def _mediana(valori: list[int]) -> float | None:
    if not valori:
        return None
    mezzo = len(valori) // 2
    if len(valori) % 2:
        return float(valori[mezzo])
    return (valori[mezzo - 1] + valori[mezzo]) / 2


def _numero(valore: float | None) -> str:
    """Mediana leggibile: 20 e non 20.0."""
    if valore is None:
        return "—"
    return str(int(valore)) if float(valore).is_integer() else str(valore)


def _riga_tempi(tempi: dict) -> str:
    """Descrizione dei tempi con il campione dichiarato, o niente se il campione è vuoto."""
    if not tempi["n"]:
        return "nessuna risposta datata"
    uno = tempi["n"] == 1
    return (
        f"mediana {_numero(tempi['mediana'])} giorni su {tempi['n']}"
        f" rispost{'a' if uno else 'e'} datat{'a' if uno else 'e'}"
        f" (min {tempi['min']}, max {tempi['max']}), giorni solari"
    )


def _riga_registro(r: dict) -> str:
    issue = f"#{r['issue']}" if r.get("issue") else "—"
    esito = r.get("esito") or "in attesa"
    esc = r.get("escalation") or "none"
    esc = "—" if esc == "none" else esc.upper()
    atto = "+".join(r.get("tipo_atto") or []) or "—"
    return (
        f"| {r.get('target', '—')} | {atto} | {issue} | {r.get('data_invio', '—')} "
        f"| {r.get('richiedente', '—')} | {r.get('scadenza') or '—'} "
        f"| {esito} | {esc} | {r.get('protocollo') or '—'} |"
    )


def _ultima_data(records: list[tuple[Path, dict]]) -> str | None:
    """Data più recente fra invii e risposte.

    L'intestazione del registro non legge l'orologio: dipende solo dai dati, così
    due build sullo stesso commit producono lo stesso byte e il controllo
    `git diff --exit-code` in CI misura lo stato dei record, non la data di
    esecuzione. Una data presa da `date.today()` faceva fallire la CI a ogni
    push fatto in un giorno senza ricostruzione del registro.
    """
    viste = [
        str(r[k])[:10]
        for _, r in records
        for k in ("data_invio", "data_risposta")
        if r.get(k)
    ]
    valide = [
        d
        for d in viste
        if len(d) == 10 and d[4] == "-" and d[7] == "-" and d.replace("-", "").isdigit()
    ]
    return max(valide) if valide else None


def build_registro(base: Path = RICHIESTE) -> str:
    records = carica_tutti(base)
    s = statistiche(records)
    ultima = _ultima_data(records)
    intestazione = (
        f"_Ultimo atto registrato: {ultima} · {s['totale']} richieste_"
        if ultima
        else f"_{s['totale']} richieste_"
    )
    esiti = " · ".join(
        [f"`{e}` {n}" for e, n in s["esiti"].items() if n]
        + [f"senza esito {s['totale'] - s['classificate']}"]
    )
    natura = " · ".join(
        [f"{t.replace('_', ' ')} {n}" for t, n in s["natura"].items() if n]
        + [f"senza risposta {s['senza_risposta']}"]
    )
    # la popolazione dichiarata accanto alla mediana: senza, il numero non si ricontrolla
    tempi = [f"- **Tempi di risposta**: {_riga_tempi(s['tempi'])}"]
    accesso = s["tempi_per_atto"]["accesso"]
    if accesso["n"] and accesso["n"] != s["tempi"]["n"]:
        tempi.append(
            f"- **Tempi, atti con `accesso`** (anche misti): {_riga_tempi(accesso)}"
        )
    doppi = sum(
        1 for _, r in records if len(r.get("tipo_atto") or []) > 1
    )
    nota_pop = (
        f"Le popolazioni per tipo si sovrappongono: {doppi} record con più di un tipo"
        " contano in ciascuno di essi, quindi i conteggi per tipo non sommano al totale."
        if doppi
        else None
    )
    righe = [
        "# Registro FOIA — richieste inviate",
        "",
        intestazione,
        "",
        "_Due assi indipendenti: l'**esito** dice cosa abbiamo ottenuto, la **natura della"
        " risposta** dice cosa è arrivato. Non si sommano fra loro._",
        "",
        f"- **Inviate**: {s['totale']}",
        f"- **Risposte ricevute**: {s['risposte']}"
        + (f" (di cui {s['classificate']} con esito registrato)" if s["classificate"] else ""),
        f"- **Esiti**: {esiti}",
        f"- **Natura della risposta**: {natura}",
        *tempi,
        f"- **Escalation**: {s['escalation']}",
        f"- **Correzioni verificate** (`ok` + data): {s['verificate']}",
        "",
        *([nota_pop, ""] if nota_pop else []),
        "`Richiedente` è un'etichetta anonima (l'identità resta locale): lo stesso numero"
        " su richieste diverse indica la stessa persona. Le copie firmate delle PEC non"
        " sono pubblicate: contengono dati del richiedente.",
        "",
        "| Target | Atto | Issue | Data invio | Richiedente | Scadenza | Esito | Escalation | Protocollo |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    righe += [_riga_registro(r) for _, r in records]
    return "\n".join(righe) + "\n"


def scadenze(records: list[tuple[Path, dict]], oggi: date | None = None) -> list[tuple[Path, dict]]:
    """Richieste senza esito, oltre la scadenza e non ancora escalate."""
    oggi = oggi or date.today()
    out = []
    for p, r in records:
        scad = r.get("scadenza")
        if not scad or r.get("esito") or r.get("closure_reason"):
            continue
        if r.get("escalation") not in (None, "none"):
            continue
        if scad < oggi.isoformat():
            out.append((p, r))
    return out


GIORNI_GRAZIA_ISSUE = 2


def senza_issue(
    records: list[tuple[Path, dict]],
    oggi: date | None = None,
    giorni: int = GIORNI_GRAZIA_ISSUE,
) -> list[tuple[Path, dict]]:
    """Richieste inviate da più di `giorni` giorni e senza Issue collegata.

    La procedura (docs/strumenti.md) prescrive: apri la Issue, poi `nuova --issue N`.
    Nulla lo imponeva, e fra il 23/11 e il 13/12 cinque richieste sono passate senza.
    """
    oggi = oggi or date.today()
    out = []
    for p, r in records:
        if r.get("issue"):
            continue
        invio = r.get("data_invio")
        if not invio:
            continue
        try:
            giorni_invio = (oggi - date.fromisoformat(invio)).days
        except ValueError:
            out.append((p, r))  # data illeggibile: è comunque un problema
            continue
        if giorni_invio > giorni:
            out.append((p, r))
    return out




def carica_termini(path: Path = TERMINI) -> list[dict]:
    """Termini legali (TAR, decisioni RPCT): date che non si calcolano dall'invio."""
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text()).get("termini") or []
    except json.JSONDecodeError:
        print(f"⚠️  {path.name} illeggibile: i termini legali non sono riportati", file=sys.stderr)
        return []


def avvisi(records: list[tuple[Path, dict]], termini: list[dict], oggi: date | None = None) -> dict:
    """Cosa scade: amministrativo (30 gg) e legale (TAR, RPCT), separati e ordinati."""
    oggi = oggi or date.today()
    scadute, in_scadenza, legali = [], [], []
    for p, r in records:
        if r.get("esito") or r.get("closure_reason"):
            continue
        scad = r.get("scadenza")
        if not scad:
            continue
        try:
            giorni = (date.fromisoformat(scad) - oggi).days
        except ValueError:
            continue
        escalata = r.get("escalation") not in (None, "none")
        voce = {"target": r.get("target"), "record": f"{r.get('target')}/{p.name}",
                "scadenza": scad, "giorni": giorni, "issue": r.get("issue"), "escalata": escalata}
        if giorni < 0 and not escalata:
            scadute.append(voce)
        elif 0 <= giorni <= 7:
            in_scadenza.append(voce)
    for t in termini:
        if t.get("chiuso"):
            continue
        try:
            giorni = (date.fromisoformat(str(t.get("data"))) - oggi).days
        except ValueError:
            continue
        if giorni <= 30:
            legali.append({**t, "giorni": giorni})
    scadute.sort(key=lambda v: v["giorni"])
    in_scadenza.sort(key=lambda v: v["giorni"])
    legali.sort(key=lambda v: v["giorni"])
    return {"scadute": scadute, "in_scadenza": in_scadenza, "legali": legali,
            "urgente": bool(scadute) or any(v["giorni"] <= 3 for v in in_scadenza + legali)}



# ── Comandi ────────────────────────────────────────────────────────────────


def cmd_nuova(args: argparse.Namespace) -> None:
    richiedente = args.richiedente or _richiedente_locale()
    try:
        path = record_nuovo(
            args.arg,
            issue=args.issue,
            richiedente=richiedente,
            data_invio=args.data,
            norma=args.norma,
            tipo_atto=args.tipo_atto,
        )
    except FileExistsError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    rec = carica_record(path)
    print(f"✅ Richiesta registrata: {path}")
    print(f"   Target: {rec['target']}  ·  richiedente {rec['richiedente']}")
    print(f"   Inviata: {rec['data_invio']}  ·  scadenza risposta: {rec['scadenza']}")
    print("   ▶  Quando arriva la risposta: python registro.py risposta "
          f"{rec['target']}/{path.name} --esito ok")


def cmd_risposta(args: argparse.Namespace) -> None:
    if not args.esito:
        print("❌ Usa --esito ok|parziale|rifiutata|ignorata", file=sys.stderr)
        sys.exit(1)
    try:
        path = risolvi_record(args.arg)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    rec = carica_record(path)
    updates: dict = {
        "esito": args.esito,
        "data_risposta": args.data_risposta or date.today().isoformat(),
    }
    if args.protocollo:
        updates["protocollo"] = args.protocollo
    if args.note:
        updates["note"] = args.note
    if args.tipo:
        updates["tipo_risposta"] = args.tipo
    if args.verificato_il:
        updates["verificato_il"] = args.verificato_il
    rec = aggiorna_record(path, **updates)
    print(f"✅ {rec['target']} ({path.name}): esito '{args.esito}' registrato")
    if args.esito == "rifiutata":
        print("   ▶  Valuta riesame RPCT: python registro.py escalation "
              f"{rec['target']}/{path.name} rpct")


def cmd_escalation(args: argparse.Namespace) -> None:
    tipo = (args.arg2 or "").lower()
    if tipo not in ("rpct", "anac"):
        print("❌ Specifica 'rpct' o 'anac'", file=sys.stderr)
        sys.exit(1)
    try:
        path = risolvi_record(args.arg)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    rec = carica_record(path)
    rec = aggiorna_record(path, escalation=tipo)
    print(f"✅ {rec['target']} ({path.name}): escalation {tipo.upper()} registrata")


def cmd_nota(args: argparse.Namespace) -> None:
    testo = args.note or args.arg2
    if not testo:
        print('❌ Usa: registro.py nota <target>/<file> "testo" [--append]', file=sys.stderr)
        sys.exit(1)
    try:
        path = risolvi_record(args.arg)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    rec = carica_record(path)
    if args.append and rec.get("note"):
        testo = f"{rec['note'].rstrip()}\n{testo}"
    rec = aggiorna_record(path, note=testo)
    print(
        f"✅ {rec['target']} ({path.name}): nota "
        f"{'aggiunta' if args.append else 'aggiornata'}"
    )


def cmd_norma(args: argparse.Namespace) -> None:
    if not args.norma:
        print("❌ Usa: registro.py norma <target>/<file> --norma <id> [--norma <id> ...]",
              file=sys.stderr)
        sys.exit(1)
    try:
        path = risolvi_record(args.arg)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    rec = carica_record(path)
    ids = list(dict.fromkeys((rec.get("norma") or []) + args.norma))
    rec = aggiorna_record(path, norma=ids)
    print(f"✅ {rec['target']} ({path.name}): norma = {', '.join(ids)}")


def cmd_verifica(args: argparse.Namespace) -> None:
    """Aggiorna tipo_risposta / verificato_il senza toccare data_risposta."""
    if not (args.tipo or args.verificato_il or args.data_risposta):
        print("❌ Usa --tipo, --verificato-il e/o --data-risposta", file=sys.stderr)
        sys.exit(1)
    try:
        path = risolvi_record(args.arg)
    except FileNotFoundError as e:
        print(f"❌ {e}", file=sys.stderr)
        sys.exit(1)
    updates: dict = {}
    if args.tipo:
        updates["tipo_risposta"] = args.tipo
    if args.verificato_il:
        updates["verificato_il"] = args.verificato_il
    if args.data_risposta:
        updates["data_risposta"] = args.data_risposta
    rec = aggiorna_record(path, **updates)
    print(
        f"✅ {rec['target']} ({path.name}): "
        f"tipo={rec.get('tipo_risposta')} · verificato_il={rec.get('verificato_il')}"
    )


def cmd_lista(args: argparse.Namespace) -> None:
    records = carica_tutti()
    if args.arg:
        records = [(p, r) for p, r in records if r.get("richiedente") == args.arg]
    if not records:
        print("Nessuna richiesta registrata.")
        return
    print(f"\n{'='*72}")
    print(f"  RICHIESTE ({len(records)})")
    print(f"{'='*72}")
    for _, r in records:
        print(
            f"  {r.get('target', '?'):28s} {r.get('data_invio', '?'):11s} "
            f"rich.{r.get('richiedente', '?'):3s} "
            f"esito={r.get('esito') or 'in attesa':10s} "
            f"esc={r.get('escalation', 'none')}"
        )
    print()


def cmd_scadenze(_args: argparse.Namespace) -> None:
    scadute = scadenze(carica_tutti())
    if not scadute:
        print("\n✅ Nessuna richiesta scaduta.\n")
        return
    print(f"\n{'='*72}")
    print(f"  SCADUTE ({len(scadute)})")
    print(f"{'='*72}")
    for p, r in scadute:
        print(f"\n  ⏰ {r.get('target')} — {p.name}")
        print(f"     Inviata {r.get('data_invio')}  ·  scaduta {r.get('scadenza')}")
        print(f"     ▶  python registro.py escalation {r.get('target')}/{p.name} rpct")
    print()


def cmd_collegamento(args: argparse.Namespace) -> None:
    if not args.arg:
        print("❌ Usa: registro.py collegamento <target>/<file> <numero issue>", file=sys.stderr)
        sys.exit(1)
    numero = args.arg2 if args.arg2 and args.arg2.isdigit() else None
    if numero is None:
        print("❌ Mancante il numero della Issue.", file=sys.stderr)
        sys.exit(1)
    path = risolvi_record(args.arg)
    rec = aggiorna_record(path, issue=int(numero))
    print(f"✅ {rec['target']} ({path.name}): issue = #{numero}")


def cmd_collegamenti(_args: argparse.Namespace) -> None:
    orfane = senza_issue(carica_tutti(), giorni=_args.giorni)
    if not orfane:
        print("\n✅ Ogni richiesta inviata ha una Issue collegata.\n")
        return
    print(f"\n❌ RICHIESTE SENZA ISSUE ({len(orfane)}) — oltre {_args.giorni} giorni dall'invio\n")
    for p, r in orfane:
        print(f"  • {r.get('target')} — inviata {r.get('data_invio')}, scadenza {r.get('scadenza')}")
        print(f"    ▶  apri la Issue, poi: python registro.py collegamento {r.get('target')}/{p.name} N")
    print()
    sys.exit(1)




def cmd_avvisi(_args: argparse.Namespace) -> None:
    """Report markdown per il promemoria: lo pubblica il workflow, non un log."""
    a = avvisi(carica_tutti(), carica_termini())
    oggi = date.today().isoformat()
    print(f"<!-- {'URGENTE' if a['urgente'] else 'OK'} -->")
    print(f"# ⏰ Scadenze — aggiornato al {oggi}\n")
    print("Generato da `registro.py avvisi` (workflow *Scadenze*). Non modificare a mano: "
          "il corpo viene riscritto ogni giorno. I termini legali stanno in `termini.json`.\n")

    if a["scadute"]:
        print("## Scadute e non escalate\n")
        print("| giorni di ritardo | richiesta | termine | Issue |")
        print("|---|---|---|---|")
        for v in a["scadute"]:
            print(f"| {-v['giorni']} | `{v['target']}` | {v['scadenza']} | #{v['issue']} |")
        print("\nRimedio: `registro.py escalation <target>/<file> rpct` (art. 5 co. 7). "
              "Se non esiste un RPCT utilizzabile, va scritto nel record: è un limite, non una dimenticanza.\n")

    if a["in_scadenza"]:
        print("## Entro 7 giorni\n")
        print("| giorni | richiesta | termine | Issue |")
        print("|---|---|---|---|")
        for v in a["in_scadenza"]:
            print(f"| {v['giorni']} | `{v['target']}` | {v['scadenza']} | #{v['issue']} |")
        print()

    if a["legali"]:
        print("## Termini legali (30 giorni)\n")
        print("| giorni | caso | tipo | data | cosa |")
        print("|---|---|---|---|---|")
        for v in a["legali"]:
            giorni = "scaduto" if v["giorni"] < 0 else v["giorni"]
            print(f"| {giorni} | `{v['caso']}` | {v['tipo']} | {v['data']} | {v.get('nota','')} |")
        print("\nFonti: art. 5 co. 7 D.Lgs. 33/2013 (riesame, 20 gg al RPCT) e art. 116 co. 1 c.p.a. "
              "(ricorso entro 30 giorni dalla decisione o dal silenzio).\n")

    if not (a["scadute"] or a["in_scadenza"] or a["legali"]):
        print("Niente in scadenza nei prossimi 7 giorni.\n")



def cmd_build(_args: argparse.Namespace) -> None:
    REGISTRO.write_text(build_registro())
    print(f"✅ Registro aggiornato: {REGISTRO}")


def _richiedente_locale() -> str:
    if RICHIEDENTE_LOCALE.exists():
        try:
            data = json.loads(RICHIEDENTE_LOCALE.read_text())
            return str(data.get("id", "01"))
        except json.JSONDecodeError:
            pass
    return "01"


# ── Main ───────────────────────────────────────────────────────────────────


def main() -> None:
    parser = argparse.ArgumentParser(description="Log condiviso delle richieste FOIA")
    parser.add_argument(
        "comando",
        choices=[
            "nuova", "risposta", "escalation", "nota", "norma", "verifica",
            "collegamento", "collegamenti", "avvisi",
            "lista", "mio", "scadenze", "build",
        ],
    )
    parser.add_argument("arg", nargs="?", help="target (nuova) o record (risposta/escalation)")
    parser.add_argument("arg2", nargs="?", help="rpct|anac (escalation)")
    parser.add_argument("--issue", type=int, help="numero della Issue GitHub (target)")
    parser.add_argument("--richiedente", help="etichetta anonima (default: da richiedente.json)")
    parser.add_argument("--data", help="data invio AAAA-MM-GG (default: oggi)")
    parser.add_argument("--esito", choices=ESITI, help="esito della risposta")
    parser.add_argument("--protocollo", help="numero di protocollo della risposta")
    parser.add_argument("--tipo", choices=TIPI_RISPOSTA, help="tipo di risposta")
    parser.add_argument(
        "--verificato-il",
        dest="verificato_il",
        metavar="AAAA-MM-GG",
        help="data in cui la correzione è stata verificata sul dato",
    )
    parser.add_argument(
        "--data-risposta",
        dest="data_risposta",
        metavar="AAAA-MM-GG",
        help="data effettiva della risposta (default: oggi)",
    )
    parser.add_argument("--note", default="", help="nota libera")
    parser.add_argument(
        "--giorni",
        type=int,
        default=2,
        help="giorni di tolleranza prima di segnalare una richiesta senza Issue (default 2)",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="aggiunge alla nota esistente invece di sostituirla",
    )
    parser.add_argument(
        "--norma",
        action="append",
        help="id dell'obbligo (obblighi/obblighi.yaml); ripetibile",
    )
    parser.add_argument(
        "--tipo-atto",
        action="append",
        choices=TIPI_ATTO,
        help="strumento dell'atto (accesso, riutilizzo, segnalazione, ...); ripetibile",
    )
    args = parser.parse_args()

    if args.comando == "nuova":
        if not args.arg:
            parser.error("'nuova' richiede un target")
        cmd_nuova(args)
    elif args.comando == "risposta":
        cmd_risposta(args)
    elif args.comando == "escalation":
        cmd_escalation(args)
    elif args.comando == "nota":
        cmd_nota(args)
    elif args.comando == "norma":
        cmd_norma(args)
    elif args.comando == "verifica":
        cmd_verifica(args)
    elif args.comando in ("lista", "mio"):
        if args.comando == "mio" and not args.arg:
            args.arg = _richiedente_locale()
            print(f"(richiedente locale: {args.arg})")
        cmd_lista(args)
    elif args.comando == "collegamento":
        cmd_collegamento(args)
    elif args.comando == "avvisi":
        cmd_avvisi(args)
    elif args.comando == "collegamenti":
        cmd_collegamenti(args)
    elif args.comando == "scadenze":
        cmd_scadenze(args)
    elif args.comando == "build":
        cmd_build(args)


if __name__ == "__main__":
    main()
