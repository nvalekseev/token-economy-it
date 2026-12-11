#!/usr/bin/env python3
"""CLAUDE.md è l'unica fonte delle regole; asciutto.py della skill token-economy-it è l'unica fonte del linter.

  python3 -I scripts/sync.py          # copia le regole in AGENTS.md, nella regola Cursor e nella SKILL.md; copia asciutto.py
  python3 -I scripts/sync.py --check  # non scrive nulla, exit 1 se una copia è diversa (CI)
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rules = open(os.path.join(ROOT, 'CLAUDE.md'), encoding='utf-8').read()
linter = open(os.path.join(ROOT, 'skills/token-economy-it/scripts/asciutto.py'), encoding='utf-8').read()
CURSOR_FM = '---\ndescription: Economia dei token in italiano: output dei tool ridotti, risposte asciutte, niente burocratese.\nglobs:\nalwaysApply: true\n---\n\n'
BLOCK = re.compile(r'(<!-- regole:inizio[^\n]*-->\n).*?(<!-- regole:fine -->)', re.S)


def skill(path):
    text = open(path, encoding='utf-8').read()
    return BLOCK.sub(lambda m: m.group(1) + rules + m.group(2), text)


targets = {
    'AGENTS.md': lambda p: rules,
    '.cursor/rules/token-economy-it.mdc': lambda p: CURSOR_FM + rules,
    'skills/token-economy-it/SKILL.md': skill,
    'skills/token-audit-it/scripts/asciutto.py': lambda p: linter,
}
drift = 0
for rel, render in targets.items():
    p = os.path.join(ROOT, rel)
    old = open(p, encoding='utf-8').read() if os.path.exists(p) else None
    new = render(p)
    if old != new:
        if '--check' in sys.argv:
            print(f'diverso: {rel} (esegui python3 -I scripts/sync.py)'); drift = 1
        else:
            open(p, 'w', encoding='utf-8').write(new); print(f'aggiornato {rel}')
sys.exit(drift)
