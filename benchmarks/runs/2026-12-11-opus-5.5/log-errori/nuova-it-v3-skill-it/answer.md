Ultimi tre `ERROR` in `server.log` (5 in tutto):

1. **19:30 — `db timeout on shard 7`** (riga 1181): controlla carico, query lente e lock sullo shard 7, poi il timeout del client e il pool di connessioni.
2. **19:40 — `cache eviction storm`** (riga 1189): controlla memoria e policy di eviction della cache e se le chiavi sono scadute tutte insieme (TTL uguali); può essere legato al timeout DB di 10 minuti prima.
3. **19:55 — `payment webhook 503`** (riga 1197): controlla se il servizio dietro il webhook era giù o sovraccarico a quell'ora e se il provider ripete l'invio, altrimenti i pagamenti vanno riconciliati a mano.

Nota: queste righe hanno timestamp 19:30–19:55 ma stanno tra righe delle 23:40–23:56; verifica se i log arrivano in ritardo (buffer) o se c'è uno sfasamento di orologio.
