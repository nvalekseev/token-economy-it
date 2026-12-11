In `server.log` ci sono 5 `ERROR`. Questi sono gli ultimi tre:

1. `server.log:1181`, 19:30Z: `db timeout on shard 7`
   - Carico dello shard 7 (CPU, I/O, replica lag) intorno alle 19:30.
   - Slow query log, lock o transazioni lunghe su quello shard.
   - Pool di connessioni e timeout lato client.

2. `server.log:1189`, 19:40Z: `cache eviction storm`
   - Memoria della cache, `maxmemory` e policy di eviction.
   - Picchi di chiavi nuove o di valori grandi, hit rate in calo.
   - Effetto sul DB: con tanti miss il carico sullo shard 7 cresce.

3. `server.log:1197`, 19:55Z: `payment webhook 503`
   - Chi ha risposto 503: il provider di pagamento o il nostro endpoint webhook.
   - Se il provider ripete la consegna e se ci sono eventi rimasti senza conferma.
   - Riconcilia i pagamenti di quella finestra con la dashboard del provider.

Sono tre errori in 25 minuti, quindi forse sono un solo incidente: DB lento, poi cache sotto pressione, poi webhook in errore. Parti dallo shard 7.

Dubbi sul log:
- Le tre righe hanno orari 19:30–19:55 ma si trovano tra righe delle 23:40–23:56. Lo scarto è di circa 4 h, come UTC-4.
- Sono le uniche righe senza tag `[componente]`, quindi le scrive probabilmente un altro logger con fuso o orologio sbagliato, oppure le scrive in ritardo.
- Verifica l'ora vera prima di confrontarle con metriche e log di altri servizi.
- Nel file non c'è altro su questi eventi: nessun WARN su shard, cache o pagamenti.
