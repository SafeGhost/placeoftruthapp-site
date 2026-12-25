#!/usr/bin/env python3
"""Тексты снов на сайте = тексты снов в приложении.
Меняет на готовых страницах только слова сна: «Ты видишь…», знак, варианты, описание для поиска
и строки поиска в assets/data. Меняет и название сна, если оно в приложении другое (адрес страницы остаётся прежним).
Страниц не добавляет, вид не трогает, слова жреца для египетских
снов остаются в приложении. Безопасно запускать повторно; без --write только считает.
Источник: oracle-apps/android-mac/app-src/app/src/main/assets/content/dreams_<lang>.json"""
import json, os, re, sys, html, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.expanduser('~/develop/oracle-apps/android-mac/app-src/app/src/main/assets/content')
MILLER = os.path.expanduser('~/develop/oracle-apps/prototype-pulse-sistrum/tools/miller/merged.json')
BASE = 'https://placeoftruthapp.com'
sys.path.insert(0, os.path.expanduser('~/develop/kuliktrade-site/_tools'))
from build_dreams import UI, slugify, tr_lower, low_first, path_for, sentences, esc  # noqa: E402
LANGS = ['en', 'es', 'pt', 'de', 'fr', 'it', 'tr', 'ja', 'ru']


def slugs():
    """dream id -> page, exactly as the pages were made; and which of them are the Egyptian ones"""
    out, seen, egypt = {}, set(), set()
    mil = [d for d in json.load(open(MILLER, encoding='utf-8')) if not d.get('adult')]
    for d in mil:
        s = slugify(d['en']['title'])
        if s in seen: s += '-' + d['id'][2:].replace('_', '-')
        seen.add(s); out[d['id']] = s
    index = open(f'{ROOT}/dreams/index.html', encoding='utf-8').read()
    egy = {html.unescape(b): a for a, b in re.findall(r'<a href="/dreams/([a-z0-9-]+)/">([^<]+) 𓂀</a>', index)}
    ids = {d['id'] for d in mil}
    for e in json.load(open(f'{APP}/dreams_en.json', encoding='utf-8'))['entries']:
        if e['id'] not in ids and e['title'] in egy:
            out[e['id']] = egy[e['title']]; egypt.add(e['id'])
    return out, egypt


def one(rx, new, s, where):
    s, n = re.subn(rx, lambda m: m.group(1) + new + m.group(2), s, count=1, flags=re.S)
    if n != 1: raise SystemExit(f'{where}: no {rx[:40]}')
    return s


def main(write):
    slug, egypt = slugs(); touched = set(); report = {}
    for l in LANGS:
        ui = UI[l]
        app = {e['id']: e for e in json.load(open(f'{APP}/dreams_{l}.json', encoding='utf-8'))['entries']}
        rp = f'{ROOT}/assets/data/dreams-{l}.json'
        rows = json.load(open(rp, encoding='utf-8')); by = {r[0]: r for r in rows}
        pages = data = 0; titles = []; signs = []; before = json.dumps(rows, ensure_ascii=False)
        for i, sl in slug.items():
            t = app[i]; where = f'{l}/{sl}'
            p = os.path.join(ROOT, path_for(l, sl).strip('/'), 'index.html')
            s = o = open(p, encoding='utf-8').read()
            title = t['title'] if l != 'tr' else tr_lower(t['title'])
            if by[sl][1] != t['title']:
                was = by[sl][1]; titles.append((sl, was, t['title'])); was = was if l != 'tr' else tr_lower(was)
                a, b = esc(ui['h1'].format(t=was)), esc(ui['h1'].format(t=title))      # the heading and the Egyptian page title
                c, d = esc(ui['title'].format(t=was)), esc(ui['title'].format(t=title))
                n = 0
                for x, y in ((c, d), (a, b)):
                    for tag in ('<title>', '<meta property="og:title" content="', '<h1>'):
                        n += s.count(tag + x); s = s.replace(tag + x, tag + y)
                if n != 3: raise SystemExit(f'{where}: title in {n} places')
                by[sl][1] = t['title']
            gl = [] if i in egypt else sentences(t.get('gloss', ''), l)
            desc = esc(ui['desc'].format(l=low_first(title, l), t=title, o=t['omen'])[:300])
            s = one(r'(<meta name="description" content=")[^"]*(")', desc, s, where)
            s = one(r'(<meta property="og:description" content=")[^"]*(")', desc, s, where)
            m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S); ld = json.loads(m.group(1))
            ld['mainEntity'][0]['name'] = ui['title'].format(t=title)
            ld['mainEntity'][0]['acceptedAnswer']['text'] = (t['omen'] + ' ' + ' '.join(gl)).strip()
            s = s[:m.start(1)] + json.dumps(ld, ensure_ascii=False) + s[m.end(1):]
            s = one(r'(<p class="dream">)[^<]*(</p>)', esc(t['dream']), s, where)
            s = one(r'(<p class="omen">)[^<]*(</p>)', esc(t['omen']), s, where)
            if i not in egypt:
                block = ('<h2>' + esc(ui['vars']) + '</h2><ul class="vars">' + ''.join('<li>' + esc(g) + '</li>' for g in gl) + '</ul>') if gl else ''
                if '<ul class="vars">' in s:
                    s = re.sub(r'<h2>[^<]*</h2><ul class="vars">.*?</ul>', lambda _: block, s, count=1, flags=re.S)
                elif block:
                    s = one(r'(<span class="sign [^\n]*</span>\n</div>\n)(\n|)', block + '\n', s, where)
            good = 'class="sign good"' in s
            if 'good' in t and bool(t['good']) != good: signs.append(sl)
            by[sl][2] = ' '.join(x for x in ((t.get('dream'), t.get('omen')) if i in egypt else (t.get('dream'), t.get('omen'), t.get('gloss'))) if x)
            if s != o:
                pages += 1; touched.add(BASE + path_for(l, sl))
                if write: open(p, 'w', encoding='utf-8').write(s)
        # a new name also stands in the A–Z list and in «similar dreams» of other pages
        links = [(f'<a href="{path_for(l, sl)}">{esc(a)}', f'<a href="{path_for(l, sl)}">{esc(b)}', a, b) for sl, a, b in titles]
        named = 0
        for dp, _, fs in os.walk(os.path.join(ROOT, path_for(l).strip('/'))) if links and write else ():
            if 'index.html' not in fs: continue
            p = os.path.join(dp, 'index.html'); s = o = open(p, encoding='utf-8').read()
            for x, y, a, b in links:
                for end in ('</a>', ' 𓂀</a>'):
                    if x + end not in s: continue
                    s = s.replace(x + end, y + end)
                    s = s.replace(f'<li data-k="{esc(a.lower())}', f'<li data-k="{esc(b.lower())}') if f'<li data-k="{esc(a.lower())}' in s else s
                    m = next((m for m in re.finditer(r'(<ul class="list">)(.*?)(</ul>)', s, re.S) if y + end in m.group(2)), None)
                    if m:
                        li = sorted(re.findall(r'<li .*?</li>', m.group(2), re.S), key=lambda v: html.unescape(re.search(r'>([^<]*)</a>', v).group(1)).lower())
                        s = s[:m.start(2)] + ''.join(li) + s[m.end(2):]
            if s != o: named += 1; open(p, 'w', encoding='utf-8').write(s)
        if named: print(l, 'new names on', named, 'pages')
        if write and json.dumps(rows, ensure_ascii=False) != before:
            json.dump(rows, open(rp, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(l, 'pages', pages, 'of', len(slug), '| titles that differ', len(titles), titles[:4], '| signs that differ', len(signs), signs[:6])
    print('not on the site:', [i for i in app if i not in slug])
    if write:
        f = f'{ROOT}/sitemap-dreams.xml'; sm = open(f, encoding='utf-8').read(); day = datetime.date.today().isoformat()
        sm = re.sub(r'<loc>([^<]*)</loc><lastmod>[^<]*</lastmod>', lambda m: f'<loc>{m.group(1)}</loc><lastmod>{day}</lastmod>' if m.group(1) in touched else m.group(0), sm)
        open(f, 'w', encoding='utf-8').write(sm)
    print('total pages', len(touched), 'written' if write else 'would change')


if __name__ == '__main__':
    main('--write' in sys.argv)
