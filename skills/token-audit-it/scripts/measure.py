#!/usr/bin/env python3
"""Misura dove Claude Code spende i token, dalle trascrizioni su questa macchina.

Legge ~/.claude/projects senza modificarlo e stampa solo aggregati, mai il contenuto delle trascrizioni.
Deriva da tools/measure.py di gatalifeltd/economizer-skills (MIT), con queste modifiche: i prezzi si
passano come opzione invece di modificare il codice; --since vale 14 giorni fa; una sezione sulla lingua
(quota di risposte in italiano, caratteri per token di output, burocratese ogni 1000 parole, con
asciutto.py); le sessioni saltate sotto /tmp sono contate, non nascoste.

  python3 -I measure.py audit                                     # ultimi 14 giorni
  python3 -I measure.py audit  --since 2026-11-10 --until 2026-11-24 --project mio-progetto
  python3 -I measure.py audit  --marker "Dagli output dei tool"   # le regole erano nel contesto?
  python3 -I measure.py replay --windows 400,450,500,550,600      # finestra di auto-compattazione
  python3 -I measure.py rework --calls 40                         # errori e riletture dopo una compattazione
  python3 -I measure.py audit  --prices 3,3.75,6,0.3,15 --usd     # $/MTok del tuo modello

Le quote sono di un conto stimato: token pesati con --prices (input, scrittura cache 5m, scrittura cache 1h,
lettura cache, output, in $/MTok). Il default è la tabella prezzi dello script originale.
"""
import argparse, glob, importlib.util, json, os, re, statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

PRICE = dict(inp=4.0, w5=5.0, w1=8.0, read=0.20, out=20.0)
CHARS_PER_TOKEN = 3.5   # only for sizing tool results in context; language stats use real output_tokens
IMAGE_TOKENS = 1600
ROOT = os.path.expanduser('~/.claude/projects')
SHOT = ('screenshot', 'zoom')
WHOLE_FILE = re.compile(r'^\s*(cat|bat|nl|less|more)\s+[^|<>;&]*$')
HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = {'it': 'italiano', 'en': 'inglese', 'mixed': 'misto', 'ru': 'russo', 'other': 'altro alfabeto', '?': 'troppo brevi'}


def load_asciutto():
    p = os.path.join(HERE, 'asciutto.py')
    if not os.path.exists(p):
        return None
    spec = importlib.util.spec_from_file_location('asciutto', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


ASC = load_asciutto()


def args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['audit', 'replay', 'rework'])
    p.add_argument('--since', default=(datetime.now(timezone.utc) - timedelta(days=14)).strftime('%Y-%m-%d'),
                   help='AAAA-MM-GG[THH:MM] (UTC); default 14 giorni fa')
    p.add_argument('--until', default='9999', help='AAAA-MM-GG[THH:MM] (UTC), escluso')
    p.add_argument('--project', default='', help='solo le sessioni la cui cartella di lavoro contiene questo testo')
    p.add_argument('--marker', default='', help='audit: conta le chiamate principali che hanno questo testo nel contesto')
    p.add_argument('--windows', default='300,350,400,450,500,550,600', help='replay: soglie in migliaia di token')
    p.add_argument('--calls', type=int, default=40, help='rework: chiamate confrontate prima e dopo una compattazione')
    p.add_argument('--prices', default='', help='$/MTok: input,write5m,write1h,read,output (default: la tabella dell\'originale)')
    p.add_argument('--include-tmp', action='store_true', help='legge anche le sessioni avviate sotto /tmp (benchmark)')
    p.add_argument('--usd', action='store_true', help='stampa anche gli importi in dollari')
    a = p.parse_args()
    if a.prices:
        vals = [float(x) for x in a.prices.split(',')]
        if len(vals) != 5:
            p.error('--prices vuole 5 numeri: input,write5m,write1h,read,output')
        PRICE.update(zip(('inp', 'w5', 'w1', 'read', 'out'), vals))
    return a


SKIPPED = Counter()


def transcripts(a):
    cut = datetime.fromisoformat(a.since[:10]).timestamp() - 86400
    for f in glob.glob(ROOT + '/**/*.jsonl', recursive=True):
        if os.path.getmtime(f) < cut:
            continue
        if not a.include_tmp and ('/private-tmp' in f or '-private-tmp-' in f):
            SKIPPED['tmp'] += 1
            continue
        yield f, '/subagents/' in f


def records(f):
    for line in open(f, errors='ignore'):
        try:
            yield line, json.loads(line)
        except ValueError:
            continue


def cost(u):
    cc = u.get('cache_creation') or {}
    w5, w1 = cc.get('ephemeral_5m_input_tokens', 0), cc.get('ephemeral_1h_input_tokens', 0)
    if not cc:
        w1 = u.get('cache_creation_input_tokens', 0)
    parts = dict(inp=u.get('input_tokens', 0) * PRICE['inp'], write=w5 * PRICE['w5'] + w1 * PRICE['w1'],
                 read=u.get('cache_read_input_tokens', 0) * PRICE['read'], out=u.get('output_tokens', 0) * PRICE['out'])
    ctx = u.get('input_tokens', 0) + u.get('cache_read_input_tokens', 0) + u.get('cache_creation_input_tokens', 0)
    return {k: v / 1e6 for k, v in parts.items()}, ctx


def project(o):
    cwd = o.get('cwd') or ''
    return os.path.basename(cwd.split('/.claude/worktrees/')[0]) if cwd else None


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(int(len(xs) * q), len(xs) - 1)] if xs else 0


def share(a, b):
    return f'{100 * a / b:.1f}%' if b else '-'


def now_iso():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M')


def language_stats(msgs, L):
    """msgs: message id -> {text: [..], other: bool, out: int}. Adds counts only, never text, to L."""
    if ASC is None:
        return
    for m in msgs.values():
        text = '\n'.join(m['text']).strip()
        if not text:
            continue
        lang = ASC.language(text)
        L['msgs', lang] += 1
        if not m['other'] and m['out']:          # text-only answer: output_tokens is the text itself
            L['chars', lang] += len(text); L['out', lang] += m['out']; L['n', lang] += 1
        if lang == 'it':
            L['words_it'] += len(ASC.words(text))
            for h in ASC.scan(text):
                L['hit', h['id']] += 1; L['hits_it'] += 1


def audit(a):
    end = a.until[:16] if a.until != '9999' else now_iso()
    days = (datetime.fromisoformat(end) - datetime.fromisoformat(a.since[:16])).total_seconds() / 86400
    T = Counter(); proj_cost = Counter(); models = Counter(); tools = Counter(); content = Counter()
    ctx = defaultdict(list); big = Counter(); comp = []
    beh = Counter(); marked = Counter(); shape = None; L = Counter()
    for f, sub in transcripts(a):
        pj = None; seen = {}; names = {}; ev = []; n = 0; reads = set(); has_marker = False; msgs = {}
        def flush():
            for at, tok, k in ev:
                content[k] += tok * max(n - at, 0) * PRICE['read'] / 1e6
        for line, o in records(f):
            pj = pj or project(o)
            if a.project and pj and a.project not in pj:
                break
            if a.marker and not has_marker and a.marker in line:
                has_marker = True
            t = o.get('type'); ts = (o.get('timestamp') or '')[:16]
            if t == 'api-request-shape' and a.since <= ts < a.until and not sub:
                shape = o
            if t == 'system' and o.get('subtype') == 'compact_boundary':
                if a.since <= ts < a.until:
                    md = o.get('compactMetadata') or {}
                    comp.append((md.get('trigger'), md.get('preTokens') or 0))
                flush(); ev = []; reads = set(); continue
            m = o.get('message') if isinstance(o.get('message'), dict) else {}
            inwin = a.since <= ts < a.until
            if t == 'assistant':
                main = not (sub or o.get('isSidechain'))
                mid = m.get('id'); u = m.get('usage')
                if mid not in seen and u and inwin:
                    seen[mid] = 0; n += 1
                    c, x = cost(u); kind = 'main' if main else 'sub'
                    for k, v in c.items():
                        T[k] += v
                    tot = sum(c.values()); T['cost'] += tot; T['calls_' + kind] += 1; T['cost_' + kind] += tot
                    proj_cost[pj or '?'] += tot; models[m.get('model', '?')] += 1; ctx[kind].append(x)
                    for th in (400e3, 550e3):
                        if x > th:
                            big[(th, 'calls')] += 1; big[(th, 'cost')] += tot
                    if main and a.marker:
                        marked['with' if has_marker else 'without'] += 1
                if main and inwin and mid:
                    rec = msgs.setdefault(mid, {'text': [], 'other': False, 'out': 0})
                    rec['out'] = max(rec['out'], (u or {}).get('output_tokens', 0))
                    for b in m.get('content') or []:
                        if isinstance(b, dict):
                            if b.get('type') == 'text':
                                rec['text'].append(b.get('text') or '')
                            else:
                                rec['other'] = True
                for b in m.get('content') or []:
                    if not (isinstance(b, dict) and b.get('type') == 'tool_use'):
                        continue
                    nm = b.get('name', ''); names[b.get('id')] = nm; inp = b.get('input') or {}
                    ev.append((n, len(json.dumps(inp)) / CHARS_PER_TOKEN, 'input dei tool'))
                    if not (inwin and mid in seen):
                        continue
                    tools[nm] += 1; seen[mid] += 1
                    if not main:
                        continue
                    beh['tool_msgs'] += seen[mid] == 1; beh['multi_msgs'] += seen[mid] == 2
                    if nm == 'Read':
                        key = (inp.get('file_path'), inp.get('offset'), inp.get('limit'))
                        beh['read'] += 1; beh['ranged'] += bool(inp.get('offset') or inp.get('limit'))
                        beh['reread'] += key in reads; reads.add(key)
                    elif nm == 'Bash' and WHOLE_FILE.search(inp.get('command', '')):
                        beh['whole_cat'] += 1
                    elif nm == 'Agent':
                        beh['agent'] += 1
                    elif inp.get('action') in SHOT:
                        beh['shot'] += 1
            elif t == 'user':
                cont = m.get('content')
                for b in cont if isinstance(cont, list) else []:
                    if not (isinstance(b, dict) and b.get('type') == 'tool_result'):
                        continue
                    cc = b.get('content'); img = 0; s = cc if isinstance(cc, str) else ''
                    if isinstance(cc, list):
                        s = ''.join(x.get('text', '') for x in cc if isinstance(x, dict) and x.get('type') == 'text')
                        img = sum(1 for x in cc if isinstance(x, dict) and x.get('type') == 'image')
                    nm = names.get(b.get('tool_use_id'), '?')
                    nm = 'mcp:' + nm.split('__')[1] if nm.startswith('mcp__') else nm
                    ev.append((n, len(s) / CHARS_PER_TOKEN, 'risultato di ' + nm))
                    if img:
                        ev.append((n, img * IMAGE_TOKENS, 'immagini'))
        flush()
        language_stats(msgs, L)

    calls = T['calls_main'] + T['calls_sub']
    if not calls:
        print('nessuna chiamata nel periodo' + (f' ({SKIPPED["tmp"]} sessioni sotto /tmp saltate; --include-tmp le legge)' if SKIPPED['tmp'] else ''))
        return
    usd = (lambda v: f' (${v:,.0f})') if a.usd else (lambda v: '')
    print(f'Periodo {a.since} .. {a.until}, {days:.1f} giorni, {calls:,} chiamate ({T["calls_main"]:,} principali, {T["calls_sub"]:,} dei sub-agenti)'
          + (f'; {SKIPPED["tmp"]} sessioni sotto /tmp saltate' if SKIPPED['tmp'] else ''))
    print(f'Chiamate al giorno {calls / days:,.0f}' + usd(T['cost'] / days).replace(')', ' al giorno)'))
    print('Ripartizione del conto: lettura cache {}, scrittura cache {}, output {}, input fuori cache {}'.format(
        *(share(T[k], T['cost']) for k in ('read', 'write', 'out', 'inp'))))
    for kind in ('main', 'sub'):
        xs = ctx[kind]
        if xs:
            who = 'principali' if kind == 'main' else 'sub-agenti'
            print(f'Contesto per chiamata, {who}: media {st.mean(xs) / 1e3:.0f}k, mediana {pct(xs, .5) / 1e3:.0f}k, p90 {pct(xs, .9) / 1e3:.0f}k'
                  + (f', ${T["cost_" + kind] / T["calls_" + kind]:.4f} per chiamata' if a.usd else ''))
    for th in (400e3, 550e3):
        print(f'Chiamate sopra {th / 1e3:.0f}k: {share(big[(th, "calls")], calls)} delle chiamate, {share(big[(th, "cost")], T["cost"])} del costo')
    auto = [p for tr, p in comp if tr == 'auto']
    print(f'Compattazioni: {len(comp)} ({len(auto)} automatiche, mediana a {pct(auto, .5) / 1e3:.0f}k)')
    print('Costo per progetto: ' + ', '.join(f'{k} {share(v, T["cost"])}' for k, v in proj_cost.most_common(8)))
    print('Modelli: ' + ', '.join(f'{k} {share(v, calls)}' for k, v in models.most_common(5)))
    print('Comportamento nella sessione principale: messaggi con 2+ chiamate a tool {}, Read con offset/limit {}, '
          'Read ripetute dello stesso file e intervallo {}, cat di file interi ogni 100 chiamate {:.2f}, '
          'Agent ogni 100 chiamate {:.2f}, screenshot ogni 100 chiamate {:.2f}'.format(
              share(beh['multi_msgs'], beh['tool_msgs']), share(beh['ranged'], beh['read']), share(beh['reread'], beh['read']),
              100 * beh['whole_cat'] / max(T['calls_main'], 1), 100 * beh['agent'] / max(T['calls_main'], 1),
              100 * beh['shot'] / max(T['calls_main'], 1)))
    if ASC is not None:
        tot = sum(L['msgs', x] for x in LANGS)
        print('Lingua delle risposte (sessione principale, messaggi con testo): ' + ', '.join(
            f'{LANGS[x]} {share(L["msgs", x], tot)}' for x in LANGS if L['msgs', x]))
        cpt = [f'{LANGS[x]} {L["chars", x] / L["out", x]:.2f} ({L["n", x]} risposte)' for x in ('it', 'en') if L['out', x]]
        print('Caratteri per token di output, risposte di solo testo: ' + (', '.join(cpt) if cpt else
              'nessuna risposta di solo testo (thinking o tool in ogni messaggio)'))
        if L['words_it']:
            top = sorted(((k[1], v) for k, v in L.items() if isinstance(k, tuple) and k[0] == 'hit'), key=lambda kv: -kv[1])[:6]
            print(f'Formule e burocratese nelle risposte in italiano: {1000 * L["hits_it"] / L["words_it"]:.1f} ogni 1000 parole'
                  + (' (le più frequenti: ' + ', '.join(f'{k} {v}' for k, v in top) + ')' if top else ''))
    else:
        print('Lingua delle risposte: asciutto.py non è accanto a questo script, sezione saltata')
    if a.marker:
        print(f'Chiamate principali con il testo del marker nel contesto: {share(marked["with"], marked["with"] + marked["without"])}')
    print('Lettura cache per contenuto (stima, quota del costo di lettura cache): ' + ', '.join(
        f'{k} {share(v, T["read"])}' for k, v in content.most_common(10)))
    print('Tool più chiamati: ' + ', '.join(f'{k} {v}' for k, v in tools.most_common(20)))
    mcp = Counter()
    for k, v in tools.items():
        if k.startswith('mcp__'):
            mcp[k.split('__')[1]] += v
    print('Chiamate per server MCP: ' + (', '.join(f'{k} {v}' for k, v in mcp.most_common()) or 'nessuna'))
    if shape:
        tl = []
        def find(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k == 'tools' and isinstance(v, list) and v and isinstance(v[0], dict):
                        tl.extend(v)
                    else:
                        find(v)
            elif isinstance(x, list):
                for v in x:
                    find(v)
        find(shape.get('shape'))
        sizes = sorted(((len(json.dumps(t)), t.get('name', '?')) for t in tl), reverse=True)
        print(f'Schemi dei tool nell\'ultima richiesta principale: {len(sizes)} tool, ~{sum(s for s, _ in sizes) / CHARS_PER_TOKEN / 1e3:.1f}k token per chiamata; i più grandi: '
              + ', '.join(f'{nm} {s / CHARS_PER_TOKEN / 1e3:.1f}k ({tools.get(nm, 0)} chiamate)' for s, nm in sizes[:8]))


def main_sequences(a, with_compactions=False):
    """Per main session: list of calls {cost, ctx, err, reads} in the window, plus compaction positions."""
    for f, sub in transcripts(a):
        if sub:
            continue
        seen = set(); s = []; comps = []; pj = None
        for _, o in records(f):
            pj = pj or project(o)
            if a.project and pj and a.project not in pj:
                break
            ts = (o.get('timestamp') or '')[:16]
            if not (a.since <= ts < a.until):
                continue
            if o.get('subtype') == 'compact_boundary':
                comps.append((len(s), (o.get('compactMetadata') or {}).get('trigger'))); continue
            m = o.get('message') if isinstance(o.get('message'), dict) else {}
            if o.get('type') == 'assistant' and not o.get('isSidechain'):
                u = m.get('usage'); mid = m.get('id')
                if u and mid not in seen:
                    seen.add(mid); c, x = cost(u); s.append(dict(cost=sum(c.values()), ctx=x, err=0, reads=[]))
                for b in m.get('content') or []:
                    if s and isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'Read':
                        s[-1]['reads'].append((b.get('input') or {}).get('file_path'))
            elif o.get('type') == 'user' and s and isinstance(m.get('content'), list):
                s[-1]['err'] += sum(1 for b in m['content'] if isinstance(b, dict) and b.get('type') == 'tool_result' and b.get('is_error'))
        if len(s) > 1:
            yield (s, comps) if with_compactions else s


def replay(a):
    POST, SUMMARY, BUFFER = 92e3, 15e3, 32e3   # context after a compaction, summary output, trigger = window - buffer
    seqs = [[c['ctx'] for c in s] for s in main_sequences(a)]
    if not seqs:
        print('nessuna sessione principale nel periodo'); return
    def run(T):
        total = 0; comps = 0; heavy = 0
        for s in seqs:
            sim = s[0]; c = 0
            for i, x in enumerate(s):
                if i:
                    d = x - s[i - 1]
                    sim = min(sim, x) if d < -100e3 else sim + d   # a real compaction in the data also resets
                if sim > T - BUFFER:
                    total += sim * PRICE['read'] / 1e6 + POST * PRICE['w1'] / 1e6 + SUMMARY * PRICE['out'] / 1e6
                    comps += 1; c += 1; sim = POST
                total += sim * PRICE['read'] / 1e6
            heavy += c >= 3
        return total, comps, heavy
    ws = [int(w) * 1000 for w in a.windows.split(',')]
    ref = run(max(ws))[0]
    print(f'{len(seqs)} sessioni principali, {sum(map(len, seqs)):,} chiamate. Costo di lettura cache e compattazioni rispetto '
          f'a una finestra di {max(ws) // 1000}k (il dettaglio perso dopo una compattazione non è nel modello; '
          'le finestre più grandi di quella in uso non si vedono nei dati):')
    for w in ws:
        c, n, h = run(w)
        print(f'  {w // 1000}k: {100 * (c / ref - 1):+.1f}%, {n} compattazioni in più, {h} sessioni con 3 o più' + (f', ${c:,.0f}' if a.usd else ''))


def rework(a):
    """Compare the K calls after each auto compaction with the K calls before it, in the same session."""
    K = a.calls; B = Counter(); A = Counter(); n = 0
    for s, comps in main_sequences(a, with_compactions=True):
        for at, trig in comps:
            if trig != 'auto' or at < K or at + K > len(s):
                continue
            n += 1
            early_before = {r for c in s[:at - K] for r in c['reads']}
            early_after = {r for c in s[:at] for r in c['reads']}
            for side, calls, early in ((B, s[at - K:at], early_before), (A, s[at:at + K], early_after)):
                for c in calls:
                    side['cost'] += c['cost']; side['err'] += c['err']
                    side['reread'] += sum(r in early for r in c['reads'])
    if not n:
        print('nessuna compattazione automatica con abbastanza chiamate prima e dopo'); return
    print(f'{n} compattazioni automatiche, {K} chiamate principali prima e dopo ciascuna (medie per compattazione):')
    print(f'  errori dei tool {B["err"] / n:.2f} -> {A["err"] / n:.2f}; letture di file già letti {B["reread"] / n:.2f} -> {A["reread"] / n:.2f}; '
          f'costo delle {K} chiamate dopo = {share(A["cost"], B["cost"])} delle {K} prima'
          + (f' (${A["cost"] / n:.2f} vs ${B["cost"] / n:.2f})' if a.usd else ''))
    print('  Più errori o riletture dopo le compattazioni vogliono dire dettaglio perso: pesali contro il risparmio di replay.')


if __name__ == '__main__':
    a = args()
    {'audit': audit, 'replay': replay, 'rework': rework}[a.cmd](a)
