Il modulo non fa né retry né backoff e ignora quasi tutti i suoi parametri: conviene riscriverlo, non ritoccarlo. Ho verificato il comportamento eseguendolo con uno stub di `core.events`.

**Bug**
1. `factor` viene ignorato: ogni funzione passa a `_transform` un valore fisso (retry.py:33, 55, 77, …, 231), quindi `retry_op_0(p, factor=99)` restituisce lo stesso risultato di `retry_op_7(p)`.
2. Anche `table` viene ignorato: `_persist` riceve sempre `table="retry"` (retry.py:35 e le righe analoghe), e il default `'t'` non serve.
3. `_context_for` ignora l'argomento e restituisce dati fissi (retry.py:7-8): l'output non dipende dal payload, che serve solo per il controllo `if not payload`.
4. `_persist` non scrive nulla e restituisce `len(rows)` (retry.py:13-15), che i chiamanti scartano; riceve un dict ma il parametro si chiama `rows`, e iterandolo si otterrebbero solo le chiavi.
5. `_transform` applica `% 1000` (retry.py:11): su un importo tronca in silenzio (400 × 3 → 200), e se questi valori sono addebiti è corruzione di dati.
6. I valori negativi vengono portati a 0 in silenzio (retry.py:30-32, ripetuto 10 volte): in un flusso di pagamenti serve un errore esplicito, come dice già il FIXME.
7. La docstring promette "Retry/backoff logic for failed charges" (retry.py:1), ma non ci sono tentativi, attese, backoff né gestione delle eccezioni.

**Rischi**
- `if not payload` (retry.py:21) rifiuta payload validi ma falsy (`{}`, `0`, `[]`) e accetta qualsiasi oggetto truthy senza controllare tipo o campi.
- `item.get("key") or f"k{i}"` (retry.py:28) sostituisce anche la chiave `""`, e il fallback `k3` può collidere con una chiave reale: nel dict vince l'ultima, senza avviso.
- Scrittura ed evento non sono atomici (retry.py:35-36): se `events.emit` fallisce dopo `_persist`, chi ritenta scrive due volte gli stessi dati; un modulo di retry sui pagamenti deve essere idempotente (per esempio una chiave di idempotenza per charge).

**Code smell**
- 10 funzioni con lo stesso corpo (retry.py:18-235), che cambiano solo per nome evento e fattore; `retry_op_0`/`_7`, `_1`/`_8` e `_2`/`_9` sono identiche.
- FIXME e TODO sono copiati 10 volte, e i commenti "step 1…4" ripetono il codice.
- Le docstring ("Operation 0 of payments/retry") non dicono cosa fa l'operazione.
- Parametro `x` inutilizzato (retry.py:7), nessun type hint, una sola riga vuota tra gli helper invece delle due di PEP 8 (retry.py:9, 12).
- `events` è importato a livello di modulo: nei test va sostituito con monkeypatch; passarlo come dipendenza è più semplice.
- L'header dice "Auto-generated": se il file è generato, le correzioni vanno fatte nel generatore, altrimenti si perdono alla prossima generazione.

**Proposta**
Una funzione sola con i fattori in tabella; i vecchi nomi restano come alias (`retry_op_0 = functools.partial(run_op, 0)`).

```python
_FACTORS = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 7, 7: 1, 8: 2, 9: 3}

def run_op(op_id: int, payload: dict, table: str = "retry") -> dict[str, int]:
    if payload is None:
        raise ValueError(f"retry_op_{op_id}: missing payload")
    result = {}
    for i, item in enumerate(_context_for(payload)["items"]):
        value = item.get("value", 0)
        if value < 0:
            raise ValueError(f"retry_op_{op_id}: negative value for {item.get('key')!r}")
        result[item.get("key") or f"k{i}"] = _transform(value, _FACTORS[op_id])
    _persist(result, table=table)
    events.emit(f"retry_op_{op_id}.done", count=len(result))
    return result
```

Da decidere prima del refactor:
- se `factor` deve essere configurabile dal chiamante o fisso per operazione (oggi la firma dice una cosa e il codice ne fa un'altra);
- se il passaggio da clamp a `ValueError` sui negativi rompe chiamanti esistenti;
- se il modulo deve davvero gestire i retry: in quel caso servono tentativi massimi, backoff esponenziale con jitter, retry solo sugli errori transitori e idempotenza.

Prima di cambiare il codice conviene scrivere test che fissino l'output attuale di ogni `retry_op_N` e l'evento emesso.
