## Sintesi


## Contesto collegato
Closes #

## Cosa cambia
- [ ] Registro / record (`registro.py`, `richieste/`)
- [ ] Anagrafica enti (`anagrafica/`, `anagrafica.py`)
- [ ] Target / issue template
- [ ] Template FOIA / bozza PEC (`bozza.py`, `docs/`)
- [ ] Docs/skills
- [ ] Test
- [ ] Dipendenze / workflow

## Cosa rimuove
_(Regola del repo: ogni PR o rimuove qualcosa, o dichiara perché non c'era niente da rimuovere.
Esempi: codice morto, file duplicati, riferimenti a percorsi inesistenti, documentazione scaduta.)_

## Verifica
- [ ] `ruff check .`
- [ ] `pytest tests/`
- [ ] `python registro.py build` → `REGISTRO.md` aggiornato, nessun diff inatteso
- [ ] `python registro.py collegamenti` → nessuna richiesta inviata senza Issue
- [ ] `python anagrafica.py`
- [ ] `python obblighi/check_citazioni.py`
- [ ] `python obblighi/validate.py` · `python obblighi/build_mapping.py --check-contract`

## Note per chi revisiona
