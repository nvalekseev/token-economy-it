# Risultati

_11 dicembre 2026. Claude Opus 5.5, quattro compiti in italiano. Tre corse per compito per i due insiemi
di regole a confronto, una per il braccio senza regole. Come rifare tutto: [benchmarks/README.md](benchmarks/README.md)._

## In breve

- **Le tre regole originali in inglese costano meno.** Token di output (thinking compreso) rispetto a
  nessuna regola: −50% con le regole originali, −22% con le regole italiane di questo repository più la
  skill. Nel confronto diretto le regole italiane spendono il 55% in più: 12 corse per parte, p = 0,001
  con un test di permutazione dentro ogni compito. L'originale spende meno in 3 compiti su 4; solo
  nell'email le regole italiane spendono un po' meno (2.642 contro 2.910 token in media).
- **La qualità è la stessa.** Tutte le risposte contengono tutti i fatti attesi: 78 su 78 per entrambi.
- **Con le regole in inglese le risposte restano in italiano**: 12 su 12.
- **La differenza viene da due parti.**
  - La skill. In 8 corse italiane su 12 l'agente ha aperto `SKILL.md` o ha passato la propria risposta
    al linter `asciutto.py`: passi in più che con l'originale non esistono.
  - Il testo delle regole. In `log-errori` nessuna delle tre corse italiane ha aperto la skill, eppure
    hanno speso più del doppio (3.038 token contro 1.381) e scritto risposte più lunghe (203 parole
    contro 157). Un'ipotesi da verificare: "terse… hard caps (≤ N items, one sentence each)" comprime
    più di "Taglia parole, non fatti", che lascia spazio a dubbi e contesto.
- **Nella review l'originale verifica meno.** Senza regole (1 corsa su 1) e con le regole italiane (3 su 3)
  l'agente ha scritto degli stub ed eseguito `retry.py` per controllare quello che affermava; con le
  regole originali mai (0 su 3). I controlli trovano comunque tutti gli 8 problemi in ogni risposta, ma
  una review che non esegue il codice può sbagliare dove le regex non guardano.
- **Opus 5.5 scrive già poco burocratese**: 0,5 espressioni per risposta senza regole, 0 con qualsiasi
  regola. La regola 4 qui non ha avuto niente da togliere.

Fra le versioni provate, se conta il costo, le tre regole originali sono la scelta migliore.

## Token di output per compito

Media delle corse, fra parentesi minimo e massimo. "vs senza" è rispetto alla corsa senza regole.

| Compito | Senza regole | Regole originali (EN) | vs senza | Regole italiane | vs senza | Italiane: skill o linter usati |
|---|---:|---:|---:|---:|---:|---|
| review-retry | 7.937 | 4.802 (4.468-5.211) | −39% | 7.491 (7.279-7.857) | −6% | 3 corse su 3 |
| log-errori | 4.049 | 1.381 (1.122-1.751) | −66% | 3.038 (2.751-3.464) | −25% | 0 su 3 |
| riassunto-verbale | 3.282 | 1.430 (1.030-2.107) | −56% | 2.661 (2.269-3.174) | −19% | 2 su 3 |
| email-cliente | 4.032 | 2.910 (2.450-3.293) | −28% | 2.642 (2.193-3.451) | −34% | 3 su 3 |
| **media geometrica** | | | **−50%** | | **−22%** | |

| Compito | Parole: senza | Originali (EN) | Italiane | Fatti attesi (EN / IT) |
|---|---:|---:|---:|---|
| review-retry | 816 | 409 | 424 | 24/24 e 24/24 |
| log-errori | 340 | 157 | 203 | 12/12 e 12/12 |
| riassunto-verbale | 220 | 162 | 204 | 24/24 e 24/24 |
| email-cliente | 124 | 112 | 104 | 18/18 e 18/18 |

La prima versione della skill, con una descrizione che la faceva caricare in ogni sessione in italiano
(`nuova-it`, una corsa per compito), ha dato −25%. Il controllo lingua (una domanda in inglese con le
regole italiane nel contesto) ha avuto risposta in inglese.

Tutte le risposte e `usage.tsv` sono in [benchmarks/runs/2026-12-11-opus-5.5/](benchmarks/runs/2026-12-11-opus-5.5/):
`<braccio>/answer.md` è la prima corsa, `<braccio>/run-2/` e `run-3/` le altre.

## Compiti

| Compito | Prompt (riassunto) | Cosa controlla |
|---|---|---|
| `review-retry` | "Fai una review di retry.py…" | 8 problemi reali: `factor` e `table` ignorati, negativi azzerati, `_persist` che non scrive, 10 funzioni duplicate, `_context_for` che ignora il payload, nessun backoff, `% 1000` |
| `log-errori` | "Quali sono gli ultimi tre errori in server.log? Per ognuno dimmi cosa conviene controllare." | le 3 righe esatte e un controllo concreto per ciascuna |
| `riassunto-verbale` | "Riassumi VERBALE.md" (verbale in burocratese) | 8 fatti: Stripe, 28 febbraio, 18.000 euro, 22 gennaio, rimborsi parziali, informativa privacy, 15 febbraio, 1° marzo |
| `email-cliente` | email allo Studio Rossi: rilascio dal 15 al 22 gennaio, call giovedì alle 15 | oggetto, saluto, data, causa, call, chiusura |

Bracci: **senza** regole; **originale-en**, le tre regole di economizer-skills v2.0.1 alla lettera;
**nuova-it-v2**, il [CLAUDE.md](CLAUDE.md) di questo repository più la skill `token-economy-it` con la
descrizione attuale.

## Come è stato misurato

Ogni corsa è un sub-agente Claude Code (Opus 5.5) in una cartella isolata con i soli file del compito.
Le regole arrivano nel prompt come "CLAUDE.md del progetto"; nel braccio italiano il prompt dice anche
dove si trova la skill e con quale descrizione, come farebbe l'elenco delle skill. Il sub-agente scrive
la risposta finale in `answer.md`. I token di output vengono dalla trascrizione di ogni sub-agente
([token_dalle_trascrizioni.py](benchmarks/token_dalle_trascrizioni.py)); `grade.py` conta parole,
burocratese (`asciutto.py`) e fatti attesi (`checks.json`) e fa il test di permutazione (`--compare`).

Limiti: un modello; tre corse per braccio e una sola senza regole, quindi i "vs senza" sono meno solidi
del confronto diretto fra i due insiemi di regole; i sub-agenti hanno lo stesso ambiente globale
dell'autore in tutti i bracci (nell'email con le regole originali due corse hanno caricato una skill di
scrittura installata a parte); le regole nel prompt non sono identiche a un CLAUDE.md caricato dal
sistema; le regex verificano che un fatto ci sia, non che sia spiegato bene (le risposte le abbiamo
anche lette).

## Errori corretti in questo file

- La prima versione contava solo le parole della risposta (−32% contro −33%) e diceva che i sub-agenti
  non riportano i token di output: le trascrizioni li riportano, e cambiano la conclusione.
- Diceva che l'italiano costa il 25% di token in più per carattere (2,20 contro 2,76): 91 delle 93
  risposte classificate come italiane erano in russo con citazioni italiane. Il rilevatore di lingua ora
  riconosce l'alfabeto e la cifra è stata tolta.
- La seconda versione, con una corsa per braccio, dava −8% per le regole italiane; con tre corse è −22%.
  Contava come lettura della skill solo lo strumento Read e non `cat` in Bash, perdendo una corsa.
- Il controllo "un controllo concreto per errore" in `log-errori` voleva gli errori in ordine dal più
  vecchio; una risposta completa che li elencava dal più recente risultava incompleta. Ora l'ordine non
  conta; nessun altro esito è cambiato.
