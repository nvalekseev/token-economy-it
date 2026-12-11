#!/usr/bin/env python3
"""Valuta le risposte del benchmark: lunghezza, burocratese e qualità (fatti attesi presenti).

  python3 -I benchmarks/grade.py <runs-dir> [--usage usage.tsv] [--out RISULTATI.md]

<runs-dir>/<task>/<braccio>/answer.md      una risposta (più ripetizioni: <braccio>/run-1/answer.md, run-2/…)
benchmarks/tasks/<task>/checks.json        {"fatto atteso": "regex"}: la risposta è completa se li contiene tutti
usage.tsv (facoltativo)                    task, braccio, token della sessione, durata in ms, token di output (dalla trascrizione)

La lunghezza è in parole e caratteri, non in token stimati: il rapporto caratteri/token cambia con la lingua
e con il codice, e una stima fissa (3,5 caratteri per token) sbaglierebbe proprio sull'italiano.
"""
import argparse, glob, importlib.util, json, math, os, re, statistics as st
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


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('runs'); p.add_argument('--usage'); p.add_argument('--out')
    a = p.parse_args()
    usage = {}
    if a.usage:
        for line in open(a.usage):
            f = line.rstrip('\n').split('\t')
            if len(f) >= 4:
                usage[(f[0], f[1])] = (int(f[2]), int(f[3]), int(f[4]) if len(f) > 4 and f[4] else None)
    res = defaultdict(list)
    for task, arm, text in answers(a.runs):
        res[(task, arm)].append(grade(task, text))
    tasks = sorted({t for t, _ in res}); arms = sorted({x for _, x in res}, key=lambda x: (x != BASE, x))
    mean = lambda task, arm, k: st.mean(r[k] for r in res[(task, arm)])
    out = ['| Task | Braccio | Parole | vs senza | Burocratese | Fatti attesi | Mancano | Lingua | Token di output | vs senza | Secondi |',
           '|---|---|---:|---:|---:|---:|---|---|---:|---:|---:|']
    for t in tasks:
        for arm in arms:
            if (t, arm) not in res:
                continue
            rs = res[(t, arm)]; w = mean(t, arm, 'words')
            base = mean(t, BASE, 'words') if (t, BASE) in res else None
            vs = f'{100 * (w / base - 1):+.0f}%' if base and arm != BASE else ''
            miss = '; '.join(sorted({m for r in rs for m in r['missing']})) or '-'
            tok, ms, ot = usage.get((t, arm), (None, None, None))
            bo = usage.get((t, BASE), (None, None, None))[2]
            ovs = f'{100 * (ot / bo - 1):+.0f}%' if ot and bo and arm != BASE else ''
            out.append(f'| {t} | {arm} | {w:.0f} | {vs} | {mean(t, arm, "filler"):.1f} | '
                       f'{sum(r["passed"] for r in rs)}/{sum(r["total"] for r in rs)} | {miss} | '
                       f'{"/".join(sorted({r["lang"] for r in rs}))} | {ot or ""} | {ovs} | {f"{ms / 1000:.0f}" if ms else ""} |')
    out += ['', '| Braccio | Parole vs senza (media geometrica) | Token di output vs senza | Burocratese per risposta | Fatti attesi |', '|---|---:|---:|---:|---:|']
    for arm in arms:
        ts = [t for t in tasks if (t, arm) in res and (t, BASE) in res]
        r = gmean_ratio([(mean(t, arm, 'words'), mean(t, BASE, 'words')) for t in ts])
        fil = st.mean(mean(t, arm, 'filler') for t in ts) if ts else 0
        ok = sum(x['passed'] for t in ts for x in res[(t, arm)]); tot = sum(x['total'] for t in ts for x in res[(t, arm)])
        ro = gmean_ratio([(usage.get((t, arm), (0, 0, None))[2], usage.get((t, BASE), (0, 0, None))[2]) for t in ts])
        fmt = lambda x: '' if arm == BASE or x != x else f'{100 * (x - 1):+.0f}%'
        out.append(f'| {arm} | {fmt(r)} | {fmt(ro)} | {fil:.1f} | {ok}/{tot} |')
    text = '\n'.join(out)
    print(text)
    if a.out:
        open(a.out, 'w', encoding='utf-8').write(text + '\n')


if __name__ == '__main__':
    main()
