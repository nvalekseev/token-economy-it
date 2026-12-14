# token-economy-it

[![CI](https://github.com/nvalekseev/token-economy-it/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/nvalekseev/token-economy-it/actions/workflows/ci.yml)

Economia dei token per agenti di codice che lavorano in italiano: Claude Code, Cursor, Codex.

Deriva da [gatalifeltd/economizer-skills](https://github.com/gatalifeltd/economizer-skills): ne tiene le
tre regole misurate e lo script di audit, ne corregge i punti deboli ([ANALISI.md](ANALISI.md)) e
aggiunge quello che serve per l'italiano.

## Le regole

Il testo che arriva in ogni sessione ([CLAUDE.md](CLAUDE.md)):

```
1. Dagli output dei tool tieni solo i campi che servono; mai log o file interi nella risposta.
2. Rispondi asciutto e strutturato, con limiti rigidi (≤ N punti, una frase ciascuno, per il codice solo il diff).
3. Non ripetere il contesto e non citare blocchi lunghi: rimanda, non ricopiare.
4. In italiano niente formule né burocratese ("Certo!", "Spero sia utile", "al fine di", "effettuare"); codice, termini tecnici ed errori restano in originale.

Testi per altre persone (email, doc, post): la lunghezza la decide lo scopo. Avvisi di sicurezza ed errori restano sempre.
```

Le regole 1-3 riprendono l'originale quasi alla lettera, compreso il tetto "≤ N punti". La 4 e la frase
finale sono nuove. Una versione precedente, con limiti più dettagliati e "Taglia parole, non fatti… dubbi
restano sempre", costava il 29% in più senza trovare un fatto in più ([RISULTATI.md](RISULTATI.md)).

## Cosa c'è

| Parte | Cosa fa |
|---|---|
| [`CLAUDE.md`](CLAUDE.md), [`AGENTS.md`](AGENTS.md), [`.cursor/rules/`](.cursor/rules/token-economy-it.mdc) | le regole per Claude Code, Codex e Cursor (stesso testo) |
| [`hooks/`](hooks/economy.py) | mette le regole in ogni sessione e sub-agente; segnala letture intere di file lunghi e letture ripetute |
| [`skills/token-economy-it`](skills/token-economy-it/SKILL.md) | forme di risposta, tabella del burocratese, lingua e termini tecnici, quando non accorciare |
| [`asciutto.py`](skills/token-economy-it/scripts/asciutto.py) | linter dell'italiano: trova formule, burocratese e riempitivi in una bozza |
| [`skills/token-audit-it`](skills/token-audit-it/SKILL.md) | misura dove vanno token e soldi su questa macchina, con una sezione sulle risposte in italiano, e guida le modifiche |
| [`benchmarks/`](benchmarks/) | quattro compiti in italiano con controlli di qualità |

## Cosa abbiamo misurato

Su Claude Opus 5.5, quattro compiti in italiano, tre corse per compito ([RISULTATI.md](RISULTATI.md)).
**Sui token di output, quelli che si pagano (thinking compreso), queste regole tagliano il 45% rispetto a
nessuna regola; le tre regole originali in inglese il 50%.** La differenza fra le due sta nel rumore
(p = 0,38), e la qualità è la stessa: tutti i fatti attesi in tutte le risposte, 78 su 78. La versione
precedente di queste regole tagliava solo il 22%. Nella review, con queste regole l'agente verifica
ancora eseguendo il codice (2 corse su 3), con l'originale no.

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
