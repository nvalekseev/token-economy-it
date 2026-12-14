Ultimi tre `ERROR` in `server.log` (su 5 totali):

1. **riga 1181, 19:30:00Z — `db timeout on shard 7`**: verifica carico, query lente e lock sullo shard 7, poi timeout e pool di connessioni verso quel nodo.
2. **riga 1189, 19:40:00Z — `cache eviction storm`**: controlla memoria della cache, TTL e politica di eviction; può essere un effetto del timeout DB di 10 minuti prima (più miss, più carico).
3. **riga 1197, 19:55:00Z — `payment webhook 503`**: verifica se il 503 arriva dal provider o dal tuo endpoint, la logica di retry e se ci sono pagamenti da riconciliare.

Nota: queste righe hanno orario 19:xx ma stanno tra righe delle 23:4x–23:5x e non hanno il tag `[componente]`; controlla fuso orario o buffering di chi le scrive, altrimenti la sequenza degli eventi può ingannare.
