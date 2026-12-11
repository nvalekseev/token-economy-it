**Verdetto:** `retry.py` non fa retry né backoff, ignora tre input su quattro e ripete la stessa funzione 10 volte. Va riscritto, non ritoccato.

Ho verificato i punti marcati "(verificato)" eseguendo il modulo con uno stub di `core.events`.

## Bug

1. **Nessun retry/backoff** (retry.py:1). Nessun ciclo di tentativi, nessuna attesa, nessuna gestione eccezioni: nome e docstring promettono una logica che non esiste.
2. **`factor` ignorato** (retry.py:18, :33 e analoghe). La firma ha `factor=2`, il corpo usa un letterale fisso. `retry_op_0(p, factor=99)` dà lo stesso output di `retry_op_0(p)` (verificato).
3. **`table` ignorato** (retry.py:18, :35). `_persist` riceve sempre `"retry"`; il default `'t'` è inutile e fuorviante.
4. **`payload` ignorato** (retry.py:7-8). `_context_for` restituisce dati fissi: l'output è identico per qualunque payload (verificato). Il payload serve solo al check di riga 21.
5. **`_persist` non scrive nulla** (retry.py:13-15) e il suo valore di ritorno è scartato da tutti i chiamanti. Riceve un dict: iterarlo dà solo le chiavi, quindi a implementazione fatta i valori andrebbero persi.
6. **`% 1000` in `_transform`** (retry.py:11) tronca in silenzio: 1000 → 0, 1250 → 250 (verificato). Su importi di addebito è perdita di dati.
7. **Negativi azzerati in silenzio** (retry.py:30-32, FIXME). Un importo negativo va rifiutato con errore, non portato a 0. Oggi è codice morto: `_context_for` non produce negativi.
8. **Funzioni duplicate anche nel comportamento:** `retry_op_0` = `retry_op_7`, `_1` = `_8`, `_2` = `_9` (stesso factor, verificato). O è un errore del generatore o tre funzioni sono di troppo.

## Code smell

- 10 copie della stessa funzione (retry.py:18-235): ~220 righe per 15 di logica; differiscono solo per factor e nome evento.
- "Auto-generated module" (retry.py:3): se il file è generato, le correzioni vanno nel generatore, altrimenti la prossima rigenerazione le cancella.
- Commenti `# step 1..4` e docstring "Operation N of payments/retry" ripetono il codice senza spiegare cosa fa l'operazione.
- `if not payload` (retry.py:21) rifiuta anche `{}` e `0`; se sono input validi serve `is None` o una validazione di tipo.
- `item.get("key") or f"k{i}"` (retry.py:28): la chiave di fallback `k1` può sovrascrivere un item con chiave reale `"k1"` senza avviso.
- `_persist` prima di `events.emit` senza gestione errori (retry.py:35-36): se `emit` fallisce, i dati risultano scritti ma l'evento non parte.
- TODO di riga 14: una round-trip per riga, da passare a scrittura batch.
- PEP 8: una sola riga vuota tra gli helper (retry.py:6-13), virgolette miste (`'t'` e `"..."`). Mancano type hint e logging.

## Miglioramenti

1. **Una sola funzione parametrica.** Con i default attuali il comportamento resta invariato, ma `factor` e `table` passati dal chiamante vengono rispettati:

```python
import functools

_DEFAULT_FACTORS = (1, 2, 3, 4, 5, 6, 7, 1, 2, 3)  # op_7..9 ripetono op_0..2: da confermare


def run_op(op_id, payload, factor=None, table="retry"):
    if not payload:
        raise ValueError(f"retry_op_{op_id}: missing payload")
    if factor is None:
        factor = _DEFAULT_FACTORS[op_id]
    result = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        key = item.get("key") or f"k{i}"
        value = max(item.get("value", 0), 0)  # FIXME: rifiutare i negativi upstream
        result[key] = _transform(value, factor=factor)
    _persist(result, table=table)
    events.emit(f"retry_op_{op_id}.done", count=len(result))
    return result


retry_op_0, retry_op_1, retry_op_2, retry_op_3, retry_op_4, \
    retry_op_5, retry_op_6, retry_op_7, retry_op_8, retry_op_9 = (
        functools.partial(run_op, n) for n in range(10)
    )
```

2. **Retry vero per gli addebiti:** numero massimo di tentativi, backoff esponenziale con jitter, retry solo su errori transitori (timeout, 5xx), mai su errori definitivi (carta rifiutata), idempotency key per evitare doppi addebiti.
3. **Importi:** rifiutare i negativi con un'eccezione; togliere `% 1000` o documentarne il motivo.
4. **Test minimi:** `factor` e `table` rispettati, output dipendente dal payload, negativi rifiutati, nessun doppio addebito su un retry.
