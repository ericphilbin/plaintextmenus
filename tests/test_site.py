"""Run with:  python3 -m unittest discover tests"""
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import build  # noqa: E402
from ptm import menumarkup  # noqa: E402
from ptm.render import WIDTH, display_width, render  # noqa: E402

HEAD = '@menumarkup: 0.1\n@name: Test Diner\n@hours: Daily 08:00-16:00\n\n'


def text(src):
    return render(menumarkup.parse(HEAD + src))


class RenderTests(unittest.TestCase):
    def test_lines_fit_width(self):
        for path in (ROOT / 'sample-data').rglob('*.menu'):
            out = render(menumarkup.parse(path.read_text(encoding='utf-8')))
            for line in out.splitlines():
                self.assertLessEqual(display_width(line), WIDTH, f'{path.name}: {line!r}')

    def test_dot_leader_right_aligns_price(self):
        line = [l for l in text('## Mains\n- Burger ... 12\n').splitlines() if 'Burger' in l][0]
        self.assertEqual(len(line), WIDTH)
        self.assertTrue(line.endswith(' 12'))

    def test_size_columns_align(self):
        out = text('## Coffee\n@sizes: Small | Large\n- Latte ... 4 | 5.50\n- Mocha ... 4.25 | 6\n').splitlines()
        rows = [l for l in out if 'Small' in l or 'Latte' in l or 'Mocha' in l]
        ends = {len(r) for r in rows}
        self.assertEqual(ends, {WIDTH})
        self.assertEqual(rows[1].rindex('4'), rows[0].index('Small') + len('Small') - 1)

    def test_multi_prices_shown_with_pipes(self):
        out = text('## Coffee\n@sizes: Small | Large\n- Latte ... 4 | 5.50\n').splitlines()
        header = [l for l in out if 'Small' in l][0]
        row = [l for l in out if 'Latte' in l][0]
        self.assertTrue(header.endswith('Small | Large'))
        self.assertTrue(row.endswith('    4 |  5.50'))
        self.assertEqual(header.index('|'), row.index('|'))

    def test_restaurant_hours_in_header(self):
        self.assertIn('Hours: Daily 08:00-16:00', text('## A\n- Toast ... 5\n'))
        out = render(menumarkup.parse(HEAD.replace('Daily 08:00-16:00', 'Mon-Fri 07:00-15:00; Sat,Sun closed')
                                      + '## A\n- Toast ... 5\n'))
        self.assertIn('Hours: Mon-Fri 07:00-15:00 · Sat,Sun closed', out)

    def test_dashes_and_ellipsis_render_like_canonical(self):
        typed = text('## Coffee\n\u2013 Latte \u2026 5.45\n\u2014 Mocha ... 6\n')
        canonical = text('## Coffee\n- Latte ... 5.45\n- Mocha ... 6\n')
        self.assertEqual(typed, canonical)

    def test_sizes_heading_appears_where_written(self):
        out = text('## Coffee\n- Espresso ... 3.95\n@sizes: 12 oz | 16 oz\n- Latte ... 5.45 | 5.95\n').splitlines()
        i_esp = next(i for i, l in enumerate(out) if 'Espresso' in l)
        i_hdr = next(i for i, l in enumerate(out) if '12 oz | 16 oz' in l)
        i_lat = next(i for i, l in enumerate(out) if 'Latte' in l)
        self.assertEqual((i_esp + 1, i_hdr + 1), (i_hdr, i_lat))

    def test_sizes_can_change_within_a_section(self):
        out = text('## Drinks\n@sizes: S | L\n- Soda ... 2 | 3\n@sizes: Glass | Bottle\n- Wine ... 9 | 34\n')
        self.assertLess(out.index('S | L'), out.index('Soda'))
        self.assertLess(out.index('Soda'), out.index('Glass | Bottle'))
        self.assertLess(out.index('Glass | Bottle'), out.index('Wine'))

    def test_section_price_inherited(self):
        self.assertIn(' 3', [l for l in text('## Drinks\n@price: 3\n- Coke\n').splitlines() if 'Coke' in l][0])

    def test_tags_and_market_price(self):
        out = text('## Fish\n- Catch of the Day ... MP [gf]\n')
        self.assertIn('Catch of the Day [gf] ...', out)
        self.assertIn(' MP', out)

    def test_wide_characters_counted_double(self):
        line = [l for l in text('## Drinks\n- 抹茶ラテ ... 6\n').splitlines() if '抹茶' in l][0]
        self.assertEqual(display_width(line), WIDTH)

    def test_options_before_addons(self):
        out = text('## Bowls\n- Bowl ... 10\n  + Avocado ... 2\n  Base:\n  * Rice\n')
        self.assertLess(out.index('Rice'), out.index('Avocado'))


class BuildTests(unittest.TestCase):
    def test_builds_sample_site(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp) / 'site'
            self.assertEqual(build.build(ROOT / 'sample-data', out, '', ''), 0)
            page = out / 'us/ca/folsom/luigis-trattoria'
            for name in ('index.html', 'menu.txt', 'menu.menu', 'menu.json'):
                self.assertTrue((page / name).exists(), name)
            self.assertIn('Luigi&#x27;s Trattoria', (out / 'index.html').read_text(encoding='utf-8'))
            self.assertIn('Folsom, CA, US', (out / 'index.html').read_text(encoding='utf-8'))

    def test_bad_menu_fails_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = pathlib.Path(tmp) / 'data' / 'us' / 'ca' / 'x'
            data.mkdir(parents=True)
            (data / 'broken.menu').write_text(HEAD + '- Orphan item ... 5\n', encoding='utf-8')
            self.assertEqual(build.build(pathlib.Path(tmp) / 'data', pathlib.Path(tmp) / 'site', '', ''), 1)

    def test_html_is_escaped(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = pathlib.Path(tmp) / 'data' / 'us' / 'ca' / 'x'
            data.mkdir(parents=True)
            (data / 'evil.menu').write_text(
                '@menumarkup: 0.1\n@name: <script>alert(1)</script>\n@hours: Daily 08:00-16:00\n\n'
                '## A\n- <b>Bold</b> ... 1\n', encoding='utf-8')
            out = pathlib.Path(tmp) / 'site'
            self.assertEqual(build.build(pathlib.Path(tmp) / 'data', out, '', ''), 0)
            self.assertTrue(list(out.rglob('evil/index.html')))
            for f in out.rglob('*.html'):
                self.assertNotIn('<script>alert', f.read_text(encoding='utf-8'))
                self.assertNotIn('<b>Bold', f.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
