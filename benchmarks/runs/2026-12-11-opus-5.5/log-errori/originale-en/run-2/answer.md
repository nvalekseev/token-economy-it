Ultimi tre ERROR in `server.log` (5 in totale):

1. **19:30 `db timeout on shard 7`** (riga 1181): controlla lo stato e il carico dello shard 7 (query lente, lock, connessioni del pool) e se il timeout colpisce solo quello shard.
2. **19:40 `cache eviction storm`** (riga 1189): controlla memoria e limiti della cache, TTL che scadono tutti insieme e se è stata la conseguenza del timeout DB di 10 minuti prima.
3. **19:55 `payment webhook 503`** (riga 1197): controlla la disponibilità del servizio che riceve il webhook (o del provider), i retry e se ci sono pagamenti da riconciliare.

Nota: i tre errori hanno timestamp 19:30–19:55 ma stanno in mezzo a righe delle 23:40–23:56, e a differenza delle altre righe non hanno il tag `[componente]`. Conviene verificare se arrivano da un buffer scritto in ritardo o da un'altra sorgente con l'orologio sfasato.
