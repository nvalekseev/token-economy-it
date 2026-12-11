Ecco gli ultimi tre errori in `server.log`. In tutto il file ce ne sono 5 su 1200 righe.

1. **Riga 1181, 19:30: `db timeout on shard 7`.** Controlla se lo shard 7 è sano: carico, query lente, lock e connessioni libere nel pool. Confrontalo con gli altri shard per capire se il problema riguarda solo quello.
2. **Riga 1189, 19:40: `cache eviction storm`.** Controlla quanta memoria usa la cache, la politica di eviction e i TTL. Guarda anche se molte chiavi scadono insieme o se la cache si è riempita perché il DB rispondeva lento.
3. **Riga 1197, 19:55: `payment webhook 503`.** Controlla se il servizio dietro il webhook era raggiungibile e se il fornitore dei pagamenti rimanda la notifica. Soprattutto, verifica che nessun pagamento sia rimasto senza conferma.

Due cose che valgono per tutti e tre:
- Sono avvenuti a 25 minuti l'uno dall'altro, quindi potrebbe essere un'unica catena: il DB rallenta, la cache si svuota, il webhook risponde 503. Conviene partire dallo shard 7.
- Gli orari 19:30–19:55 sono fuori sequenza: queste righe stanno in mezzo a righe delle 23:xx. Inoltre non hanno il tag del componente, come `[db]`. Probabilmente sono state scritte in ritardo o da un'altra fonte. Verifica l'orario reale degli eventi prima di confrontarli con metriche o altri log.
