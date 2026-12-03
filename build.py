#!/usr/bin/env python3
"""Build the PlainTextMenus static site from a folder of .menu files.

    python3 build.py                              # sample-data -> _site
    python3 build.py --data ../plaintextmenus-data/menus --out _site
    python3 -m http.server -d _site 8000          # preview at http://localhost:8000

Every menu is parsed; any parse error fails the whole build, so a broken
submission can never reach the live site.

Copyright (c) 2026 The PlainTextMenus Authors. MIT License.
"""
import argparse
import html
import json
import pathlib
import shutil
import string
import sys

from ptm import menumarkup
from ptm.render import render

ROOT = pathlib.Path(__file__).resolve().parent
TEMPLATES = ROOT / 'templates'
STATIC = ROOT / 'static'


def template(name):
    return string.Template((TEMPLATES / name).read_text(encoding='utf-8'))


def location_label(parts):
    """('us', 'ca', 'folsom') -> 'Folsom, CA, US'"""
    *region, city = parts
    return ', '.join([city.replace('-', ' ').title()] + [r.upper() for r in reversed(region)])


def load(data_dir):
    menus, errors = [], []
    for path in sorted(data_dir.rglob('*.menu')):
        rel = path.relative_to(data_dir)
        try:
            source = path.read_text(encoding='utf-8')
            doc = menumarkup.parse(source)
        except (menumarkup.ParseError, UnicodeDecodeError) as e:
            errors.append(f'{rel}: {e}')
            continue
        loc_parts = rel.parent.parts
        menus.append({
            'rel': rel.as_posix(),
            'slug': rel.with_suffix('').as_posix(),
            'source': source,
            'doc': doc,
            'name': doc['meta'].get('name', rel.stem),
            'cuisine': doc['meta'].get('cuisine', ''),
            'location': location_label(loc_parts) if loc_parts else 'Unknown',
        })
    return menus, errors


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def build(data_dir, out_dir, base, edit_url):
    menus, errors = load(data_dir)
    if errors:
        print('Build failed — fix these menus:', *errors, sep='\n  ', file=sys.stderr)
        return 1

    if out_dir.exists():
        shutil.rmtree(out_dir)
    shutil.copytree(STATIC, out_dir / 'static')
    layout = template('layout.html')

    def page(title, body):
        return layout.substitute(title=html.escape(title), body=body, base=base)

    # One folder per restaurant: index.html, menu.txt, menu.menu, menu.json
    menu_tpl = template('menu.html')
    for m in menus:
        folder = out_dir / m['slug']
        text = render(m['doc'])
        write(folder / 'menu.txt', text)
        write(folder / 'menu.menu', m['source'])
        write(folder / 'menu.json', json.dumps(m['doc'], indent=2, ensure_ascii=False) + '\n')
        edit = (f' · <a href="{html.escape(edit_url)}/{html.escape(m["rel"])}">Edit on GitHub</a>'
                if edit_url else '')
        body = menu_tpl.substitute(base=base, slug=m['slug'], menu=html.escape(text),
                                   location=html.escape(m['location']), edit=edit)
        write(folder / 'index.html', page(m['name'], body))

    # Home page, grouped by location, with a client-side filter
    by_loc = {}
    for m in menus:
        by_loc.setdefault(m['location'], []).append(m)
    groups, txt = [], ['PLAINTEXTMENUS', '', f'{len(menus)} menus', '']
    for loc in sorted(by_loc):
        items = []
        txt.append(loc.upper())
        for m in sorted(by_loc[loc], key=lambda m: m['name'].lower()):
            search = html.escape(f"{m['name']} {m['cuisine']} {loc}".lower(), quote=True)
            cuisine = f' <span class="cuisine">{html.escape(m["cuisine"])}</span>' if m['cuisine'] else ''
            items.append(f'<li data-search="{search}"><a href="{base}/{m["slug"]}/">'
                         f'{html.escape(m["name"])}</a>{cuisine}</li>')
            txt.append(f'  {m["name"]}  ({base}/{m["slug"]}/menu.txt)')
        groups.append(f'<section class="group"><h2>{html.escape(loc)}</h2><ul>{"".join(items)}</ul></section>')
        txt.append('')
    if not groups:
        groups = [f'<p>No menus yet. <a href="{base}/about/">Add the first one</a>.</p>']
    count = f'{len(menus)} menu' + ('' if len(menus) == 1 else 's')
    body = template('index.html').substitute(base=base, count=count, groups='\n'.join(groups))
    write(out_dir / 'index.html', page('PlainTextMenus', body))
    write(out_dir / 'index.txt', '\n'.join(txt))
    write(out_dir / 'about' / 'index.html', page('About', template('about.html').substitute(base=base)))
    write(out_dir / '.nojekyll', '')

    print(f'Built {len(menus)} menu(s) into {out_dir}')
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--data', default=ROOT / 'sample-data', type=pathlib.Path, help='folder of .menu files')
    ap.add_argument('--out', default=ROOT / '_site', type=pathlib.Path, help='output folder')
    ap.add_argument('--base', default='', help='URL path prefix, e.g. /plaintextmenus for a GitHub project page')
    ap.add_argument('--edit-url', default='',
                    help='URL prefix for "Edit on GitHub" links, e.g. https://github.com/you/plaintextmenus-data/edit/main/menus')
    args = ap.parse_args()
    sys.exit(build(args.data, args.out, args.base.rstrip('/'), args.edit_url.rstrip('/')))


if __name__ == '__main__':
    main()
