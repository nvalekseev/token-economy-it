## Review di `retry.py`

**Bug e rischi** (il modulo è in `payments`, quindi pesano)
1. Il docstring (riga 1) parla di "retry/backoff", ma il modulo non ritenta nulla: non ci sono loop, `sleep`, gestione delle eccezioni né un limite di tentativi.
2. `factor` e `table` vengono ignorati in tutte e 10 le funzioni, perché `_transform` riceve un factor scritto a mano e `_persist` riceve sempre `table="retry"`: `retry_op_0(p, factor=5)` usa comunque 1.
3. `_context_for(x)` (riga 7) ignora il payload e restituisce sempre gli stessi 5 item, quindi il payload serve solo al check `if not payload`.
4. `_persist` (riga 13) non scrive niente, il valore che restituisce viene scartato e il parametro si chiama `rows` ma riceve un dict.
5. `_transform` fa `% 1000`, che su un importo è un troncamento silenzioso (1200 diventa 200).
6. I valori negativi diventano 0 senza errore (il FIXME di riga 31 è ripetuto 10 volte); su un addebito va sollevata un'eccezione, e oggi è anche codice morto perché `_context_for` non produce negativi.
7. Con `item.get("key") or f"k{i}"`, una chiave reale `"k3"` e un item senza chiave all'indice 3 collidono, e il secondo sovrascrive il primo senza avviso.
8. `events.emit` arriva dopo `_persist` senza try né transazione: se l'emit fallisce il dato resta scritto e l'evento si perde, e chi riesegue l'operazione duplica la scrittura (manca l'idempotenza, che in un modulo di retry è essenziale).

**Code smell**
9. Ci sono 10 funzioni copia-incolla (~200 righe) che cambiano solo nel factor e nel nome dell'evento; `retry_op_7/8/9` (factor 1/2/3) si comportano come `retry_op_0/1/2`.
10. I nomi `retry_op_N` e i docstring "Operation N" non dicono cosa fa la funzione, e i commenti "step 1…4" ripetono il codice.
11. Il default `table='t'` non significa niente, non ci sono type hint e alle righe 9 e 12 manca la seconda riga vuota richiesta da PEP 8.
12. Il docstring dice "Auto-generated": se il file è davvero generato, la correzione va fatta nel generatore.

**Miglioramenti**
13. Implementare il retry vero, con un numero massimo di tentativi, backoff esponenziale con jitter e retry solo sugli errori transitori (a mano o con `tenacity`).
14. Usare una idempotency key per ogni addebito, così un retry non addebita due volte.
15. Far scrivere `_persist` in batch (TODO di riga 14) dentro una transazione insieme all'emit, oppure con un outbox.
16. Aggiungere test su: `factor`/`table` rispettati, payload vuoto, chiavi duplicate, valori negativi, importi ≥ 1000.

**Refactor proposto** (sostituisce le righe 18–235)
```diff
-def retry_op_0(payload, factor=2, table='t'):
-    ...  # x10
+def run_retry_op(name: str, payload, factor: int, table: str = "retry") -> dict[str, int]:
+    if not payload:
+        raise ValueError(f"{name}: missing payload")
+    result: dict[str, int] = {}
+    for i, item in enumerate(_context_for(payload).get("items", [])):
+        key = item.get("key") or f"k{i}"
+        if key in result:
+            raise ValueError(f"{name}: duplicate key {key!r}")
+        value = item.get("value", 0)
+        if value < 0:
+            raise ValueError(f"{name}: negative value for {key!r}")
+        result[key] = _transform(value, factor=factor)
+    _persist(result, table=table)
+    events.emit(f"{name}.done", count=len(result))
+    return result
```
Se ci sono chiamanti di `retry_op_N`, conviene tenerli come wrapper di una riga verso `run_retry_op` finché non vengono migrati. Prima di unire i casi 7–9 con 0–2 va verificato se il factor ripetuto è voluto. Passare da clamp a eccezione sui negativi cambia il comportamento: va concordato con chi gestisce i dati a monte.
