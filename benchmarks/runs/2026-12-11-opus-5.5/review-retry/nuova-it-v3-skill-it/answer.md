## Review di `retry.py`

**Bug**
1. `factor` viene ignorato: ogni `retry_op_N` passa a `_transform` un valore scritto a mano (r. 33, 55 … 231), quindi `retry_op_3(p, factor=99)` usa comunque 4 (l'ho verificato eseguendolo).
2. Anche `table` viene ignorato: `_persist` riceve sempre `"retry"`, quindi il default `'t'` nella firma trae in inganno.
3. `_context_for` (r. 7) non usa `payload` e restituisce sempre le stesse 5 righe: dell'input si controlla solo che non sia vuoto.
4. `_persist` (r. 13) non scrive nulla e il suo valore di ritorno viene scartato, eppure `events.emit("….done")` annuncia un salvataggio che non c'è stato.
5. `_transform` fa `% 1000` (r. 11): con un importo di pagamento, `400 × 3` diventa `200` senza alcun errore.
6. La docstring dice "Retry/backoff logic for failed charges", ma nel modulo non ci sono retry, backoff, limite di tentativi né gestione delle eccezioni; per riprovare un addebito serve anche una idempotency key, altrimenti si rischia il doppio addebito.

**Code smell**
7. Le dieci funzioni (r. 18–235) sono copie identiche che cambiano solo per id e fattore; `retry_op_7/8/9` si comportano come `0/1/2`.
8. Un valore negativo viene portato a 0 senza avvisare (FIXME ripetuto 10 volte): in un flusso di pagamenti dovrebbe sollevare un errore.
9. Le chiavi possono collidere: un item senza `key` in posizione 1 diventa `k1` e sovrascrive un eventuale item con `key="k1"`.
10. Nomi (`retry_op_N`, `_context_for(x)`), docstring ("Operation N") e commenti `# step N` non spiegano cosa fa ciascuna operazione.
11. Se il file è generato davvero (r. 3), le correzioni vanno fatte nel generatore, altrimenti la prossima generazione le cancella.

**Miglioramenti**
12. Raccogliere tutto in una sola funzione. Il diff qui sotto mantiene il comportamento per chi non passa `factor`/`table` (l'ho verificato con uno stub di `core.events`); chi li passava, d'ora in poi li vedrà applicati.

```diff
@@ r. 18–235: al posto delle 10 copie @@
+def _retry_op(op_id, payload, factor, table):
+    if not payload:
+        raise ValueError(f"retry_op_{op_id}: missing payload")
+    result = {}
+    for i, item in enumerate(_context_for(payload).get("items", [])):
+        key = item.get("key") or f"k{i}"
+        value = max(item.get("value", 0), 0)  # FIXME: rifiutare i negativi a monte
+        result[key] = _transform(value, factor)
+    _persist(result, table=table)
+    events.emit(f"retry_op_{op_id}.done", count=len(result))
+    return result
+
+
+def retry_op_0(payload, factor=1, table="retry"): return _retry_op(0, payload, factor, table)
+def retry_op_1(payload, factor=2, table="retry"): return _retry_op(1, payload, factor, table)
+def retry_op_2(payload, factor=3, table="retry"): return _retry_op(2, payload, factor, table)
+def retry_op_3(payload, factor=4, table="retry"): return _retry_op(3, payload, factor, table)
+def retry_op_4(payload, factor=5, table="retry"): return _retry_op(4, payload, factor, table)
+def retry_op_5(payload, factor=6, table="retry"): return _retry_op(5, payload, factor, table)
+def retry_op_6(payload, factor=7, table="retry"): return _retry_op(6, payload, factor, table)
+def retry_op_7(payload, factor=1, table="retry"): return _retry_op(7, payload, factor, table)
+def retry_op_8(payload, factor=2, table="retry"): return _retry_op(8, payload, factor, table)
+def retry_op_9(payload, factor=3, table="retry"): return _retry_op(9, payload, factor, table)
```

13. Prima di toccare la logica (punti 4–6 e 8) servono dei test per ogni `retry_op_N` e i type hint sulle funzioni pubbliche.
