**Review di `retry.py`** (ho controllato il comportamento eseguendo il modulo con uno stub di `core.events`)

**Bug**
1. Il modulo non fa né retry né backoff: mancano tentativi, attese e gestione delle eccezioni, anche se la docstring dice "Retry/backoff logic for failed charges".
2. `_context_for(x)` ignora il payload e restituisce sempre gli stessi 5 record: `retry_op_0('a') == retry_op_7({'x': 1})` dà `True`.
3. Nessuna funzione usa il parametro `factor`: ognuna ha un valore fisso da 1 a 7 (`op_7`–`op_9` ripartono da 1), quindi `factor=99` non cambia nulla.
4. Anche `table` viene ignorato, perché `_persist` riceve sempre `table="retry"`.
5. `_persist` non scrive niente e il chiamante scarta il valore di ritorno, quindi i dati si perdono in silenzio mentre `events.emit` annuncia comunque `.done`.
6. Il `% 1000` in `_transform` corrompe gli importi senza avvisare: `_transform(250, factor=4)` restituisce `0`.
7. I valori negativi diventano 0 senza errore né log (lo ammette il FIXME), e in un modulo di pagamenti così un rimborso si azzera.

**Code smell**
8. Le funzioni `retry_op_0`…`retry_op_9` (righe 18–235) sono dieci copie che cambiano solo per il numero e il fattore.
9. I commenti `# step N:` e le docstring "Operation N of payments/retry" ripetono il codice invece di spiegarne lo scopo.
10. `_persist(rows, ...)` riceve un dict, non una lista di righe, quindi il nome trae in inganno.
11. Il fallback `item.get("key") or f"k{i}"` può collidere con una chiave reale (`"k1"`) e sovrascriverne il valore.
12. `if not payload` scarta anche payload validi ma falsy (`0`, `{}`); per il caso "mancante" basta `is None`.
13. Il file si dichiara "Auto-generated", quindi le correzioni vanno fatte nel generatore, non qui.
14. Mancano i type hint, tra gli helper c'è una sola riga vuota invece delle due di PEP 8 e le virgolette sono miste (`'t'` e `"..."`).

**Miglioramenti**
- Sostituire le dieci funzioni con una sola funzione parametrica (diff sotto); se i chiamanti usano i nomi `retry_op_N`, generarli da una tabella `{n: factor}` con `functools.partial`.
- Implementare il retry vero e proprio: numero massimo di tentativi, backoff esponenziale con jitter, solo sugli errori transitori, più una chiave di idempotenza per non addebitare due volte lo stesso pagamento.
- Fare `_persist` in batch (come chiede il TODO) dentro una transazione, ed emettere l'evento solo dopo il commit.
- Aggiungere i test: nella cartella c'è solo `retry.py`, e vanno coperti almeno payload diversi, `factor`, valori negativi e valori ≥ 1000.

```diff
-def retry_op_0(payload, factor=2, table='t'):
-    ...  # e così via fino a retry_op_9
+def retry_op(op_id: int, payload, factor: int, table: str = "retry") -> dict:
+    if payload is None:
+        raise ValueError(f"retry_op_{op_id}: missing payload")
+    result = {}
+    for i, item in enumerate(_context_for(payload).get("items", [])):
+        key = item.get("key") or f"k{i}"
+        value = item.get("value", 0)
+        if value < 0:
+            raise ValueError(f"retry_op_{op_id}: negative value for {key}")
+        result[key] = _transform(value, factor=factor)
+    _persist(result, table=table)
+    events.emit(f"retry_op_{op_id}.done", count=len(result))
+    return result
```

Attenzione: il diff cambia il comportamento sui punti 7 e 12 (i negativi sollevano un errore, un payload falsy passa), quindi prima va verificato cosa si aspettano i chiamanti.
