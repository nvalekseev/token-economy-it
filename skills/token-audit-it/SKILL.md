---
name: token-audit-it
description: Misura dove vanno i token e i soldi di Claude Code su questa macchina, sceglie le tre leve più grandi, applica solo quelle che il proprietario approva e misura di nuovo. Ha una sezione sull'italiano: quota delle risposte in italiano, caratteri per token di output rispetto all'inglese, formule e burocratese ogni 1000 parole. Usala per "audit dei token", "perché Claude Code costa tanto", "dove vanno i token", "quanto costano le risposte in italiano", costo della cache, finestra di compattazione, quali tool, plugin o server MCP spegnere, o per verificare se funzionano le regole di token-economy-it.
license: MIT
---

# token-audit-it: misura, cambia una leva, misura di nuovo

`<skill-dir>` è la cartella di questo file. Lo script è `<skill-dir>/scripts/measure.py` e funziona
anche se la skill è installata da sola, fuori dal plugin: `asciutto.py` è accanto.

## Regole

1. **Prima i numeri.** Nessuna raccomandazione senza un numero misurato su questa macchina.
2. **Solo aggregati.** Non stampare né citare il contenuto delle trascrizioni: lo script stampa conteggi e quote.
3. **Il proprietario decide leva per leva.** Settings, plugin, server MCP e CLAUDE.md sono suoi: mostra
   il numero, l'effetto atteso e il rischio, poi cambia solo ciò che approva.
4. **Mai comprare token con la qualità.** Una leva che può perdere dettagli (una finestra di
   compattazione più bassa) richiede `rework` prima e dopo.
5. **Finestre della stessa durata.** Confronta un periodo prima e uno dopo di uguale lunghezza: il costo
   per chiamata oscilla del 10-15% da un giorno all'altro, variazioni più piccole sono rumore.
6. **Prezzi del modello giusto.** Se il modello principale non è quello della tabella di default,
   passa `--prices input,write5m,write1h,read,output` in $/MTok, altrimenti le quote del conto sono sbagliate.

## Passi

1. **Audit** degli ultimi 14 giorni (default; date UTC, `--until` esclusivo):
   `python3 -I <skill-dir>/scripts/measure.py audit`
   Aggiungi `--project <nome>` per un solo repository, `--marker "Dagli output dei tool"` per verificare
   che le regole fossero nel contesto. Ci mette circa un minuto su qualche migliaio di sessioni.
2. **Scegli le tre leve più grandi** per quota attesa del conto:

   | Segnale nell'audit | Leva | Verifica |
   |---|---|---|
   | le chiamate sopra 400k pesano >15% del costo | finestra di auto-compattazione (`autoCompactWindow`) | `replay`, poi `rework` |
   | uno schema di tool grande con poche o zero chiamate | negare il tool nel `.claude/settings.json` del progetto | lista degli schemi nel prossimo audit |
   | molte skill elencate, plugin inutilizzati | disattivare i plugin (`enabledPlugins`) | dimensione dell'elenco skill |
   | un server MCP con ~0 chiamate | spegnerlo | chiamate MCP per server |
   | Read con offset/limit bassa, `cat` di file interi alta | leggere per intervalli; il hook del plugin lo segnala già | riga del comportamento |
   | screenshot per 100 chiamate alti | screenshot piccoli o zoom | riga del comportamento |
   | quota del marker sotto ~95% | regole non nel contesto: riavvia le sessioni vecchie | `--marker` |
   | risposte italiane >30% e burocratese >2 ogni 1000 parole | plugin `token-economy-it` o le sue regole nel CLAUDE.md | sezione lingua |

3. **Riferisci** una sola tabella: leva, numero misurato, effetto atteso, rischio, modifica esatta
   (file e riga). Chiedi al proprietario quali applicare.
4. **Applica** solo le leve approvate, una modifica per leva. Annota data, modifica e numeri di partenza
   (nelle note del progetto o nella memoria dell'agente) con una data di nuova misura fra 14 giorni.
   Se l'ambiente ha attività pianificate, proponi al proprietario di crearne una per quella data,
   invece di affidarti solo alla memoria.
5. **Misura di nuovo** in quella data con lo stesso comando sul periodo dopo la modifica. Tieni una leva
   che ha mosso la sua metrica senza alzare il rework; annulla quella che non l'ha mossa.

## La sezione lingua

- **Lingua delle risposte**: quota dei messaggi dell'assistente in italiano, inglese, misto, russo e altro
  alfabeto; «troppo brevi» sono i messaggi troppo corti per decidere. Un testo in russo con citazioni
  italiane conta come russo, non come italiano.
- **Caratteri per token di output**: solo risposte di solo testo (senza tool né thinking), dove
  `output_tokens` è il testo stesso. Più basso = la stessa frase costa più token. Contiene markdown e
  codice, quindi confronta l'italiano con l'inglese della stessa macchina, non con numeri di altri.
- **Burocratese ogni 1000 parole**: conteggio di `asciutto.py` sulle risposte italiane, con le
  espressioni più frequenti (solo il nome dell'espressione, mai il testo).

Per le altre leve e i numeri di riferimento vedi il [PLAYBOOK dell'originale](https://github.com/gatalifeltd/economizer-skills/blob/main/PLAYBOOK.md) (in inglese).
