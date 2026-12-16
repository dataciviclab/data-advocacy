# data-advocacy

Chiediamo alle pubbliche amministrazioni i dati che già detengono, in un formato che si possa
usare. Un dataset per richiesta: un difetto documentato con una data, una PEC, una risposta da
leggere. Quello che otteniamo finisce in un registro pubblico, con i limiti dichiarati.

## Il problema, in due esempi

**Il catalogo dichiara una frequenza che non rispetta.** La scheda del monitoraggio ERP del
Ministero delle Infrastrutture dice «si aggiorna ogni 6 ore». All'ultima verifica (novembre 2026) il
file CSV riportava come ultima modifica il **4 marzo 2022**, e il periodo più recente al suo
interno era il **1° aprile 2020**. Lo stesso Ministero, nella relazione al Parlamento aggiornata al
31 dicembre 2025, scrive che il monitoraggio viene effettuato «mediante applicativo informatico
predisposto dal Ministero»: il dato è detenuto, vivo, e non è quello che pubblica.

**Il dato esiste, ma non si può elaborare.** I detenuti per istituto del DAP sono pubblicati solo in
tabelle HTML. Li abbiamo chiesti in CSV. Il DAP ce li ha mandati in un file Excel — al richiedente,
non sul sito — e controllando righe e totali abbiamo trovato un foglio incoerente. Segnalato, il
DAP l'ha corretto.

Nessuno dei due problemi è «il dato non c'è». È la forma, ed è la parte che nessuno misura.

## Cosa facciamo

1. **Documentiamo il difetto** con prove datate: l'URL, il formato, l'ultima modifica, e dove
   esiste un atto ufficiale che dimostri che il dato è detenuto e corrente.
2. **Presentiamo un'istanza per dataset** — accesso civico generalizzato (art. 5 co. 2 D.Lgs.
   33/2013) o riutilizzo (artt. 5-6 D.Lgs. 36/2006) — mai il catalogo intero: le richieste di
   censimento vengono respinte, e giustamente.
3. **Registriamo ogni atto**: ente, ufficio, data, protocollo, risposta, tempi, esito.
4. **Se il difetto è sistemico** usiamo la segnalazione al responsabile della trasparenza, non
   l'accesso: sono due strumenti diversi.
5. **Verifichiamo la risposta sul dato.** Una risposta che dice «fatto» non è un dato corretto: le
   somme si ricontrollano.

Le citazioni normative delle nostre istanze sono verificate da uno script: articolo e comma sono
confrontati con il testo di legge, e una citazione che non risulta blocca l'atto prima dell'invio.
Le norme che non possiamo verificare sono dichiarate una per una.

## Cosa abbiamo ottenuto

Al **16 dicembre 2026**, su 28 atti registrati:

| | |
|---|---|
| Risposte ricevute | **13** (12 con esito registrato) |
| Accolte | **4** |
| Parziali | **5** |
| Dinieghi | **3** |
| Tempi, tutte le risposte | da **3 a 39 giorni**, mediana **20** (13 risposte datate) |
| Tempi, atti con `accesso` (anche misti) | da **18 a 39 giorni**, mediana **28** (7 risposte datate) |
| Escalation al responsabile della trasparenza | **10** |

I due tempi non dicono la stessa cosa, e conviene tenerli separati: le risposte più rapide arrivano
su chiarimenti tecnici, segnalazioni e istanze di riutilizzo (3, 6, 8 e 12 giorni), mentre sulle
**istanze di accesso** la mediana sale a **28 giorni**, cioè quasi il termine di legge. Le
popolazioni si sovrappongono: i **5** atti che sono insieme `accesso` e `riutilizzo` contano in
entrambe, quindi i conteggi per tipo non sommano al totale.

Esito e natura della risposta sono due assi diversi: un inoltro o una richiesta di chiarimenti è una
risposta ricevuta che non ha ancora un esito. I due conteggi non si sommano fra loro.

Le risposte accolte hanno prodotto cose piccole e verificabili: un file corretto dopo la nostra
segnalazione, chiarimenti scritti che hanno reso usabile un dataset, una versione in formato aperto.
Le altre sono in attesa o negate. Il numero è piccolo e lo diciamo: una ventina di amministrazioni
non è un campione.

Il dato che ci sembra più utile a chi fa il nostro lavoro: **le amministrazioni rispondono**, ma
sulle istanze di accesso lo fanno al limite del termine — mediana 28 giorni su 7 risposte, massimo
39. Quando la risposta arriva, il problema non è solo la forma: è anche il tempo.

Ogni numero qui sopra si può ricontrollare in [`REGISTRO.md`](REGISTRO.md), che è generato dai
record in `richieste/`: una riga per richiesta, con la data e il protocollo.

## Cosa pubblichiamo

- **Il registro** — richiesta, ente, ufficio, date, protocollo, esito, tempi. Nessun dato
  personale: i richiedenti compaiono come etichette (`01`, `02`, …).
- **I dataset** che nascono dalle risposte, con i limiti in testa: cosa copre, cosa manca, cosa
  non si può sommare.
- **I difetti che restano**, anche quando la richiesta è chiusa. Un diniego motivato è un risultato,
  non un fallimento da nascondere.

Il contesto pubblico di ogni richiesta è la Issue collegata: ente, dataset, difetto, data di
invio, scadenza. Le copie firmate delle istanze restano locali, perché contengono i dati del
richiedente.

## Come partecipare

Quattro ruoli, separabili: non serve farli tutti.

| Ruolo | Cosa fa | Serve la PEC? |
|---|---|---|
| **Segnalatore** | trova il dataset e il difetto, apre la Issue con l'evidenza | no |
| **Richiedente** | invia la richiesta come persona fisica | sì |
| **Revisore** | controlla che l'evidenza sia datata e riproducibile prima dell'invio | no |
| **Manutentore** | merge, registro, coerenza del board | no |

I target pronti e non ancora inviati stanno nella colonna **Da inviare** del
[board delle richieste](https://github.com/orgs/dataciviclab/projects/8). Chi non ha una PEC può
comunque proporre un target, verificarlo e scrivere la richiesta: **un'altra persona la invierà**.

Com'è fatta una richiesta, per intero e senza dati personali:
[`docs/esempio-atto.md`](docs/esempio-atto.md). Le istruzioni passo per passo:
[`CONTRIBUTING.md`](CONTRIBUTING.md).

## Cosa chiediamo — e cosa no

**Sì** — un dataset pubblicato male: dentro un PDF, dietro una dashboard, in XLSX, con una serie
ferma, o assente dal catalogo nazionale.

**No** — il catalogo completo del patrimonio informativo di un ente. Chiediamo un dataset per
richiesta: è la forma che un ufficio può evadere, ed è quella che nella nostra esperienza ottiene
risposta.

**No** — dati personali, atti riservati, documenti coperti da segreto.

Ogni difetto dichiarato ha tre cose: un **URL**, una **data di verifica**, un esito
**riproducibile**. Le regole sono in [`DISCLAIMER.md`](DISCLAIMER.md).

## Con chi lavoriamo

Il registro è un dato che non ci risulta venga pubblicato da altri: **come le amministrazioni
italiane rispondono alle istanze di accesso**, con tempi e forma della risposta. Se a
un'organizzazione serve, lo strutturiamo come dataset.

Il metodo è trasferibile: si può imparare a scrivere un'istanza che non venga respinta, e a
verificare la risposta quando arriva. Le nostre istanze sono pubbliche, quindi si possono leggere.

Non facciamo consulenza legale e non rappresentiamo nessuno davanti a un giudice. Non cerchiamo
visibilità: cerchiamo dataset.

## Documenti

- [Come contribuire](CONTRIBUTING.md) · [Codice di condotta](CODE_OF_CONDUCT.md)
- [Cosa pubblichiamo e diritto di replica](DISCLAIMER.md)
- [Modello dei dati](docs/modello-dati.md) · [Strumenti e comandi](docs/strumenti.md)
- [Dossier dei casi](dossier/README.md)
- [Board delle richieste](https://github.com/orgs/dataciviclab/projects/8)
- [Campagna precedente (2026, archiviata)](legacy/layer1/README.md)

## Licenza

Codice: MIT (vedi [`LICENSE`](LICENSE)). Per i contenuti pubblicati e il diritto di replica vedi
[`DISCLAIMER.md`](DISCLAIMER.md).
