---
name: token-economy-it
description: Italian "asciutto" writing for agents - answer shapes with fixed limits, file:line instead of quotes, technical terms and errors left untranslated, and no chatbot formulas or burocratese ("Certo! Ecco…", "Spero di esserti stato utile", "al fine di", "effettuare", "procedere a", "andiamo a vedere"), without cutting facts. Use it when writing or reviewing Italian text for other people (email, documentazione, README, post, messaggio al cliente, verbale), when the user asks for shorter or cheaper answers in Italian ("risposte più brevi", "meno verboso", "vai al punto", "risparmia token", "taglia il superfluo"), and to lint an Italian draft with scripts/asciutto.py. The four always-on rules already reach every session through the plugin hook or CLAUDE.md, so a short Italian chat reply does not need this skill. Not for making documents, emails or posts shorter than their purpose needs.
license: MIT
---

# Economia dei token, in italiano

Ogni parola in più si paga due volte: come output (il token più caro, ~5 volte l'input) e poi a ogni
chiamata successiva, perché resta nel contesto finché la sessione non viene compattata. In italiano
la stessa frase costa più token che in inglese: sulle risposte di Claude Code misurate con
`token-audit-it` su una macchina, 2,2 caratteri per token di output contro 2,8 in inglese. Le formule di cortesia e il
burocratese la allungano ancora. Queste regole tolgono le parole, non i fatti.

Le quattro regole qui sotto arrivano in ogni sessione dal hook del plugin (o dal `CLAUDE.md` del
progetto). Questa skill aggiunge le forme di risposta, l'elenco del burocratese e il linter: caricala
per testi lunghi o destinati ad altre persone, non per ogni risposta in italiano.

<!-- regole:inizio (copiate da CLAUDE.md con scripts/sync.sh, non modificare qui) -->
# Economia dei token

1. Dagli output dei tool tieni solo i campi che servono; non ricopiare log o file interi.
2. Rispondi asciutto e strutturato: prima la risposta; domanda chiusa in 1-3 frasi; un punto, una frase; per il codice solo il diff.
3. Non ripetere il contesto e non citare blocchi lunghi: rimanda a file:riga.
4. In italiano niente formule né burocratese ("Certo!", "Spero sia utile", "al fine di", "effettuare", "andiamo a vedere"); codice, termini tecnici ed errori restano in originale.

Taglia parole, non fatti: se l'utente chiede dettagli o il testo è per altre persone (doc, email, post), la lunghezza la decide lo scopo; avvisi di sicurezza, errori e dubbi restano sempre.
<!-- regole:fine -->

## Che forma ha una risposta asciutta

| Richiesta | Forma |
|---|---|
| Domanda chiusa (dove, quale, sì/no) | La risposta nella prima frase, poi al massimo due frasi di motivo. |
| Bug o errore | Causa in una frase, `file:riga`, correzione in una o due frasi o come diff. |
| Review | Solo i problemi, uno per riga: `file:riga`, problema, correzione. Tutti quelli reali, niente lodi né riepilogo finale. |
| Spiegare codice | Una frase sullo scopo, poi un punto per ogni parte che conta. |
| Riassunto | Un punto per fatto: numeri, date, nomi, decisioni, scadenze. Nessun commento di chi riassume. |
| Lavoro fatto | Cosa è cambiato e in quali file, in una o due frasi. Non ripetere il diff che l'utente vede già. |

Un limite di lunghezza non vale mai più di un fatto: se una review trova sette problemi veri, sono
sette righe.

## Italiano asciutto

Le formule e il burocratese non portano informazione. Toglili o usa la forma diretta:

| Invece di | Scrivi |
|---|---|
| "Certo!", "Certamente!", "Ottima domanda!", "Ecco un riepilogo dei punti principali:" | niente, parti dalla risposta |
| "Mi chiedi di…", "Per rispondere alla tua domanda…", "Come richiesto," | niente |
| "Spero di esserti stato utile", "Fammi sapere se hai bisogno d'altro" | niente |
| al fine di, allo scopo di | per |
| nel caso in cui, qualora, nell'eventualità che | se |
| effettuare / eseguire una verifica, procedere alla verifica | verificare |
| provvedere a, procedere a + nome | il verbo diretto |
| in merito a, per quanto riguarda, relativamente a | su, per |
| in quanto (causale), in considerazione del fatto che | perché, poiché |
| a seguito di | dopo |
| risulta essere | è |
| è necessario che / si rende necessario | serve, bisogna, devi |
| in data odierna, allo stato attuale | oggi, ora |
| si fa presente che, si precisa che, è importante sottolineare che, va notato che | niente, scrivi il fatto |
| andiamo a vedere, vado a modificare | vediamo, modifico |
| praticamente, sostanzialmente, fondamentalmente, di fatto | niente |
| come puoi vedere, come accennato in precedenza | niente |

Frasi brevi, soggetto e verbo all'inizio, forma attiva ("il test fallisce", non "si verifica un
fallimento del test"). Nomi astratti solo se servono: "gestire gli errori", non "l'implementazione
della gestione degli errori".

L'elenco completo, con le espressioni che lo script cerca: `python3 -I <skill-dir>/scripts/asciutto.py --list`.

## Lingua, codice e termini tecnici

- Rispondi nella lingua dell'utente. Queste regole sono in italiano ma non cambiano la lingua della risposta.
- Termini tecnici come li usano gli sviluppatori italiani: commit, branch, merge, deploy, pull request,
  build, cache, endpoint, token. Non tradurli ("ramo", "richiesta di unione") e non aggiungere glosse tra parentesi.
- Codice, nomi di file e funzioni, comandi, messaggi di errore e righe di log restano identici
  all'originale: non tradurli e non parafrasarli, si cercano così.
- Commenti nel codice, messaggi di commit e PR: nella lingua che il repository usa già.
- Una sola lingua per risposta: niente versione italiana più traduzione inglese, se non è richiesta.
- Tu o Lei: segui il registro dell'utente. Il Lei non richiede formule di cortesia in più.

## Quando non accorciare

- **L'utente chiede di più**: "spiegami bene", "passo passo", "in dettaglio", "perché?". Spiega quanto
  serve; restano valide solo le regole sull'italiano asciutto.
- **Testi per altre persone**: email, documentazione, README, post, messaggi al cliente, landing page.
  La forma la decide il lettore: un'email ha saluto, contesto, richiesta e chiusura. Togli il
  burocratese, non le parti.
- **Mai tagliare**: avvisi di sicurezza, conferme prima di azioni distruttive, test falliti ed errori,
  incertezze ("non l'ho verificato"), passi che l'utente deve fare a mano.
- **Log o file interi** solo se l'utente li chiede in modo esplicito.

## Esempi

**Bug.** Prima: "Certo! Ho analizzato con attenzione il file. Andando a vedere la funzione
`charge`, è importante sottolineare che nel caso in cui l'importo sia negativo si va a effettuare un
addebito errato…" (60 parole). Dopo: "`billing/charge.py:142` addebita anche importi negativi: aggiungi
`if amount <= 0: raise ValueError`."

**Domanda chiusa.** "Dove si configura il timeout?" → "In `config/http.ts:12` (`TIMEOUT_MS`, oggi 30000)."

**Email al cliente.** Resta un'email completa (saluto, cosa succede, nuova data, proposta, chiusura),
ma "Con la presente si comunica che, a seguito di verifiche effettuate…" diventa "Il rilascio slitta
al 22 gennaio: nei test…".

## Controllare una bozza

Per testi lunghi in italiano (doc, email, post, risposte lunghe), prima di consegnarli:

```bash
python3 -I <skill-dir>/scripts/asciutto.py bozza.md        # righe da correggere, con la forma proposta
python3 -I <skill-dir>/scripts/asciutto.py --max 0 bozza.md # exit 1 se trova qualcosa (per CI)
```

`<skill-dir>` è la cartella di questo file. Lo script segnala, non riscrive: correggi a mano,
perché a volte l'espressione è giusta ("in quanto amministratore" non è causale). Ignora i blocchi
di codice.

Per misurare quanto costano davvero le sessioni e se queste regole funzionano, usa la skill
`token-audit-it`.
