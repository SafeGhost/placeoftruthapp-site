#!/usr/bin/env python3
"""Run once when Place of Truth opens on the App Store: every "coming soon" becomes the App Store link.
Usage: python3 tools/appstore-live.py [--dry]"""
import os, re, sys, json, html
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPLE = "https://apps.apple.com/app/id6853196478"
LANGS = ["en", "ru", "es", "pt", "de", "fr", "it", "tr", "ja"]
LIVE = {"en": "On Google Play and the App Store", "ru": "Уже в Google Play и App Store", "es": "Ya en Google Play y App Store",
        "pt": "Já no Google Play e na App Store", "de": "Jetzt bei Google Play und im App Store",
        "fr": "Déjà sur Google Play et l’App Store", "it": "Già su Google Play e App Store",
        "tr": "Google Play ve App Store’da yayında", "ja": "Google PlayとApp Storeで公開中"}
FIN = {"en": "Place of Truth is on Google Play and the App Store.", "ru": "Place of Truth уже в Google Play и App Store.",
       "es": "Place of Truth ya está en Google Play y App Store.", "pt": "Place of Truth já está no Google Play e na App Store.",
       "de": "Place of Truth ist jetzt bei Google Play und im App Store.", "fr": "Place of Truth est sur Google Play et l’App Store.",
       "it": "Place of Truth è su Google Play e App Store.", "tr": "Place of Truth artık Google Play ve App Store’da.",
       "ja": "Place of TruthはGoogle PlayとApp Storeで公開中です。"}
ALT = {"en": "Download on the App Store", "ru": "Загрузить в App Store", "es": "Descargar en App Store", "pt": "Baixar na App Store",
       "de": "Laden im App Store", "fr": "Télécharger dans l’App Store", "it": "Scarica su App Store", "tr": "App Store’dan indir",
       "ja": "App Storeからダウンロード"}
dry = "--dry" in sys.argv
S = json.load(open(os.path.join(ROOT, "tools/home_strings.json"), encoding="utf-8"))
done = {"home": 0, "dreams": 0}; left = []
def save(p, s):
    if not dry: open(p, "w", encoding="utf-8").write(s)
def badge(s): # home page and its template: the App Store badge becomes a link and loses its "soon" tag
    return re.sub(r'<button type="button" class="store as" data-msg="[^"]*">(<img [^>]*>)<span class="tag">[^<]*</span></button>',
                  rf'<a class="store as" href="{APPLE}">\1</a>', s)
for lang in LANGS:
    p = os.path.join(ROOT, "index.html" if lang == "en" else os.path.join(lang, "index.html"))
    s = open(p, encoding="utf-8").read()
    t = badge(s).replace(html.escape(S[lang]["st_soon"]), html.escape(LIVE[lang])).replace(html.escape(S[lang]["fin_p"]), html.escape(FIN[lang]))
    t = t.replace('"operatingSystem":"Android"', '"operatingSystem":"Android, iOS"')
    t = t.replace('?v=28"', '?v=29"')
    if t != s: done["home"] += 1; save(p, t)
    if t.count(APPLE) != 2 or 'class="store as" data-msg' in t: left.append(p)
    S[lang]["st_soon"], S[lang]["fin_p"] = LIVE[lang], FIN[lang]
    base = os.path.join(ROOT, "dreams" if lang == "en" else os.path.join(lang, "dreams"))
    link = (f'<a class="as" href="{APPLE}"><img src="/assets/stores/as-{lang}.svg" alt="{ALT[lang]}" height="40" loading="lazy"></a>')
    for dp, _, fs in os.walk(base):
        for f in fs:
            if not f.endswith(".html"): continue
            p = os.path.join(dp, f); s = open(p, encoding="utf-8").read()
            t = re.sub(r'<span class="as">[^<]*</span>', link, s)
            t = t.replace('/dreams/dreams.css?v=15', '/dreams/dreams.css?v=16').replace('/assets/dream-search.js?v=15', '/assets/dream-search.js?v=16')
            if t != s: done["dreams"] += 1; save(p, t)
if not dry:
    json.dump(S, open(os.path.join(ROOT, "tools/home_strings.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
p = os.path.join(ROOT, "tools/home.tpl.html"); s = open(p, encoding="utf-8").read(); save(p, badge(s).replace('"operatingSystem":"Android"', '"operatingSystem":"Android, iOS"'))
print("would change" if dry else "changed", done, "not right:", left)
