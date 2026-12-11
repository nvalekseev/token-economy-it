# token-economy-it

Economia dei token per agenti di codice che lavorano in italiano: Claude Code, Cursor, Codex.

Deriva da [gatalifeltd/economizer-skills](https://github.com/gatalifeltd/economizer-skills): ne tiene le
tre regole misurate e lo script di audit, ne corregge i punti deboli ([ANALISI.md](ANALISI.md)) e
aggiunge quello che serve per l'italiano.

## Le regole

Il testo che arriva in ogni sessione ([CLAUDE.md](CLAUDE.md)):

```
1. Dagli output dei tool tieni solo i campi che servono; non ricopiare log o file interi.
2. Rispondi asciutto e strutturato: prima la risposta; domanda chiusa in 1-3 frasi; un punto, una frase; per il codice solo il diff.
3. Non ripetere il contesto e non citare blocchi lunghi: rimanda a file:riga.
4. In italiano niente formule né burocratese ("Certo!", "Spero sia utile", "al fine di", "effettuare", "andiamo a vedere"); codice, termini tecnici ed errori restano in originale.

Taglia parole, non fatti: se l'utente chiede dettagli o il testo è per altre persone (doc, email, post), la lunghezza la decide lo scopo; avvisi di sicurezza, errori e dubbi restano sempre.
```

Le regole 1-3 sono quelle dell'originale, con limiti concreti al posto di "≤ N items". La 4 e la frase
finale sono nuove.

## Cosa c'è

| Parte | Cosa fa |
|---|---|
| [`CLAUDE.md`](CLAUDE.md), [`AGENTS.md`](AGENTS.md), [`.cursor/rules/`](.cursor/rules/token-economy-it.mdc) | le regole per Claude Code, Codex e Cursor (stesso testo) |
| [`hooks/`](hooks/economy.py) | mette le regole in ogni sessione e sub-agente; segnala letture intere di file lunghi e letture ripetute |
| [`skills/token-economy-it`](skills/token-economy-it/SKILL.md) | forme di risposta, tabella del burocratese, lingua e termini tecnici, quando non accorciare |
| [`asciutto.py`](skills/token-economy-it/scripts/asciutto.py) | linter dell'italiano: trova formule, burocratese e riempitivi in una bozza |
| [`skills/token-audit-it`](skills/token-audit-it/SKILL.md) | misura dove vanno token e soldi su questa macchina, anche per lingua, e guida le modifiche |
| [`benchmarks/`](benchmarks/) | quattro compiti in italiano con controlli di qualità |

## Cosa abbiamo misurato

Su Claude Opus 5.5, quattro compiti in italiano, una ripetizione ([RISULTATI.md](RISULTATI.md)).
Tutte le risposte, con e senza regole, contengono tutti i fatti attesi (26 su 26). Il testo finale si
accorcia di circa un terzo con qualsiasi versione delle regole. **Sui token di output, quelli che si
pagano (thinking compreso), le tre regole originali in inglese tagliano il 39%, queste regole italiane
solo l'8%.** Con una ripetizione il rumore è grande, ma l'originale ha speso meno in tutti e quattro i
compiti: per ora, se conta il costo, le tre regole originali restano la scelta misurata. Le regole in
italiano non fanno rispondere in italiano a una domanda in inglese.

## Installazione

Installa un solo formato per strumento, e non insieme al plugin originale `token-economy`: le regole
arriverebbero due volte.

**Claude Code (plugin).** Il repository è privato: serve l'accesso git a GitHub con l'account che lo vede.

```
/plugin marketplace add nvalekseev/token-economy-it
/plugin install token-economy-it@token-economy-it
```

Il plugin aggiunge le regole a ogni sessione e sub-agente (salta se il `CLAUDE.md` del progetto le ha
già), le note sulle letture e le due skill. Gli hook richiedono `python3`.

**Solo le regole.** Copia [`CLAUDE.md`](CLAUDE.md) nella radice del progetto o in `~/.claude/CLAUDE.md`.
Una sessione ripresa da prima della modifica usa il testo vecchio.

**Cursor.** Copia [`.cursor/rules/token-economy-it.mdc`](.cursor/rules/token-economy-it.mdc) in `.cursor/rules/`.

**Codex.** Copia [`AGENTS.md`](AGENTS.md) nella radice del progetto o in `~/.codex/AGENTS.md`.

## Controllare un testo

```bash
python3 -I skills/token-economy-it/scripts/asciutto.py bozza.md
python3 -I skills/token-economy-it/scripts/asciutto.py --list      # le espressioni cercate
```

## Misurare

```bash
python3 -I skills/token-audit-it/scripts/measure.py audit                 # ultimi 14 giorni
python3 -I skills/token-audit-it/scripts/measure.py audit --marker "Dagli output dei tool"
python3 -I skills/token-audit-it/scripts/measure.py replay                # finestra di compattazione
```

Legge le trascrizioni locali in `~/.claude/projects` e stampa solo aggregati. Con un modello diverso da
quello della tabella prezzi, passa `--prices input,write5m,write1h,read,output` in $/MTok. Le leve oltre
le regole (finestra di compattazione, tool e plugin inutilizzati, cache TTL) sono spiegate nel
[PLAYBOOK dell'originale](https://github.com/gatalifeltd/economizer-skills/blob/main/PLAYBOOK.md).

## Contribuire

Le regole si modificano solo in [`CLAUDE.md`](CLAUDE.md), il linter solo in
`skills/token-economy-it/scripts/asciutto.py`; poi `python3 -I scripts/sync.py` copia tutto.
La CI fallisce se le copie divergono. Test: `python3 -I tests/test_hooks.py` e `python3 -I tests/test_asciutto.py`.
Se cambi il testo delle regole, ripeti il benchmark: piccole modifiche a un file di regole si vedono nei numeri.

## Licenza

[MIT](LICENSE). Contiene codice e fixture di economizer-skills (MIT, © 2026 gatalifeltd).
