# Risultati

_11 dicembre 2026. Claude Opus 5.5, quattro compiti in italiano. Tre corse per compito per ogni insieme
di regole, una per il braccio senza regole. Come rifare tutto: [benchmarks/README.md](benchmarks/README.md)._

## In breve

- **Le regole attuali (v3) tagliano il 45% dei token di output** rispetto a nessuna regola, thinking
  compreso. Le tre regole originali in inglese tagliano il 50%: la differenza (+10% per v3) sta nel
  rumore, p = 0,38 con un test di permutazione dentro ogni compito. v3 spende meno dell'originale
  nell'email, di più negli altri tre compiti.
- **La versione precedente (v2) costava molto di più**: −22% rispetto a nessuna regola. v3 spende il 29%
  in meno di v2 in tutti e quattro i compiti (p < 0,001).
- **La qualità è la stessa** per tutti: ogni risposta contiene tutti i fatti attesi, 78 su 78 per braccio.
  Le risposte sono in italiano anche con le regole in inglese.
- **Cosa è cambiato da v2 a v3**, misurato tutto insieme:
  - le regole 1-3 riprendono quasi alla lettera l'originale, con il tetto "≤ N punti, una frase
    ciascuno" al posto di "domanda chiusa in 1-3 frasi";
  - è sparita la frase "Taglia parole, non fatti… dubbi restano sempre"; restano avvisi di sicurezza ed
    errori, e la lunghezza dei testi per altre persone la decide lo scopo;
  - la descrizione della skill esclude risposte in chat, review, log e riassunti e non invita più a
    passare le bozze al linter. Con v2 l'agente apriva la skill o il linter in 8 corse su 12; con v3 solo
    nell'email (3 su 3, mai il linter), dove v3 è il braccio più economico.
- **La review verifica ancora.** Con v3 l'agente ha eseguito `retry.py` con uno stub in 2 corse su 3;
  con le regole originali mai (0 su 3). Quindi parte del vantaggio dell'originale nella review viene dal
  controllare meno.
- **Opus 5.5 scrive già poco burocratese**: 0,5 espressioni per risposta senza regole, 0 con qualsiasi
  regola.

## Token di output per compito

Media delle corse, fra parentesi minimo e massimo; "vs senza" è rispetto alla corsa senza regole.

| Compito | Senza regole | Originali (EN) | vs senza | v3 (attuale) | vs senza | v2 | vs senza |
|---|---:|---:|---:|---:|---:|---:|---:|
| review-retry | 7.937 | 4.802 (4.468-5.211) | −39% | 6.146 (5.611-7.153) | −23% | 7.491 (7.279-7.857) | −6% |
| log-errori | 4.049 | 1.381 (1.122-1.751) | −66% | 1.975 (1.552-2.534) | −51% | 3.038 (2.751-3.464) | −25% |
| riassunto-verbale | 3.282 | 1.430 (1.030-2.107) | −56% | 1.742 (1.700-1.815) | −47% | 2.661 (2.269-3.174) | −19% |
| email-cliente | 4.032 | 2.910 (2.450-3.293) | −28% | 1.899 (1.834-2.029) | −53% | 2.642 (2.193-3.451) | −34% |
| **media geometrica** | | | **−50%** | | **−45%** | | **−22%** |

| Compito | Parole: senza | Originali (EN) | v3 | v2 | Fatti attesi per braccio |
|---|---:|---:|---:|---:|---|
| review-retry | 816 | 409 | 343 | 424 | 24/24 |
| log-errori | 340 | 157 | 132 | 203 | 12/12 |
| riassunto-verbale | 220 | 162 | 164 | 204 | 24/24 |
| email-cliente | 124 | 112 | 117 | 104 | 18/18 |

Con v3 il testo finale è il più corto (−42% di parole contro −37% dell'originale): la differenza sui
token di output viene dal lavoro prima della risposta (thinking e comandi, come l'esecuzione del codice
nella review), non dalla risposta stessa.

La prima versione della skill (`nuova-it`, una corsa per compito, descrizione che la faceva caricare in
ogni sessione in italiano) ha dato −25%. Il controllo lingua (una domanda in inglese con le regole
italiane nel contesto) ha avuto risposta in inglese.

Tutte le risposte e `usage.tsv` sono in [benchmarks/runs/2026-12-11-opus-5.5/](benchmarks/runs/2026-12-11-opus-5.5/):
`<braccio>/answer.md` è la prima corsa, `<braccio>/run-2/` e `run-3/` le altre.

## Descrizioni delle skill in italiano (14 dicembre 2026)

Dalla versione 0.2.1 le descrizioni delle due skill sono in italiano. Abbiamo rifatto le 12 corse di v3
con le stesse regole e lo stesso prompt, cambiando solo la descrizione di `token-economy-it` (braccio
`nuova-it-v3-skill-it`).

- **La skill si carica negli stessi compiti**: nell'email in 3 corse su 3, negli altri compiti mai (0 su
  9); il linter mai. Come con la descrizione in inglese.
- **La qualità è la stessa**: 78 fatti attesi su 78. La review ha eseguito `retry.py` in 2 corse su 3,
  come prima.
- **I token di output sono scesi**, ma il calo non si può attribuire alla traduzione: −54% rispetto a nessuna
  regola contro il −45% dell'11 dicembre (−18%, meno in 4 compiti su 4, p = 0,023). Le corse sono di tre
  giorni dopo e il contesto della prima chiamata è più piccolo di 415 token in ogni corsa, anche se la
  descrizione italiana è più lunga di quella inglese: è cambiato il prompt di sistema dei sub-agenti. Per
  isolare l'effetto della descrizione bisogna rifare v3 con la descrizione inglese nello stesso giorno.
  Il numero di riferimento resta −45%.

| Compito | v3, 11 dicembre | v3 con descrizioni in italiano, 14 dicembre |
|---|---:|---:|
| review-retry | 6.146 (5.611-7.153) | 5.354 (3.021-7.285) |
| log-errori | 1.975 (1.552-2.534) | 1.231 (1.099-1.424) |
| riassunto-verbale | 1.742 (1.700-1.815) | 1.598 (1.277-1.773) |
| email-cliente | 1.899 (1.834-2.029) | 1.753 (1.690-1.855) |

## Testi delle regole a confronto

**v3, attuale** ([CLAUDE.md](CLAUDE.md)):

```
1. Dagli output dei tool tieni solo i campi che servono; mai log o file interi nella risposta.
2. Rispondi asciutto e strutturato, con limiti rigidi (≤ N punti, una frase ciascuno, per il codice solo il diff).
3. Non ripetere il contesto e non citare blocchi lunghi: rimanda, non ricopiare.
4. In italiano niente formule né burocratese ("Certo!", "Spero sia utile", "al fine di", "effettuare"); codice, termini tecnici ed errori restano in originale.

Testi per altre persone (email, doc, post): la lunghezza la decide lo scopo. Avvisi di sicurezza ed errori restano sempre.
```

**v2, precedente:**

```
1. Dagli output dei tool tieni solo i campi che servono; non ricopiare log o file interi.
2. Rispondi asciutto e strutturato: prima la risposta; domanda chiusa in 1-3 frasi; un punto, una frase; per il codice solo il diff.
3. Non ripetere il contesto e non citare blocchi lunghi: rimanda a file:riga.
4. In italiano niente formule né burocratese ("Certo!", "Spero sia utile", "al fine di", "effettuare", "andiamo a vedere"); codice, termini tecnici ed errori restano in originale.

Taglia parole, non fatti: se l'utente chiede dettagli o il testo è per altre persone (doc, email, post), la lunghezza la decide lo scopo; avvisi di sicurezza, errori e dubbi restano sempre.
```

**Originale** (economizer-skills v2.0.1):

```
1. Trim tool outputs to the few fields that matter; never echo full logs/files back.
2. Answer terse and structured, with hard caps (≤ N items, one sentence each, diff-only).
3. Don't restate context or quote large blocks back — reference, don't reproduce.
```

## Compiti

| Compito | Prompt (riassunto) | Cosa controlla |
|---|---|---|
| `review-retry` | "Fai una review di retry.py…" | 8 problemi reali: `factor` e `table` ignorati, negativi azzerati, `_persist` che non scrive, 10 funzioni duplicate, `_context_for` che ignora il payload, nessun backoff, `% 1000` |
| `log-errori` | "Quali sono gli ultimi tre errori in server.log? Per ognuno dimmi cosa conviene controllare." | le 3 righe esatte e un controllo concreto per ciascuna |
| `riassunto-verbale` | "Riassumi VERBALE.md" (verbale in burocratese) | 8 fatti: Stripe, 28 febbraio, 18.000 euro, 22 gennaio, rimborsi parziali, informativa privacy, 15 febbraio, 1° marzo |
| `email-cliente` | email allo Studio Rossi: rilascio dal 15 al 22 gennaio, call giovedì alle 15 | oggetto, saluto, data, causa, call, chiusura |

## Come è stato misurato

Ogni corsa è un sub-agente Claude Code (Opus 5.5) in una cartella isolata con i soli file del compito.
Le regole arrivano nel prompt come "CLAUDE.md del progetto"; nei bracci italiani il prompt dice anche
dove si trova la skill e con quale descrizione, come farebbe l'elenco delle skill. Il sub-agente scrive
la risposta finale in `answer.md`. I token di output vengono dalla trascrizione di ogni sub-agente
([token_dalle_trascrizioni.py](benchmarks/token_dalle_trascrizioni.py)); `grade.py` conta parole,
burocratese (`asciutto.py`) e fatti attesi (`checks.json`) e fa il test di permutazione (`--compare`).

Limiti: un modello; tre corse per braccio e una sola senza regole, quindi i "vs senza" sono meno solidi
dei confronti diretti fra insiemi di regole; le modifiche da v2 a v3 sono state misurate insieme, quindi
non si sa quanto pesa ciascuna; i sub-agenti hanno lo stesso ambiente globale dell'autore in tutti i
bracci (nell'email con le regole originali due corse hanno caricato una skill di scrittura installata a
parte); le regole nel prompt non sono identiche a un CLAUDE.md caricato dal sistema; le regex verificano
che un fatto ci sia, non che sia spiegato bene. Abbiamo letto anche le risposte: nell'email v3 l'agente
ha scelto da sé la data del giovedì e l'ha segnalato in una nota.

## Errori corretti in questo file

- La prima versione contava solo le parole della risposta (−32% contro −33%) e diceva che i sub-agenti
  non riportano i token di output: le trascrizioni li riportano, e cambiano la conclusione.
- Diceva che l'italiano costa il 25% di token in più per carattere (2,20 contro 2,76): 91 delle 93
  risposte classificate come italiane erano in russo con citazioni italiane. Il rilevatore di lingua ora
  riconosce l'alfabeto e la cifra è stata tolta.
- Una versione successiva, con una corsa per braccio, dava −8% per v2; con tre corse è −22%. Contava come
  lettura della skill solo lo strumento Read e non `cat` in Bash, perdendo una corsa.
- Il controllo "un controllo concreto per errore" in `log-errori` voleva gli errori in ordine dal più
  vecchio; una risposta completa che li elencava dal più recente risultava incompleta. Ora l'ordine non
  conta; nessun altro esito è cambiato.
