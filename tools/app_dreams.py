#!/usr/bin/env python3
"""Сонник сайта = сонник приложения.
1) Добавляет страницы снов, которые есть в приложении, но не на сайте (наш египетский сонник,
   в т.ч. сны с папируса Chester Beatty III), на 9 языках: страница, оглавление, поиск, sitemap.
2) На всех страницах снов ставит заметный блок «весь сонник бесплатно в приложении» со значком Google Play.
3) Обновляет число снов везде на сайте.
Безопасно запускать повторно. После него: python3 tools/patch_dreams.py && python3 tools/add_csp.py
Источник снов: oracle-apps/android-mac/app-src/app/src/main/assets/content/dreams_<lang>.json"""
import json, os, re, sys, html, datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.expanduser('~/develop/oracle-apps/android-mac/app-src/app/src/main/assets/content')
BASE = 'https://placeoftruthapp.com'
PLAY = 'https://play.google.com/store/apps/details?id=com.oracleapps.placeoftruth'
LANGS = ['en', 'es', 'pt', 'de', 'fr', 'it', 'tr', 'ja', 'ru']
LANG_NAME = dict(en='English', es='Español', pt='Português', de='Deutsch', fr='Français', it='Italiano', tr='Türkçe', ja='日本語', ru='Русский')
TODAY = datetime.date.today().isoformat()
sys.path.insert(0, os.path.expanduser('~/develop/kuliktrade-site/_tools'))
from build_dreams import UI, CATS, slugify, tr_lower, low_first, path_for, CAT_IMG  # noqa: E402

PAP_BOOK = dict(en="Pharaohs' Dream Book", de='Traumbuch der Pharaonen', es='Libro de los sueños de los faraones',
                fr='Livre des rêves des pharaons', it='Libro dei sogni dei faraoni', ja='ファラオの夢の書',
                pt='Livro dos sonhos dos faraós', tr='Firavunların Rüya Kitabı', ru='Сонник фараонов')
PAP_STAMP = dict(en='From the Egyptian papyrus', de='Aus dem ägyptischen Papyrus', es='Del papiro egipcio',
                 fr='Du papyrus égyptien', it='Dal papiro egizio', ja='エジプトのパピルスより', pt='Do papiro egípcio',
                 tr='Mısır papirüsünden', ru='Из египетского папируса')
SRC_PAP = dict(
    en='From the Egyptian dream book of Papyrus Chester Beatty III, about 1220 BC (British Museum), retold in modern words.',
    ru='Из египетского сонника папируса Честер Битти III, около 1220 года до н. э. (Британский музей), пересказано современным языком.',
    es='Del libro de los sueños egipcio del papiro Chester Beatty III, hacia 1220 a. C. (Museo Británico), contado con palabras de hoy.',
    pt='Do livro dos sonhos egípcio do papiro Chester Beatty III, por volta de 1220 a.C. (Museu Britânico), recontado em palavras de hoje.',
    de='Aus dem ägyptischen Traumbuch des Papyrus Chester Beatty III, um 1220 v. Chr. (British Museum), in heutigen Worten nacherzählt.',
    fr='D’après le livre des rêves égyptien du papyrus Chester Beatty III, vers 1220 av. J.-C. (British Museum), raconté avec des mots d’aujourd’hui.',
    it='Dal libro dei sogni egizio del papiro Chester Beatty III, circa 1220 a.C. (British Museum), raccontato con parole di oggi.',
    tr='Chester Beatty III papirüsündeki Mısır rüya kitabından (MÖ 1220 dolayları, British Museum), bugünün diliyle anlatıldı.',
    ja='チェスター・ビーティー・パピルスIII（紀元前1220年ごろ、大英博物館）のエジプトの夢の書を、現代の言葉で語り直したものです。')
SRC_OWN = dict(
    en='From the Place of Truth dream book, written in the spirit of the Egyptian dream papyrus Chester Beatty III.',
    ru='Из сонника Place of Truth, написано в духе египетского сонника на папирусе Честер Битти III.',
    es='Del libro de los sueños de Place of Truth, escrito con el espíritu del papiro egipcio de los sueños Chester Beatty III.',
    pt='Do livro dos sonhos do Place of Truth, escrito no espírito do papiro egípcio dos sonhos Chester Beatty III.',
    de='Aus dem Traumbuch von Place of Truth, geschrieben im Geist des ägyptischen Traumpapyrus Chester Beatty III.',
    fr='Tiré du livre des rêves de Place of Truth, écrit dans l’esprit du papyrus égyptien des rêves Chester Beatty III.',
    it='Dal libro dei sogni di Place of Truth, scritto nello spirito del papiro egizio dei sogni Chester Beatty III.',
    tr='Place of Truth rüya kitabından; Mısır’ın Chester Beatty III rüya papirüsünün ruhuyla yazıldı.',
    ja='Place of Truthの夢の書より。エジプトの夢のパピルス、チェスター・ビーティーIIIにならって書かれています。')
MEANS = dict(en='What the priest says', ru='Что говорит жрец', es='Lo que dice el sacerdote', pt='O que diz o sacerdote',
             de='Was der Priester sagt', fr='Ce que dit le prêtre', it='Cosa dice il sacerdote', tr='Rahip ne diyor', ja='神官のことば')
TEASE = dict(en='The priest will explain this dream in the Place of Truth app. Free.',
             ru='Жрец объяснит этот сон в приложении Place of Truth. Бесплатно.',
             es='El sacerdote te explicará este sueño en la app Place of Truth. Gratis.',
             pt='O sacerdote vai explicar este sonho no app Place of Truth. Grátis.',
             de='Der Priester erklärt dir diesen Traum in der App Place of Truth. Kostenlos.',
             fr='Le prêtre vous expliquera ce rêve dans l’appli Place of Truth. Gratuit.',
             it='Il sacerdote ti spiegherà questo sogno nell’app Place of Truth. Gratis.',
             tr='Rahip bu rüyayı Place of Truth uygulamasında açıklayacak. Ücretsiz.',
             ja='この夢の意味は、Place of Truthアプリで神官が説き明かします。無料です。')
BAR = dict(en='The whole dream book, free', ru='Весь сонник — бесплатно', es='Todo el libro de los sueños, gratis',
           pt='Todo o livro dos sonhos, grátis', de='Das ganze Traumbuch, kostenlos', fr='Tout le livre des rêves, gratuit',
           it='Tutto il libro dei sogni, gratis', tr='Rüya kitabının tamamı ücretsiz', ja='夢の書のすべてが無料')
ALSO = dict(en='This dream in Miller’s dream book', ru='Этот сон в соннике Миллера', es='Este sueño en el libro de Miller',
            pt='Este sonho no livro de Miller', de='Dieser Traum im Traumbuch von Miller', fr='Ce rêve dans le livre de Miller',
            it='Questo sogno nel libro di Miller', tr='Bu rüya Miller’ın kitabında', ja='ミラーの夢の本でのこの夢')
ALSO_PAP = dict(en='This dream in the Pharaohs’ Dream Book', ru='Этот сон в соннике фараонов', es='Este sueño en el libro de los faraones',
                pt='Este sonho no livro dos faraós', de='Dieser Traum im Traumbuch der Pharaonen', fr='Ce rêve dans le livre des pharaons',
                it='Questo sogno nel libro dei faraoni', tr='Bu rüya Firavunların Rüya Kitabı’nda', ja='ファラオの夢の書でのこの夢')
# Заметный блок приложения на каждой странице сна
FREE_H = dict(en='The whole dream book is free in the app', ru='Весь сонник бесплатно в приложении',
              es='Todo el libro de los sueños, gratis en la app', pt='Todo o livro dos sonhos, grátis no app',
              de='Das ganze Traumbuch kostenlos in der App', fr='Tout le livre des rêves, gratuit dans l’appli',
              it='Tutto il libro dei sogni, gratis nell’app', tr='Rüya kitabının tamamı uygulamada ücretsiz', ja='夢の書のすべてがアプリで無料')
FREE_P = dict(en='With it come the Egyptian oracle and the priests’ calendar. Free to download, no account, no ads.',
              ru='Вместе с ним — египетский оракул и календарь жрецов. Скачать бесплатно, без аккаунта и без рекламы.',
              es='Con él vienen el oráculo egipcio y el calendario de los sacerdotes. Descarga gratis, sin cuenta y sin anuncios.',
              pt='Com ele vêm o oráculo egípcio e o calendário dos sacerdotes. Baixe grátis, sem conta e sem anúncios.',
              de='Dazu das ägyptische Orakel und der Kalender der Priester. Kostenlos laden, ohne Konto und ohne Werbung.',
              fr='Avec lui, l’oracle égyptien et le calendrier des prêtres. Téléchargement gratuit, sans compte et sans publicité.',
              it='In più, l’oracolo egizio e il calendario dei sacerdoti. Download gratuito, senza account e senza pubblicità.',
              tr='Yanında Mısır kâhini ve rahiplerin takvimi de var. Ücretsiz indir; hesap yok, reklam yok.',
              ja='エジプトの神託と神官の暦も入っています。無料でダウンロード、アカウント不要、広告なし。')
APPLE = 'https://apps.apple.com/app/id6853196478'
AS_ALT = dict(en='Download on the App Store', ru='Загрузить в App Store', es='Descargar en App Store', pt='Baixar na App Store',
              de='Laden im App Store', fr='Télécharger dans l’App Store', it='Scarica su App Store', tr='App Store’dan indir', ja='App Storeからダウンロード')
GP_ALT = dict(en='Get it on Google Play', ru='Доступно в Google Play', es='Disponible en Google Play', pt='Disponível no Google Play',
              de='Jetzt bei Google Play', fr='Disponible sur Google Play', it='Disponibile su Google Play', tr='Google Play’den alın', ja='Google Play で手に入れよう')
LEAD = dict(en='Find what your dream means. Dreams explained in plain words: from the Egyptian dream papyrus and Gustavus Miller’s classic dream book.',
            ru='Узнай, к чему снится твой сон. Толкования простыми словами: из египетского сонника на папирусе и классического сонника Густавуса Миллера.',
            es='Descubre qué significa tu sueño. Sueños explicados con palabras sencillas: del papiro egipcio de los sueños y del clásico libro de Gustavus Miller.',
            pt='Descubra o que seu sonho significa. Sonhos explicados em palavras simples: do papiro egípcio dos sonhos e do clássico livro de Gustavus Miller.',
            de='Finde heraus, was dein Traum bedeutet. Traumdeutung in einfachen Worten: aus dem ägyptischen Traumpapyrus und dem klassischen Traumbuch von Gustavus Miller.',
            fr='Découvrez ce que signifie votre rêve. Des rêves expliqués simplement : d’après le papyrus égyptien des rêves et le célèbre livre de Gustavus Miller.',
            it='Scopri cosa significa il tuo sogno. Sogni spiegati con parole semplici: dal papiro egizio dei sogni e dal classico libro di Gustavus Miller.',
            tr='Rüyanın ne anlama geldiğini öğren. Rüyalar sade bir dille: Mısır rüya papirüsünden ve Gustavus Miller’ın klasik kitabından.',
            ja='あなたの夢の意味を調べましょう。エジプトの夢のパピルスとグスタフス・ミラーの古典的な夢の本から、夢の意味をやさしい言葉で解説します。')
S_PAP = dict(en='The pharaohs’ dream book has a dream about this. Read it free in the Place of Truth app on Google Play.',
             ru='Этот сон есть в соннике фараонов. Читай его бесплатно в приложении Place of Truth в Google Play.',
             es='El libro de los sueños de los faraones tiene un sueño sobre esto. Léelo gratis en la app Place of Truth en Google Play.',
             pt='O livro dos sonhos dos faraós tem um sonho sobre isso. Leia grátis no app Place of Truth no Google Play.',
             de='Das Traumbuch der Pharaonen kennt einen Traum dazu. Lies ihn kostenlos in der App Place of Truth bei Google Play.',
             fr='Le livre des rêves des pharaons a un rêve à ce sujet. Lisez-le gratuitement dans l’appli Place of Truth sur Google Play.',
             it='Il libro dei sogni dei faraoni ha un sogno su questo. Leggilo gratis nell’app Place of Truth su Google Play.',
             tr='Firavunların rüya kitabında bununla ilgili bir rüya var. Place of Truth uygulamasında Google Play’de ücretsiz oku.',
             ja='ファラオの夢の書にこの夢があります。Google PlayのPlace of Truthアプリで無料で読めます。')
A, B = '<!--FREEAPP-->', '<!--/FREEAPP-->'


def esc(s): return html.escape(s or '', quote=True)


def freeapp(lang):
    return (f'{A}<aside class="freeapp"><img class="ic" src="/assets/icon.png" alt="" width="64" height="64" loading="lazy">'
            f'<div><h3>{esc(FREE_H[lang])}</h3><p>{esc(FREE_P[lang])}</p>'
            f'<a class="gp" href="{PLAY}"><img src="/assets/stores/gp-{lang}.png" alt="{esc(GP_ALT[lang])}" height="52" loading="lazy"></a>'
            f'<a class="as" href="{APPLE}"><img src="/assets/stores/as-{lang}.svg" alt="{esc(AS_ALT[lang])}" height="40" loading="lazy"></a></div></aside>{B}')


C, D = '<!--APPBAR-->', '<!--/APPBAR-->'


def appbar(lang):
    return (f'{C}<a class="appbar" href="{PLAY}"><img src="/assets/icon.png" alt="" width="36" height="36">'
            f'<span>{esc(BAR[lang])}</span><img class="gpb" src="/assets/stores/gp-{lang}.png" alt="{esc(GP_ALT[lang])}" height="36"></a>{D}')


def page(lang, d, t, slug, rel, also):
    ui = UI[lang]
    title = t['title'] if lang != 'tr' else tr_lower(t['title'])
    h1 = ui['h1'].format(t=title)
    ttl = f'{h1}: {PAP_BOOK[lang]}'
    desc = ui['desc'].format(l=low_first(title, lang), t=title, o=t['omen'])[:300]
    alts = {l: path_for(l, slug) for l in LANGS}
    canon = alts[lang]
    img = CAT_IMG.get(d['category'], 'sphinx-night')
    alt = '\n'.join(f'<link rel="alternate" hreflang="{l}" href="{BASE}{alts[l]}">' for l in LANGS)
    alt += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}{alts["en"]}">'
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang,
          "mainEntity": [{"@type": "Question", "name": ui['title'].format(t=title),
                          "acceptedAnswer": {"@type": "Answer", "text": t['omen']}}]}
    sign = ui['good'] if d.get('good') else ui['bad']
    stamp = f'<p class="stamp">𓂀 {esc(PAP_STAMP[lang])}</p>' if d.get('papyrus') else ''
    rels = ''.join(f'<li><a href="{path_for(lang, s)}">{esc(n)}</a></li>' for s, n in rel)
    also_html = f'<p class="also"><a href="{path_for(lang, also)}">{esc(ALSO[lang])} →</a></p>' if also else ''
    langs = ' · '.join(f'<a href="{alts[l]}" hreflang="{l}">{LANG_NAME[l]}</a>' if l != lang else f'<b>{LANG_NAME[l]}</b>' for l in LANGS)
    cta = re.sub(r'^Place of Truth\s*[:：—–-]\s*', '', ui['cta']); cta = cta[:1].upper() + cta[1:]
    src = SRC_PAP[lang] if d.get('papyrus') else SRC_OWN[lang]
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(ttl)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{BASE}{canon}">
{alt}
<meta property="og:title" content="{esc(ttl)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{BASE}/assets/pot/{img}-wide.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="/assets/fonts/fonts.css?v=1">
<link rel="icon" href="/assets/icon.png" type="image/png">
<link rel="stylesheet" href="/dreams/dreams.css?v=16">
<style>.hero{{background-image:url(/assets/pot/{img}-wide.jpg)}}@media (max-width:700px){{.hero{{background-image:url(/assets/pot/{img}-tall.jpg)}}}}</style>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
</head>
<body>
<header class="top"><a class="brand" href="{path_for(lang)}"><img src="/assets/icon.png" alt="" width="32" height="32">{esc(ui['dict'])}</a></header>
<section class="hero small"><div class="hero-in"><nav class="crumbs"><a href="{path_for(lang)}">{esc(ui['dict'])}</a> › {esc(CATS[d['category']][lang])}</nav><h1>{esc(h1)}</h1></div></section>
<main>
<article>
<div class="scroll">
{stamp}<p class="dream">{esc(t['dream'])}</p>
<p class="omen">{esc(t['omen'])}</p>
<span class="sign {'good' if d.get('good') else 'bad'}">{esc(sign)}</span>
</div>
<h2>{esc(MEANS[lang])}</h2><a class="tease" href="{PLAY}"><span class="lock">𓂀</span><span>{esc(TEASE[lang])}</span><img src="/assets/stores/gp-{lang}.png" alt="{esc(GP_ALT[lang])}" height="40" loading="lazy"></a>
{also_html}
{('<h2>'+esc(ui['related'])+'</h2><ul class="rel">'+rels+'</ul>') if rels else ''}
</article>
<!--SEARCH--><!--/SEARCH-->
<aside class="cta">
  <img class="phone" src="/assets/pot/shots/{lang}/4.jpg" alt="Place of Truth" loading="lazy" width="150" height="267">
  <div><h3>Place of Truth</h3><p>{esc(cta)}</p><p class="soon"><a href="{PLAY}">{esc(GP_ALT[lang])}</a></p><a class="btn" href="{'/' if lang == 'en' else '/' + lang + '/'}">{esc(ui['cta_btn'])}</a></div>
</aside>
<p class="src">{esc(src)}</p>
</main>
<footer><span>{esc(ui['lang'])}:</span> {langs}<br><a href="{'/' if lang == 'en' else '/' + lang + '/'}">Place of Truth</a></footer>
</body>
</html>
'''


def main():
    merged = {d['id'] for d in json.load(open(os.path.expanduser('~/develop/oracle-apps/prototype-pulse-sistrum/tools/miller/merged.json')))}
    app = {l: {e['id']: e for e in json.load(open(f'{APP}/dreams_{l}.json', encoding='utf-8'))['entries']} for l in LANGS}
    new = [e for e in app['en'].values() if e['id'] not in merged]
    rows = {l: json.load(open(f'{ROOT}/assets/data/dreams-{l}.json', encoding='utf-8')) for l in LANGS}
    # Miller slugs exactly as build_dreams made them (the search data also holds our Egyptian dreams)
    mil = [d for d in json.load(open(os.path.expanduser('~/develop/oracle-apps/prototype-pulse-sistrum/tools/miller/merged.json'))) if not d.get('adult')]
    old_slugs, seen = set(), set()
    for d in mil:
        sl = slugify(d['en']['title'])
        if sl in seen: sl = sl + '-' + d['id'][2:].replace('_', '-')
        seen.add(sl); old_slugs.add(sl)
    # slug: own word; if Miller already has it, add -egypt; remember the Miller twin
    for e in new:
        s = slugify(e['title'])
        e['twin'] = s if s in old_slugs else None
        e['slug'] = s + '-egypt' if s in old_slugs else s
    new_slugs = {e['slug'] for e in new}
    old_rows = {l: [r for r in rows[l] if r[0] not in new_slugs] for l in LANGS}
    # related: near words of the dream vs keys of all dreams (en)
    pool = [(r[0], set((r[3] if len(r) > 3 else '').lower().split()) | set(r[0].split('-'))) for r in old_rows['en']]
    pool += [(e['slug'], set(e.get('keys', '').lower().split()) | set(e['slug'].split('-'))) for e in new]
    for e in new:
        near = set(e.get('near', '').lower().split()) | set(e.get('keys', '').lower().split())
        sc = sorted(((len(near & w), s) for s, w in pool if s not in (e['slug'], e['twin']) and near & w), key=lambda x: (-x[0], x[1]))
        e['rel'] = [s for _, s in sc[:8]]
    n_total = len(old_rows['en']) + len(new)
    names = {l: {r[0]: r[1] for r in old_rows[l]} for l in LANGS}
    for l in LANGS:
        for e in new:
            names[l][e['slug']] = app[l][e['id']]['title']
    urls = []
    for l in LANGS:
        for e in new:
            t = app[l][e['id']]
            rel = [(s, names[l][s]) for s in e['rel'] if s in names[l]]
            p = os.path.join(ROOT, path_for(l, e['slug']).strip('/'), 'index.html')
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'w', encoding='utf-8').write(page(l, e, t, e['slug'], rel, e['twin']))
        urls += [path_for(l, e['slug']) for e in new]
        # index page: add <li> into its category, keep alphabetic order
        ip = os.path.join(ROOT, path_for(l).strip('/'), 'index.html')
        s = open(ip, encoding='utf-8').read()
        s = re.sub(r'<li data-k="[^"]*" class="egy">.*?</li>', '', s)
        for cat in CATS:
            h2 = f'<section class="cat"><h2>{html.escape(CATS[cat][l], quote=True)}</h2><ul class="list">'
            i = s.find(h2)
            if i < 0: continue
            j = s.find('</ul>', i)
            items = re.findall(r'<li data-k="[^"]*"><a href="[^"]*">[^<]*</a></li>', s[i + len(h2):j])
            items += [f'<li data-k="{esc((app[l][e["id"]]["title"] + " " + app[l][e["id"]].get("keys", "")).lower())}" class="egy"><a href="{path_for(l, e["slug"])}">{esc(app[l][e["id"]]["title"])} 𓂀</a></li>'
                      for e in new if e['category'] == cat]
            items.sort(key=lambda x: re.search(r'>([^<]*)</a>', x).group(1).lower())
            s = s[:i + len(h2)] + ''.join(items) + s[j:]
        s = re.sub(r'(<p class="lead">)[^<]*', lambda m: m.group(1) + esc(LEAD[l]), s, count=1)
        open(ip, 'w', encoding='utf-8').write(s)
    # Miller twins: link to the Egyptian version
    for l in LANGS:
        for e in new:
            if not e['twin']: continue
            p = os.path.join(ROOT, path_for(l, e['twin']).strip('/'), 'index.html')
            s = open(p, encoding='utf-8').read()
            s = re.sub(r'<p class="also egy">.*?</p>\n?', '', s)
            s = s.replace('</article>', f'<p class="also egy"><a href="{path_for(l, e["slug"])}">{esc(ALSO_PAP[l])} 𓂀 →</a></p>\n</article>', 1)
            open(p, 'w', encoding='utf-8').write(s)
    # every dream page: the free-app block right after the article; numbers; live store text
    pages = 0
    for l in LANGS:
        base = os.path.join(ROOT, path_for(l).strip('/'))
        for dp, _, fs in os.walk(base):
            if 'index.html' not in fs: continue
            p = os.path.join(dp, 'index.html'); s = open(p, encoding='utf-8').read()
            s = re.sub(re.escape(A) + '.*?' + re.escape(B), '', s, flags=re.S)
            s = re.sub(re.escape(C) + '.*?' + re.escape(D), '', s, flags=re.S)
            s = s.replace('</body>', appbar(l) + '\n</body>', 1)
            if dp != base:
                s = s.replace('</article>', '</article>\n' + freeapp(l), 1); pages += 1
            s = s.replace('/dreams/dreams.css?v=15', '/dreams/dreams.css?v=16')
            open(p, 'w', encoding='utf-8').write(s)
    # home strings: the live papyrus line. The number of dreams is stated nowhere (Konstantin, 2026-12-25).
    hs = json.load(open(f'{ROOT}/tools/home_strings.json', encoding='utf-8'))
    for l in LANGS:
        hs[l]['s_pap'] = S_PAP[l]
    json.dump(hs, open(f'{ROOT}/tools/home_strings.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # sitemap: add new urls once
    sm_p = f'{ROOT}/sitemap-dreams.xml'; sm = open(sm_p, encoding='utf-8').read()
    add = []
    for e in new:
        alts = {l: path_for(l, e['slug']) for l in LANGS}
        for l in LANGS:
            if f'<loc>{BASE}{alts[l]}</loc>' in sm: continue
            add.append(f'<url><loc>{BASE}{alts[l]}</loc><lastmod>{TODAY}</lastmod>' + ''.join(f'<xhtml:link rel="alternate" hreflang="{x}" href="{BASE}{a}"/>' for x, a in alts.items()) + '</url>')
    sm = sm.replace('</urlset>', '\n'.join(add) + ('\n' if add else '') + '</urlset>')
    open(sm_p, 'w', encoding='utf-8').write(sm)
    print('new dreams', len(new), 'total', n_total, 'new pages', len(new) * len(LANGS), 'pages with app block', pages, 'sitemap +', len(add))


if __name__ == '__main__':
    main()
