#!/usr/bin/env python3
"""Valuta le risposte del benchmark: lunghezza, burocratese e qualità (fatti attesi presenti).

  python3 -I benchmarks/grade.py <runs-dir> [--usage usage.tsv] [--compare A B] [--out RISULTATI.md]

<runs-dir>/<task>/<braccio>/answer.md      una risposta (altre ripetizioni: <braccio>/run-2/answer.md, run-3/…)
benchmarks/tasks/<task>/checks.json        {"fatto atteso": "regex"}: la risposta è completa se li contiene tutti
usage.tsv (facoltativo)                    task, braccio, contesto finale, durata in ms, token di output (dalla trascrizione);
                                           una riga per corsa, più righe con lo stesso task e braccio sono ripetizioni

La lunghezza è in parole e caratteri, non in token stimati: il rapporto caratteri/token cambia con la lingua
e con il codice, e una stima fissa (3,5 caratteri per token) sbaglierebbe proprio sull'italiano.
"""
import argparse, glob, importlib.util, itertools, json, math, os, random, re, statistics as st
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location(
    'asciutto', os.path.join(HERE, '..', 'skills', 'token-economy-it', 'scripts', 'asciutto.py'))
asciutto = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(asciutto)
BASE = 'senza'


def answers(runs):
    for f in sorted(glob.glob(os.path.join(runs, '*', '*', '**', 'answer.md'), recursive=True)):
        task, arm = os.path.relpath(f, runs).split(os.sep)[:2]
        yield task, arm, open(f, encoding='utf-8').read()


def grade(task, text):
    p = os.path.join(HERE, 'tasks', task, 'checks.json')
    checks = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
    passed = {name: bool(re.search(rx, text, re.I)) for name, rx in checks.items()}
    s = asciutto.summary(text)
    return dict(words=s['words'], chars=s['chars'], filler=s['hits'], lang=asciutto.language(text),
                passed=sum(passed.values()), total=len(passed), missing=[k for k, v in passed.items() if not v])


def gmean_ratio(pairs):
    pairs = [(a, b) for a, b in pairs if a and b]
    return math.exp(st.mean(math.log(a / b) for a, b in pairs)) if pairs else float('nan')


def load_usage(path):
    """{(task, braccio): [corse]}; più righe con lo stesso task e braccio sono ripetizioni."""
    u = defaultdict(list)
    for line in open(path, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) >= 4:
            u[(f[0], f[1])].append(dict(ctx=int(f[2]), ms=int(f[3]), out=int(f[4]) if len(f) > 4 and f[4] else None))
    return u


def outs(u, t, arm):
    return [r['out'] for r in u.get((t, arm), []) if r['out']]


def compare(u, tasks, a, b, cap=200_000):
    """Token di output di b rispetto ad a: rapporto (media geometrica fra i compiti dei rapporti fra medie)
    e p a due code da un test di permutazione dentro ogni compito (esatto fino a `cap` combinazioni)."""
    groups = [(outs(u, t, a), outs(u, t, b)) for t in tasks]
    groups = [(x, y) for x, y in groups if x and y]
    if not groups:
        return None
    stat = lambda pairs: st.mean(math.log(st.mean(y) / st.mean(x)) for x, y in pairs)
    obs = stat(groups)
    per_task = []
    for x, y in groups:
        pool, k = x + y, len(x)
        per_task.append([math.log(st.mean([pool[i] for i in range(len(pool)) if i not in idx]) /
                                  st.mean([pool[i] for i in idx]))
                         for idx in itertools.combinations(range(len(pool)), k)])
    total = math.prod(len(o) for o in per_task)
    if total <= cap:
        combos = itertools.product(*per_task)
    else:
        rnd = random.Random(0); total = cap
        combos = ([rnd.choice(o) for o in per_task] for _ in range(cap))
    hits = sum(abs(st.mean(c)) >= abs(obs) - 1e-12 for c in combos)
    return dict(ratio=math.exp(obs), p=hits / total, tasks=len(groups),
                runs=(sum(len(x) for x, _ in groups), sum(len(y) for _, y in groups)),
                wins=sum(st.mean(y) < st.mean(x) for x, y in groups))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('runs'); p.add_argument('--usage'); p.add_argument('--out')
    p.add_argument('--compare', nargs=2, metavar=('A', 'B'), help='confronta i token di output di B con quelli di A')
    a = p.parse_args()
    usage = load_usage(a.usage) if a.usage else {}
    res = defaultdict(list)
    for task, arm, text in answers(a.runs):
        res[(task, arm)].append(grade(task, text))
    tasks = sorted({t for t, _ in res}); arms = sorted({x for _, x in res}, key=lambda x: (x != BASE, x))
    mean = lambda task, arm, k: st.mean(r[k] for r in res[(task, arm)])
    mout = lambda t, arm: st.mean(outs(usage, t, arm)) if outs(usage, t, arm) else None
    out = ['| Task | Braccio | Corse | Parole | vs senza | Burocratese | Fatti attesi | Mancano | Lingua | Token di output (min-max) | vs senza | Secondi |',
           '|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|']
    for t in tasks:
        for arm in arms:
            if (t, arm) not in res:
                continue
            rs = res[(t, arm)]; w = mean(t, arm, 'words')
            base = mean(t, BASE, 'words') if (t, BASE) in res else None
            vs = f'{100 * (w / base - 1):+.0f}%' if base and arm != BASE else ''
            miss = '; '.join(sorted({m for r in rs for m in r['missing']})) or '-'
            xs = outs(usage, t, arm); ot = mout(t, arm); bo = mout(t, BASE)
            otxt = (f'{ot:.0f}' + (f' ({min(xs)}-{max(xs)})' if len(xs) > 1 else '')) if ot else ''
            ovs = f'{100 * (ot / bo - 1):+.0f}%' if ot and bo and arm != BASE else ''
            ms = [r['ms'] for r in usage.get((t, arm), [])]
            out.append(f'| {t} | {arm} | {len(rs)} | {w:.0f} | {vs} | {mean(t, arm, "filler"):.1f} | '
                       f'{sum(r["passed"] for r in rs)}/{sum(r["total"] for r in rs)} | {miss} | '
                       f'{"/".join(sorted({r["lang"] for r in rs}))} | {otxt} | {ovs} | {f"{st.mean(ms) / 1000:.0f}" if ms else ""} |')
    out += ['', '| Braccio | Parole vs senza (media geometrica) | Token di output vs senza | Burocratese per risposta | Fatti attesi |', '|---|---:|---:|---:|---:|']
    for arm in arms:
        ts = [t for t in tasks if (t, arm) in res and (t, BASE) in res]
        r = gmean_ratio([(mean(t, arm, 'words'), mean(t, BASE, 'words')) for t in ts])
        fil = st.mean(mean(t, arm, 'filler') for t in ts) if ts else 0
        ok = sum(x['passed'] for t in ts for x in res[(t, arm)]); tot = sum(x['total'] for t in ts for x in res[(t, arm)])
        ro = gmean_ratio([(mout(t, arm), mout(t, BASE)) for t in ts])
        fmt = lambda x: '' if arm == BASE or x != x else f'{100 * (x - 1):+.0f}%'
        out.append(f'| {arm} | {fmt(r)} | {fmt(ro)} | {fil:.1f} | {ok}/{tot} |')
    if a.compare:
        c = compare(usage, tasks, *a.compare)
        out += [''] + ([f'{a.compare[1]} rispetto a {a.compare[0]}, token di output: {100 * (c["ratio"] - 1):+.0f}% '
                        f'(media geometrica su {c["tasks"]} compiti, {c["runs"][0]} e {c["runs"][1]} corse; '
                        f'{a.compare[1]} spende meno in {c["wins"]} compiti su {c["tasks"]}; '
                        f'p = {c["p"]:.3f}, test di permutazione dentro ogni compito)']
                       if c else [f'nessun compito con token di output per {a.compare[0]} e {a.compare[1]}'])
    text = '\n'.join(out)
    print(text)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(text + '\n')


if __name__ == '__main__':
    main()
