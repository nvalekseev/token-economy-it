#!/usr/bin/env python3
"""Measure where Claude Code spends tokens, from the transcripts on this machine.

Read-only over ~/.claude/projects; prints aggregates only, never transcript content.
Derived from gatalifeltd/economizer-skills tools/measure.py (MIT), with these changes:
prices are a flag, not an edit; --since defaults to 14 days ago; a language section (share of Italian
answers, characters per output token by language, Italian filler per 1000 words, via asciutto.py);
sessions skipped under /tmp are counted, not hidden.

  python3 -I measure.py audit                                     # last 14 days
  python3 -I measure.py audit  --since 2026-11-10 --until 2026-11-24 --project nesso
  python3 -I measure.py audit  --marker "Dagli output dei tool"   # were the rules in context?
  python3 -I measure.py replay --windows 400,450,500,550,600      # auto-compact window model
  python3 -I measure.py rework --calls 40                         # errors and re-reads after a compaction
  python3 -I measure.py audit  --prices 3,3.75,6,0.3,15 --usd     # your model's $/MTok

Shares are of an estimated bill: token counts weighted by --prices (input, cache write 5m, cache write 1h,
cache read, output, in $/MTok). The default is the price table of the original script.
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
                   help='YYYY-MM-DD[THH:MM] (UTC); default 14 days ago')
    p.add_argument('--until', default='9999', help='YYYY-MM-DD[THH:MM] (UTC), exclusive')
    p.add_argument('--project', default='', help='only sessions whose working directory contains this text')
    p.add_argument('--marker', default='', help='audit: count main calls whose context holds this text')
    p.add_argument('--windows', default='300,350,400,450,500,550,600', help='replay: thresholds in k tokens')
    p.add_argument('--calls', type=int, default=40, help='rework: calls compared before / after a compaction')
    p.add_argument('--prices', default='', help='$/MTok: input,write5m,write1h,read,output (default: the original table)')
    p.add_argument('--include-tmp', action='store_true', help='also read sessions run under /tmp (benchmarks)')
    p.add_argument('--usd', action='store_true', help='print dollar amounts too')
    a = p.parse_args()
    if a.prices:
        vals = [float(x) for x in a.prices.split(',')]
        if len(vals) != 5:
            p.error('--prices needs 5 numbers: input,write5m,write1h,read,output')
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
                    ev.append((n, len(json.dumps(inp)) / CHARS_PER_TOKEN, 'tool inputs'))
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
                    ev.append((n, len(s) / CHARS_PER_TOKEN, 'result: ' + nm))
                    if img:
                        ev.append((n, img * IMAGE_TOKENS, 'images'))
        flush()
        language_stats(msgs, L)

    calls = T['calls_main'] + T['calls_sub']
    if not calls:
        print('no calls in window' + (f' ({SKIPPED["tmp"]} sessions under /tmp skipped; --include-tmp reads them)' if SKIPPED['tmp'] else ''))
        return
    usd = (lambda v: f' (${v:,.0f})') if a.usd else (lambda v: '')
    print(f'Window {a.since} .. {a.until}, {days:.1f} days, {calls:,} calls ({T["calls_main"]:,} main, {T["calls_sub"]:,} subagent)'
          + (f'; {SKIPPED["tmp"]} sessions under /tmp skipped' if SKIPPED['tmp'] else ''))
    print(f'Calls per day {calls / days:,.0f}' + usd(T['cost'] / days).replace(')', ' per day)'))
    print('Bill split: cache read {}, cache write {}, output {}, uncached input {}'.format(
        *(share(T[k], T['cost']) for k in ('read', 'write', 'out', 'inp'))))
    for kind in ('main', 'sub'):
        xs = ctx[kind]
        if xs:
            print(f'Context per call, {kind}: mean {st.mean(xs) / 1e3:.0f}k, median {pct(xs, .5) / 1e3:.0f}k, p90 {pct(xs, .9) / 1e3:.0f}k'
                  + (f', ${T["cost_" + kind] / T["calls_" + kind]:.4f} per call' if a.usd else ''))
    for th in (400e3, 550e3):
        print(f'Calls above {th / 1e3:.0f}k: {share(big[(th, "calls")], calls)} of calls, {share(big[(th, "cost")], T["cost"])} of cost')
    auto = [p for tr, p in comp if tr == 'auto']
    print(f'Compactions: {len(comp)} ({len(auto)} auto, median at {pct(auto, .5) / 1e3:.0f}k)')
    print('Cost by project: ' + ', '.join(f'{k} {share(v, T["cost"])}' for k, v in proj_cost.most_common(8)))
    print('Models: ' + ', '.join(f'{k} {share(v, calls)}' for k, v in models.most_common(5)))
    print('Main-session behavior: messages with 2+ tool calls {}, Read with offset/limit {}, Read of the same file and range again {}, '
          'whole-file cat per 100 calls {:.2f}, Agent per 100 calls {:.2f}, screenshots per 100 calls {:.2f}'.format(
              share(beh['multi_msgs'], beh['tool_msgs']), share(beh['ranged'], beh['read']), share(beh['reread'], beh['read']),
              100 * beh['whole_cat'] / max(T['calls_main'], 1), 100 * beh['agent'] / max(T['calls_main'], 1),
              100 * beh['shot'] / max(T['calls_main'], 1)))
    if ASC is not None:
        tot = sum(L['msgs', x] for x in ('it', 'en', 'mixed', 'ru', 'other', '?'))
        print('Answer language (main, messages with text): ' + ', '.join(
            f'{x} {share(L["msgs", x], tot)}' for x in ('it', 'en', 'mixed', 'ru', 'other', '?') if L['msgs', x]))
        cpt = [f'{x} {L["chars", x] / L["out", x]:.2f} ({L["n", x]} text-only answers)' for x in ('it', 'en') if L['out', x]]
        print('Characters per output token, text-only answers: ' + (', '.join(cpt) if cpt else
              'no text-only answers (thinking or tool calls in every message)'))
        if L['words_it']:
            top = sorted(((k[1], v) for k, v in L.items() if isinstance(k, tuple) and k[0] == 'hit'), key=lambda kv: -kv[1])[:6]
            print(f'Italian filler and burocratese: {1000 * L["hits_it"] / L["words_it"]:.1f} per 1000 words'
                  + (' (most frequent: ' + ', '.join(f'{k} {v}' for k, v in top) + ')' if top else ''))
    else:
        print('Answer language: asciutto.py not found next to this script; language section skipped')
    if a.marker:
        print(f'Main calls with the marker text in context: {share(marked["with"], marked["with"] + marked["without"])}')
    print('Cache read by content (estimate, share of cache-read cost): ' + ', '.join(
        f'{k} {share(v, T["read"])}' for k, v in content.most_common(10)))
    print('Top tools by calls: ' + ', '.join(f'{k} {v}' for k, v in tools.most_common(20)))
    mcp = Counter()
    for k, v in tools.items():
        if k.startswith('mcp__'):
            mcp[k.split('__')[1]] += v
    print('MCP servers by calls: ' + (', '.join(f'{k} {v}' for k, v in mcp.most_common()) or 'none'))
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
        print(f'Tool schemas in the latest main request: {len(sizes)} tools, ~{sum(s for s, _ in sizes) / CHARS_PER_TOKEN / 1e3:.1f}k tokens per call; largest: '
              + ', '.join(f'{nm} {s / CHARS_PER_TOKEN / 1e3:.1f}k ({tools.get(nm, 0)} calls)' for s, nm in sizes[:8]))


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
        print('no main sessions in window'); return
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
    print(f'{len(seqs)} main sessions, {sum(map(len, seqs)):,} calls. Cache read + compaction cost vs a {max(ws) // 1000}k window '
          '(lost detail after a compaction is not modeled; windows above the one in use are not visible in the data):')
    for w in ws:
        c, n, h = run(w)
        print(f'  {w // 1000}k: {100 * (c / ref - 1):+.1f}%, {n} extra compactions, {h} sessions with 3+' + (f', ${c:,.0f}' if a.usd else ''))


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
        print('no auto compactions with enough calls on both sides'); return
    print(f'{n} auto compactions, {K} main calls before vs after each (means per compaction):')
    print(f'  tool errors {B["err"] / n:.2f} -> {A["err"] / n:.2f}; reads of files read earlier {B["reread"] / n:.2f} -> {A["reread"] / n:.2f}; '
          f'cost of the {K} calls after = {share(A["cost"], B["cost"])} of the {K} before'
          + (f' (${A["cost"] / n:.2f} vs ${B["cost"] / n:.2f})' if a.usd else ''))
    print('  Rising errors or re-reads after compactions mean lost detail; weigh them against the replay saving.')


if __name__ == '__main__':
    a = args()
    {'audit': audit, 'replay': replay, 'rework': rework}[a.cmd](a)
