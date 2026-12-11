**Review di `retry.py`**

Ho letto il codice senza eseguirlo, perché il modulo `core` non è nel progetto.

**Bug e rischi, dal più grave**
1. I parametri `factor` e `table` non vengono usati: ogni funzione ha il factor scritto nel codice e `table="retry"`, quindi un valore passato dal chiamante viene scartato senza errori (righe 18, 33, 35 e le stesse righe nelle altre funzioni).
2. `_context_for(x)` non usa il suo argomento e restituisce sempre gli stessi dati, quindi l'output non dipende da `payload`, che serve solo per il controllo `if not payload` (righe 7-8).
3. `_persist` non salva niente e il suo valore di ritorno non viene usato, quindi l'evento `.done` parte anche se non è stato scritto nulla (righe 13-15, 35-36).
4. `_transform` applica `% 1000`, quindi in un modulo di pagamenti un importo da 1000 in su viene troncato senza avvisi (riga 11).
5. Un valore negativo diventa 0 e un valore mancante diventa 0, quindi un dato di addebito sbagliato passa invece di dare errore (riga 29, FIXME alla riga 31).
6. Le chiavi possono collidere: con chiavi duplicate o con il fallback `f"k{i}"` una voce sovrascrive l'altra in `result` e `count` esce più basso del reale (riga 28).
7. I factor sono sospetti: da op_0 a op_6 vanno da 1 a 7, poi op_7, op_8 e op_9 ripartono da 1, 2, 3, il che sembra un errore di copia-incolla e va verificato (righe 187, 209, 231).

**Code smell**
1. Ci sono dieci funzioni identiche, circa 220 righe, che cambiano solo per una costante.
2. Nome e docstring parlano di "retry/backoff", ma nel codice non ci sono retry, backoff, gestione delle eccezioni né idempotency key, che per un riaddebito sono indispensabili.
3. `retry_op_N` e "Operation N" non dicono cosa fa la funzione, e i commenti `# step 1..4` ripetono il codice.
4. `events` è importato a livello di modulo, quindi è difficile sostituirlo con un mock nei test.
5. Mancano i type hint, tra le funzioni top-level c'è una sola riga vuota invece delle due di PEP 8, e le virgolette sono miste.

**Miglioramenti**
1. Usare una sola funzione parametrizzata e, se servono i nomi pubblici, generarli da una tabella:
```python
FACTORS = [1, 2, 3, 4, 5, 6, 7, 1, 2, 3]  # verificare op_7..op_9

def run_retry_op(op_id, payload, *, table="retry"):
    if not payload:
        raise ValueError(f"retry_op_{op_id}: missing payload")
    result = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        value = item.get("value")
        if value is None or value < 0:
            raise ValueError(f"retry_op_{op_id}: invalid value at item {i}: {value!r}")
        result[item.get("key") or f"k{i}"] = _transform(value, FACTORS[op_id])
    written = _persist(result, table=table)
    events.emit(f"retry_op_{op_id}.done", count=written)
    return result
```
2. Rifiutare negativi, valori mancanti e chiavi duplicate a monte, oppure sollevare `ValueError`, invece di correggerli in silenzio.
3. Togliere `% 1000`, oppure documentare perché serve.
4. Implementare `_persist` con scrittura a batch (TODO alla riga 14) ed emettere l'evento solo dopo un salvataggio riuscito.
5. Se il modulo deve davvero ritentare, aggiungere backoff esponenziale con jitter, un limite di tentativi e un'idempotency key per ogni addebito.
6. La docstring dice "Auto-generated", quindi la correzione va fatta nel generatore, non solo in questo file.
7. Aggiungere un test parametrizzato su `op_id`, più i casi limite: payload vuoto, valore negativo, chiave duplicata, valore da 1000 in su.
