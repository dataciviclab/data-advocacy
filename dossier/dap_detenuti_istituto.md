# DAP — detenuti e capienze per istituto

**Caso**: dap_detenuti_istituto · **Issue**: #37 · **Record**: `richieste/dap_detenuti_istituto/2026-11-12_01.json`

## Cosa abbiamo chiesto

Il **12 novembre 2026** abbiamo chiesto, con istanza di riutilizzo (prot. 47137 del 1° dicembre
2026), i dati su **detenuti presenti e capienze per istituto**, ultimi dodici mesi, in **CSV**:
regione, istituto, tipo, capienza regolamentare, detenuti presenti, donne, stranieri.

## Cosa è arrivato

Il **2 dicembre** il DAP ha consegnato un file `presenti_istituto.xlsx` (prot.
`m_dg.GDAP.02/12/2026.0556968.E`): 13 fogli mensili da novembre 2025 a novembre 2026, 188-189
istituti per mese (192 distinti), 20 regioni.

**Un difetto nel file.** Il foglio di **gennaio 2026 conteneva i dati di giugno**. Ce ne siamo
accorti controllando righe e totali; lo abbiamo segnalato il 4 dicembre. L'**11 dicembre** il DAP
ha inviato un file rifatto (`presenti_istituto_new.xlsx`, prot. `m_dg.GDAP.11/12/2026.0570652.E`)
e scritto:

> «i dati erroneamente elaborati erano quelli di gennaio 2026. Abbiamo ricontrollato anche i dati
> relativi agli altri mesi, che corrispondono a quanto rilevabile dal Sistema Informativo»

Verificato sul file nuovo: gennaio è ora distinto da giugno, la somma delle righe-istituto coincide
con la riga Totale in tutti i 13 mesi, la serie è coerente (dicembre 2025: 63.499; gennaio 2026:
63.734; febbraio 2026: 63.801). Novembre 2026: **66.063 detenuti su 51.289 posti** (128,8%),
3.007 donne, 20.881 stranieri.

## Cosa resta

- Il formato è **XLSX, non CSV**.
- Il DAP ha dichiarato che «i dati in oggetto sono **disponibili solo in formato html** sul sito
  istituzionale»: il file corretto è stato trasmesso a noi, **non è pubblicato**. Il canale
  pubblico resta una tabella HTML.

## Cosa non sosteniamo

- **Non sosteniamo che l'errore fosse nel foglio di giugno**: la nostra prima lettura diceva il
  contrario — che giugno contenesse gennaio — ed era **invertita**. Lo avevamo corretto il 4
  dicembre, prima che il DAP rispondesse.
- **Non sosteniamo che il dato sia stato negato**: il DAP l'ha trasmesso e poi l'ha corretto.
- **Non sosteniamo che i dati siano pubblicati in formato aperto**: sono in HTML sul sito, secondo
  quanto dichiara il DAP stesso.

## Replica dell'ente

_Stato: verifica fattuale richiesta il ______ (7 giorni lavorativi). Nessuna replica ricevuta._

## Fonti

- Record: `richieste/dap_detenuti_istituto/2026-11-12_01.json`
- Issue: https://github.com/dataciviclab/data-advocacy/issues/37
