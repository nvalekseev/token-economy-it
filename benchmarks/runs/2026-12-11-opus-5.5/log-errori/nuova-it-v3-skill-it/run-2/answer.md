In `server.log` ci sono 5 `ERROR`. Questi sono gli ultimi tre:

1. **Riga 1181, 19:30:00Z: `ERROR db timeout on shard 7`.** Il problema riguarda solo lo shard 7. Guarda lì le query lente, i lock, la CPU e l'I/O, poi confronta il timeout del client con la latenza reale.
2. **Riga 1189, 19:40:00Z: `ERROR cache eviction storm`.** Controlla memoria e `maxmemory` della cache, la policy di eviction e i TTL scaduti tutti insieme. Verifica anche se è un effetto del timeout sul db di 10 minuti prima: con il db lento la cache si riempie e poi si svuota di colpo.
3. **Riga 1197, 19:55:00Z: `ERROR payment webhook 503`.** Il 503 indica un servizio non disponibile. Controlla se ha risposto così il provider dei pagamenti o il tuo endpoint, poi i retry e i pagamenti rimasti senza conferma. Va controllato per primo, perché riguarda i soldi.

Nota: i tre errori hanno timestamp tra le 19:30 e le 19:55, ma nel file stanno in mezzo a righe delle 23:3x–23:5x. Quindi sono scritti in ritardo di circa 4 ore, oppure c'è uno sfasamento dell'orologio o un buffer di log. Prima di cercare la causa sugli altri sistemi, verifica qual è l'ora giusta.
