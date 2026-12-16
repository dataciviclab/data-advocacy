# Dossier

Una pagina per caso: **cosa abbiamo chiesto, cosa è arrivato, cosa resta, cosa non sosteniamo**.
Sono la parte pubblica del lavoro — il registro (`REGISTRO.md`) misura i casi, il dossier li
racconta.

## Regole

- **Breve**: ~400 parole. Quattro sezioni, niente tabelle di numeri aggregati: quelli stanno nel
  registro, che è uno solo.
- **Derivato, non fonte**: i protocolli e gli esiti vengono dal record in `richieste/`. Se il record
  cambia, il dossier si aggiorna nella stessa PR.
- **Niente dati personali né testi degli atti**: si citano data, protocollo e issue. Le copie
  firmate restano locali.
- **Niente message-id, percorsi interni o riferimenti riservati** (sono controllati in
  `bozze/NOTICE` prima dell'invio).
- **Replica**: se un ente risponde alla richiesta di verifica fattuale, la replica si incolla nella
  sezione «Replica dell'ente» con la data, e il dossier si aggiorna. La sezione esiste sempre,
  anche vuota, con la riga di stato.
- **Cosa non sosteniamo** non è una formalità: è dove finiscono le nostre letture errate e i limiti
  della richiesta. Un dossier senza quella sezione non è pronto.

## Indice

| Dossier | Esito | Issue |
|---|---|---|
| [DGStat — modalità di definizione penale](dgstat_modalita_definizione.md) | `ok` | #45 |
| [OpenCivitas — RDF servizi_totali 2022](opencivitas_rdf2022_tot.md) | `ok` | #27 |
| [DAP — detenuti e capienze per istituto](dap_detenuti_istituto.md) | `parziale` | #37 |

## Template

```markdown
# <Titolo>

**Caso**: <target> · **Issue**: #N · **Record**: `richieste/<target>/<file>`

## Cosa abbiamo chiesto
## Cosa è arrivato
## Cosa resta
## Cosa non sosteniamo

## Replica dell'ente
_Stato: nessuna replica ricevuta._ (oppure: ricevuta il … — testo qui)

## Fonti
```

## Come si genera una notifica di verifica

Le notifiche agli enti (`bozze/*_NOTICE.eml`) chiedono una verifica fattuale prima della
pubblicazione, con 7 giorni lavorativi per replicare. Vanno generate **il giorno dell'invio**:
la data sta nella firma. Il riferimento pubblico da citare è il dossier.
