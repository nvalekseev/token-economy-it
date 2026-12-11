"""Hook di Claude Code per l'economia dei token. Non blocca mai un tool: qualsiasi errore esce con 0, in silenzio.

  economy.py rules  SessionStart / SubagentStart: aggiunge al contesto le regole del CLAUDE.md del plugin, a meno che
                    un CLAUDE.md / AGENTS.md del progetto (o delle cartelle sopra) o ~/.claude/CLAUDE.md non le contenga già.
  economy.py read   PreToolUse su Read e Bash: una nota accanto al risultato quando una lettura ripete lo stesso file e
                    intervallo senza modifiche, o carica per intero un file lungo (Read, cat/bat/nl/less/more, head/tail -n,
                    sed -n 'a,bp').

Rispetto all'originale (gatalifeltd/economizer-skills, MIT): lo stato si scrive sotto lock e in modo atomico, perché
le Read parallele nello stesso messaggio scrivevano lo stesso file JSON in contemporanea; head/tail/sed contano come
letture; i file di stato più vecchi di 7 giorni vengono cancellati.
"""
import json, os, re, shlex, sys, tempfile, time

try:
    import fcntl
except ImportError:          # Windows: niente lock (solo POSIX); la scrittura resta atomica ma Read parallele possono perdere voci
    fcntl = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARKER = 'Dagli output dei tool tieni solo i campi che servono'
BIG_LINES = 400
STATE_DIR = os.path.join(tempfile.gettempdir(), 'token-economy-it-hooks')
MAX_AGE = 7 * 86400

WHOLE = re.compile(r'\s*(cat|bat|nl|less|more)\s+(\S+)\s*')
HEAD_TAIL = re.compile(r'\s*(head|tail)\s+(?:-n\s*|-)(\d+)\s+(\S+)\s*')
SED = re.compile(r'''\s*sed\s+-n\s+['"]?(\d+),(\d+)p['"]?\s+(\S+)\s*''')


def emit(event, text):
    if text:
        print(json.dumps({'hookSpecificOutput': {'hookEventName': event, 'additionalContext': text}}))


def state_file(inp):
    return os.path.join(STATE_DIR, re.sub(r'[^\w-]', '_', inp.get('session_id') or 'none') + '.json')


def cleanup():
    try:
        now = time.time()
        for n in os.listdir(STATE_DIR):
            p = os.path.join(STATE_DIR, n)
            if now - os.path.getmtime(p) > MAX_AGE:
                os.remove(p)
    except OSError:
        pass


def rules(inp):
    cleanup()
    if inp.get('source') in ('compact', 'clear'):
        for suffix in ('', '.lock'):
            try:
                os.remove(state_file(inp) + suffix)   # le letture precedenti non sono più nel contesto
            except OSError:
                pass
    d = os.path.abspath(inp.get('cwd') or os.getcwd()); dirs = []
    while True:   # Claude Code carica CLAUDE.md dalla cartella di lavoro e da quelle sopra
        dirs.append(d)
        if os.path.dirname(d) == d:
            break
        d = os.path.dirname(d)
    names = ('CLAUDE.md', 'AGENTS.md', 'CLAUDE.local.md', os.path.join('.claude', 'CLAUDE.md'))
    paths = [os.path.join(x, n) for x in dirs for n in names]
    for p in paths + [os.path.expanduser('~/.claude/CLAUDE.md')]:
        try:
            if MARKER in open(p, encoding='utf-8', errors='ignore').read():
                return   # già caricate da Claude Code: non mandarle due volte
        except OSError:
            pass
    text = open(os.path.join(ROOT, 'CLAUDE.md'), encoding='utf-8', errors='ignore').read().strip()
    emit(inp.get('hook_event_name') or 'SessionStart', text)


def line_count(path):
    with open(path, 'rb') as f:
        return sum(1 for _ in f)


def target(inp):
    """(path, (offset, limit), lines asked or None for the whole file) of a read, or None."""
    tool, ti = inp.get('tool_name'), inp.get('tool_input') or {}
    if tool == 'Read':
        off, lim = ti.get('offset'), ti.get('limit')
        if lim is None and off:          # dall'offset alla fine del file
            try:
                lim = max(line_count(ti.get('file_path')) - int(off) + 1, 0)
            except (OSError, TypeError, ValueError):
                lim = None
        return ti.get('file_path'), (off, ti.get('limit')), lim
    if tool != 'Bash':
        return None
    cmd = ti.get('command') or ''
    m = WHOLE.fullmatch(cmd)
    if m:
        path, rng, n = m.group(2), (None, None), None
    elif HEAD_TAIL.fullmatch(cmd):
        m = HEAD_TAIL.fullmatch(cmd)
        n = int(m.group(2)); path = m.group(3); rng = (m.group(1), n)
    elif SED.fullmatch(cmd):
        m = SED.fullmatch(cmd)
        a, b = int(m.group(1)), int(m.group(2)); path = m.group(3); rng = (a, b - a + 1); n = b - a + 1
    else:
        return None
    path = shlex.split(path)[0]
    if not os.path.isabs(path):
        path = os.path.join(inp.get('cwd') or os.getcwd(), path)
    return path, rng, n


class Locked:
    def __init__(self, path):
        self.path = path + '.lock'

    def __enter__(self):
        self.f = open(self.path, 'w')
        if fcntl:
            fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *exc):
        if fcntl:
            fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def read(inp):
    t = target(inp)
    if not t:
        return
    path, rng, asked = t
    if not path or not os.path.isfile(path):
        return
    os.makedirs(STATE_DIR, exist_ok=True)
    sf = state_file(inp); note = None
    with Locked(sf):
        try:
            state = json.load(open(sf))
        except (OSError, ValueError):
            state = {'reads': {}, 'noted': []}
        key = json.dumps([path, *rng]); mtime = os.path.getmtime(path)
        if state['reads'].get(key) == mtime and key not in state['noted']:
            note = (f'{os.path.basename(path)} è già stato letto in questa sessione con lo stesso intervallo e non è '
                    'cambiato: il contenuto è già nel contesto.')
            state['noted'].append(key)
        elif path not in state['noted']:
            n = line_count(path)
            loaded = n if asked is None else min(int(asked), n)
            if loaded > BIG_LINES:
                how = 'per intero' if loaded == n else f'per {loaded} righe'
                note = (f'{os.path.basename(path)} ha {n} righe ed è stato letto {how}. `grep -n` e poi Read con '
                        'offset/limit caricano solo la parte che serve; tutto ciò che si legge resta nel contesto '
                        'per ogni chiamata successiva.')
                state['noted'].append(path)
        state['reads'][key] = mtime
        fd, tmp = tempfile.mkstemp(dir=STATE_DIR)
        with os.fdopen(fd, 'w') as f:
            json.dump(state, f)
        os.replace(tmp, sf)
    emit('PreToolUse', note)


if __name__ == '__main__':
    try:
        data = json.load(sys.stdin)
        {'rules': rules, 'read': read}[sys.argv[1]](data)
    except Exception:
        pass
    sys.exit(0)
