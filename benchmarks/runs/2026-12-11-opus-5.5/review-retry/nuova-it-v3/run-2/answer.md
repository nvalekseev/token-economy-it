## Review di `retry.py`

Ho controllato i punti 1, 2, 3 e 5 eseguendo il modulo con uno stub di `core.events`.

**Bug**
1. `factor` e `table` nelle firme vengono ignorati: il corpo usa costanti (`factor=1..7`, `table="retry"`), quindi `retry_op_0(p, factor=99)` restituisce lo stesso risultato senza errori.
2. `_context_for(x)` non usa `x`: ogni chiamata restituisce gli stessi 5 item e `payload` serve solo per il controllo `if not payload`.
3. `_transform` applica `% 1000`: su un importo di pagamento i valori ≥ 1000 vengono troncati senza avviso (`_transform(600, 2) == 200`).
4. I valori negativi diventano 0 senza avviso (FIXME, righe 30-32 e copie): in un modulo pagamenti questo nasconde dati sbagliati, meglio `raise`.
5. `retry_op_7/8/9` usano factor 1/2/3 come `retry_op_0/1/2` e danno lo stesso output: errore di copia-incolla o mancano i factor 8-10?
6. `_persist` non scrive nulla e il suo valore di ritorno viene ignorato, quindi nessuna operazione salva davvero.
7. Un item con `key="k3"` e un item senza chiave all'indice 3 si sovrascrivono a vicenda senza avviso.

**Code smell**
1. Righe 18-235: 10 funzioni identiche che differiscono solo per il factor e per il nome dell'evento.
2. Il docstring dice "Retry/backoff logic for failed charges", ma il modulo non ha retry, backoff, gestione delle eccezioni né idempotency key.
3. I commenti `# step 1..4` e i docstring "Operation N" non aggiungono informazioni.
4. `_persist(rows, ...)` riceve un dict anche se il parametro si chiama `rows`, e il modulo non ha type hint.
5. `events.emit` viene chiamato dopo `_persist` senza gestione degli errori: se l'emit fallisce, il dato è salvato ma l'evento si perde (valutare un outbox).
6. Il modulo è "Auto-generated": va corretto il generatore, altrimenti la prossima generazione cancella le modifiche.

**Miglioramenti**

Ho verificato che `RETRY_OPS[n]` restituisce lo stesso output di `retry_op_n` per n = 0..9. Cambia il comportamento con valori negativi e chiavi duplicate, che ora sollevano `ValueError`.

```diff
+import functools
 from core import events
@@ righe 18-235 @@
-def retry_op_0(payload, factor=2, table='t'):
-    ...
-def retry_op_9(payload, factor=2, table='t'):
-    ...
+def retry_op(payload, *, factor, event, table="retry"):
+    if not payload:
+        raise ValueError(f"{event}: missing payload")
+    result = {}
+    for i, item in enumerate(_context_for(payload).get("items", [])):
+        key = item.get("key") or f"k{i}"
+        value = item.get("value", 0)
+        if value < 0:
+            raise ValueError(f"{event}: negative value for {key}")
+        if key in result:
+            raise ValueError(f"{event}: duplicate key {key}")
+        result[key] = _transform(value, factor=factor)
+    _persist(result, table=table)
+    events.emit(f"{event}.done", count=len(result))
+    return result
+
+_FACTORS = (1, 2, 3, 4, 5, 6, 7, 1, 2, 3)  # 7-9 ripetono 0-2: da confermare
+RETRY_OPS = {
+    n: functools.partial(retry_op, factor=f, event=f"retry_op_{n}")
+    for n, f in enumerate(_FACTORS)
+}
```

- Se i chiamanti usano `retry_op_N`, aggiungere alias espliciti (`retry_op_0 = RETRY_OPS[0]`); le chiamate che passano `factor` o `table` come argomenti posizionali vanno convertite in keyword.
- Test minimi da aggiungere: `factor` e `table` rispettati, valore negativo → `ValueError`, valore ≥ 1000, payload vuoto.
