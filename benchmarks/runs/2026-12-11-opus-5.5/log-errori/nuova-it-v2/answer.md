Ultimi tre `ERROR` in `server.log` (5 in totale):

1. `server.log:1181` — `db timeout on shard 7` (19:30Z)
   - Stato dello shard 7 verso le 19:30: CPU, I/O, lock, query lente, lag di replica.
   - Saturazione del connection pool e timeout configurato.
   - Se hanno rallentato anche gli altri shard o solo il 7.

2. `server.log:1189` — `cache eviction storm` (19:40Z)
   - Memoria usata rispetto al limite e policy di eviction.
   - TTL che scadono tutti insieme, picco di scritture o valori molto grandi.
   - Hit rate e carico sul db subito dopo: le miss finiscono sul db.

3. `server.log:1197` — `payment webhook 503` (19:55Z)
   - Dal log non si capisce chi ha restituito il 503 (il nostro endpoint o il provider): guarda il registro consegne e retry del provider di pagamento.
   - Che nessun pagamento sia andato perso o processato due volte (idempotenza sui retry).

Note:
- I tre errori cadono in 25 minuti: possibile cascata tra db, cache e webhook; è un'ipotesi, il log non la prova, va confrontata con le metriche 19:30–20:00.
- I timestamp degli `ERROR` (19:30–19:55) sono circa 4 ore indietro rispetto alle righe vicine (23:39–23:56): scrittura ritardata, clock skew o fuso sbagliato, da chiarire prima di correlare con altri sistemi.
- Le tre righe non hanno il tag `[componente]` né dettagli (stack trace, request id): per andare a fondo servono i log di db, cache e servizio webhook.
