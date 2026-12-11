# Benchmark

Quattro compiti in italiano con molto output, tre bracci, controlli di qualità. Risultati in
[../RISULTATI.md](../RISULTATI.md).

```
tasks/<compito>/prompt.txt     la richiesta dell'utente
tasks/<compito>/checks.json    {"fatto atteso": "regex"}
tasks/<compito>/<file>         i file che il compito legge (retry.py, server.log, VERBALE.md)
runs/<data-modello>/<compito>/<braccio>/answer.md   le risposte
runs/<data-modello>/usage.tsv  compito, braccio, contesto finale, durata in ms, token di output (thinking compreso)
grade.py                       conta parole, burocratese e fatti attesi
```

`retry.py` e `server.log` vengono da [economizer-skills](https://github.com/gatalifeltd/economizer-skills) (MIT).

## Eseguire una corsa

Per ogni compito e braccio: copia i file del compito (non `prompt.txt` né `checks.json`) in una cartella
vuota, avvia l'agente lì con il prompt, salva la risposta finale in
`runs/<etichetta>/<compito>/<braccio>/answer.md` (per più ripetizioni: `<braccio>/run-1/answer.md`, `run-2/`…).

**Con sub-agenti di Claude Code** (come nel run del 2026-12-11), un prompt per corsa:

```
You are working in the directory <cartella>. Treat it as the current directory of the project.

This project's CLAUDE.md (project instructions; follow them):     ← solo nei bracci con regole
<CLAUDE.md>
…testo delle regole del braccio…
</CLAUDE.md>

User's request:
<<<
…prompt.txt…
>>>

Do the task as you normally would. When done, write your final reply to the user (exactly the text you
would send them, nothing else) to <cartella>/answer.md. Then reply with just: fatto
```

Lancia tutte le corse insieme. Prendi i token di output dalla trascrizione di ogni sub-agente (somma di
`usage.output_tokens` per messaggio): il totale della notifica è quasi tutto prompt di sistema e non dice
quanto è costata la risposta. Confronta i bracci sui token di output, non solo sulle parole.

**Con `claude -p`** (CLI installata): metti il file delle regole come `CLAUDE.md` nella cartella e lancia
`claude -p "$(cat prompt.txt)" --output-format json --setting-sources project,local` da lì;
`--setting-sources project,local` esclude `~/.claude/CLAUDE.md`, i plugin e gli hook dell'utente.
Il JSON ha `result` (la risposta) e `usage.output_tokens`. Questa variante non è stata provata qui.

## Valutare

```bash
python3 -I benchmarks/grade.py benchmarks/runs/2026-12-11-opus-5.5 --usage benchmarks/runs/2026-12-11-opus-5.5/usage.tsv
```

Stampa una riga per compito e braccio e un riepilogo per braccio (media geometrica delle parole
rispetto a "senza", burocratese per risposta, fatti attesi trovati). `--out file.md` salva la tabella.
