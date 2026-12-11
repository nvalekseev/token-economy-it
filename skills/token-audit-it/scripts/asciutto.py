#!/usr/bin/env python3
"""asciutto: trova formule da chatbot, burocratese e riempitivi in un testo italiano.

  python3 -I asciutto.py bozza.md [altro.md ...]   # righe da correggere, con la forma proposta
  cat bozza.md | python3 -I asciutto.py            # da stdin
  python3 -I asciutto.py --max 0 bozza.md          # exit 1 se le occorrenze sono più di 0 (per CI)
  python3 -I asciutto.py --json bozza.md           # solo conteggi, in JSON
  python3 -I asciutto.py --list                    # tutte le espressioni cercate

Segnala e non riscrive: a volte l'espressione è giusta ("in quanto amministratore" non è causale).
Ignora i blocchi di codice (``` ... ```) e il codice inline (`...`).
measure.py (skill token-audit-it) usa scan() e language() per contare il burocratese nelle risposte.
"""
import argparse, json, re, sys
from collections import Counter

A = "['’]"   # apostrofo dritto o tipografico
ART = rf"(a|al|alla|allo|all{A}|ai|agli|alle)"

# (id, espressione, forma proposta, categoria). Forma proposta vuota = togli.
PATTERNS = [
    # Aperture e chiusure da chatbot, domanda ripetuta
    ('apertura', r"^[ \t>*_-]*(certo|certamente|assolutamente|perfetto|ottima domanda|bella domanda|volentieri|con piacere)\s*[!.,:]", '', 'formula'),
    ('ecco-intro', r"^[ \t>*_-]*ecco\b[^\n:]{0,80}:", '', 'formula'),
    ('spero-utile', r"\bspero (che |di )?[^\n.!?]{0,50}\b(utile|d['’]aiuto|chiar[oa]|serva)\b[^\n.!?]*[.!]?", '', 'formula'),
    ('fammi-sapere', r"\b(fammi|fatemi|mi faccia|mi fate) sapere se\b[^\n.!?]*[.!?]?", '', 'formula'),
    ('non-esitare', r"\bnon (esitare|esiti|esitate) a\b[^\n.!?]*[.!?]?", '', 'formula'),
    ('come-richiesto', r"\bcome (richiesto|da (tua|sua|vostra) richiesta)\b,?", '', 'formula'),
    ('ripete-domanda', r"^[ \t]*(mi (chiedi|hai chiesto|domandi)|hai chiesto|per rispondere alla (tua|sua) domanda)\b[^\n.:]*[.:,]?", '', 'formula'),
    # Burocratese
    ('al-fine-di', r"\b(al fine di|allo scopo di)\b", 'per', 'burocratese'),
    ('nel-caso-in-cui', rf"\b(nel caso in cui|nel caso che|nell{A}eventualità (che|in cui)|qualora)\b", 'se', 'burocratese'),
    ('effettuare', r"\beffettu[a-zàèéìòù]*\b", 'il verbo diretto (fare, verificare, pagare…)', 'burocratese'),
    ('procedere-a', rf"\bproced(e|o|i|iamo|ete|ono|ere|erei|erebbe|endo|erà|eremo|eranno|uto|eva|evano)\s+{ART}\b",
     "il verbo diretto (procedere all'installazione → installare)", 'burocratese'),
    ('provvedere-a', rf"\bprovved(e|o|i|iamo|ete|ono|ere|endo|erà|eranno|uto)\s+{ART}\b", 'il verbo diretto', 'burocratese'),
    ('in-merito-a', rf"\b(in merito {ART}|per quanto (riguarda|concerne)|relativamente {ART}|in relazione {ART}|con riferimento {ART})\b",
     'su, per, quanto a', 'burocratese'),
    ('in-quanto', r"\bin quanto\b(?! (tale|tali|amministrat|responsabil|titolar|client|utent|sviluppat|autor|propriet))",
     'perché (se è causale)', 'burocratese'),
    ('a-seguito-di', rf"\b(a seguito (di|del|della|dello|dell{A}|dei|degli|delle)|in seguito {ART})\b", 'dopo, per', 'burocratese'),
    ('il-fatto-che', r"\b(in considerazione del fatto che|dato il fatto che|visto il fatto che|per il fatto che|a causa del fatto che|nonostante il fatto che)\b",
     'perché, poiché, anche se', 'burocratese'),
    ('risulta-essere', r"\b(risulta|risultano|risultava|risulterebbe) essere\b", 'è, sono', 'burocratese'),
    ('e-necessario', r"\b(è necessario|si rende necessari[oa]|occorre procedere)\b", 'serve, bisogna, devi', 'burocratese'),
    ('in-data-odierna', r"\b(in data odierna|allo stato attuale|al momento attuale|a far data dal?|a decorrere dal?)\b", 'oggi, ora, dal', 'burocratese'),
    ('di-cui-sopra', r"\bdi cui sopra\b", 'questo, citato', 'burocratese'),
    ('si-fa-presente', r"\bsi (fa presente|precisa|segnala|evidenzia|sottolinea|rappresenta|comunica) che\b", '', 'burocratese'),
    ('importante-notare', r"\b(è (importante|bene|utile|opportuno) (sottolineare|notare|ricordare|evidenziare|precisare|segnalare)|"
     r"va (notato|sottolineato|ricordato|precisato|detto|evidenziato)|vale la pena (di )?(notare|sottolineare|ricordare|menzionare)) che\b",
     '', 'burocratese'),
    ('mediante', r"\bmediante\b", 'con', 'burocratese'),
    ('in-essere', r"\b((porre|posto|posta|posti|poste) )?in essere\b", 'fare, attivo', 'burocratese'),
    ('dare-luogo', r"\bdar[ea]? luogo (a|al|alla|ad)\b", 'causare', 'burocratese'),
    ('pari-a', r"\b(una percentuale|un importo|un valore|una cifra|un numero|un totale) pari a(l|ll['’])?\b", 'il numero', 'burocratese'),
    ('entro-e-non-oltre', r"\bentro e non oltre\b", 'entro', 'burocratese'),
    # Perifrasi
    ('andare-a', r"\b(vado|vai|va|andiamo|andate|vanno|andrò|andremo|andrà|andranno|andando) a ([a-zàèéìòù]+(are|ere|ire))\b", 'il verbo diretto', 'perifrasi'),
    ('di-seguito', r"\bdi seguito (trovi|trova|trovate|riporto|riportiamo|ti mostro|ti elenco|elenco|sono riportat[ie]|si riporta|si riportano)\b", '', 'perifrasi'),
    ('come-vedi', r"\bcome (puoi|può|potete|si può) (vedere|notare|osservare)\b,?", '', 'perifrasi'),
    ('come-detto', rf"\bcome (accennato|detto|menzionato|anticipato|indicato) (in precedenza|prima|sopra|poc{A}anzi)\b,?", '', 'perifrasi'),
    ('in-modo', r"\bin (modo|maniera) (corrett[oa]|efficace|efficiente|rapid[oa]|semplice|automatic[oa]|esplicit[oa]|manuale|complet[oa]|sicur[oa])\b",
     "l'avverbio in -mente", 'perifrasi'),
    # Riempitivi
    ('riempitivo', r"\b(praticamente|sostanzialmente|fondamentalmente|essenzialmente|di fatto|in sostanza|tutto sommato|per così dire)\b", '', 'riempitivo'),
]
COMPILED = [(pid, re.compile(rx, re.I | re.M), sug, cat) for pid, rx, sug, cat in PATTERNS]

IT_WORDS = set('il lo la gli le di che è e per non una un del della delle dei degli nel nella con sono si questo questa '
               'anche come più ma se al alla dal dalla perché quando ogni tutti già può essere hai ho sei ci'.split())
EN_WORDS = set('the and of to is that for with it this are be on as not you an by from or which was have has can will '
               'your if what there their'.split())
CODE = re.compile(r"```.*?(```|\Z)|`[^`\n]*`", re.S)


def strip_code(text):
    """Blank out code blocks and inline code, keeping offsets and line numbers."""
    return CODE.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), text)


def words(text):
    return re.findall(r"[a-zàèéìòù]+", strip_code(text).lower())


def language(text):
    """'it', 'en', 'mixed', 'ru', 'other' (another script) or '?' (too little text).

    The script is checked first: a Russian answer that quotes a few Italian words must not count as Italian.
    """
    letters = re.findall(r'[^\W\d_]', strip_code(text))
    if letters:
        cyr = sum('\u0400' <= ch <= '\u04ff' for ch in letters)
        latin = sum(ch.isascii() or ch in 'àèéìòùÀÈÉÌÒÙ' for ch in letters)
        if cyr > 0.2 * len(letters):
            return 'ru'
        if latin < 0.8 * len(letters):
            return 'other'
    ws = words(text)
    it = sum(w in IT_WORDS for w in ws); en = sum(w in EN_WORDS for w in ws)
    if it + en < 5:
        return '?'
    return 'it' if it > 1.5 * en else 'en' if en > 1.5 * it else 'mixed'


def saving(match, sug):
    """Characters saved by the proposed form; 0 when the rewrite is not mechanical."""
    if not sug:
        return len(match)
    first = re.split(r',| \(', sug)[0].strip()
    return max(len(match) - len(first), 0) if ' ' not in first else 0


def scan(text):
    """List of hits: id, category, start, end, the matched text, proposed form, characters saved."""
    clean = strip_code(text); hits = []
    for pid, rx, sug, cat in COMPILED:
        for m in rx.finditer(clean):
            s = m.group(0).strip()
            if s:
                hits.append(dict(id=pid, cat=cat, start=m.start(), end=m.end(), match=s, suggestion=sug, saving=saving(s, sug)))
    return sorted(hits, key=lambda h: h['start'])


def summary(text):
    """Aggregates only (no text): words, hits, hits per 1000 words, characters saved, counts by category and id."""
    hs = scan(text); n = len(words(text))
    return dict(words=n, hits=len(hs), per_1000_words=round(1000 * len(hs) / n, 1) if n else 0.0,
                chars_saved=sum(h['saving'] for h in hs), chars=len(text),
                by_category=dict(Counter(h['cat'] for h in hs)), by_id=dict(Counter(h['id'] for h in hs)))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('files', nargs='*', help='file da controllare (nessuno = stdin)')
    p.add_argument('--max', type=int, default=None, help='exit 1 se le occorrenze totali superano questo numero')
    p.add_argument('--json', action='store_true', help='stampa solo i conteggi, in JSON')
    p.add_argument('--list', action='store_true', help='elenca le espressioni cercate')
    a = p.parse_args()
    if a.list:
        for pid, rx, sug, cat in PATTERNS:
            print(f'{cat:<12} {pid:<18} → {sug or "(togli)"}')
        return 0
    docs = [(f, open(f, encoding='utf-8', errors='replace').read()) for f in a.files] or [('<stdin>', sys.stdin.read())]
    total = 0
    if a.json:
        out = {f: summary(t) for f, t in docs}
        total = sum(s['hits'] for s in out.values())
        print(json.dumps(out if len(out) > 1 else next(iter(out.values())), ensure_ascii=False, indent=1))
    else:
        for f, t in docs:
            hs = scan(t); total += len(hs)
            for h in hs:
                line = t.count('\n', 0, h['start']) + 1
                print(f'{f}:{line}: «{h["match"]}» → {h["suggestion"] or "(togli)"} [{h["cat"]}]')
            s = summary(t)
            cats = ', '.join(f'{k} {v}' for k, v in sorted(s['by_category'].items(), key=lambda kv: -kv[1]))
            print(f'{f}: {s["hits"]} occorrenze in {s["words"]} parole ({s["per_1000_words"]} ogni 1000)'
                  + (f': {cats}' if cats else '') + f'; ~{s["chars_saved"]} caratteri in meno con le forme proposte')
    return 1 if a.max is not None and total > a.max else 0


if __name__ == '__main__':
    sys.exit(main())
