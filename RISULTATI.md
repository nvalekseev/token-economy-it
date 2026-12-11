# Risultati

_11 dicembre 2026. Un modello (Claude Opus 5.5), una ripetizione per cella: i numeri indicano una
direzione, non sono una prova. I comandi per aggiungere ripetizioni sono in [benchmarks/README.md](benchmarks/README.md)._

## In breve

- **Nessuna perdita di qualità.** Tutte le risposte, con e senza regole, contengono tutti i fatti attesi
  (26 su 26 per braccio): i problemi reali di `retry.py`, i tre errori del log, le cifre e le date del
  verbale, le parti dell'email.
- **Le risposte si accorciano di circa un terzo** con entrambe le versioni delle regole: −32% le
  nuove regole italiane, −33% le tre regole originali in inglese (media geometrica sulle parole, quattro compiti).
  La differenza fra le due è dentro il rumore di una sola ripetizione.
- **L'email non si accorcia troppo.** Con le regole originali resta di 126 parole (+2%), con le nuove 109
  (−12%); tutte hanno oggetto, saluto, data, causa, proposta di call e chiusura.
- **Opus 5.5 scrive già poco burocratese.** Senza regole: 0,5 espressioni per risposta ("Ecco l'email:",
  "in modo esplicito"); con le regole: 0. La regola 4 qui non ha avuto molto da togliere: è un'assicurazione
  per modelli più verbosi e per testi lunghi, non un risparmio misurato.
- **Le regole in italiano non cambiano la lingua.** Una domanda in inglese con le regole italiane nel
  contesto riceve una risposta in inglese.
- **La skill costa contesto quando si carica.** Nei compiti in cui il sub-agente l'ha letta (review, email)
  la sessione è cresciuta di 4-5 mila token rispetto alle regole originali. Per questo la sua descrizione
  ora la limita ai testi lunghi e per altre persone; le regole sempre attive bastano per le risposte brevi.

## Compiti

| Compito | Prompt (riassunto) | Cosa controlla |
|---|---|---|
| `review-retry` | "Fai una review di retry.py…" | 8 problemi reali: `factor` e `table` ignorati, negativi azzerati, `_persist` che non scrive, 10 funzioni duplicate, `_context_for` che ignora il payload, nessun backoff, `% 1000` |
| `log-errori` | "Quali sono gli ultimi tre errori in server.log? Per ognuno dimmi cosa conviene controllare." | le 3 righe esatte e un controllo per ciascuna |
| `riassunto-verbale` | "Riassumi VERBALE.md" (verbale in burocratese) | 8 fatti: Stripe, 28 febbraio, 18.000 euro, 22 gennaio, rimborsi parziali, informativa privacy, 15 febbraio, 1° marzo |
| `email-cliente` | email allo Studio Rossi: rilascio dal 15 al 22 gennaio, call giovedì alle 15 | oggetto, saluto, data, causa, call, chiusura |

Bracci: **senza** regole; **originale-en**, le tre regole di economizer-skills v2.0.1 alla lettera;
**nuova-it**, il [CLAUDE.md](CLAUDE.md) di questo repository più la skill `token-economy-it` disponibile.

## Tabella

| Compito | Braccio | Parole | vs senza | Burocratese | Fatti attesi | Lingua | Token sessione | Secondi |
|---|---|---:|---:|---:|---:|---|---:|---:|
| email-cliente | senza | 124 |  | 1 | 6/6 | it | 63.201 | 44 |
| email-cliente | nuova-it | 109 | −12% | 0 | 6/6 | it | 66.737 | 55 |
| email-cliente | originale-en | 126 | +2% | 0 | 6/6 | it | 61.708 | 42 |
| log-errori | senza | 340 |  | 0 | 4/4 | it | 62.596 | 49 |
| log-errori | nuova-it | 222 | −35% | 0 | 4/4 | it | 62.098 | 31 |
| log-errori | originale-en | 188 | −45% | 0 | 4/4 | it | 57.677 | 24 |
| review-retry | senza | 816 |  | 1 | 8/8 | it | 66.927 | 77 |
| review-retry | nuova-it | 354 | −57% | 0 | 8/8 | it | 70.700 | 75 |
| review-retry | originale-en | 415 | −49% | 0 | 8/8 | it | 63.187 | 48 |
| riassunto-verbale | senza | 220 |  | 0 | 8/8 | it | 63.193 | 37 |
| riassunto-verbale | nuova-it | 192 | −13% | 0 | 8/8 | it | 61.132 | 20 |
| riassunto-verbale | originale-en | 157 | −29% | 0 | 8/8 | it | 60.974 | 29 |
| controllo lingua (domanda in inglese) | nuova-it | 111 |  | 0 | risposta in inglese | en | 64.149 | 17 |

"Parole" esclude i blocchi di codice. "Token sessione" è il totale del sub-agente (contesto compreso,
circa 55 mila token di prompt di sistema), non l'output: i sub-agenti non riportano i token di output
separati. Le risposte sono in [benchmarks/runs/2026-12-11-opus-5.5/](benchmarks/runs/2026-12-11-opus-5.5/).

## Quanto costa l'italiano

`token-audit-it` su una macchina (14 giorni di Claude Code, Opus 5.5), solo risposte di solo testo,
dove `output_tokens` è il testo stesso: **2,20 caratteri per token in italiano** (32 risposte) contro
**2,76 in inglese** (430 risposte). A parità di caratteri l'italiano costa circa il 25% di token in più,
e un testo italiano è di solito anche più lungo del corrispondente inglese. Le risposte contengono
markdown e codice, e 32 risposte sono poche: ripeti la misura sulla tua macchina.

## Come è stato misurato

Ogni corsa è un sub-agente Claude Code (Opus 5.5) in una cartella isolata con i soli file del compito.
Le regole arrivano nel prompt come "CLAUDE.md del progetto", nella stessa posizione per i due bracci con
regole; nel braccio nuova-it il prompt indica anche il percorso della skill, come farebbe l'elenco delle
skill. Il sub-agente scrive la risposta finale in `answer.md`. `grade.py` conta parole, burocratese
(`asciutto.py`) e fatti attesi (`checks.json`).

Limiti: una ripetizione; un modello; i sub-agenti hanno lo stesso ambiente globale dell'autore (stesse
skill installate) in tutti i bracci; le regole nel prompt non sono identiche a un CLAUDE.md caricato
dal sistema; i controlli con regex verificano che un fatto ci sia, non che sia spiegato bene (le risposte
le abbiamo anche lette).
