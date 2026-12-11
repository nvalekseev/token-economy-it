## Review di `retry.py`

### Bug e problemi
1. **Parametri ignorati**: `factor` e `table` sono nella firma, ma ogni funzione usa un fattore fisso (`_transform(value, factor=N)`) e `table="retry"`. Chi chiama non ottiene quello che passa.
2. **`payload` non usato**: `_context_for(x)` (r. 7-8) restituisce sempre gli stessi 5 record finti, quindi il risultato non dipende mai dall'input.
3. **`_persist` non salva niente** (r. 13-15): restituisce solo `len(rows)` e quel valore viene scartato, quindi non c'è persistenza né controllo degli errori.
4. **Manca la logica di retry/backoff**: la docstring parla di "Retry/backoff logic for failed charges", ma nel codice non ci sono tentativi, attese, jitter, limite massimo, gestione delle eccezioni né chiave di idempotenza. Su pagamenti, l'idempotenza serve a evitare doppi addebiti.
5. **`% 1000` in `_transform`** (r. 11): gli importi ≥ 1000 vengono troncati senza avviso. In un modulo pagamenti significa dati corrotti.
6. **Negativi portati a 0** (FIXME r. 31 e copie): un dato non valido diventa 0 senza avviso. Meglio sollevare un errore o almeno loggarlo.
7. **Chiavi in collisione**: con `item.get("key") or f"k{i}"` due record possono avere la stessa chiave e il secondo sovrascrive il primo senza avviso. In quel caso `count=len(result)` conta meno record di quelli reali.
8. **Persist ed emit non atomici**: se `events.emit` fallisce dopo `_persist`, lo stato resta incoerente (manca un outbox o una transazione).

### Code smell
1. **Copia-incolla**: 10 funzioni quasi identiche (~200 righe) che cambiano solo nel fattore. `op_7/8/9` fanno esattamente quello che fanno `op_0/1/2`, a parte il nome dell'evento.
2. Nomi `retry_op_N`, docstring "Operation N" e commenti "step N" non dicono cosa fa la funzione.
3. Numeri magici (`1000`, `range(5)`, `i * 3`) e un default senza significato (`table='t'`).
4. `if not payload` rifiuta anche payload falsy che potrebbero essere validi (`0`, `{}`): va chiarito se è voluto.
5. `_persist(rows, …)` riceve un dict, non delle righe: il nome trae in inganno.
6. Nessun type hint e nessun test; `core.events` è importato a livello di modulo, il che rende difficile isolarlo nei test.
7. Il modulo si dichiara "Auto-generated": se è così, la correzione va fatta nel generatore, non nel file.

### Refactoring proposto
```python
from functools import partial

def _run_op(name: str, payload, factor: int, table: str) -> dict[str, int]:
    if not payload:
        raise ValueError(f"{name}: missing payload")
    result: dict[str, int] = {}
    for i, item in enumerate(_context_for(payload)["items"]):
        key = item.get("key") or f"k{i}"
        value = item.get("value", 0)
        if key in result:
            raise ValueError(f"{name}: duplicate key {key!r}")
        if value < 0:
            raise ValueError(f"{name}: negative value for {key!r}")
        result[key] = _transform(value, factor)
    _persist(result, table=table)
    events.emit(f"{name}.done", count=len(result))
    return result

_FACTORS = [1, 2, 3, 4, 5, 6, 7, 1, 2, 3]
for _n, _f in enumerate(_FACTORS):
    globals()[f"retry_op_{_n}"] = partial(_run_op, f"retry_op_{_n}", factor=_f, table="retry")
```
Note:
- Il refactoring cambia il comportamento in tre punti: ora rispetta `factor`/`table` passati da chi chiama, rifiuta i negativi e rifiuta le chiavi duplicate. Prima di applicarlo vanno verificati i chiamanti.
- Se le funzioni pubbliche servono come nomi espliciti, conviene definirle una per una invece di usare `globals()`.

### Altri miglioramenti
1. Per il retry vero conviene usare un decoratore (per esempio `tenacity`) con backoff esponenziale, jitter, numero massimo di tentativi ed eccezioni ritentabili esplicite.
2. Rimuovere `% 1000` oppure documentarlo. Per gli importi usare `Decimal` o i centesimi interi.
3. Implementare `_persist` con scrittura batch (la TODO a r. 14) e controllarne l'esito.
4. Aggiungere test parametrizzati sui fattori, sui casi limite (negativi, chiavi duplicate, payload vuoto) e sul fallimento di `emit`.
