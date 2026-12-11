Gli ultimi tre ERROR in `server.log`:

1. **Riga 1181, 19:30:00Z, `db timeout on shard 7`.** Controlla se lo shard 7 è vivo e quanto è carico (CPU, I/O, lock, query lente), e se il pool di connessioni verso di lui è esaurito.
2. **Riga 1189, 19:40:00Z, `cache eviction storm`.** Guarda memoria e `maxmemory`/policy di eviction della cache. Verifica anche se è la conseguenza del timeout sul DB: le letture che falliscono riempiono la cache o la svuotano. Infine cerca TTL che scadono tutti insieme.
3. **Riga 1197, 19:55:00Z, `payment webhook 503`.** Vedi se il 503 arriva dal provider di pagamento o dal tuo endpoint. Nel secondo caso è probabile che derivi da DB/cache degradati. Controlla poi che il provider ritenti l'invio e che i pagamenti di quella finestra non siano andati persi.

Nota: i tre errori cadono in 25 minuti e sembrano una catena (DB, poi cache, poi webhook), quindi parti dallo shard 7. Inoltre i loro timestamp (19:30–19:55) sono indietro di circa 4 ore rispetto alle righe vicine (23:xx). Verifica se c'è clock skew o se il logging è bufferizzato prima di correlarli con altre metriche.
