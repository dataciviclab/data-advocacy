# OpenCivitas — il file RDF dei servizi totali 2022 non si apriva

**Caso**: opencivitas_rdf2022_tot · **Issue**: #27 · **Record**: `richieste/opencivitas_rdf2022_tot/2026-11-06_01.json`

## Cosa abbiamo chiesto

Il **6 novembre 2026** abbiamo chiesto, con accesso civico generalizzato, il **file RDF della
finanza comunale dei servizi totali per il 2022** (`2022_FC80TOT_2.rdf`) pubblicato nella sezione
Open Data del MEF/RGS: il file presente non si apriva — errore di sintassi XML alla riga 6790,
colonna 2 — e chiedevamo una versione valida ed elaborabile.

## Cosa è arrivato

Il **4 dicembre 2026 alle 17:31** Sogei, per conto del MEF/RGS, ha risposto (prot.
`SOGEI_PROT_74305_2026`):

> «l'errore di sintassi sul file 2022_FC80TOT_2.rdf è stato risolto. La versione corretta ed
> elaborabile è ora disponibile nella sezione Open Data»

Verificato: il portale pubblica un **file nuovo** con nome diverso,
`2022_FC80_TOT_2022_02_1_IT.rdf` (21.708.648 byte, md5 `155ede2f…`), e l'XML è **valido**.

## Cosa resta

- Il **vecchio file** `2022_FC80TOT_2.rdf` (18.853.242 byte, md5 `2744645f…`) **è ancora online**
  allo stesso indirizzo e **resta non valido**, con lo stesso errore «mismatched tag: line 6790,
  column 2». Chi aveva quel link continua a scaricare un file che non si apre: non è stato rimosso
  né rediretto.
- L'indirizzo di assistenza indicato da Sogei (`assisteassistenzaentilocali@sogei.it`) contiene un
  refuso probabile in «assiste».
- Il dataset non è ancora stato costruito dal Lab.

## Cosa non sosteniamo

- **Non sosteniamo che il file non sia stato corretto**: la versione nuova esiste ed è valida. Il
  difetto residuo riguarda il vecchio link.
- **Non sosteniamo che il MEF abbia ignorato la richiesta**: la richiesta era stata inoltrata
  dall'URP, e la risposta è arrivata nei termini. Prima dell'inoltro, il RPCT aveva precisato di
  non essere competente per l'accesso generalizzato e di esserlo solo per il riesame (art. 5 co. 7
  D.Lgs. 33/2013).

## Replica dell'ente

_Stato: verifica fattuale richiesta il ______ (7 giorni lavorativi). Nessuna replica ricevuta._

## Fonti

- Record: `richieste/opencivitas_rdf2022_tot/2026-11-06_01.json`
- Issue: https://github.com/dataciviclab/data-advocacy/issues/27
- Portale: sezione Open Data del MEF — RGS (file `2022_FC80_TOT_2022_02_1_IT.rdf`)
