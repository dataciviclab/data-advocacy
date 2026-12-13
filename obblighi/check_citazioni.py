#!/usr/bin/env python3
"""Verifica che ogni citazione normativa del repo esista davvero.

Nasce da un errore reale: tre PEC hanno citato «art. 7, comma 3» del D.Lgs. 33/2013,
comma che non esiste (l'art. 7 ha un solo comma). Il controllo lo aveva segnalato
una nota a mano, ma nulla impediva di ripetere l'errore: ed è stato ripetuto.

Come funziona
-------------
1. `riferimenti.yaml` contiene, per ogni norma citata, l'elenco dei commi esistenti
   di ogni articolo, verificato su legal-graph. Nessuna rete: il file è il contratto.
2. Il check scansiona i testi e verifica che ogni «art. N, co. M» abbia un articolo
   presente e un comma esistente.
3. Le citazioni tra virgolette caporali («…») sono citazioni *di* una forma sbagliata:
   vengono ignorate, altrimenti le note che spiegano l'errore risultano errori.

Uso:
    python obblighi/check_citazioni.py            # check (CI)
    python obblighi/check_citazioni.py --refresh  # rigenera riferimenti.yaml (serve legal-graph)
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
RIFERIMENTI = Path(__file__).resolve().parent / "riferimenti.yaml"

# sigla usata nei testi -> (urn legal-graph, regex che riconosce la norma)
NORME: dict[str, tuple[str, str]] = {
    "33/2013": (
        "urn:nir:stato:decreto.legislativo:2013-03-14;33",
        r"D\.\s?Lgs\.?\s*33\s*/\s*2013",
    ),
    "36/2006": (
        "urn:nir:stato:decreto.legislativo:2006-01-24;36",
        r"D\.\s?Lgs\.?\s*36\s*/\s*2006",
    ),
    "82/2005": (
        "urn:nir:stato:decreto.legislativo:2005-03-07;82",
        r"D\.\s?Lgs\.?\s*82\s*/\s*2005|\bCAD\b",
    ),
    "104/2010": (
        "urn:nir:stato:decreto.legislativo:2010-07-02;104",
        r"D\.\s?Lgs\.?\s*104\s*/\s*2010|\bc\.p\.a\.?|codice del processo amministrativo",
    ),
    "175/2016": (
        "urn:nir:stato:decreto.legislativo:2016-08-19;175",
        r"D\.\s?Lgs\.?\s*175\s*/\s*2016|testo unico in materia di societ",
    ),
}

# norme che citiamo ma non verifichiamo comma per comma, con il motivo dichiarato.
# Non sono errori: la citazione passa, ma il check la nomina invece di ignorarla.
FUORI_PERIMETRO: dict[str, str] = {
    "97/2016": "D.Lgs. di riforma del 33/2013: le modifiche sono già nel testo coordinato",
    "50/2016": "codice dei contratti, citato di passaggio",
    "200/2021": "disciplina nazionale dei pagamenti PAC",
    "2021/2116": "regolamento UE: legal-graph copre la normativa italiana",
    "2023/2854": "Data Act, regolamento UE",
    "2023/138": "regolamento UE sugli high-value datasets",
    "2019/1024": "direttiva open data (open data directive)",
    "47/2014": "decreto-legge sul piano casa",
}

ART = re.compile(
    r"art(?:icolo)?\.?\s*(\d+(?:-bis)?)(?:\s*(?:,\s*)?(?:co\.?|comma)\s*(\d+))?",
    re.I,
)
# riconosce una citazione normativa generica: serve a non lasciare invisibile
# una norma che non è in NORME (prima passava senza essere né verificata né segnalata).
NORMA_GENERICA = re.compile(
    r"(?:D\.\s?Lgs\.?|D\.\s?L\.|decreto legislativo|decreto-legge"
    r"|Reg\.\s?UE|Regolamento UE|direttiva UE|legge)\s*(\d+)\s*/\s*(\d{4})",
    re.I,
)
QUOTATA = re.compile(r"«[^»]*»")

ESTENSIONI = {".json", ".md", ".yaml", ".yml", ".py", ".txt"}
ESCLUSI = {"bozze", "data", "_local", "tests", "__pycache__", ".git", ".venv", "out"}
# un decreto deve seguire la citazione entro questa finestra (forma "art. N … D.Lgs. X/Y")
FINESTRA = 130


def _righe_da_scansionare(path: Path) -> list[str]:
    """Righe del file con le citazioni tra caporali rimosse (sono citazioni di errori altrui)."""
    testo = path.read_text(errors="replace")
    testo = QUOTATA.sub(lambda m: " " * len(m.group(0)), testo)
    return testo.splitlines()


def _file_da_verificare() -> list[Path]:
    out = []
    for p in sorted(REPO.rglob("*")):
        if not p.is_file() or p.suffix not in ESTENSIONI:
            continue
        if any(parte in ESCLUSI for parte in p.parts):
            continue
        out.append(p)
    return out


def carica_riferimenti(path: Path = RIFERIMENTI) -> dict:
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def _comma_esiste(rif: dict, norma: str, articolo: str, comma: str | None) -> bool | None:
    """True/False se verificabile, None se la norma o l'articolo non sono in tabella."""
    articoli = ((rif.get("norme") or {}).get(norma) or {}).get("articoli") or {}
    if articolo not in articoli:
        return None
    commi = articoli[articolo].get("commi")
    if commi is None:  # articolo noto ma non verificabile (es. testo non disponibile)
        return None
    if not comma:
        return True
    return int(comma) in commi


def _norma_nella_coda(coda: str) -> str | None:
    """Identificativo della norma citata dopo l'articolo, o None se non se ne cita una.

    Prima cerca le norme verificate (`NORME`), poi qualsiasi forma riconoscibile: così una
    norma non coperta diventa un errore esplicito invece di passare invisibile.
    """
    for norma, (_urn, pat) in NORME.items():
        if re.search(pat, coda, re.I):
            return norma
    m = NORMA_GENERICA.search(coda)
    if m:
        return f"{m.group(1)}/{m.group(2)}"
    return None


def verifica_testo(rif: dict, testo: str, etichetta: str = "testo") -> tuple[list[str], list[str], int]:
    """Come `verifica`, ma su una stringa: serve a controllare un atto prima di generarlo."""
    errori, ignote, ok = [], [], 0
    testo = QUOTATA.sub(lambda m: " " * len(m.group(0)), testo)
    for riga in testo.splitlines():
        for m in ART.finditer(riga):
            art, comma = m.group(1), m.group(2)
            coda = riga[m.end(): m.end() + FINESTRA]
            norma = _norma_nella_coda(coda)
            if norma is None:
                continue
            etichetta_riga = f"{etichetta}: art. {art}"
            if comma:
                etichetta_riga += f", co. {comma}"
            if norma in FUORI_PERIMETRO:
                ignote.append(f"{etichetta_riga}, {norma} — fuori perimetro: {FUORI_PERIMETRO[norma]}")
                continue
            if norma not in NORME:
                errori.append(
                    f"{etichetta_riga}, norma {norma}   ← norma non coperta dal check: "
                    f"aggiungila a NORME, oppure dichiarala in FUORI_PERIMETRO   | {riga.strip()[:90]}"
                )
                continue
            etichetta_riga += f", D.Lgs. {norma}"
            articoli = ((rif.get("norme") or {}).get(norma) or {}).get("articoli") or {}
            if art not in articoli:
                errori.append(
                    f"{etichetta_riga}   ← articolo non presente in riferimenti.yaml: "
                    f"esegui `python obblighi/check_citazioni.py --refresh`   | {riga.strip()[:90]}"
                )
                continue
            esito = _comma_esiste(rif, norma, art, comma)
            if esito is None:
                ignote.append(etichetta_riga)
            elif esito:
                ok += 1
            else:
                errori.append(f"{etichetta_riga}   ← {riga.strip()[:110]}")
    return errori, ignote, ok


def verifica(rif: dict, percorso: Path) -> tuple[list[str], list[str], int]:
    try:
        nome_file = percorso.relative_to(REPO)
    except ValueError:
        nome_file = percorso
    return verifica_testo(rif, percorso.read_text(errors="replace"), str(nome_file))


def _refresh(rif: dict) -> dict:
    """Rigenera la tabella interrogando legal-graph (serve il pacchetto installato)."""
    try:
        from legal_graph.mcp.reports import _impl_legal_text
    except ImportError as e:  # pragma: no cover - dipende dall'ambiente
        raise SystemExit(f"legal_graph non disponibile: {e}") from e

    # articoli da verificare: quelli già in tabella + quelli citati nei testi
    # + quelli degli obblighi canonici (che citano per campi, non in prosa)
    preesistenti = rif.get("norme") or {}
    richiesti: dict[str, set[str]] = {
        n: set((preesistenti.get(n) or {}).get("articoli") or {}) for n in NORME
    }
    urn2norma = {urn: norma for norma, (urn, _pat) in NORME.items()}
    obblighi_path = Path(__file__).resolve().parent / "obblighi.yaml"
    if obblighi_path.exists():
        for obbligo in yaml.safe_load(obblighi_path.read_text()) or []:
            norma = urn2norma.get(obbligo.get("urn"))
            if norma and obbligo.get("articolo") is not None:
                richiesti[norma].add(str(obbligo["articolo"]))
    for p in _file_da_verificare():
        for riga in _righe_da_scansionare(p):
            for m in ART.finditer(riga):
                coda = riga[m.end(): m.end() + FINESTRA]
                for norma, (_urn, pat) in NORME.items():
                    if re.search(pat, coda, re.I):
                        richiesti[norma].add(m.group(1))
                        break

    norme = {}
    for norma, (urn, _pat) in NORME.items():
        articoli = {}
        for art in sorted(richiesti[norma], key=lambda a: int(a.split("-")[0])):
            try:
                res = _impl_legal_text(urn, articolo=art)
                testo = res.get("text", "") if isinstance(res, dict) else ""
            except Exception:
                testo = ""
            commi = [int(x) for x in re.findall(r"(?m)^\s*(\d+)\.\s*$", testo)]
            articoli[art] = {"commi": sorted(set(commi)) or None}
        norme[norma] = {"urn": urn, "articoli": articoli}
    return {"verificato_il": None, "fonte": "legal-graph", "norme": norme}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true", help="rigenera riferimenti.yaml da legal-graph")
    args = ap.parse_args()

    rif = carica_riferimenti()
    if args.refresh:
        from datetime import date

        nuovo = _refresh(rif)
        nuovo["verificato_il"] = date.today().isoformat()
        RIFERIMENTI.write_text(
            "# Struttura dei commi degli articoli citati nei testi del repo.\n"
            "# Generato da `python obblighi/check_citazioni.py --refresh` (legal-graph).\n"
            "# `commi: null` = articolo noto ma testo non verificabile: il check segnala, non fallisce.\n"
            + yaml.safe_dump(nuovo, allow_unicode=True, sort_keys=False)
        )
        print(f"✅ {RIFERIMENTI.relative_to(REPO)} rigenerato ({nuovo['verificato_il']})")
        rif = nuovo

    errori, ignote, ok = [], [], 0
    for p in _file_da_verificare():
        e, i, k = verifica(rif, p)
        errori += e
        ignote += i
        ok += k

    print(f"citazioni verificate: {ok}")
    if ignote:
        print(f"non verificate ({len(set(ignote))}):")
        for x in sorted(set(ignote))[:8]:
            print(f"  ? {x}")
    if errori:
        print(f"\n❌ CITAZIONI INESISTENTI: {len(errori)}", file=sys.stderr)
        for x in errori:
            print(f"  ✗ {x}", file=sys.stderr)
        print("\nCorreggi la citazione; se la norma è nuova, aggiungila a NORME e rigenera "
              "la tabella con --refresh. Se non è verificabile, dichiarala in FUORI_PERIMETRO.",
              file=sys.stderr)
        return 1
    print("✅ nessuna citazione inesistente")
    return 0


if __name__ == "__main__":
    sys.exit(main())
