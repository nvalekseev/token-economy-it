Ultimi tre `ERROR` in `server.log` (5 in tutto su 1200 righe):

1. **Riga 1181, 19:30:00Z: `db timeout on shard 7`**: controlla stato e carico dello shard 7 (CPU, lock, query lente nei suoi log), latenza di rete verso quel nodo e se il timeout del client è troppo basso.
2. **Riga 1189, 19:40:00Z: `cache eviction storm`**: controlla memoria usata contro `maxmemory`, policy di eviction e hit rate; può essere un effetto del timeout sul db di 10 minuti prima (più miss, più riempimenti), oppure un deploy o un flush che ha svuotato la cache.
3. **Riga 1197, 19:55:00Z: `payment webhook 503`**: controlla se il 503 viene dal provider di pagamento o dal nostro endpoint (log del load balancer, health check), se i retry sono partiti e se ci sono pagamenti rimasti senza conferma da riconciliare.

Nota: le tre righe hanno orari 19:30–19:55 ma stanno tra righe delle 23:40–23:55 e non hanno il tag `[componente]`, quindi probabilmente arrivano da un'altra fonte o in ritardo. Quando incroci gli orari con altri sistemi, prendi per buono il timestamp della riga, non la sua posizione nel file.
