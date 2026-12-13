#!/usr/bin/env python3
"""bozza.py — genera bozze .eml pronte da aprire/inviare nel client PEC.

Legge una nota-richiesta in markdown e produce un .eml per ogni blocco PEC.
Una nota può contenere più richieste (una per blocco, con id).

Metadati (uno per richiesta; l'id è opzionale):

    <!-- PEC m1
    TO=m_inf@pec.mit.gov.it
    SUBJECT=Richiesta di accesso civico generalizzato ...
    ATTACH=2026-11-05_allegato_GTFS_NAP.md
    FILE=mit_gtfs_nap
    -->

    ... testo della nota ...

    <!-- PEC:BODY m1 -->
    Al Ministero ...
    <!-- /PEC:BODY m1 -->

I percorsi in ATTACH sono relativi alla cartella della nota.
`FILE` (opzionale) fissa il nome del .eml; altrimenti si usa `<nota>__<id>.eml`.

Uso:
    python bozza.py <nota.md>              # tutte le richieste della nota
    python bozza.py <nota.md> --id m1      # una sola
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import re
import sys
from datetime import date, datetime
from email.message import EmailMessage
from pathlib import Path

try:  # fuso italiano nell'header Date, anche se il processo gira in UTC
    from zoneinfo import ZoneInfo

    _TZ = ZoneInfo("Europe/Rome")
except Exception:  # pragma: no cover - ambient senza tzdata
    _TZ = None

REPO = Path(__file__).resolve().parent
RICHIEDENTE = REPO / "richiedente.json"
BOZZE = REPO / "bozze"

# Placeholder nelle note -> campo di richiedente.json (o valore automatico)
_FILL = {
    "NOME COGNOME": "nome",
    "nome": "nome",
    "PEC_EMAIL": "pec",
    "RUOLO": "firma",
    "ruolo": "firma",
    "DATA": "_today",
    "data": "_today",
}

_META_RE = re.compile(r"<!--\s*PEC(\s+[A-Za-z0-9_-]+)?\s*\n(.*?)-->", re.S)
_BODY_RE = re.compile(
    r"<!--\s*PEC:BODY(\s+[A-Za-z0-9_-]+)?\s*-->(.*?)<!--\s*/PEC:BODY(\s+[A-Za-z0-9_-]+)?\s*-->",
    re.S,
)


def _richiedente() -> dict:
    if RICHIEDENTE.exists():
        return json.loads(RICHIEDENTE.read_text())
    return {}


def _fill(body: str, ric: dict) -> tuple[str, list[str]]:
    """Sostituisce i placeholder [CAMPO] coi valori di richiedente.json.

    Ritorna (testo, placeholder_non_risolti).
    """
    missing: list[str] = []

    def repl(m: re.Match) -> str:
        field = _FILL.get(m.group(1).strip())
        if field is None:
            missing.append(m.group(0))
            return m.group(0)
        if field == "_today":
            return date.today().strftime("%d/%m/%Y")
        val = str(ric.get(field, "") or "").strip()
        if not val:
            missing.append(m.group(0))
            return m.group(0)
        return val

    return re.sub(r"\[([^\]]+)\]", repl, body), missing


def _blocks(nota: str) -> dict[str, dict]:
    """Estrae i blocchi PEC: id -> {TO, SUBJECT, ATTACH[], FILE, body}."""
    out: dict[str, dict] = {}
    for m in _META_RE.finditer(nota):
        bid = (m.group(1) or "").strip() or "default"
        meta: dict = {"ATTACH": []}
        for line in m.group(2).splitlines():
            line = line.strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip().upper(), v.strip()
            if k == "ATTACH":
                meta["ATTACH"].append(v)
            else:
                meta[k] = v
        out.setdefault(bid, {}).update(meta)
    for m in _BODY_RE.finditer(nota):
        bid = (m.group(1) or "").strip() or "default"
        out.setdefault(bid, {})["body"] = m.group(2).strip()
    return out


def _plain(md: str) -> str:
    out = []
    for line in md.splitlines():
        s = line.rstrip()
        if s.startswith("#"):
            s = s.lstrip("# ").upper()
        out.append(s.replace("**", ""))
    return "\n".join(out).strip() + "\n"


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# "1. ", "a) ", "A. " a inizio riga = nuovo elemento, non continuazione
_ITEM_RE = re.compile(r"^(?:\d+\.|[a-z]\)|[A-Z]\.)\s")


def _html(md: str) -> str:
    """Markdown minimale -> HTML a granularita' di paragrafo.

    Le righe andate a capo nello stesso paragrafo vengono unite: senza questo,
    ogni riga diventa un <p> e la lettera appare come una colonna di righe staccate.
    """
    parts = ["<html><body>"]
    buf: list[str] = []

    def flush() -> None:
        if not buf:
            return
        text = " ".join(x.strip() for x in buf).strip()
        buf.clear()
        if not text:
            return
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", _esc(text))
        parts.append(f"<p>{text}</p>")

    for line in md.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if stripped.startswith("#"):
            flush()
            parts.append(f"<h3>{_esc(stripped.lstrip('#').strip())}</h3>")
            continue
        # voce di elenco: blocco a se'
        if stripped.startswith(("- ", "* ", "\u2022 ")):
            flush()
            buf.append(stripped[2:])
            flush()
            continue
        # nuovo item numerato o letterale a colonna 0 -> paragrafo nuovo;
        # altrimenti e' la continuazione del paragrafo corrente
        if _ITEM_RE.match(stripped) and not line[:1].isspace():
            flush()
        buf.append(stripped)
    flush()
    parts.append("</body></html>")
    return "\n".join(parts)


def _verifica_citazioni(body: str, bid: str) -> None:
    """Blocca la generazione se il testo cita articoli o commi che non esistono.

    Nasce da un errore reale: una bozza citava «art. 7, comma 3» del D.Lgs. 33/2013,
    comma inesistente. Il controllo in CI lo intercetta dopo, ma qui lo ferma prima
    che diventi un atto.
    """
    try:
        import importlib.util
        import sys

        spec = importlib.util.spec_from_file_location(
            "check_citazioni", REPO / "obblighi" / "check_citazioni.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        riferimenti = mod.carica_riferimenti()
        if not riferimenti:
            print("❌ tabella `obblighi/riferimenti.yaml` assente o vuota: "
                  "l'atto non viene generato senza il controllo citazioni.", file=sys.stderr)
            raise SystemExit(1)
        errori, ignote, _ok = mod.verifica_testo(riferimenti, body, f"blocco {bid}")
    except Exception as e:  # pragma: no cover - dipende dall'ambiente
        print(f"❌ controllo citazioni non eseguito ({e}): l'atto non viene generato.", file=sys.stderr)
        raise SystemExit(1) from e
    if ignote:
        print("⚠️  citazioni non verificate in questo atto:", file=sys.stderr)
        for x in ignote:
            print(f"   ? {x}", file=sys.stderr)
    if errori:
        print("❌ citazioni normative inesistenti o non coperte dal testo:", file=sys.stderr)
        for x in errori:
            print(f"   ✗ {x}", file=sys.stderr)
        raise SystemExit(1)


def _verifica_destinatario(meta: dict, body: str, bid: str, anagrafica: dict | None = None) -> None:
    """Se il blocco dichiara `ENTE=`, il destinatario deve esistere ed essere raggiungibile lì.

    Nasce da un errore reale (13/12/2026): una PEC al MIMIT nominava la «Direzione Generale
    Prezzi», che non esiste. L'indirizzo era corretto, quindi nessun controllo se ne accorgeva.
    Ora il nome viene dall'anagrafica, e la denominazione scritta nell'atto deve corrispondere.
    """
    ente = (meta.get("ENTE") or "").strip()
    if not ente:
        return

    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location("anagrafica", REPO / "anagrafica.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if anagrafica is None:
        anagrafica = mod.carica()

    nome, pec_ufficio, ident = mod.descrivi(anagrafica, ente)
    to = (meta.get("TO") or "").strip().lower()
    noti = mod.indirizzi(anagrafica, ente.partition("/")[0])
    if to not in noti:
        print(f"❌ blocco {bid}: {to} non è un indirizzo dell'ente `{ente}`. "
              f"Noti: {', '.join(sorted(noti))}", file=sys.stderr)
        raise SystemExit(1)

    print(f"   ente: {nome} · ufficio {ident} · PEC {pec_ufficio or to}")

    # Un riesame va al RPCT, non alla PEC generale: se l'indirizzo del RPCT è noto,
    # mandarlo altrove è un modo sicuro per farsi rispondere «non competenza».
    if (meta.get("RUOLO") or "").strip().lower() == "rpct":
        ente_id = ente.partition("/")[0]
        r = ((anagrafica.get("entities") or {}).get(ente_id) or {}).get("rpct") or {}
        stato, pec_rpct = r.get("stato"), (r.get("pec") or "").lower()
        if stato == "trovato":
            if to != pec_rpct:
                print(f"❌ blocco {bid}: un riesame va alla PEC del RPCT, non a {to}.\n"
                      f"   RPCT: {pec_rpct} — fonte: {r.get('fonte')}", file=sys.stderr)
                raise SystemExit(1)
            print("   ruolo: riesame → PEC del RPCT (verificata in anagrafica)")
        else:
            print(f"⚠️  blocco {bid}: RPCT non individuato per `{ente_id}` ({stato or 'assente'}). "
                  f"La PEC va all'indirizzo generale: l'ente deve instradarla.", file=sys.stderr)

    # il corpo è mandato a capo a 100 colonne: una denominazione può spezzarsi su due righe
    for riga in [" ".join(body.splitlines())]:
        for m in re.finditer(r"(Direzione Generale|Dipartimento|Divisione)[^\n]{0,90}", riga):
            scritto = mod.normalizza(m.group(0))
            noti = [mod.normalizza(n) for n in mod.nomi_noti(anagrafica, ente)]
            noti = [n for n in noti if n]
            if len(scritto) < 20:
                print(f"⚠️  blocco {bid}: denominazione troppo generica per essere verificata → «{m.group(0)[:80]}»",
                      file=sys.stderr)
            elif not any(scritto in n or n in scritto for n in noti):
                print(f"⚠️  blocco {bid}: denominazione non in anagrafica → «{m.group(0)[:80]}»",
                      file=sys.stderr)


def build(nota_path: Path, only: str | None = None) -> list[Path]:
    blocks = _blocks(nota_path.read_text())
    ric = _richiedente()
    nome = ric.get("nome") or "NOME COGNOME"
    pec = ric.get("pec") or "PEC"
    made: list[Path] = []
    missing: list[str] = []

    for bid, meta in blocks.items():
        if only and bid != only:
            continue
        to, subject, body = meta.get("TO"), meta.get("SUBJECT"), meta.get("body")
        if not (to and subject and body):
            raise ValueError(f"Blocco '{bid}' incompleto (TO/SUBJECT/BODY)")

        body, miss = _fill(body, ric)
        missing += miss

        _verifica_destinatario(meta, body, bid)
        _verifica_citazioni(body, bid)

        msg = EmailMessage()
        msg["From"] = f"{nome} <{pec}>"
        msg["To"] = to
        if meta.get("CC"):
            msg["Cc"] = meta["CC"]
        msg["Subject"] = subject
        msg["Date"] = datetime.now(_TZ).strftime("%a, %d %b %Y %H:%M:%S %z")
        msg.set_content(_plain(body))
        msg.add_alternative(_html(body), subtype="html")

        for rel in meta["ATTACH"]:
            p = Path(rel)
            if not p.is_absolute():
                p = nota_path.parent / rel
            if not p.exists():
                raise FileNotFoundError(f"Allegato non trovato: {p}")
            ctype = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
            maintype, _, subtype = ctype.partition("/")
            msg.add_attachment(
                p.read_bytes(), maintype=maintype, subtype=subtype, filename=p.name
            )

        name = meta.get("FILE") or (
            nota_path.stem if bid == "default" else f"{nota_path.stem}__{bid}"
        )
        out = BOZZE / f"{name}.eml"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(msg.as_bytes())
        made.append(out)

    if not made:
        raise ValueError("Nessun blocco PEC trovato nella nota")
    if missing:
        print(
            "⚠️  Placeholder non compilati (mancano in richiedente.json): "
            + ", ".join(sorted(set(missing))),
            file=sys.stderr,
        )
    return made


def main() -> None:
    ap = argparse.ArgumentParser(description="Genera bozze .eml da una nota-richiesta")
    ap.add_argument("nota", help="file markdown della richiesta (con blocchi PEC)")
    ap.add_argument("--id", help="genera solo il blocco con questo id")
    args = ap.parse_args()

    for out in build(Path(args.nota), args.id):
        print(f"✅ Bozza: {out}")


if __name__ == "__main__":
    main()
