# Modello dei dati

Tre entità, una sola fonte di verità.

| Entità | Dove vive | Chi la scrive |
|---|---|---|
| **Target** — dataset + evidenza del difetto | Issue GitHub (`foia-request.yml`) | chiunque |
| **Richiesta** — una PEC inviata | `richieste/<target>/<data>_<richiedente>.json` | `registro.py` |
| **Registro** — tabella pubblica | `REGISTRO.md` | `registro.py` (generato) |

## La richiesta

Un file JSON per ogni PEC inviata. Append-only: non si riscrive il record altrui, si aggiunge il
proprio.

```json
{
  "target": "art_d15",
  "issue": 19,
  "richiedente": "01",
  "data_invio": "2026-11-03",
  "scadenza": "2026-12-03",
  "protocollo": null,
  "data_risposta": null,
  "esito": null,
  "escalation": "none",
  "note": "",
  "norma": ["art7_formato_aperto"],
  "tipo_risposta": null,
  "verificato_il": null
}
```

### Campi

- `target` — slug del dataset richiesto, corrisponde alla cartella.
- `issue` — numero della Issue che descrive il target.
- `richiedente` — etichetta anonima (`01`, `02`, …). L'identità vera resta in `richiedente.json`,
  che non è versionato. **Un numero per persona**: `richiedente.example.json` arriva con `01`, e il
  primo che contribuisce tiene `01`. Chi arriva dopo prende il primo numero libero guardando
  `REGISTRO.md` (oggi è in uso solo `01`). Due persone con lo stesso numero producono record
  indistinguibili; se scrivono sullo stesso target lo stesso giorno si scontrano anche sul nome del
  file, che è `<target>/<data>_<richiedente>.json`.
- `data_invio` / `scadenza` — la scadenza è `data_invio + 30 giorni`, calcolata in automatico per le
  **istanze di accesso**. È **`null`** per gli atti che non hanno un termine di decadenza — per
  esempio le **segnalazioni al RPCT** ex art. 43 del D.Lgs. 33/2013: una scadenza inventata le fa
  comparire in `scadenze` e negli avvisi come se fossero in ritardo. Se il termine non esiste, il
  campo resta vuoto e nel registro si legge `—`.
- `protocollo` — numero assegnato dall'ente alla ricezione.
- `esito` — cosa abbiamo ottenuto, **non come è arrivato**:

  | valore | significato |
  |---|---|
  | `null` | in attesa: nessuna risposta, oppure una risposta che non decide |
  | `ok` | abbiamo ottenuto ciò che abbiamo chiesto, e la risposta ha valore di riscontro |
  | `parziale` | abbiamo ottenuto **parte** di ciò che abbiamo chiesto |
  | `rifiutata` | la richiesta è stata negata con motivazione |
  | `ignorata` | il termine è passato senza alcuna risposta |

  `parziale` non significa «la risposta è arrivata male». Il canale è un fatto distinto (posta
  ordinaria, firma non attendibile, nessun protocollo) e sta nella nota, o in un campo dedicato:
  caricarlo sull'esito lo fa significare due cose e rende i conteggi non riproducibili.
- `escalation` — `none` · `rpct` · `anac`.
- `norma` — id degli obblighi applicati, da `obblighi/obblighi.yaml`.
- `tipo_atto` — **lista** (come `norma`) degli strumenti con cui l'atto è stato presentato:
  `accesso` (accesso civico generalizzato, art. 5 co. 2 D.Lgs. 33/2013) · `riutilizzo` (istanza di
  riutilizzo, art. 5 D.Lgs. 36/2006) · `segnalazione` (al RPCT, art. 43 D.Lgs. 33/2013) ·
  `chiarimento` (chiarimento tecnico su un dataset).
  È una lista, non un valore singolo, perché **cinque atti dichiarano due strumenti nello stesso
  oggetto** («Richiesta di accesso civico generalizzato ex art. 5 D.Lgs. 33/2013 **e** istanza di
  riutilizzo ex art. 5 D.Lgs. 36/2006»): sceglierne uno sarebbe una gerarchia che l'atto non
  contiene.
  Serve a calcolare le statistiche **per popolazione**: al 16/12/2026 la mediana dei tempi è 20
  giorni su tutte le 13 risposte datate e **28** sulle **7** risposte ad atti che includono
  `accesso`. Le popolazioni **si sovrappongono**: i 5 atti che sono insieme `accesso` e
  `riutilizzo` contano in entrambe, quindi i conteggi per tipo non sommano al totale.
  Il campo è **obbligatorio**: un record senza `tipo_atto` non si scrive, perché uscirebbe in
  silenzio dalle statistiche per popolazione (la stessa lezione di `norma`, che è obbligatoria nel
  modello ed è vuota in quattro record).
  Regola di coerenza, verificata da un test: `segnalazione` implica `scadenza: null`; ogni altro
  tipo implica una scadenza presente.
- `tipo_risposta` — `null` · `nessuna` · `interlocutoria` · `negativa_motivata` ·
  `documentazione` · `impegno`. È un asse **ortogonale** all'esito: dice cosa è arrivato, non
  cosa ha risolto.
- `verificato_il` — data in cui la correzione è stata verificata **sul dato**.
- `closure_reason` — perché la richiesta si chiude senza esito, quando l'esito non c'è:
  `fuori_perimetro` (l'ente non è destinatario della norma), `limite_rpct` (non esiste un RPCT
  utilizzabile), `rinuncia` (scelta nostra, motivata nella nota). Una richiesta chiusa così **non
  compare** in `scadenze` né negli avvisi: non è una scadenza, è una conclusione. L'esito resta
  `null` perché non abbiamo ricevuto né un sì né un no.

**Correzione verificata** = `esito: ok` **e** `verificato_il` valorizzato. Un "ok" senza verifica
sul dato non conta.

### Dove sta il testo dell'atto

Le bozze `.eml` stanno in `bozze/`, che **non è versionata**: contengono nome e PEC della persona
fisica che ha firmato. Nei record il percorso compare come «copia locale, non versionata».
Il contenuto pubblico dell'atto è nel commento della Issue collegata; il record ne conserva la
sostanza (cosa è stato chiesto, a chi, quando, con quale risposta). Chi clona il repo non trova le
`.eml`, e non deve trovarle.

## Escalation

La scadenza si calcola da sola. Passati i 30 giorni senza esito:

1. **Riesame al RPCT** (art. 5 co. 7 D.Lgs. 33/2013) — `registro.py escalation <target>/<file> rpct`
2. **Segnalazione ANAC** se il riesame resta senza risposta — `... anac`

## Il registro

`REGISTRO.md` è generato da `registro.py build` e non va editato a mano. La CI verifica che sia
allineato ai record: se una PR modifica `richieste/` senza rigenerarlo, i test falliscono.

## Gli obblighi

`obblighi/` chiude la catena norma → ente → fonte → obbligo. Ogni obbligo è ancorato a `urn`,
`articolo`, `comma` e a un frammento di testo (`testo_ancora`), così la citazione è verificabile
e non editoriale. Dettagli in [`obblighi/README.md`](../obblighi/README.md).
