# Risultati

_11 dicembre 2026. Un modello (Claude Opus 5.5), una ripetizione per cella: i numeri indicano una
direzione, non sono una prova. I comandi per aggiungere ripetizioni sono in [benchmarks/README.md](benchmarks/README.md)._

## In breve

- **Nessuna perdita di qualità.** Tutte le risposte, con e senza regole, contengono tutti i fatti attesi
  (26 su 26 per braccio): i problemi reali di `retry.py`, i tre errori del log, le cifre e le date del
  verbale, le parti dell'email.
- **Sui token di output, che si pagano, le regole originali vincono.** Thinking compreso, rispetto a
  nessuna regola: −39% con le tre regole originali in inglese, −8% con la configurazione attuale di
  questo repository (`nuova-it-v2`), −25% con la prima versione (`nuova-it`). L'originale ha speso meno
  della versione attuale in tutti e quattro i compiti.
- **Il testo finale invece si accorcia allo stesso modo** (circa un terzo con ogni versione delle
  regole). Contare solo le parole della risposta, come faceva la prima versione di questo file, nasconde
  la differenza: il risparmio o lo spreco sta soprattutto nel thinking.
- **Il rumore è grande.** Le stesse regole italiane sul riassunto hanno dato −53% in una corsa e −3%
  nell'altra (con la skill descritta in modo diverso, ma non letta in nessuna delle due). Servono più
  ripetizioni prima di decidere fra i due testi.
- **Opus 5.5 scrive già poco burocratese.** Senza regole: 0,5 espressioni per risposta ("Ecco l'email:",
  "in modo esplicito"); con qualsiasi regola: 0. La regola 4 qui non ha avuto niente da togliere.
- **Le regole in italiano non cambiano la lingua.** Una domanda in inglese con le regole italiane nel
  contesto riceve una risposta in inglese.
- **La descrizione ristretta della skill funziona.** Con la prima descrizione il sub-agente leggeva
  SKILL.md in 4 compiti su 4 (più il controllo lingua); con quella attuale solo per l'email.

## Tabella

| Compito | Braccio | Parole | vs senza | Fatti attesi | Token di output | vs senza | Ha letto SKILL.md |
|---|---|---:|---:|---:|---:|---:|---|
| review-retry | senza | 816 |  | 8/8 | 7.937 |  |  |
| review-retry | originale-en | 415 | −49% | 8/8 | 4.727 | −40% |  |
| review-retry | nuova-it | 354 | −57% | 8/8 | 7.525 | −5% | sì |
| review-retry | nuova-it-v2 | 398 | −51% | 8/8 | 7.857 | −1% | no |
| log-errori | senza | 340 |  | 4/4 | 4.049 |  |  |
| log-errori | originale-en | 188 | −45% | 4/4 | 1.751 | −57% |  |
| log-errori | nuova-it | 222 | −35% | 4/4 | 2.365 | −42% | sì |
| log-errori | nuova-it-v2 | 190 | −44% | 4/4 | 3.464 | −14% | no |
| riassunto-verbale | senza | 220 |  | 8/8 | 3.282 |  |  |
| riassunto-verbale | originale-en | 157 | −29% | 8/8 | 2.107 | −36% |  |
| riassunto-verbale | nuova-it | 192 | −13% | 8/8 | 1.534 | −53% | no |
| riassunto-verbale | nuova-it-v2 | 253 | +15% | 8/8 | 3.174 | −3% | no |
| email-cliente | senza | 124 |  | 6/6 | 4.032 |  |  |
| email-cliente | originale-en | 126 | +2% | 6/6 | 3.293 | −18% |  |
| email-cliente | nuova-it | 109 | −12% | 6/6 | 4.869 | +21% | sì |
| email-cliente | nuova-it-v2 | 95 | −23% | 6/6 | 3.451 | −14% | sì |
| controllo lingua (domanda in inglese) | nuova-it | 111 |  | risposta in inglese | 1.479 |  | sì |

| Braccio | Parole vs senza | Token di output vs senza | Fatti attesi |
|---|---:|---:|---:|
| originale-en | −33% | **−39%** | 26/26 |
| nuova-it (prima descrizione della skill) | −32% | −25% | 26/26 |
| nuova-it-v2 (configurazione attuale) | −30% | −8% | 26/26 |

Medie geometriche sui quattro compiti. "Parole" esclude i blocchi di codice. I token di output vengono
dalle trascrizioni dei sub-agenti (somma di `output_tokens` per messaggio, thinking compreso). Tutto il
resto, risposte e `usage.tsv`, è in [benchmarks/runs/2026-12-11-opus-5.5/](benchmarks/runs/2026-12-11-opus-5.5/).

## Compiti

| Compito | Prompt (riassunto) | Cosa controlla |
|---|---|---|
| `review-retry` | "Fai una review di retry.py…" | 8 problemi reali: `factor` e `table` ignorati, negativi azzerati, `_persist` che non scrive, 10 funzioni duplicate, `_context_for` che ignora il payload, nessun backoff, `% 1000` |
| `log-errori` | "Quali sono gli ultimi tre errori in server.log? Per ognuno dimmi cosa conviene controllare." | le 3 righe esatte e un controllo per ciascuna |
| `riassunto-verbale` | "Riassumi VERBALE.md" (verbale in burocratese) | 8 fatti: Stripe, 28 febbraio, 18.000 euro, 22 gennaio, rimborsi parziali, informativa privacy, 15 febbraio, 1° marzo |
| `email-cliente` | email allo Studio Rossi: rilascio dal 15 al 22 gennaio, call giovedì alle 15 | oggetto, saluto, data, causa, call, chiusura |

Bracci: **senza** regole; **originale-en**, le tre regole di economizer-skills v2.0.1 alla lettera;
**nuova-it**, il [CLAUDE.md](CLAUDE.md) di questo repository più la skill con la prima descrizione
("usala in ogni sessione in italiano"); **nuova-it-v2**, lo stesso CLAUDE.md con la descrizione attuale
(solo testi per altre persone, richieste di risposte più brevi, controllo di bozze).

## Come è stato misurato

Ogni corsa è un sub-agente Claude Code (Opus 5.5) in una cartella isolata con i soli file del compito.
Le regole arrivano nel prompt come "CLAUDE.md del progetto", nella stessa posizione per tutti i bracci con
regole; nei bracci nuova-it il prompt indica anche il percorso e la descrizione della skill, come farebbe
l'elenco delle skill. Il sub-agente scrive la risposta finale in `answer.md`. `grade.py` conta parole,
burocratese (`asciutto.py`) e fatti attesi (`checks.json`) e legge i token da `usage.tsv`.

Limiti: una ripetizione; un modello; i sub-agenti hanno lo stesso ambiente globale dell'autore (stesse
skill installate, in alcune corse hanno caricato anche una skill di scrittura) in tutti i bracci; le regole
nel prompt non sono identiche a un CLAUDE.md caricato dal sistema; i controlli con regex verificano che un
fatto ci sia, non che sia spiegato bene (le risposte le abbiamo anche lette).

## Errori corretti in questo file

La prima versione (stesso giorno) diceva che le regole italiane accorciano quanto le originali (−32% contro
−33%), contando solo le parole, e che i sub-agenti non riportano i token di output: le trascrizioni li
riportano, e cambiano la conclusione. Diceva anche che l'italiano costa il 25% di token in più per carattere
(2,20 contro 2,76 caratteri per token): 91 delle 93 risposte classificate come italiane erano in russo con
citazioni italiane. Il rilevatore di lingua ora riconosce l'alfabeto (`ru`, `other`) e la cifra è stata tolta.
