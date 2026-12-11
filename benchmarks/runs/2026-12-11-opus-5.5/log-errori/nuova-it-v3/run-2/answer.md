Ultimi tre `ERROR` in `server.log` (su 5 in tutto):

1. **Riga 1181, 19:30:00Z: `db timeout on shard 7`**
   Controlla salute e carico dello shard 7 (CPU, I/O, lock, query lente) e se il timeout del client è troppo basso.

2. **Riga 1189, 19:40:00Z: `cache eviction storm`**
   Controlla memoria e `maxmemory`/policy di eviction della cache, e se il timeout sul db delle 19:30 ha fatto ripopolare la cache in massa.

3. **Riga 1197, 19:55:00Z: `payment webhook 503`**
   Controlla se il 503 arriva dal provider o dal nostro endpoint, e che i retry del webhook siano attivi, così i pagamenti di quella finestra non vanno persi.

Nota: le righe `ERROR` hanno timestamp di 4-8 ore indietro rispetto alle righe vicine (es. 19:30 tra righe delle 23:4x). Verifica orologio o timezone di chi le scrive prima di correlarle con altri eventi.
