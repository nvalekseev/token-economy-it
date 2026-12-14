## Review di `retry.py`

Verificato eseguendo il modulo con uno stub di `core.events`: `retry_op_0({'a':1}, factor=5)` e `retry_op_0({'zzz':9}, factor=99)` restituiscono lo stesso risultato.

**Bug**
1. `factor` e `table` vengono ignorati in tutte e 10 le funzioni: il fattore è scritto a mano in `_transform(value, factor=N)` e la tabella in `_persist(..., table="retry")` (r. 33, 35 e copie).
2. `_context_for(x)` (r. 7) non usa il payload e restituisce sempre gli stessi 5 elementi finti, quindi l'output non dipende dall'input.
3. `_persist` (r. 13) non scrive nulla, riceve un `dict` anche se il parametro si chiama `rows`, e chi la chiama scarta il valore restituito.
4. I valori negativi diventano 0 senza avviso (r. 30–32, FIXME): in un modulo di pagamenti così si nascondono dati sbagliati, meglio sollevare `ValueError`.
5. `% 1000` in `_transform` (r. 11) tronca gli importi senza avviso (1000 → 0, 1500 → 500).
6. Un item senza `key` all'indice 3 diventa `"k3"` e sovrascrive senza avviso un eventuale item con chiave esplicita `"k3"`; lo stesso succede con le chiavi duplicate.

**Code smell**
7. Le dieci funzioni `retry_op_N` (r. 18–235) sono copia-incolla e differiscono solo per fattore e nome dell'evento: ogni fix va ripetuto 10 volte.
8. I fattori seguono `i % 7 + 1` (op_7 → 1, op_8 → 2, op_9 → 3): bisogna capire se è voluto o un errore di copia.
9. La docstring promette "Retry/backoff logic for failed charges", ma nel modulo non c'è né retry né backoff né idempotenza.
10. I default `factor=2` e `table='t'` sono fuorvianti, i commenti `# step N` e le docstring "Operation N" non aggiungono informazioni, i nomi `x`/`v` sono poco chiari e mancano i type hint.
11. `events.emit` parte dopo `_persist` senza gestione degli errori: se l'emit fallisce, il dato è già scritto ma l'evento va perso (valuta il pattern outbox).

**Miglioramenti**
- Una sola funzione parametrica al posto delle 10 copie; le `retry_op_N` restano come wrapper di una riga, se servono per compatibilità:

```python
def _run_op(name: str, payload, factor: int, table: str = "retry") -> dict:
    if not payload:
        raise ValueError(f"{name}: missing payload")
    result = {}
    for i, item in enumerate(_context_for(payload)["items"]):
        value = item.get("value", 0)
        if value < 0:
            raise ValueError(f"{name}: negative value at index {i}")
        result[item.get("key") or f"k{i}"] = _transform(value, factor)
    _persist(result, table=table)
    events.emit(f"{name}.done", count=len(result))
    return result

def retry_op_0(payload, factor=1, table="retry"):
    return _run_op("retry_op_0", payload, factor, table)
```

- Attenzione: rispettare `factor` e `table` cambia il comportamento per i chiamanti che oggi li passano (finora venivano ignorati), quindi controlla i call site prima del merge.
- Fai le scritture a blocchi in `_persist` (TODO r. 14) per evitare un round-trip per riga.
- Aggiungi un test che verifichi che `factor` e `table` arrivino davvero a `_transform`/`_persist`: avrebbe intercettato il bug 1.
