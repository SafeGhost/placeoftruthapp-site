#!/usr/bin/env python3
"""Builds the approved home languages using existing, local search data by default.
Run from anywhere: python3 tools/build_home.py
Sources: tools/home.tpl.html, tools/home_strings.json,
home_display.json, assets/data. --refresh-from-app is only for the upstream maintainer."""
import json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MILLER = os.path.expanduser('~/develop/oracle-apps/prototype-pulse-sistrum/tools/miller/merged.json')
APP = os.path.expanduser('~/develop/oracle-apps/android-mac/app-src/app/src/main/assets/content/dreams_{}.json')
APPSTR = os.path.expanduser('~/develop/oracle-apps/android-mac/app-src/app/src/main/assets/strings/{}.json')
LANGS = ['en', 'ru', 'es', 'pt', 'de', 'fr', 'it', 'tr', 'ja']
HREFLANG = {'pt': 'pt'}
POPULAR = ['snakes', 'teeth', 'water', 'wedding', 'flying', 'dog']
VER = '32'

RU_AM = {
    'udjat': ("Уджат", "Его носили все — от детей до фараонов — против болезней и сглаза.",
              "Уджат носили на шее и на запястье: верили, что Око Гора, исцелённое Тотом, бережёт от болезней и злого взгляда. Его надевали детям и брали в дорогу, его рисовали на носу лодок, чтобы лодка «видела» путь.", -1),
    'scarab': ("Скарабей", "Скарабея носили почти все египтяне — ради обновления и удачи.",
               "Скарабей был самым любимым амулетом Египта: его носили в перстнях и на шнурке, им ставили печати на письма и кувшины. Верили, что он, как Хепри, выкатывающий солнце, помогает начать заново. Аменхотеп III рассылал большие скарабеи с рассказами о своих делах, как объявления.", 1),
    'ankh': ("Анх", "Анх вплетали в украшения и вырезали на вещах, чтобы жизнь не иссякала.",
             "Анх носили в ожерельях и браслетах, вырезали на ручках зеркал и на сосудах для воды. Для египтян это был знак дыхания, которое дают боги: на стенах храмов боги подносят анх к лицу фараона.", -1),
}


def sentences(s, lang):
    if lang == 'ja':
        return [x + '。' for x in s.split('。') if x.strip()]
    return [x for x in re.split(r'(?<=[.!?])\s+', s) if x.strip()]


def amulets(lang):
    tr = {} if lang == 'ru' else json.load(open(APPSTR.format(lang), encoding='utf-8'))
    t = (lambda s: s) if lang == 'ru' else (lambda s: tr[s])
    # the app's amulet texts were rewritten later: if a Russian key is gone, keep the note the live home page shows
    dst = os.path.join(ROOT, 'index.html' if lang == 'en' else f'{lang}/index.html')
    m = re.search(r'<script id="i18n" type="application/json">(.*?)</script>', open(dst, encoding='utf-8').read(), re.S)
    live = json.loads(m.group(1).replace('<\\/', '</')).get('notes', {}) if m else {}
    out = {}
    for k, (name, belief, power, idx) in RU_AM.items():
        try:
            note = t(belief) + ' ' + sentences(t(power), lang)[idx]
        except KeyError:
            note = live[k]
        out[k] = {'name': t(name), 'note': note}
    return out


def strip_article(name, lang):
    if lang == 'en':
        return re.sub(r'^(A|An|The) ', '', name)
    return name


def main():
    S = json.load(open(os.path.join(ROOT, 'tools/home_strings.json'), encoding='utf-8'))
    tpl = open(os.path.join(ROOT, 'tools/home.tpl.html'), encoding='utf-8').read()
    tpl = re.sub(r'\?v=\d+', '?v=' + VER, tpl)
    import argparse
    parser = argparse.ArgumentParser(description="Rebuild reviewed home pages from the local snapshot.")
    parser.add_argument('--langs', nargs='+', choices=LANGS, default=LANGS)
    parser.add_argument('--refresh-from-app', action='store_true', help='Upstream only. Requires the original source repositories.')
    args = parser.parse_args()
    with open(os.path.join(ROOT, 'tools/home_display.json'), encoding='utf-8') as src:
        display = json.load(src)
    if not set(args.langs) <= set(display):
        parser.error('Some pages do not have reviewed media and captions yet.')
    if args.refresh_from_app:
        miller = [d for d in json.load(open(MILLER, encoding='utf-8')) if not d.get('adult')]
        os.makedirs(os.path.join(ROOT, 'assets/data'), exist_ok=True)

        # slugs exactly as the dream pages use them
        en_index = open(os.path.join(ROOT, 'dreams/index.html'), encoding='utf-8').read()
        page_slugs = dict((html.unescape(b), a) for a, b in re.findall(r'<a href="/dreams/([a-z0-9-]+)/">([^<]+)</a>', en_index))


    import home_films
    available = home_films.prepare(args.langs)
    for lang in args.langs:
        prefix = '' if lang == 'en' else '/' + lang
        if args.refresh_from_app:
            rows, names = [], {}
            for d in miller:
                e = d[lang]
                slug = page_slugs.get(d['en']['title'])
                if not slug:
                    raise SystemExit('no page for ' + d['en']['title'])
                text = ' '.join(x for x in (e.get('dream'), e.get('omen'), e.get('gloss')) if x)
                rows.append([slug, e['title'], text, (e.get('keys', '') + ' ' + e.get('near', '')).strip()])
                names[slug] = e['title']
            # Egyptian dreams of the app have their own pages since 2026-12-15 (tools/app_dreams.py, marked 𓂀 in the index)
            app = json.load(open(APP.format(lang), encoding='utf-8'))['entries']
            app_en = {x['id']: x for x in json.load(open(APP.format('en'), encoding='utf-8'))['entries']}
            site_ids = {d['id'] for d in miller}
            only = [x for x in app if x['id'] not in site_ids]
            for x in only:
                slug = page_slugs.get(app_en[x['id']]['title'] + ' 𓂀')
                if not slug:
                    raise SystemExit('no page for app dream ' + x['id'])
                text = ' '.join(y for y in (x.get('dream'), x.get('omen')) if y)  # the priest's reading stays in the app
                rows.append([slug, x['title'], text, (x.get('keys', '') + ' ' + x.get('near', '')).strip()])
                names[slug] = x['title']
            json.dump(rows, open(os.path.join(ROOT, f'assets/data/dreams-{lang}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))
            keys = []  # every app dream is on the site now: no 'only in the app' hint
            json.dump(keys, open(os.path.join(ROOT, f'assets/data/app-keys-{lang}.json'), 'w', encoding='utf-8'),
                      ensure_ascii=False, separators=(',', ':'))

        else:
            with open(os.path.join(ROOT, f'assets/data/dreams-{lang}.json'), encoding='utf-8') as src:
                rows = json.load(src)
            with open(os.path.join(ROOT, f'assets/data/app-keys-{lang}.json'), encoding='utf-8') as src:
                keys = json.load(src)
            names = {row[0]: row[1] for row in rows}
        st = dict(S[lang])
        st.update(display[lang])
        am = st.pop('amulets')
        if args.refresh_from_app:
            am = amulets(lang)
        popular = [[s, strip_article(names[s], lang)] for s in POPULAR]
        st.update({
            'lang': lang, 'prefix': prefix, 'shots': lang,
            'am_scarab': am['scarab']['name'], 'am_ankh': am['ankh']['name'],
            'note_udjat': am['udjat']['note'],
            'chips': ''.join(f'<a href="{prefix}/dreams/{s}/">{html.escape(n)}</a>' for s, n in popular),
            'hreflang': '\n'.join(f'<link rel="alternate" hreflang="{HREFLANG.get(l, l)}" href="https://placeoftruthapp.com{"" if l == "en" else "/" + l}/">' for l in LANGS)
                        + '\n<link rel="alternate" hreflang="x-default" href="https://placeoftruthapp.com/">',
            'langlinks': ' · '.join(
                (f'<b>{S[l]["lang_name"]}</b>' if l == lang else
                 f'<a href="{"" if l == "en" else "/" + l}/" hreflang="{HREFLANG.get(l, l)}" lang="{l}">{S[l]["lang_name"]}</a>') for l in LANGS),
            'langmenu': '<details class="lang"><summary aria-label="' + html.escape(S[lang]['nav_lang']) + '">' + lang.upper() + '</summary><div>' + ''.join(
                f'<a href="{"" if l == "en" else "/" + l}/" hreflang="{HREFLANG.get(l, l)}" lang="{l}"' + (' aria-current="page"' if l == lang else '') + f'>{S[l]["lang_name"]}</a>' for l in LANGS) + '</div></details>',
        })
        i18n = {
            'lang': lang, 'prefix': prefix, 'v': VER, 'home': True,
            'popular': popular,
            'notes': {k: v['note'] for k, v in am.items()},
            's': {k: st[k] for k in ('s_near', 's_none', 's_all', 's_pap', 's_open')},
        }
        st['i18n'] = json.dumps(i18n, ensure_ascii=False).replace('</', '<\\/')
        # Pages without a localized movie have no player, placeholder or dead link.
        page = re.sub(r'<!-- film -->(.*?)<!-- /film -->',
                      r'\1' if lang in available else '', tpl, flags=re.S)
        if lang not in available:
            page = page.replace('class="wrap story"', 'class="wrap story text-only"')
        # Media are static local files. Fail before generating broken references.
        for name in re.findall(r'/assets/pot/(?:film|screens)/[^" ]+', page):
            path = name.replace('{{shots}}', lang)
            if not os.path.isfile(os.path.join(ROOT, path[1:])):
                raise FileNotFoundError(path)
        out = page
        for k, v in st.items():
            if k in ('chips', 'hreflang', 'langlinks', 'langmenu', 'i18n'):
                out = out.replace('{{' + k + '}}', v)
            else:
                out = out.replace('{{' + k + '}}', html.escape(v, quote=True) if k not in ('prefix', 'lang', 'shots') else v)
        left = re.findall(r'\{\{\w+\}\}', out)
        if left:
            raise SystemExit(f'{lang}: unfilled {left}')
        dst = os.path.join(ROOT, 'index.html' if lang == 'en' else f'{lang}/index.html')
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'w', encoding='utf-8').write(out)
        print(lang, 'ok', len(rows), 'dreams,', len(keys), 'app-only words')


    album = os.path.join(os.path.dirname(ROOT), 'pokaz')
    if os.path.isfile(os.path.join(album, 'Смотреть.html')):
        # Include pages from previous builds when rebuilding only selected languages.
        shown = []
        for code in LANGS:
            target = os.path.join(ROOT, 'index.html' if code == 'en' else f'{code}/index.html')
            with open(target, encoding='utf-8') as page_file:
                if f'place-of-truth-15s-{code}.mp4' in page_file.read():
                    shown.append(code)
        with open(os.path.join(album, 'films.js'), 'w', encoding='utf-8') as handle:
            handle.write('window.availableFilms = ' + json.dumps(shown) + ';\n')
        print('Live movies:', ', '.join(shown))


if __name__ == '__main__':
    main()
    import add_csp; add_csp.main()  # security <meta> tags back into every rebuilt page
