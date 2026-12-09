#!/usr/bin/env python3
"""Puts the security <meta> tags (Content-Security-Policy + referrer) into every page, right after <meta charset>.
GitHub Pages cannot send real headers, so these are the only ones we can set.
Safe to run again after any rebuild (build_home.py, patch_dreams.py): the old tags are replaced.
The hash of the inline import map (home pages) is computed from each page, so a changed import map keeps working.
Usage: python3 tools/add_csp.py [--dry]"""
import os, re, sys, base64, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {'.git', 'tools'}
SKIP_FILES = {'google84a0fdf76afb07e7.html', '_mobile.html'}  # Search Console file must stay byte-for-byte
TAG = re.compile(r'\n?<meta http-equiv="Content-Security-Policy"[^>]*>|\n?<meta name="referrer"[^>]*>')
IMPORTMAP = re.compile(r'<script type="importmap">(.*?)</script>', re.S)


def policy(page):
    hashes = ["'sha256-%s'" % base64.b64encode(hashlib.sha256(m.encode('utf-8')).digest()).decode()
              for m in IMPORTMAP.findall(page)]
    return '; '.join([
        "default-src 'self'",
        "script-src 'self' " + ' '.join(hashes) if hashes else "script-src 'self'",
        "style-src 'self' 'unsafe-inline'",   # inline <style> blocks in dream pages and 404; no script risk
        "img-src 'self' data: blob:",          # GLTFLoader turns textures inside .glb into blob: images
        "font-src 'self'",
        "connect-src 'self' blob: data:",
        "worker-src 'self' blob:",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "upgrade-insecure-requests",
    ]).replace('  ', ' ')


def main():
    dry = '--dry' in sys.argv
    changed = total = 0
    for dp, dn, fs in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for f in fs:
            if not f.endswith('.html') or f in SKIP_FILES:
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8').read()
            if '<meta charset="utf-8">' not in s:
                print('no <meta charset>, skipped:', os.path.relpath(p, ROOT))
                continue
            total += 1
            base = TAG.sub('', s)
            tags = ('\n<meta http-equiv="Content-Security-Policy" content="%s">'
                    '\n<meta name="referrer" content="strict-origin-when-cross-origin">') % policy(base)
            t = base.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + tags, 1)
            if t != s:
                changed += 1
                if not dry:
                    open(p, 'w', encoding='utf-8').write(t)
    print('pages', total, 'changed', changed, '(dry run)' if dry else '')


if __name__ == '__main__':
    main()
