Gli ultimi tre `ERROR` in `server.log`:

1. **`server.log:1181`**: `db timeout on shard 7` (19:30:00Z)
   - Controlla se lo shard 7 è vivo e quanto è carico (CPU, I/O, lock, query lente).
   - Guarda se il pool di connessioni verso lo shard 7 è esaurito e se il timeout del client è troppo basso.
   - Se il timeout capita solo sullo shard 7, cerca una hot partition (chiavi o tenant che finiscono tutti lì).

2. **`server.log:1189`**: `cache eviction storm` (19:40:00Z)
   - Controlla memoria della cache e `maxmemory`/policy di eviction: probabilmente è satura.
   - Cerca TTL scaduti tutti insieme o una scrittura massiva di chiavi grandi.
   - Verifica se è legato al timeout sul DB delle 19:30: le miss in più spingono carico sul database, e un DB lento allunga i tempi di ripopolamento.

3. **`server.log:1197`**: `payment webhook 503` (19:55:00Z)
   - Capisci chi ha risposto 503: il nostro endpoint del webhook o il provider di pagamento.
   - Se è il nostro endpoint, cerca la causa a valle (DB o cache dei punti 1-2) e controlla health check e capacità.
   - Controlla che il provider ritenti il webhook e che l'handler sia idempotente; poi riconcilia i pagamenti di quella finestra, perché potresti aver perso degli eventi.

Note:
- Il file non è in ordine cronologico, ma questi tre sono gli ultimi anche per timestamp. Gli altri due `ERROR` sono a `:201` e `:641`, alle 01:00 e alle 05:00.
- Le righe non hanno stack trace e nessun `WARN` cita shard, eviction o pagamenti: la catena DB → cache → webhook è un'ipotesi, non l'ho verificata.
