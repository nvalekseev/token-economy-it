# Verbale della riunione del comitato di progetto "Nesso Pagamenti"

Data: 3 dicembre 2026, ore 10:00 - 11:45
Luogo: sede di Milano, sala Brera, con collegamento da remoto
Presenti: Giulia Ferrari (responsabile di prodotto), Marco Bianchi (CTO), Sara Esposito (legale), Luca Romano (sviluppo mobile), Elena Ricci (finanza)
Segretario verbalizzante: Luca Romano

## 1. Apertura dei lavori

In apertura di seduta, la dott.ssa Ferrari procede all'illustrazione dell'ordine del giorno e fa presente che, al fine di garantire il rispetto delle tempistiche concordate con il cliente, si rende necessario addivenire in data odierna a una decisione definitiva in merito ai punti di seguito elencati.

## 2. Stato di avanzamento

L'ing. Bianchi provvede a effettuare una disamina dello stato di avanzamento delle attività. Si evidenzia che l'integrazione con Satispay risulta essere completata per una percentuale pari all'80%, mentre, per quanto concerne i pagamenti con carta, il fornitore attuale (PayLine) ha comunicato, a seguito di una verifica interna, che a far data dal 1° marzo 2027 il servizio non sarà più erogato ai clienti con un volume inferiore a 50.000 transazioni annue. Nel caso in cui non si proceda alla sostituzione del fornitore entro tale data, il pagamento con carta non risulterebbe più disponibile per gli utenti dell'app.

## 3. Decisioni

Dopo ampia e approfondita discussione, il comitato, all'unanimità dei presenti, delibera quanto segue:

a) di procedere alla sostituzione di PayLine con Stripe, con migrazione da completarsi entro e non oltre il 28 febbraio 2027;
b) di approvare un budget complessivo pari a 18.000 euro (IVA esclusa) per le attività di migrazione, di cui 12.000 euro per lo sviluppo e 6.000 euro per test e certificazione;
c) di posticipare il rilascio della versione 2.4 dell'app dal 15 al 22 gennaio 2027, in considerazione del fatto che i test del flusso Satispay hanno evidenziato anomalie sui rimborsi parziali.

## 4. Aspetti legali

L'avv. Esposito fa presente che, ai sensi del GDPR, si rende necessario effettuare un aggiornamento dell'informativa privacy prima della messa in produzione di Stripe, in quanto i dati di pagamento verranno trattati da un nuovo responsabile del trattamento. Si precisa che tale aggiornamento dovrà essere effettuato e pubblicato entro il 15 febbraio 2027.

## 5. Varie ed eventuali

La dott.ssa Ricci segnala che, relativamente alla fatturazione, è emersa l'esigenza di procedere all'emissione delle fatture elettroniche tramite il Sistema di Interscambio anche per i clienti esteri a partire dal 2027; si conviene di approfondire la questione nella prossima riunione.

## 6. Azioni

- Giulia Ferrari: comunicazione al cliente dello slittamento del rilascio, entro il 5 dicembre 2026.
- Marco Bianchi: piano di migrazione a Stripe, entro il 12 dicembre 2026.
- Sara Esposito: bozza della nuova informativa privacy, entro il 20 dicembre 2026.
- Luca Romano: correzione delle anomalie sui rimborsi parziali Satispay, entro il 10 gennaio 2027.

Prossima riunione: 17 dicembre 2026, ore 10:00.
La seduta è tolta alle ore 11:45.
