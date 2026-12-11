Ultimi tre `ERROR` in `server.log` (5 in tutto):

1. **Riga 1181: `2026-05-01T19:30:00Z ERROR db timeout on shard 7`**
   Controlla carico, lock e slow query dello shard 7 e confrontalo con gli altri shard per capire se il problema è solo lì o se il timeout del client è troppo basso.

2. **Riga 1189: `2026-05-01T19:40:00Z ERROR cache eviction storm`**
   Controlla memoria usata rispetto al limite, eviction policy e TTL, e se il picco di scritture nasce dal timeout db di 10 minuti prima (retry, ricarichi in massa).

3. **Riga 1197: `2026-05-01T19:55:00Z ERROR payment webhook 503`**
   Controlla chi ha risposto 503 (il vostro endpoint, un proxy o il provider) e se l'evento è stato ritentato; se no, riconcilia i pagamenti di quella finestra.

Nota: queste righe hanno timestamp 19:30–19:55 ma nel file stanno tra righe delle 23:40–23:56 e non hanno il tag `[componente]`, quindi controlla orologio, fuso o buffering di chi le scrive prima di correlarle con altri eventi.
