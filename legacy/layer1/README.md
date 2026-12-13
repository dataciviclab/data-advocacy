# Layer 1 — campagna 2026 (chiusa)

Qui vive la **prima campagna**: le richieste ai cataloghi nazionali, con la selezione dei dataset
e le bozze generate una per una. È finita: i target scelti sono confluiti nella campagna Layer 2
(`richieste/`, `registro.py`), che lavora un dataset per istanza invece di chiedere un catalogo.

Codice conservato per memoria e per rileggere le scelte, **non è il lavoro corrente** e non è in CI.

| File | Cos'era |
|---|---|
| `foia.py` | generatore delle bozze Layer 1 (catalogo), con invio SMTP opzionale |
| `data/` | output della campagna: tracker storico, esempi IPZS, selezioni |
| `enti/enti.json` | anagrafica Layer 1 — **superata** da `anagrafica/registry.json` |
| `schemas/`, `template-catalogo.txt` | schema e template della richiesta di catalogo |
| `.env.example` | credenziali SMTP/IMAP usate solo da `foia.py` |
| `TARGETS-2026-11-10.md` | snapshot dei target pronti, fermo al 10/11/2026 |

## Se ti serve

```bash
python legacy/layer1/foia.py --report     # funziona, legge i file di questa cartella
```

`richiedente.json` e `bozze/` restano in root: la corrispondenza è personale e non si duplica.

## Perché è qui e non cancellato

Le scelte della campagna precedente spiegano quelle della corrente — per esempio perché non
chiediamo più un catalogo intero. Cancellarle avrebbe reso il repo più pulito e la memoria più
povera. Se un giorno non serviranno più a nessuno, si cancellano: `git log` le conserva.
