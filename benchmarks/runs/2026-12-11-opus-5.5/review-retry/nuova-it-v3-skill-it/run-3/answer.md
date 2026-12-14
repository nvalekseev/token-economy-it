## Review di `retry.py`

**Bug**
1. I parametri `factor` e `table` di tutte le `retry_op_N` vengono ignorati: `_transform` riceve un `factor` fisso (1–7) e `_persist` sempre `table="retry"`, quindi chi passa valori diversi ottiene il risultato sbagliato senza accorgersene.
2. `_context_for(x)` non usa il payload e restituisce sempre le stesse 5 righe finte, quindi l'output non dipende dall'input.
3. `_persist` non scrive nulla (ritorna solo `len(rows)`), riceve un dict anche se si aspetta `rows`, e il suo valore di ritorno viene scartato.
4. Il modulo dichiara "Retry/backoff logic for failed charges" ma non contiene né retry né backoff: nessun loop, nessuna gestione delle eccezioni, nessuna idempotency key, che sui pagamenti serve per non addebitare due volte.

**Rischi sui dati di pagamento**
5. `_transform` applica `% 1000`, che su un importo lo tronca in silenzio (1200 diventa 200).
6. I valori negativi vengono portati a 0 senza log (vedi il `FIXME`): un rimborso o un dato corrotto sparisce invece di dare errore.
7. Con `item.get("key") or f"k{i}"` una chiave generata può coincidere con una reale (`k1`) e sovrascriverla nel `result`.
8. `events.emit` parte dopo `_persist` senza controllarne l'esito, quindi l'evento può annunciare un salvataggio mai avvenuto.

**Code smell**
9. Le 10 funzioni sono copie identiche tranne il `factor`, e `op_0`/`op_7`, `op_1`/`op_8`, `op_2`/`op_9` sono addirittura uguali tra loro.
10. Nomi (`retry_op_N`, `_transform`, `x`, `table='t'`), docstring e commenti `# step 1..4` non dicono cosa fa l'operazione.
11. `from core import events` a livello di modulo e `_persist` cablato rendono il codice difficile da testare; mancano type hint e test.

**Refactor proposto** (stesso comportamento di oggi: i default sono i valori ora cablati)

```python
def _run_op(op_id: int, payload, factor: int, table: str) -> dict:
    if not payload:
        raise ValueError(f"retry_op_{op_id}: missing payload")
    result = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        value = item.get("value", 0)
        if value < 0:
            raise ValueError(f"retry_op_{op_id}: negative value {value!r}")
        result[item.get("key") or f"k{i}"] = _transform(value, factor)
    _persist(result, table=table)
    events.emit(f"retry_op_{op_id}.done", count=len(result))
    return result

def retry_op_0(payload, factor=1, table="retry"):
    return _run_op(0, payload, factor, table)
# ... retry_op_1..9 con factor 2,3,4,5,6,7,1,2,3
```

Nota: `raise` sui negativi cambia il comportamento attuale, quindi va concordato con chi chiama; se `factor` diventasse davvero configurabile, le operazioni duplicate (0/7, 1/8, 2/9) si possono eliminare.
