Nel file ci sono 5 righe ERROR. Le ultime tre sono queste (l'ordine è lo stesso sia per posizione nel file sia per orario):

**1. 19:30:00Z, `db timeout on shard 7`** (riga 1181)
Da controllare:
- carico dello shard 7 in quel momento: CPU, I/O, lock, query lente;
- se gli altri shard erano a posto o se il problema era generale;
- rete verso quel nodo e pool di connessioni del servizio (connessioni esaurite?);
- se il timeout impostato è adeguato o troppo stretto.

**2. 19:40:00Z, `cache eviction storm`** (riga 1189)
Da controllare:
- memoria della cache: uso rispetto al limite, policy di eviction;
- hit rate e numero di scritture in quei minuti;
- chiavi molto grandi o tante chiavi con lo stesso TTL che scadono insieme;
- il legame con l'errore di 10 minuti prima: se la cache svuota, le richieste finiscono sul db, e un db lento a sua volta peggiora la cache.

**3. 19:55:00Z, `payment webhook 503`** (riga 1197)
Questo è il più urgente, perché può lasciare pagamenti incassati con ordini non aggiornati.
- Per prima cosa, capire la direzione. Se è il provider di pagamento a chiamare noi e a ricevere 503, il nostro endpoint era giù o sovraccarico, forse per via di db e cache. Se siamo noi a chiamare il provider, va guardata la sua status page.
- Se i retry sono partiti e sono andati a buon fine.
- Nel pannello del provider, quali eventi di pagamento risultano non consegnati, da riconciliare a mano.

I tre errori cadono in 25 minuti e potrebbero essere un'unica catena (shard 7 lento, poi cache sotto pressione, poi webhook che risponde 503). Il log non basta a dimostrarlo: le righe intorno sono solo messaggi di routine ("heartbeat ok", "cache hit" e simili). Partirei dallo shard 7.

Una nota sugli orari: queste tre righe dicono 19:30–19:55, ma nel file stanno tra righe delle 23:39 e delle 23:56, e a differenza delle altre non hanno il tag del modulo (`[db]`, `[cache]`...). Lo stesso succede ai due errori precedenti. Quindi gli ERROR vengono scritti in ritardo, da un altro processo o con un orologio sfasato di circa 4 ore. Prima di confrontarli con metriche o altri log, conviene capire quale dei due orari è quello vero.
