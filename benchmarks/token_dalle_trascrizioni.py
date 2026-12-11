#!/usr/bin/env python3
"""Righe di usage.tsv dalle trascrizioni dei sub-agenti di Claude Code.

  python3 -I benchmarks/token_dalle_trascrizioni.py <cartella-trascrizioni> agenti.tsv >> runs/<etichetta>/usage.tsv

agenti.tsv: id dell'agente, compito, braccio (una riga per corsa). La trascrizione è <cartella>/<id>.output
(o <id>.jsonl). Su stdout: compito, braccio, contesto finale, durata in ms, token di output (somma di
usage.output_tokens per messaggio, thinking compreso). Su stderr, per ogni corsa: se l'agente ha aperto
SKILL.md o lanciato asciutto.py, con qualsiasi strumento (Read, Skill o cat in Bash).
"""
import json, os, sys
from datetime import datetime


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    tdir, agents = sys.argv[1:]
    for line in open(agents, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) < 3:
            continue
        aid, task, arm = f[:3]
        path = next((p for p in (os.path.join(tdir, aid + e) for e in ('.output', '.jsonl')) if os.path.exists(p)), None)
        if not path:
            print(f'{aid}: trascrizione non trovata', file=sys.stderr); continue
        out = 0; seen = set(); last = {}; t0 = t1 = None; skill = lint = False
        for l in open(path, encoding='utf-8', errors='ignore'):
            try:
                o = json.loads(l)
            except ValueError:
                continue
            ts = o.get('timestamp')
            if ts:
                t0 = t0 or ts; t1 = ts
            m = o.get('message') if isinstance(o.get('message'), dict) else {}
            if o.get('type') != 'assistant':
                continue
            u = m.get('usage')
            if u:
                last = u
                if m.get('id') not in seen:
                    seen.add(m.get('id')); out += u.get('output_tokens', 0)
            for b in m.get('content') or []:
                if isinstance(b, dict) and b.get('type') == 'tool_use':
                    s = json.dumps(b.get('input'), ensure_ascii=False)
                    skill |= 'SKILL.md' in s or b.get('name') == 'Skill'
                    lint |= 'asciutto' in s
        ctx = sum(last.get(k, 0) for k in ('input_tokens', 'cache_read_input_tokens', 'cache_creation_input_tokens'))
        ms = int((datetime.fromisoformat(t1.replace('Z', '+00:00')) - datetime.fromisoformat(t0.replace('Z', '+00:00'))).total_seconds() * 1000) if t0 else 0
        print(f'{task}\t{arm}\t{ctx}\t{ms}\t{out}')
        print(f'{task} {arm} {aid}: output {out}, skill {"sì" if skill else "no"}, linter {"sì" if lint else "no"}', file=sys.stderr)


if __name__ == '__main__':
    main()
