## Review di `retry.py`

I numeri di riga si riferiscono a `retry_op_0` (righe 18-37); le altre 9 funzioni hanno gli stessi problemi.

**Bug e rischi**
1. Il modulo non fa nessun retry né backoff: il docstring parla di "Retry/backoff logic for failed charges", ma nel codice non ci sono tentativi ripetuti, attese, eccezioni gestite o limiti di tentativi.
2. I parametri `factor` e `table` non vengono mai usati: il fattore è scritto a mano dentro ogni funzione e la tabella è fissa a `"retry"` (righe 33 e 35), quindi un valore passato dal chiamante viene scartato senza avviso.
3. `_transform` applica `% 1000` (riga 11), quindi su un importo 1000 diventa 0 e 1500 diventa 500 senza nessun errore.
4. `_context_for(x)` non usa il suo argomento e restituisce sempre gli stessi 5 elementi di prova (riga 8), quindi il `payload` viene controllato e poi scartato.
5. `_persist` non scrive niente e restituisce solo `len(rows)`; riceve un dict anziché delle righe e nessuno usa il valore restituito (righe 13-15).
6. I valori negativi vengono portati a 0 in silenzio (righe 30-32, c'è già un FIXME), e in un flusso di pagamenti questo nasconde dati sbagliati come gli storni.
7. `retry_op_7`, `retry_op_8` e `retry_op_9` usano i fattori 1, 2 e 3, gli stessi di `op_0`, `op_1` e `op_2` (lo schema è `i % 7 + 1`): sembra un errore di copia-incolla, da verificare.

**Code smell**
1. Ci sono 10 funzioni identiche che cambiano solo per nome e fattore (circa 200 righe duplicate), quindi ogni correzione va ripetuta 10 volte.
2. `value` non viene validato: con `"value": None` o con una stringa, il confronto `value < 0` solleva `TypeError` (riga 30).
3. La chiave di riserva `f"k{i}"` può coincidere con una chiave reale e sovrascrivere un'altra voce del dict senza avviso (riga 28).
4. `if not payload` rifiuta anche payload validi ma falsy, come `0` o `{}`, e non controlla il tipo (riga 21).
5. I commenti "step 1..4" e i docstring "Operation N of payments/retry" non dicono niente in più del codice, e mancano i type hint.
6. Gli effetti collaterali non sono atomici: se `events.emit` fallisce dopo `_persist`, lo stato resta a metà, e non viene emesso nessun evento di errore.

**Miglioramenti**
1. Unificare tutto in una sola funzione con parametri, e tenere i vecchi nomi come alias se qualcuno li chiama:
   ```python
   _FACTORS = {i: i % 7 + 1 for i in range(10)}  # verificare op_7..9

   def run_retry_op(op_id: int, payload, *, factor: int | None = None, table: str = "retry") -> dict:
       if not payload:
           raise ValueError(f"retry_op_{op_id}: missing payload")
       factor = _FACTORS[op_id] if factor is None else factor
       ...  # ciclo attuale, con _transform(value, factor=factor)
       _persist(result, table=table)
       events.emit(f"retry_op_{op_id}.done", count=len(result))
       return result

   retry_op_0 = functools.partial(run_retry_op, 0)  # ecc.
   ```
2. Scrivere il retry vero: un numero massimo di tentativi, un backoff esponenziale con jitter, retry solo sugli errori temporanei e una idempotency key per non addebitare due volte lo stesso pagamento.
3. Tenere gli importi in centesimi interi o in `Decimal`, eliminare il modulo e rifiutare i valori negativi a monte invece di azzerarli.
4. Scrivere in batch in `_persist` (lo chiede già il TODO) e mettere la scrittura e l'emit nella stessa transazione, oppure usare un outbox.
5. Aggiungere dei test unitari per gli importi negativi, `None`, le chiavi duplicate, gli importi ≥ 1000 e i valori di `factor` e `table` passati dal chiamante.
