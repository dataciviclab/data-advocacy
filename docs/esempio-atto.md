# Esempio di atto — una richiesta di accesso civico, per intero

Questo è il modello che copiamo. È una richiesta reale (Ministero delle Infrastrutture, novembre
2026) ripulita di nome e PEC: il resto è com'è stato inviato, comprese le parti che si sbagliano
più spesso.

Si passa a `bozza.py` così com'è: `python bozza.py docs/esempio-atto.md`.

## Come si legge

| Parte | A cosa serve |
|---|---|
| Blocco `PEC` | destinatario, oggetto, allegati. `ENTE=` fa controllare l'indirizzo e il nome dell'ufficio all'anagrafica |
| Intestazione | ente e ufficio **con il nome che ha davvero**, non quello che ricordiamo |
| Premesse | solo fatti datati e verificabili, con la fonte. Nessuna premessa che non sapremmo difendere |
| `CHIEDE` | il dato, il formato, e nient'altro. Una cosa sola, circoscritta |
| Clausola di uscita | cosa succede se negano, o se il dato non c'è: così la risposta è utile in ogni caso |
| Firma | nome, ruolo, data |

---

<!-- PEC
TO=dg.casa-div3@pec.mit.gov.it
ENTE=mit/dg_casa
SUBJECT=Istanza di accesso civico generalizzato — estrazione del monitoraggio ERP al 31 dicembre 2025 con dettaglio comunale, in CSV
FILE=esempio_atto_mit_erp
-->

<!-- PEC:BODY -->
Al Ministero delle Infrastrutture e dei Trasporti
Direzione Generale per la Casa e la Riqualificazione Urbana
Divisione 3 — DG Casa e Riqualificazione Urbana
PEC: dg.casa-div3@pec.mit.gov.it

Oggetto: istanza di accesso civico generalizzato — estrazione del monitoraggio ERP al 31 dicembre
2025 con dettaglio comunale, in formato CSV

Il sottoscritto [NOME COGNOME], in proprio e per DataCivicLab, formula istanza di accesso civico
generalizzato ai sensi dell'articolo 5, comma 2, del D.Lgs. 33/2013.

## 1. Il dato richiesto

L'estrazione del monitoraggio degli interventi di edilizia residenziale pubblica alla data del
**31 dicembre 2025**, con dettaglio comunale, negli stessi campi del CSV già pubblicato sul
catalogo: `Codice`, `CodiceIstat`, `ComuneID`, `Provincia`, `Regione`, `LineaIntervento`,
`Attuatore`, `Stato`, `ImportoIntervento`, `NumeroAlloggi`, `LavoriIniziatiData`,
`LavoriUltimatiData`, `AlloggiAssegnatiNumero`.

Formato richiesto: CSV, UTF-8, con dizionario dei campi.

## 2. Perché il dato è detenuto e aggiornato

Il Ministero pubblica sul catalogo il dataset *Interventi di recupero di edilizia residenziale
pubblica*, con l'indicazione «si aggiorna ogni 6 ore». Alla verifica del 23 novembre 2026 il file
CSV riportava come data di ultima modifica il **4 marzo 2022**, e il periodo di monitoraggio più
recente in esso contenuto era il **1° aprile 2020**.

Che il dato sia detenuto e corrente è documentato dalla relazione al Parlamento prevista
dall'articolo 4, comma 9-bis, del decreto-legge 28 marzo 2014, n. 47, convertito dalla legge 23
maggio 2014, n. 80 — Doc. XXVII n. 31, aggiornata al 31 dicembre 2025 — che per gli interventi di
linea b) riporta: «Gli alloggi ammessi a finanziamento statale sono complessivamente 44.825. Le
unità abitative ultimate risultano pari a 16.464. Gli alloggi assegnati agli aventi titolo sono in
totale 6.705».

La stessa relazione indica che il monitoraggio «viene effettuato mediante applicativo informatico
predisposto dal Ministero».

## 3. Il difetto

Il dato è pubblicato in una forma che non si può elaborare: il file disponibile è fermo a una data
che contraddice la frequenza dichiarata nella scheda del catalogo. Non manca il dato: manca
l'aggiornamento.

## CHIEDE

a) l'estrazione del monitoraggio alla data del 31 dicembre 2025, con dettaglio comunale, negli
   stessi campi del CSV già pubblicato, in formato CSV con dizionario dei campi;

b) l'indicazione della struttura che detiene la serie e della periodicità effettiva di
   aggiornamento, anche in relazione all'indicazione «si aggiorna ogni 6 ore» riportata nella
   scheda del catalogo.

La richiesta concerne dati aggregati per comune e non dati personali.

Ove accolta, chiediamo che i dati siano pubblicati in formato aperto, in aggiornamento del dataset
esistente.

Qualora l'estrazione non sia disponibile, chiediamo che venga indicato l'ufficio che detiene
l'applicativo di monitoraggio e la ragione per cui il dato non è estraibile: sarà un limite
dichiarato dall'Amministrazione, e come tale sarà trattato.

Restiamo a disposizione per circoscrivere ulteriormente l'oggetto, anche a una sola annualità o a
un sottoinsieme di campi.

Ai sensi dell'articolo 5, comma 6, del D.Lgs. 33/2013 la risposta è attesa entro trenta giorni con
provvedimento espresso e motivato.

Cordiali saluti,

[NOME COGNOME] — [DATA]
DataCivicLab
<!-- /PEC:BODY -->

---

## Evidenze (non fanno parte dell'atto)

| Elemento | Valore |
|---|---|
| Dataset | *Interventi di recupero di edilizia residenziale pubblica*, catalogo MIT |
| Frequenza dichiarata | «si aggiorna ogni 6 ore» |
| Ultima modifica del file | 4 marzo 2022 (verifica 23/11/2026) |
| Periodo più recente nel file | 1° aprile 2020 |
| Atto ufficiale che prova la titolarità | Doc. XXVII n. 31, agg. 31/12/2025 |
| Destinatario | DG Casa, Divisione 3 — `dg.casa-div3@pec.mit.gov.it` (anagrafica: `mit/dg_casa`) |

## Cosa NON fare, imparato sul campo

- **Non contestare una risposta senza averla riletta.** In una replica abbiamo scritto che
  l'amministrazione «contraddiceva» un atto parlamentare: l'atto elencava l'inserimento dati tra le
  *problematiche* che l'ufficio risolve, non tra i suoi compiti. La risposta era compatibile.
- **Non chiedere campi che il dataset non ha.** Una bozza chiedeva due colonne inesistenti
  presentandole come «la tabella così come pubblicata»: regalo a chi vuole rispondere in parte.
- **Non promettere una pubblicazione** che non dipende da noi.
- **Citare l'ufficio con il nome esatto**, preso dall'anagrafica o dal sito: un nome plausibile ma
  inventato fa perdere giorni.
