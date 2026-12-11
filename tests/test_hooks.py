"""Controlla hooks/economy.py su input simulati di Claude Code. Esegui: python3 -I tests/test_hooks.py"""
import json, os, subprocess, sys, tempfile, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(REPO, 'hooks', 'economy.py')
tmp = tempfile.mkdtemp()
env = dict(os.environ, HOME=tmp, TMPDIR=tmp)
fails = 0


def run(mode, payload):
    p = subprocess.run([sys.executable, '-I', HOOK, mode], input=json.dumps(payload) if isinstance(payload, dict) else payload,
                       capture_output=True, text=True, env=env, timeout=10)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)['hookSpecificOutput'] if p.stdout.strip() else None


def check(name, got, want):
    global fails
    ok = want(got)
    fails += not ok
    print(('ok   ' if ok else 'FAIL ') + name)


def read(sid, tool, ti):
    return run('read', {'session_id': sid, 'cwd': tmp, 'tool_name': tool, 'tool_input': ti})


open(os.path.join(tmp, 'big.txt'), 'w').write('x\n' * 500)
open(os.path.join(tmp, 'small.txt'), 'w').write('x\n' * 10)
big, small = os.path.join(tmp, 'big.txt'), os.path.join(tmp, 'small.txt')

out = run('rules', {'hook_event_name': 'SessionStart', 'source': 'startup', 'cwd': tmp, 'session_id': 's'})
check('regole iniettate se nessun CLAUDE.md le contiene', out, lambda o: o and 'Dagli output dei tool' in o['additionalContext'])
check('nome evento del sub-agente rispedito', run('rules', {'hook_event_name': 'SubagentStart', 'cwd': tmp}),
      lambda o: o and o['hookEventName'] == 'SubagentStart')
check('nessuna iniezione sotto un repo il cui CLAUDE.md ha già le regole',
      run('rules', {'hook_event_name': 'SessionStart', 'cwd': os.path.join(REPO, 'tests')}), lambda o: o is None)
check('Read intera di un file lungo segnalata', read('s', 'Read', {'file_path': big}), lambda o: o and '500 righe' in o['additionalContext'])
check('stessa Read senza modifiche segnalata', read('s', 'Read', {'file_path': big}), lambda o: o and 'già stato letto' in o['additionalContext'])
check('terza Read identica in silenzio', read('s', 'Read', {'file_path': big}), lambda o: o is None)
check('Read breve per intervallo in silenzio', read('s', 'Read', {'file_path': small, 'offset': 1, 'limit': 5}), lambda o: o is None)
time.sleep(1.1); open(small, 'a').write('y\n')
check('Read dopo una modifica del file in silenzio', read('s', 'Read', {'file_path': small, 'offset': 1, 'limit': 5}), lambda o: o is None)
check('cat di un file lungo segnalato', read('s2', 'Bash', {'command': 'cat big.txt'}), lambda o: o and 'per intero' in o['additionalContext'])
check('cat in una pipeline ignorato', read('s3', 'Bash', {'command': 'cat big.txt | head'}), lambda o: o is None)
check('head -n 5000 su un file lungo segnalato', read('s5', 'Bash', {'command': 'head -n 5000 big.txt'}),
      lambda o: o and '500 righe' in o['additionalContext'])
check('head -n 50 in silenzio', read('s6', 'Bash', {'command': 'head -n 50 big.txt'}), lambda o: o is None)
check("sed -n '1,450p' segnalato", read('s7', 'Bash', {'command': "sed -n '1,450p' big.txt"}),
      lambda o: o and 'per 450 righe' in o['additionalContext'])
check('Read con limit 450 segnalata', read('s8', 'Read', {'file_path': big, 'offset': 1, 'limit': 450}),
      lambda o: o and 'per 450 righe' in o['additionalContext'])
check('Read da offset 450 senza limit in silenzio', read('s9', 'Read', {'file_path': big, 'offset': 450}), lambda o: o is None)
proj = os.path.join(tmp, 'proj'); os.makedirs(os.path.join(proj, '.claude'))
open(os.path.join(proj, '.claude', 'CLAUDE.md'), 'w').write(open(os.path.join(REPO, 'CLAUDE.md')).read())
check('nessuna iniezione se le regole sono in .claude/CLAUDE.md', run('rules', {'hook_event_name': 'SessionStart', 'cwd': proj}), lambda o: o is None)
read('s4', 'Read', {'file_path': small, 'offset': 2, 'limit': 3})
run('rules', {'hook_event_name': 'SessionStart', 'source': 'compact', 'cwd': REPO, 'session_id': 's4'})
check('la compattazione azzera la cronologia delle letture', read('s4', 'Read', {'file_path': small, 'offset': 2, 'limit': 3}), lambda o: o is None)

# Read parallele nello stesso messaggio: lo stato deve restare JSON valido e contenerle tutte
files = []
for i in range(12):
    p = os.path.join(tmp, f'f{i}.txt'); open(p, 'w').write('a\n'); files.append(p)
procs = [subprocess.Popen([sys.executable, '-I', HOOK, 'read'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, text=True)
         for _ in files]
for pr, f in zip(procs, files):
    pr.stdin.write(json.dumps({'session_id': 'par', 'cwd': tmp, 'tool_name': 'Read', 'tool_input': {'file_path': f}})); pr.stdin.close()
for pr in procs:
    pr.wait(10)
state = json.load(open(os.path.join(tmp, 'token-economy-it-hooks', 'par.json')))
check('12 Read parallele: stato valido con 12 letture', state, lambda s: len(s['reads']) == 12)

old = os.path.join(tmp, 'token-economy-it-hooks', 'old.json'); open(old, 'w').write('{}')
os.utime(old, (time.time() - 8 * 86400,) * 2)
run('rules', {'hook_event_name': 'SessionStart', 'source': 'startup', 'cwd': tmp, 'session_id': 'x'})
check('file di stato più vecchi di 7 giorni cancellati', os.path.exists(old), lambda e: not e)
p = subprocess.run([sys.executable, '-I', HOOK, 'read'], input='non json', capture_output=True, text=True, env=env)
check('input non valido: exit 0 in silenzio', p, lambda p: p.returncode == 0 and not p.stdout)
sys.exit(1 if fails else 0)
