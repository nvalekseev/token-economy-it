# Punti deboli di economizer-skills e cosa cambia qui

Analisi di [gatalifeltd/economizer-skills](https://github.com/gatalifeltd/economizer-skills) v2.0.1
(11 dicembre 2026). Il lavoro originale è serio: misura prima di raccomandare e ha tolto le regole che
non funzionavano. I punti sotto sono quello che manca o si rompe, con la correzione fatta in questo repository.

## Regole e skill

**1. La skill `token-economy` è una copia del CLAUDE.md, e una skill non è il posto giusto per regole sempre attive.**
Il corpo della skill è il CLAUDE.md, titolo `# CLAUDE.md` compreso. La descrizione dice "Use during any
coding/agent task": una skill si carica su richiesta, quindi o non scatta mai o scatta ovunque. Senza
il plugin (che inietta le regole con un hook) la skill da sola fa poco.
*Qui:* le regole sempre attive arrivano dal hook o dal CLAUDE.md. La skill `token-economy-it` contiene
quello che non sta in quattro righe (forme di risposta, elenco del burocratese, linter) e scatta su
testi lunghi o per altre persone. La sua descrizione l'abbiamo ristretta dopo il benchmark, perché
caricarla costa circa 4-5 mila token di contesto.

**2. Le regole sono astratte.** "Hard caps (≤ N items…)" non dice quanto vale N; "diff-only" non dice
cosa fare quando la domanda è una spiegazione. Gli esempi stanno in EXAMPLES.md, che il modello non
vede. Lo stesso FINDINGS nota che le regole legate a un'azione concreta cambiano il comportamento e
quelle astratte no.
*Qui:* la skill ha una tabella "richiesta → forma" con esempi, per i testi lunghi. Nelle regole sempre
attive, invece, una prima versione con limiti più dettagliati (domanda chiusa in 1-3 frasi, un punto una
frase) costava di più dell'originale; la regola 2 ora riprende "≤ N punti, una frase ciascuno". Su
questo punto l'originale aveva ragione ([RISULTATI.md](RISULTATI.md)).

**3. Nessuna eccezione.** "Answer terse" vale anche per email, documentazione, post, tutorial e per
l'utente che chiede "spiegami bene". Un tetto sul numero di punti può far sparire problemi reali da
una review. Non c'è niente su avvisi di sicurezza, errori e incertezze, che non vanno tagliati.
*Qui:* l'ultima riga delle regole lascia fuori i testi per altre persone (la lunghezza la decide lo
scopo) e tiene sempre avvisi di sicurezza ed errori. Una prima versione, più lunga ("Taglia parole, non
fatti… dubbi restano sempre", nessun tetto sul numero di punti), costava di più senza trovare un fatto in
più. Il timore che il tetto faccia sparire problemi da una review non si è visto: con le regole attuali
ogni review ha riportato tutti gli 8 problemi reali.

**4. Solo inglese.** Regole, esempi e benchmark sono in inglese. Per l'italiano mancano due cose:
il gonfiore ha forme proprie (formule da chatbot come "Certo! Ecco…",
burocratese come "al fine di", "effettuare", "procedere a", "andiamo a vedere"); e c'è il rischio di
tradurre termini tecnici, nomi e messaggi di errore o di rispondere in due lingue.
*Qui:* regola 4, tabella del burocratese, sezione "lingua, codice e termini", linter `asciutto.py`,
benchmark su compiti in italiano e un controllo che le regole in italiano non cambino la lingua di una
risposta a una domanda in inglese.

## Misure

**5. La qualità non è misurata dove si dichiara il risparmio.** La serie 3 (compiti con molto output,
−19%) non ha controlli: i `verify.sh` esistono solo nella serie 1. Lo slogan "without making it dumber"
non ha un numero dietro: una review più corta potrebbe trovare meno problemi e nessuno lo conta.
*Qui:* ogni compito ha `checks.json` con i fatti che la risposta deve contenere (i problemi reali di
`retry.py`, le date e le cifre del verbale, le parti dell'email) e `grade.py` li conta accanto alla lunghezza.

**6. Fixture sintetiche.** `retry.py` e `ledger.py` sono 10 funzioni generate quasi identiche. Va bene
per contare token, poco per giudicare una review o un riassunto.
*Qui:* `retry.py` resta (ha problemi veri e verificabili), ma ci sono anche un verbale aziendale in
burocratese, un log e un'email per un cliente.

**7. Campioni piccoli.** 2-3 ripetizioni per cella: nessun agente da solo arriva a p < 0,05 (lo dice
FINDINGS), e su Sonnet il costo della sessione sale del 2%. La serie 4 è un utente, una macchina, un
prima/dopo senza controllo.
*Qui:* non risolto. Il nostro benchmark è ancora più piccolo (1 ripetizione per cella, un solo modello)
e lo diciamo in [RISULTATI.md](RISULTATI.md), con i comandi per aggiungere ripetizioni.

**8. Prezzi e rapporti fissi nel codice.** `PRICE` in `measure.py` è la tabella di un modello, da
modificare a mano ("edit it for yours"). `CHARS_PER_TOKEN = 3.5` vale per ogni lingua e per il codice.
*Qui:* `--prices` da riga di comando; la sezione lingua usa i veri `output_tokens` delle risposte di solo
testo invece di una stima fissa.

**9. Il thinking è più della metà dell'output** (58% secondo FINDINGS) e nessuna regola lo tocca; il
PLAYBOOK lo cita come leva non misurata.
*Qui:* non risolto; un file di regole non può cambiarlo, serve `effortLevel`.

## Codice

**10. `token-audit` funziona solo dentro il plugin.** Lo script è a `<skill-dir>/../../tools/measure.py`:
copiando la skill in `~/.claude/skills/` il percorso non esiste.
*Qui:* `measure.py` e `asciutto.py` stanno in `skills/token-audit-it/scripts/`.

**11. Il hook `rules` cerca una frase inglese esatta.** Se il CLAUDE.md contiene le regole tradotte o
riformulate, il marker non c'è e le regole arrivano due volte.
*Qui:* il marker è la frase della regola 1 italiana; il README dice di non tenere entrambi i plugin.

**12. Il hook `read` vede solo `cat file` e scrive lo stato senza lock.** Non vede `head -n 5000`,
`sed -n '1,900p'`, `less`, `bat`. Lo stato è un JSON riscritto da ogni chiamata: con più Read nello
stesso messaggio (che il PLAYBOOK consiglia) i processi scrivono insieme e lo stato si corrompe o perde
letture. I file di stato in `/tmp` non vengono mai cancellati.
*Qui:* lock con `fcntl`, scrittura atomica (`os.replace`), head/tail/sed/bat/nl/less/more riconosciuti,
file più vecchi di 7 giorni cancellati. Test con 12 Read parallele.

**13. La nuova misura dopo 14 giorni si affida alla memoria.** Nessun promemoria.
*Qui:* la skill propone al proprietario un'attività pianificata, se l'ambiente le supporta.

**14. Piccolezze.** `datetime.utcnow()` è deprecato; le sessioni sotto `/tmp` vengono saltate senza dirlo.
*Qui:* `datetime.now(timezone.utc)`; l'audit conta le sessioni saltate e `--include-tmp` le legge.
