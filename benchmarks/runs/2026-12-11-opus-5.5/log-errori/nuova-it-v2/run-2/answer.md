Ultimi tre `ERROR` in `server.log` (5 in tutto su 1200 righe), dal più recente:

1. `server.log:1197`: `2026-05-01T19:55:00Z ERROR payment webhook 503`
   - Stato del servizio che riceve il webhook o del provider di pagamento a quell'ora: il 503 indica un servizio non disponibile o sovraccarico.
   - Se il provider ha ritentato l'evento o se il pagamento è andato perso: confronta con la dashboard del provider.
   - Log di load balancer o reverse proxy alle 19:55 e idempotenza dell'handler in caso di retry.

2. `server.log:1189`: `2026-05-01T19:40:00Z ERROR cache eviction storm`
   - Memoria della cache (used vs `maxmemory`) e policy di eviction.
   - Chiavi con lo stesso TTL che scadono insieme o un picco di scritture.
   - Hit rate e carico sul db subito dopo: un'ondata di miss carica il db.

3. `server.log:1181`: `2026-05-01T19:30:00Z ERROR db timeout on shard 7`
   - Salute dello shard 7: CPU, I/O, lock, replica lag.
   - Slow query log e saturazione del pool di connessioni in quell'intervallo.
   - Hot key o partizione sbilanciata: è l'unico shard coinvolto.

Da notare:
- I tre errori cadono in 25 minuti: verifica se hanno una causa comune (picco di traffico, deploy, problema di infrastruttura) partendo dallo shard 7, il più vecchio.
- Le righe `ERROR` non hanno il tag `[componente]` e il loro orario (19:xx) è fuori sequenza rispetto alle righe vicine (23:xx). Prima di correlarle con altri log per orario, controlla quale processo le scrive e il suo orologio.
- Il log non dà altro contesto: niente stack trace, request id o messaggi collegati.
