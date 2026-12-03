"""Render a parsed MenuMarkup document as canonical plain text.

Every menu on PlainTextMenus is shown in this one layout: fixed width,
dot leaders, prices right-aligned in columns.

Copyright (c) 2026 The PlainTextMenus Authors. MIT License.
"""
import textwrap
import unicodedata

WIDTH = 64


def display_width(text):
    """Columns the text occupies in a monospace font (CJK and emoji count 2)."""
    return sum(2 if unicodedata.east_asian_width(c) in ('W', 'F') else 1 for c in text)


def pad_left(text, width):
    return ' ' * max(0, width - display_width(text)) + text


def leader(left, right, width=WIDTH):
    """'Name .......... 14' filled to width. Overflows rather than truncating."""
    if not right:
        return left
    gap = width - display_width(left) - display_width(right) - 2
    return f'{left} {"." * max(3, gap)} {right}'


def spread(left, right, width=WIDTH):
    """Left text and right text on one line, separated by spaces."""
    gap = width - display_width(left) - display_width(right)
    return left + ' ' * max(2, gap) + right if right else left


def wrap(text, indent='  ', first=None, width=WIDTH):
    return textwrap.fill(text, width, initial_indent=first if first is not None else indent,
                         subsequent_indent=indent, break_on_hyphens=False)


COLUMN_SEP = ' | '   # spec §7.1: multi-prices are shown with a pipe between them


def format_columns(values, colw):
    return COLUMN_SEP.join(pad_left(v, colw) for v in values)


def format_price(price, colw):
    if price is None:
        return ''
    if isinstance(price, list):
        return format_columns(price, colw)
    return price


def size_runs(items):
    """Split items into consecutive runs that share the same @sizes (spec §5.2: positional)."""
    runs = []
    for item in items:
        key = tuple(item.get('sizes') or ())
        if runs and runs[-1][0] == key:
            runs[-1][1].append(item)
        else:
            runs.append((key, [item]))
    return runs


def column_width(sizes, items):
    """Widest size label or multi-price value among items that share these sizes."""
    widths = [display_width(s) for s in sizes]
    for item in items:
        for p in [item.get('price')] + [a.get('price') for a in item.get('addons', [])]:
            if isinstance(p, list):
                widths += [display_width(x) for x in p]
    return max(widths, default=0)


def entry_line(entry, prefix, colw, default_price=None):
    name = entry['name']
    if entry.get('tags'):
        name += ' [' + ', '.join(entry['tags']) + ']'
    price = entry.get('price', default_price)
    return leader(prefix + name, format_price(price, colw))


def render_section(section):
    out = []
    attrs = section.get('attrs', {})
    title = section['title']
    if section.get('level', 2) == 2:
        out += [title.upper(), '-' * WIDTH]
    else:
        out += [title, '·' * display_width(title)]
    if section.get('description'):
        out.append(wrap(section['description'], indent=''))
    default_price = attrs.get('price')
    for sizes, items in size_runs(section['items']):
        colw = column_width(sizes, items)
        if sizes:   # size labels go where @sizes was written
            out.append(pad_left(format_columns(sizes, colw), WIDTH))
        for item in items:
            out.append(entry_line(item, '', colw, default_price))
            if item.get('description'):
                out.append(wrap(item['description']))
            for group in item.get('options', []):
                out.append('  ' + (group['label'] or 'Choose one') + ':')
                for choice in group['choices']:
                    out.append(entry_line(choice, '    * ', colw))
            for addon in item.get('addons', []):
                out.append(entry_line(addon, '  + ', colw))
    notes = [wrap(n, first='> ', indent='  ') for n in section.get('notes', [])]
    if notes:
        out += [''] + notes
    return '\n'.join(out)


def format_hours(hours):
    """'Mon-Fri 11:00-15:00; Sat,Sun 09:00-14:00' -> 'Mon-Fri 11:00-15:00 · Sat,Sun 09:00-14:00'"""
    if hours == 'varies':
        return 'Varies'
    return ' · '.join(w.strip() for w in hours.split(';'))


def render_header(doc):
    meta = doc['meta']
    out = [meta.get('name', 'Untitled').upper()]
    line1 = ' · '.join(x for x in (meta.get('cuisine'), meta.get('address')) if x)
    line2 = ' · '.join(x for x in (meta.get('phone'), meta.get('website')) if x)
    out += [wrap(x, indent='') for x in (line1, line2) if x]
    if meta.get('hours'):
        out.append(wrap('Hours: ' + format_hours(meta['hours']), indent='       ', first=''))
    for note in doc.get('notes', []):
        out += ['', wrap(note, first='> ', indent='  ')]
    return '\n'.join(out)


def render(doc):
    """Return the whole menu as plain text, ending with a newline."""
    blocks = [render_header(doc)]
    for menu in doc['menus']:
        attrs = menu.get('attrs', {})
        if menu.get('title'):
            blocks.append('\n'.join(['=' * WIDTH,
                                     spread(menu['title'].upper(), format_hours(attrs['hours']) if attrs.get('hours') else ''),
                                     '=' * WIDTH]))
        if menu.get('description'):
            blocks.append(wrap(menu['description'], indent=''))
        for note in menu.get('notes', []):
            blocks.append(wrap(note, first='> ', indent='  '))
        blocks += [render_section(s) for s in menu['sections']]
    updated = doc['meta'].get('updated')
    footer = f'Menu last verified {updated}.' if updated else 'Verification date unknown.'
    blocks.append('-' * WIDTH + '\n' + footer)
    return '\n\n'.join(blocks) + '\n'
