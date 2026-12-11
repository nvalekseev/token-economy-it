"""Controlla scripts/asciutto.py su frasi note. Esegui: python3 -I tests/test_asciutto.py"""
import importlib.util, os, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('asciutto', os.path.join(REPO, 'skills', 'token-economy-it', 'scripts', 'asciutto.py'))
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
fails = 0


def ids(text):
    return [h['id'] for h in A.scan(text)]


def check(name, ok):
    global fails
    fails += not ok
    print(('ok   ' if ok else 'FAIL ') + name)


SHOULD = {
    'apertura': 'Certo! Il bug è alla riga 3.',
    'ecco-intro': 'Ecco un riepilogo dei punti principali:\n- uno',
    'spero-utile': 'Il fix è pronto. Spero che questo ti sia utile!',
    'fammi-sapere': 'Fammi sapere se hai bisogno di altro.',
    'al-fine-di': 'Serve un indice al fine di velocizzare la query.',
    'nel-caso-in-cui': 'Nel caso in cui il test fallisca, riprova.',
    'effettuare': 'Bisogna effettuare una verifica del token.',
    'procedere-a': "Ora procediamo all'installazione del pacchetto.",
    'in-merito-a': 'In merito alla tua domanda sulla cache: è fredda.',
    'risulta-essere': 'Il servizio risulta essere lento.',
    'si-fa-presente': 'Si fa presente che il server è giù.',
    'importante-notare': 'È importante sottolineare che manca il test.',
    'andare-a': 'Adesso andiamo a modificare il file di config.',
    'riempitivo': 'Il modulo praticamente non fa nulla.',
    'in-quanto': 'Il test fallisce in quanto manca il mock.',
    'il-fatto-che': 'Ho rimandato, in considerazione del fatto che i test falliscono.',
    'come-detto': 'Come detto in precedenza, la cache è fredda.',
}
for pid, text in SHOULD.items():
    check(f'trova {pid}', pid in ids(text))

CLEAN = [
    'Il bug è in `billing/charge.py:142`: addebita anche importi negativi.',
    "L'utente in quanto amministratore può cancellare i progetti.",
    'Ho aggiunto un test per i rimborsi parziali.',
    'Certo che sì, funziona anche senza cache',            # "certo che" non è un\'apertura
    '```python\n# effettuare la verifica al fine di testare\nx = 1\n```',
    'Usa `procedere_al_pagamento()` per il checkout.',
    'Procedo con il deploy?',
]
for text in CLEAN:
    check(f'pulito: {text[:40]!r}', ids(text) == [])

check('lingua italiana', A.language('Il test fallisce perché manca il mock della cache e il server non risponde.') == 'it')
check('lingua inglese', A.language('The test fails because the cache mock is missing and the server does not answer.') == 'en')
check('poco testo = ?', A.language('ok') == '?')
check('russo con citazioni italiane = ru', A.language('Правило 4 запрещает формулы вроде "al fine di" и "effettuare", а также "Spero sia utile" и "che il test è".') == 'ru')
s = A.summary('Al fine di verificare, si fa presente che il test va. Spero sia utile.')
check('summary: conteggi senza testo', s['hits'] == 3 and 'match' not in str(s) and s['chars_saved'] > 0)
sys.exit(1 if fails else 0)
