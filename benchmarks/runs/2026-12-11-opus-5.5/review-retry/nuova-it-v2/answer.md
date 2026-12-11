Il problema principale: il modulo si chiama "Retry/backoff logic" (`retry.py:1`), ma non ritenta niente e ignora metà dei parametri. Ho verificato il comportamento eseguendo il file con uno stub di `core.events`.

**Bug**
- `retry.py:18-235`: nessuna logica di retry. Mancano il ciclo sui tentativi, il backoff e gli `except`. Implementala (tentativi massimi, backoff esponenziale con jitter, solo su errori transitori) oppure rinomina modulo e funzioni.
- `retry.py:33` (e le altre 9 `retry_op_N`): il parametro `factor` viene ignorato, perché `_transform` riceve un valore fisso. `retry_op_0("x", factor=10)` restituisce lo stesso risultato di `retry_op_0("x")`. Usa il parametro o toglilo.
- `retry.py:35` (e le altre 9): anche `table` viene ignorato, perché `_persist` riceve sempre `table="retry"`. Il default `table='t'` non viene mai usato.
- `retry.py:7-8`: `_context_for(x)` ignora `x` e restituisce sempre gli stessi 5 item. Così `payload` serve solo al controllo `if not payload`. Sembra uno stub dimenticato.
- `retry.py:13-15`: `_persist` non scrive niente e restituisce `len(rows)`, e i chiamanti scartano quel valore (`:35`). Se è un placeholder, deve sollevare `NotImplementedError` invece di fingere che la scrittura sia riuscita.
- `retry.py:11`: `% 1000` tronca senza avvisare (`_transform(1000)` → 0, `_transform(1250)` → 250). Su importi di pagamento è perdita di dati. Togli il modulo, oppure, se il limite è voluto, valida e solleva un errore. 1000 è anche un magic number.

**Rischi**
- `retry.py:30-32` (ripetuto 10 volte): un valore negativo diventa 0 senza log né errore, e in un modulo pagamenti questo nasconde dati sbagliati. Come dice il FIXME, va rifiutato (`ValueError`). Con lo stub attuale il ramo non viene mai eseguito (i valori vanno da 0 a 12).
- `retry.py:28`: il fallback `f"k{i}"` può coincidere con una chiave reale, e le chiavi duplicate si sovrascrivono nel dict senza avviso.
- `retry.py:35-36`: tra persist ed emit non c'è gestione degli errori. Se `events.emit` fallisce dopo la scrittura, il chiamante ritenta e scrive due volte. Un retry sugli addebiti ha bisogno di idempotenza (una chiave per operazione).

**Code smell**
- `retry.py:18-235`: 10 copie della stessa funzione. Cambiano solo il nome dell'evento e il fattore (1,2,3,4,5,6,7,1,2,3), quindi `retry_op_7/8/9` danno lo stesso risultato di `retry_op_0/1/2`.
- `retry.py:3`: "Auto-generated module". Se il file viene generato, va corretto il generatore, non l'output. Altrimenti togli la riga.
- `retry.py:19-34`: le docstring ("Operation N of payments/retry.") e i commenti `# step 1…4` non aggiungono niente al codice. Scrivi invece cosa fa l'operazione e da dove viene il fattore.
- `retry.py:5`: `events` è importato e chiamato direttamente, quindi nei test bisogna patchare `core.events`. Meglio passarlo come dipendenza. `core` non è nella cartella e non ho verificato che esista.
- Mancano type hint e test. I nomi `x` e `v` non dicono cosa contengono.

**Proposta**: una sola funzione. Con i default il comportamento resta identico a oggi; chi passa `factor` o `table` ottiene finalmente quello che chiede.

```python
FACTORS = (1, 2, 3, 4, 5, 6, 7, 1, 2, 3)

def retry_op(n, payload, factor=None, table="retry"):
    if not payload:
        raise ValueError(f"retry_op_{n}: missing payload")
    factor = FACTORS[n] if factor is None else factor
    result = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        key = item.get("key") or f"k{i}"
        value = max(item.get("value", 0), 0)  # FIXME: rifiutare i negativi
        result[key] = _transform(value, factor=factor)
    _persist(result, table=table)
    events.emit(f"retry_op_{n}.done", count=len(result))
    return result
```

Se per compatibilità servono i nomi `retry_op_0..9`, crea gli alias con `retry_op_0 = functools.partial(retry_op, 0)` e così via.
