#!/usr/bin/env python3
"""Checks every page: links and images resolve, title/description/canonical present, no old domain."""
import os, re, json, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad, pages, warn = [], 0, []
def exists(url, here):
    url = url.split('#')[0].split('?')[0]
    if not url: return True
    p = os.path.join(ROOT, url.lstrip('/')) if url.startswith('/') else os.path.normpath(os.path.join(os.path.dirname(here), url))
    return os.path.isfile(p) or os.path.isfile(os.path.join(p, 'index.html'))
for dp, dn, fs in os.walk(ROOT):
    dn[:] = [d for d in dn if d not in ('.git', 'tools')]
    for f in fs:
        if not f.endswith('.html') or f.startswith('_'): continue
        p = os.path.join(dp, f); s = open(p, encoding='utf-8').read(); pages += 1
        rel = os.path.relpath(p, ROOT)
        for u in re.findall(r'(?:href|src)="([^"]+)"', s):
            if u.startswith(('http:', 'https:', 'mailto:', '#', 'data:', 'tel:')): continue
            if not exists(u, p): bad.append((rel, u))
        if f == '404.html': continue
        for need, rx in (('title', r'<title>[^<]{5,}</title>'), ('description', r'<meta name="description" content="[^"]{20,}"'), ('lang', r'<html lang="\w')):
            if not re.search(rx, s): warn.append((rel, 'no ' + need))
        if 'kuliktrade.com' in s.replace('support@kuliktrade.com', '').replace('admin@kuliktrade.com', ''):
            warn.append((rel, 'old domain'))
        for c in re.findall(r'<link rel="canonical" href="https://placeoftruthapp.com([^"]*)"', s):
            if not exists(c or '/', p): bad.append((rel, 'canonical ' + c))
for f in os.listdir(os.path.join(ROOT, 'assets/data')):
    json.load(open(os.path.join(ROOT, 'assets/data', f), encoding='utf-8'))
print('pages', pages, 'broken', len(bad), 'warnings', len(warn))
for b in bad[:30]: print('BROKEN', b)
from collections import Counter
print(Counter(w[1] for w in warn))
for w in warn[:15]: print('WARN', w)

# In a stand-alone site copy, compare each search index against its local pages.
if '--site-only' in sys.argv:
    failures = []
    for lang in ('en', 'ru', 'es', 'pt', 'de', 'fr', 'it', 'tr', 'ja'):
        folder = os.path.join(ROOT, '' if lang == 'en' else lang, 'dreams')
        with open(os.path.join(ROOT, 'assets', 'data', 'dreams-' + lang + '.json'), encoding='utf-8') as src:
            rows = json.load(src)
        slugs = {row[0] for row in rows}
        pages_here = {f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder, f, 'index.html'))}
        if len(slugs) != len(rows) or slugs != pages_here:
            failures.append((lang, len(rows), len(pages_here), sorted(slugs ^ pages_here)[:5]))
    print('local search vs pages:', failures or 'OK', '(app content not accessed)')
    sys.exit(1 if bad or failures else 0)

# Rule (Konstantin, 2026-12-15): the site never offers more than the app.
# Every dream on the site must exist in the app's dream book, in every language.
import json as _j
_APP = os.path.expanduser('~/develop/oracle-apps/android-mac/app-src/app/src/main/assets/content/dreams_{}.json')
_MIL = os.path.expanduser('~/develop/oracle-apps/prototype-pulse-sistrum/tools/miller/merged.json')
_miller = {d['id'] for d in _j.load(open(_MIL)) if not d.get('adult')}
_extra = 0
for _l in ['en', 'ru', 'es', 'pt', 'de', 'fr', 'it', 'tr', 'ja']:
    _app = {e['id'] for e in _j.load(open(_APP.format(_l)))['entries']}
    _base = os.path.join(ROOT, 'dreams' if _l == 'en' else _l + '/dreams')
    _pages = sum(1 for d in os.listdir(_base) if os.path.isdir(os.path.join(_base, d)))
    _rows = len(_j.load(open(os.path.join(ROOT, f'assets/data/dreams-{_l}.json'))))
    _missing_in_app = _miller - _app
    if _missing_in_app or _pages > len(_app) or _rows > len(_app):
        _extra += 1
        print(f'SITE > APP [{_l}]: site pages {_pages}, search rows {_rows}, app dreams {len(_app)}, Miller dreams not in app {len(_missing_in_app)}')
    elif _pages < len(_app):
        print(f'site < app [{_l}]: {_pages} pages vs {len(_app)} app dreams — run tools/app_dreams.py')
print('site vs app dream book:', 'OK' if not _extra else f'{_extra} languages show more than the app')
