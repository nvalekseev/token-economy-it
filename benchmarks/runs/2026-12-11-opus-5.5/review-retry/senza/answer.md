## Review di `retry.py`

Il codice gira, ma non fa quello che dichiara. La docstring parla di "retry/backoff logic for failed charges", eppure nel file non c'è alcun retry. Ci sono invece dieci copie della stessa funzione, e ognuna ignora due dei suoi tre parametri. Ho eseguito il modulo con un finto `core.events`, visto che `core` non è nella cartella, per confermare i punti qui sotto. `retry.py` non l'ho modificato.

### Problemi seri (correttezza)

1. **Nessuna logica di retry o backoff.** Non ci sono tentativi multipli, attese, gestione delle eccezioni né limite di tentativi. I nomi `retry_op_N` e la docstring del modulo sono fuorvianti. Siamo nei pagamenti: quando il retry verrà scritto davvero, servirà una chiave di idempotenza per ogni addebito, altrimenti un nuovo tentativo può addebitare due volte.

2. **`factor` e `table` vengono ignorati in tutte e 10 le funzioni.** Il fattore è fisso nella chiamata (`_transform(value, factor=1)`, riga 33 e analoghe) e la tabella pure (`_persist(result, table="retry")`, riga 35 e analoghe). Ho verificato che `retry_op_0({...}, factor=100, table="charges")` restituisce lo stesso risultato di `retry_op_0({...})`. Chi chiama crede di controllare questi valori, ma non controlla niente. In più il default `factor=2` contraddice il valore fisso: `retry_op_0` usa 1, `retry_op_4` usa 5.

3. **`_context_for(x)` ignora il suo argomento** (riga 7-8). Restituisce sempre le stesse cinque righe finte (`row0..row4`, valori 0, 3, 6, 9, 12). Il `payload` serve quindi solo al controllo `if not payload` e il risultato non dipende mai dall'input. È uno stub finito nel percorso di produzione.

4. **`_persist` non salva nulla** (riga 13-15): restituisce `len(rows)` e non usa `table`. Il valore di ritorno viene poi ignorato da tutti i chiamanti. Riceve inoltre un `dict` anche se il parametro si chiama `rows`: un'implementazione ingenua che itera `rows` salverebbe solo le chiavi, senza i valori.

5. **`_transform` fa `% 1000`** (riga 11). Su un importo il risultato si azzera senza alcun avviso: `_transform(400, 3)` restituisce `200`, non `1200`. Se il modulo è voluto (un bucket, un hash), va spiegato e il 1000 va messo in una costante con un nome. Se non è voluto, è un bug che corrompe i dati.

6. **I valori negativi diventano 0 senza alcun segnale** (il FIXME ripetuto 10 volte, es. righe 30-32). Nei pagamenti un importo negativo è un errore nei dati oppure un rimborso, e azzerarlo nasconde entrambe le cose. Come dice il FIXME stesso, va rifiutato (`raise ValueError`) o almeno loggato.

7. **Persist ed emit non sono atomici** (righe 35-36). Se `_persist` riesce ed `events.emit` fallisce, i dati sono salvati ma l'evento si perde. Se l'operazione viene poi ripetuta, la scrittura si duplica, perché non è idempotente. Per i pagamenti conviene un outbox, oppure emettere l'evento solo dopo il commit.

### Code smell

- **Dieci funzioni copia-incolla.** Ho controllato: tolti nome e fattore, i corpi sono identici. Il fattore segue `(i % 7) + 1`, quindi `retry_op_7/8/9` si comportano come `retry_op_0/1/2` e cambia solo il nome dell'evento. Ogni correzione, compreso il FIXME, va applicata 10 volte, e prima o poi una copia resta indietro.
- **Nomi senza significato:** `retry_op_N`, "Operation N of payments/retry", `x`, `v`. Né il nome né la docstring dicono cosa fa ciascuna operazione.
- **Commenti che ripetono il codice** ("step 1: validate inputs", ...) in ogni funzione.
- **Numeri magici:** `1000`, `range(5)`, `i * 3`.
- **Chiavi che si sovrascrivono:** con `item.get("key") or f"k{i}"` una chiave vuota ricade su `k{i}`, e chiavi duplicate (o un `"k1"` esplicito insieme a un fallback `"k1"`) si sovrascrivono nel dict senza errore. Così `count` nell'evento può risultare minore del numero di righe in ingresso.
- **Codice morto in pratica:** con lo stub attuale i valori non sono mai negativi e le chiavi ci sono sempre, quindi il clamp e il fallback non scattano mai. Un test su questo modulo passa senza verificare nulla.
- **`if not payload`** considera "mancante" qualsiasi valore falsy (`0`, `""`, `[]`), e non c'è alcuna validazione del tipo.
- **L'evento porta solo `count`**, senza l'id dell'addebito o del payload, quindi è difficile da correlare nei log.
- **Import fisso di `core.events`:** per testare bisogna sostituire un modulo intero. Passare l'emitter come dipendenza renderebbe i test più semplici.
- **Stile:** mancano i type hint; tra gli helper in cima c'è una sola riga vuota invece delle due previste da PEP 8; le virgolette sono miste (`'t'` contro `"..."`).
- La docstring dice "Auto-generated module for benchmark fixture". Se il file è davvero generato, le correzioni vanno fatte nel generatore. Se non lo è, la frase va tolta.

### Miglioramenti proposti

1. **Una sola funzione parametrizzata** al posto delle dieci copie:

```python
from core import events

_DEFAULT_FACTORS = (1, 2, 3, 4, 5, 6, 7, 1, 2, 3)


def run_retry_op(op_id: int, payload, *, factor: int | None = None,
                 table: str = "retry") -> dict[str, int]:
    if not payload:
        raise ValueError(f"retry_op_{op_id}: missing payload")
    if factor is None:
        factor = _DEFAULT_FACTORS[op_id]

    result: dict[str, int] = {}
    for i, item in enumerate(_context_for(payload).get("items", [])):
        key = item.get("key") or f"k{i}"
        value = item.get("value", 0)
        if value < 0:
            raise ValueError(f"retry_op_{op_id}: negative value for {key!r}")
        result[key] = _transform(value, factor)

    _persist(result, table=table)
    events.emit(f"retry_op_{op_id}.done", count=len(result))
    return result
```

   Se ci sono chiamanti esterni di `retry_op_N`, si possono tenere dei wrapper sottili che chiamano `run_retry_op(N, ...)`. Due scelte vanno però decise in modo esplicito, perché cambiano il comportamento: onorare `factor` e `table` (oppure togliere quei parametri) e rifiutare i negativi invece di azzerarli.

2. **`_context_for` deve usare davvero `payload`.** In alternativa va rinominato e spostato tra i fixture di test.
3. **`_persist` va implementato davvero**, con scrittura a batch come chiede il TODO (`executemany` o un'unica transazione), un tipo chiaro (lista di righe o `dict`, non `rows` per un dict) e una gestione esplicita del valore di ritorno.
4. **Il `% 1000` va tolto, oppure documentato** con una costante. Per gli importi conviene usare interi in centesimi o `Decimal`.
5. **Se il modulo deve fare retry:** limite di tentativi, backoff esponenziale con jitter, retry solo sugli errori transitori e chiave di idempotenza per addebito.
6. **Test minimi:** `factor` e `table` vengono rispettati, i negativi vengono rifiutati, l'output cambia al cambiare del payload, l'evento viene emesso una sola volta con il conteggio giusto.
