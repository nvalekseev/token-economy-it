**Bug**

- `retry.py:1` — la docstring promette "Retry/backoff logic for failed charges", ma il modulo non ha retry, backoff, conteggio tentativi né gestione delle eccezioni — implementare la logica o correggere nome e docstring.
- `retry.py:7-8` — `_context_for` ignora `payload` e restituisce sempre gli stessi 5 elementi fissi, quindi l'output di ogni `retry_op_*` non dipende dall'input — caricare i dati reali dal payload.
- `retry.py:18,33` (uguale in tutte le `retry_op_*`) — il parametro `factor` è ignorato: `_transform` riceve una costante cablata, e `retry_op_0(p, factor=99)` dà lo stesso risultato di `retry_op_0(p)` — passare `factor=factor`.
- `retry.py:18,35` (idem) — anche `table` è ignorato: `_persist` usa sempre `"retry"`, e il default `'t'` non ha effetto — passare `table=table`.
- `retry.py:13-15` — `_persist` non scrive nulla e ritorna solo `len(rows)`; riceve un dict ma il parametro si chiama `rows`; i chiamanti scartano il valore di ritorno, quindi un errore di scrittura passerebbe inosservato — implementare la scrittura batch del TODO e lasciar propagare gli errori.
- `retry.py:11` — `% 1000` riduce in silenzio i valori ≥ 1000 (`_transform(400, 3)` → `200`): su importi di pagamento è perdita di dati — togliere il modulo, o sollevare un errore oltre la soglia se il limite è voluto.
- `retry.py:30-32` (×10) — gli importi negativi diventano 0 senza log né errore, in un modulo di pagamenti (lo ammette il FIXME) — sollevare `ValueError` o rifiutarli a monte. Con i dati fissi di `_context_for` il ramo oggi è codice morto.
- `retry.py:28` — la chiave di ripiego `f"k{i}"` può collidere con una chiave reale, e chiavi duplicate si sovrascrivono nel dict senza avviso — controllare i duplicati prima di inserire.

**Code smell**

- `retry.py:18-235` — 10 funzioni copia-incolla che differiscono solo per nome evento e costante di `_transform`; `retry_op_0`/`7`, `1`/`8`, `2`/`9` danno lo stesso output — una funzione parametrica (sotto).
- `retry.py:3` — "Auto-generated module": se è generato, le correzioni vanno nel generatore, altrimenti si perdono alla prossima generazione.
- `retry.py:19-34` — docstring "Operation N of payments/retry", commenti `# step N` e nomi `retry_op_N` non dicono cosa fa l'operazione — nomi e docstring che descrivono lo scopo.
- `retry.py:7` — parametro `x` inutilizzato e con nome muto.
- `retry.py:21` — `if not payload` controlla solo la truthiness; il contenuto del payload non viene mai validato.
- `retry.py:6,9,12` — una sola riga vuota tra funzioni top-level (PEP 8 ne vuole 2), niente type hint, virgolette miste (`'t'` / `"retry"`).

**Proposta** (sostituisce `retry.py:18-235`)

```python
_OP_FACTORS = (1, 2, 3, 4, 5, 6, 7, 1, 2, 3)  # default attuali di retry_op_0..9


def _retry_op(n: int, payload, factor: int, table: str = "retry") -> dict:
    if not payload:
        raise ValueError(f"retry_op_{n}: missing payload")
    result = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        key = item.get("key") or f"k{i}"
        value = item.get("value", 0)
        if value < 0:
            raise ValueError(f"retry_op_{n}: negative value for {key}")
        if key in result:
            raise ValueError(f"retry_op_{n}: duplicate key {key}")
        result[key] = _transform(value, factor=factor)
    _persist(result, table=table)
    events.emit(f"retry_op_{n}.done", count=len(result))
    return result


def retry_op_0(payload, factor=_OP_FACTORS[0], table="retry"):
    return _retry_op(0, payload, factor, table)
# ... idem per 1-9, oppure i chiamanti usano direttamente _retry_op(n, ...)
```

Cambia comportamento in due punti: `factor`/`table` passati dal chiamante ora contano, e negativi o chiavi duplicate sollevano `ValueError` invece di passare in silenzio.

Nella cartella non ci sono test né il modulo `core`: ho verificato i bug su `factor`, `% 1000` e `retry_op_0 == retry_op_7` con uno stub di `core.events`; il vero `events.emit` non l'ho visto.
