# PlainTextMenus

**Restaurant menus, in plain text.** A crowd-sourced website where every menu loads instantly, reads well on any screen, and is free to reuse.

Menus are written in [MenuMarkup](https://github.com/menumarkup/menumarkup), an open plain-text format. This repository is the website: it turns a folder of `.menu` files into a static site.

```
PIZZA
----------------------------------------------------------------
Wood-fired, 900°F. Gluten-free crust available.
                                                       10" | 14"
Margherita [v] .......................................  14 |  19
  San Marzano tomato, fior di latte, basil.
Diavola [spicy:2] ....................................  16 |  22
  Soppressata, chili oil, honey.
  + Extra cheese .....................................   2 |   3
  + Gluten-free crust [gf] ...........................   3 |   4
```

## Quick start

Python 3.8 or newer. No dependencies.

```sh
python3 build.py                         # build sample-data/ into _site/
python3 -m http.server -d _site 8000     # open http://localhost:8000
python3 -m unittest discover tests       # run the tests
```

## How it works

```
.menu files ──► parse (MenuMarkup) ──► validate ──► render ──► _site/
                                          │
                                 any error fails the build
```

For each restaurant the build writes four files:

| URL | Contents |
|---|---|
| `/us/ca/folsom/luigis-trattoria/` | The menu page |
| `…/menu.txt` | Canonical plain-text rendering (64 columns) |
| `…/menu.menu` | The original MenuMarkup source |
| `…/menu.json` | Parsed data |

The home page lists every menu grouped by city with an instant filter, and `/index.txt` is the same list in plain text.

## Repository layout

| Path | What it is |
|---|---|
| `build.py` | Static site builder |
| `ptm/render.py` | Canonical plain-text menu layout: dot leaders, aligned price columns |
| `ptm/menumarkup.py` | MenuMarkup 0.1 reference parser, vendored from the spec repo |
| `templates/` | HTML templates (Python `string.Template`) |
| `static/style.css` | The one stylesheet |
| `sample-data/` | Fictional menus for development and tests |
| `tests/` | Unit tests for the renderer and builder |
| `.github/workflows/deploy.yml` | Tests every PR; deploys `main` to GitHub Pages |

## Deploying

1. Push to GitHub.
2. In the repo, go to **Settings → Pages** and set **Source** to **GitHub Actions**.
3. Every push to `main` runs the tests, builds and publishes to `https://<you>.github.io/plaintextmenus/`.

## Data

Real menus live in the `plaintextmenus-data` repository under the ODbL, laid out as `menus/<country>/<state>/<city>/<restaurant>.menu`. `sample-data/` holds fictional menus for development and tests.

To build locally from the real data:

```sh
git clone https://github.com/<you>/plaintextmenus-data ../plaintextmenus-data
python3 build.py --data ../plaintextmenus-data/menus
```

**On GitHub,** the deploy workflow uses the data repo once you tell it where it is: **Settings → Secrets and variables → Actions → Variables → New repository variable**, name `DATA_REPO`, value `<you>/plaintextmenus-data`. Without it, the site builds from `sample-data/`.

The site rebuilds on every push here, every 6 hours, and immediately after each merge to the data repo if that repo's `SITE_DISPATCH_TOKEN` is set up (see its README).

## Roadmap

- [x] `plaintextmenus-data` repository and contributor terms
- [x] Build from the data repo in CI
- [ ] Replace the vendored parser with the published `menumarkup` package
- [ ] Web form for submitting menus without GitHub
- [ ] Search across dishes, not just restaurants
- [ ] Custom domain

## License

Code: [MIT](LICENSE). Menu data: ODbL 1.0 (in the data repository). Sample menus in this repo are fictional.
