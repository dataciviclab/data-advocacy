#!/usr/bin/env python3
"""Anagrafica degli enti: chi è il destinatario, con quale PEC, con quale ufficio.

Nasce da un errore reale (13/12/2026): una PEC è stata indirizzata alla
«Direzione Generale Prezzi» del MIMIT, ufficio che non esiste né sul sito dell'ente né in IPA.
La PEC è partita comunque, perché l'indirizzo era quello giusto dell'ente: nessun controllo
poteva accorgersene. Ora il destinatario si dichiara per **identificativo** e il nome lo fornisce
l'anagrafica, non la memoria di chi scrive.

Uso:
    python anagrafica.py               # valida l'anagrafica (gate CI), esce 1 se rotta
    python anagrafica.py --ente mimit  # scheda di un ente
    python anagrafica.py --lista       # elenco degli enti

Solo standard library: è un file di contratto, non un servizio.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent
REGISTRY = REPO / "anagrafica" / "registry.json"

PEC_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$")


def normalizza(testo: str) -> str:
    """Minuscolo, senza accenti, spazi compattati: serve solo a confrontare i nomi."""
    s = unicodedata.normalize("NFKD", testo or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", " ", s.lower())
    return " ".join(s.split())


def carica(path: Path = REGISTRY) -> dict:
    if not path.exists():
        raise SystemExit(f"❌ anagrafica assente: {path}")
    return json.loads(path.read_text())


def valida(d: dict) -> list[str]:
    """Errori che rendono l'anagrafica inutilizzabile (non opinioni sullo stile)."""
    errori: list[str] = []
    enti = d.get("entities") or {}
    unita = d.get("units") or {}
    if not enti:
        return ["`entities` vuoto"]

    for eid, e in enti.items():
        if not e.get("name"):
            errori.append(f"{eid}: manca `name`")
        pec = e.get("pec")
        if pec and not PEC_RE.match(pec):
            errori.append(f"{eid}: PEC non valida ({pec})")
        if not pec and e.get("status") == "active":
            errori.append(f"{eid}: ente attivo senza PEC")
        for uid in e.get("units") or []:
            if uid not in unita:
                errori.append(f"{eid}: unità `{uid}` dichiarata ma assente in `units`")

    for uid, u in unita.items():
        eid = u.get("entity_id")
        if eid not in enti:
            errori.append(f"unità `{uid}`: `entity_id` {eid!r} non esiste")
        if not u.get("name"):
            errori.append(f"unità `{uid}`: manca `name`")
        pec = u.get("pec")
        if pec and not PEC_RE.match(pec):
            errori.append(f"unità `{uid}`: PEC non valida ({pec})")

    for eid, e in enti.items():
        r = e.get("rpct")
        if not r:
            continue
        if r.get("stato") not in ("trovato", "parziale", "non_trovato"):
            errori.append(f"{eid}: rpct.stato non valido ({r.get('stato')!r})")
        if r.get("pec") and not PEC_RE.match(r["pec"]):
            errori.append(f"{eid}: rpct.pec non valida ({r['pec']})")
        if r.get("stato") == "trovato" and not r.get("pec"):
            errori.append(f"{eid}: rpct segnato come trovato ma senza PEC")
        if r.get("stato") in ("trovato", "parziale") and not r.get("fonte"):
            errori.append(f"{eid}: rpct senza fonte")

    for case_id, info in (d.get("case_to_entity") or {}).items():
        eid = info.get("entity_id") if isinstance(info, dict) else info
        uid = info.get("unit_id") if isinstance(info, dict) else None
        if eid not in enti:
            errori.append(f"case_to_entity[{case_id}]: ente {eid!r} non esiste")
        if uid and uid not in unita:
            errori.append(f"case_to_entity[{case_id}]: unità {uid!r} non esiste")

    visti: dict[str, str] = {}
    for eid, e in enti.items():
        for pec in [e.get("pec")] + [unita[u].get("pec") for u in (e.get("units") or []) if u in unita]:
            if not pec:
                continue
            if pec in visti and visti[pec] != eid:
                errori.append(f"PEC {pec} usata da {visti[pec]} e da {eid}")
            visti[pec] = eid
    return errori


def indirizzi(d: dict, ente_id: str) -> dict[str, str]:
    """PEC note dell'ente: {indirizzo: 'ente' oppure unit_id}."""
    e = (d.get("entities") or {}).get(ente_id)
    if not e:
        raise SystemExit(f"❌ ente sconosciuto: {ente_id}")
    out: dict[str, str] = {}
    if e.get("pec"):
        out[e["pec"].lower()] = "ente"
    unita = d.get("units") or {}
    for uid in e.get("units") or []:
        pec = (unita.get(uid) or {}).get("pec")
        if pec:
            out[pec.lower()] = uid
    rpct = (e.get("rpct") or {}).get("pec")
    if rpct:
        out[rpct.lower()] = "rpct"
    return out


def descrivi(d: dict, ente_id: str) -> tuple[str, str, str]:
    """(nome ufficiale, PEC, identificativo) del destinatario dichiarato.

    `ente_id` è `mimit` oppure `mimit/dgcm_div6`.
    """
    ente, _, unit_id = ente_id.partition("/")
    e = (d.get("entities") or {}).get(ente)
    if not e:
        raise SystemExit(f"❌ ente sconosciuto: {ente}")
    if not unit_id:
        return e["name"], e.get("pec") or "", ente
    u = (d.get("units") or {}).get(unit_id)
    if not u:
        raise SystemExit(f"❌ unità sconosciuta: {unit_id} (ente {ente})")
    return u["name"], u.get("pec") or e.get("pec") or "", unit_id


def nomi_noti(d: dict, ente_id: str) -> list[str]:
    """Nomi ufficiali (ente + unità) con cui confrontare la denominazione scritta nell'atto."""
    ente, _, _ = ente_id.partition("/")
    e = (d.get("entities") or {}).get(ente) or {}
    nomi = [e.get("name") or ""] + list(e.get("aliases") or [])
    unita = d.get("units") or {}
    for uid in e.get("units") or []:
        u = unita.get(uid) or {}
        nomi.append(u.get("name") or "")
        nomi.extend(u.get("alias") or [])
    return [n for n in nomi if n]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ente", help="scheda di un ente, es. mimit o mimit/dgcm_div6")
    ap.add_argument("--lista", action="store_true", help="elenco degli enti")
    args = ap.parse_args()

    d = carica()

    if args.ente:
        nome, pec, ident = descrivi(d, args.ente)
        e = d["entities"][args.ente.partition("/")[0]]
        print(f"{nome}\n  identificativo: {ident}\n  PEC: {pec or '—'}")
        print(f"  IPA: {e.get('ipa_code') or '—'} ({e.get('ipa_confidence') or '?'})")
        for uid in e.get("units") or []:
            u = (d.get("units") or {}).get(uid) or {}
            print(f"  unità {uid}: {u.get('name')} — {u.get('pec') or 'senza PEC'}")
        r = e.get("rpct")
        if r:
            print(f"  RPCT [{r.get('stato')}]: {r.get('nome') or '—'} · {r.get('pec') or 'nessuna PEC'}")
            if r.get("nota"):
                print(f"    {r['nota']}")
        return 0

    if args.lista:
        for eid, e in sorted((d.get("entities") or {}).items()):
            print(f"{eid:22} {e.get('ipa_code') or '—':12} {e.get('name')}")
        return 0

    errori = valida(d)
    if errori:
        print(f"❌ anagrafica enti: {len(errori)} errori", file=sys.stderr)
        for x in errori:
            print(f"  ✗ {x}", file=sys.stderr)
        return 1
    print(f"✅ anagrafica enti valida: {len(d.get('entities') or {})} enti, "
          f"{len(d.get('units') or {})} unità, {len(d.get('case_to_entity') or {})} casi mappati")
    return 0


if __name__ == "__main__":
    sys.exit(main())
