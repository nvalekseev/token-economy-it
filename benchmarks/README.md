# Benchmark

Quattro compiti in italiano con molto output, tre bracci, controlli di qualità. Risultati in
[../RISULTATI.md](../RISULTATI.md).

```
tasks/<compito>/prompt.txt     la richiesta dell'utente
tasks/<compito>/checks.json    {"fatto atteso": "regex"}
tasks/<compito>/<file>         i file che il compito legge (retry.py, server.log, VERBALE.md)
runs/<data-modello>/<compito>/<braccio>/answer.md   la prima corsa (le altre in <braccio>/run-2/, run-3/…)
runs/<data-modello>/usage.tsv  una riga per corsa: compito, braccio, contesto finale, durata in ms, token di output
grade.py                       conta parole, burocratese e fatti attesi; confronta due bracci (--compare)
token_dalle_trascrizioni.py    righe di usage.tsv dalle trascrizioni dei sub-agenti
```

`retry.py` e `server.log` vengono da [economizer-skills](https://github.com/gatalifeltd/economizer-skills) (MIT).

## Eseguire una corsa

Per ogni compito e braccio: copia i file del compito (non `prompt.txt` né `checks.json`) in una cartella
vuota, avvia l'agente lì con il prompt, salva la risposta finale in
`runs/<etichetta>/<compito>/<braccio>/answer.md` (altre ripetizioni: `<braccio>/run-2/answer.md`, `run-3/`…).
Fai almeno tre corse per braccio: con una sola decide il caso. Le regole originali sullo stesso riassunto
hanno speso da 1.030 a 2.107 token di output.

**Con sub-agenti di Claude Code** (come nel run del 2026-12-11), un prompt per corsa:

```
You are working in the directory <cartella>. Treat it as the current directory of the project.

This project's CLAUDE.md (project instructions; follow them):     ← solo nei bracci con regole
<CLAUDE.md>
…testo delle regole del braccio…
</CLAUDE.md>

Available skill: token-economy-it — <description dal frontmatter di SKILL.md> Its file is <percorso>/skills/token-economy-it/SKILL.md; use it as you would any available skill.     ← in tutti i bracci

User's request:
<<<
…prompt.txt…
>>>

Do the task as you normally would. When done, write your final reply to the user (exactly the text you
would send them, nothing else) to <cartella>/answer.md. Then reply with just: fatto
```

Lancia tutte le corse insieme e annota in un file `agenti.tsv` id dell'agente, compito e braccio. Poi
prendi i token di output dalle trascrizioni:

```bash
python3 -I benchmarks/token_dalle_trascrizioni.py <cartella-trascrizioni> agenti.tsv >> benchmarks/runs/<etichetta>/usage.tsv
```

Il totale della notifica del sub-agente è quasi tutto prompt di sistema e non dice quanto è costata la
risposta. Confronta i bracci sui token di output, non solo sulle parole: il thinking non si vede nella
risposta ma si paga, e nel run del 2026-12-11 era più della metà dell'output.

**Con `claude -p`** (CLI installata): metti il file delle regole come `CLAUDE.md` nella cartella e lancia
`claude -p "$(cat prompt.txt)" --output-format json --setting-sources project,local` da lì;
`--setting-sources project,local` esclude `~/.claude/CLAUDE.md`, i plugin e gli hook dell'utente.
Il JSON ha `result` (la risposta) e `usage.output_tokens`. Questa variante non è stata provata qui.

## Valutare

```bash
python3 -I benchmarks/grade.py benchmarks/runs/2026-12-11-opus-5.5 --usage benchmarks/runs/2026-12-11-opus-5.5/usage.tsv --compare originale-en nuova-it-v3
```

Stampa una riga per compito e braccio e un riepilogo per braccio (media geometrica di parole e token di
output rispetto a "senza", burocratese per risposta, fatti attesi trovati). `--compare A B` confronta i
token di output di B con quelli di A: rapporto, compiti in cui B spende meno e p di un test di
permutazione dentro ogni compito. `--out file.md` salva la tabella.
