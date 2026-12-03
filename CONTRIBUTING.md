# Contributing

## Adding or fixing a menu

Menus will live in the `plaintextmenus-data` repository. Until it exists, use `sample-data/` here to try things out.

1. Copy an existing `.menu` file to `<country>/<state>/<city>/<restaurant-name>.menu` (lowercase, hyphens for spaces).
2. Transcribe the restaurant's own menu. See the [MenuMarkup cheat sheet](https://github.com/menumarkup/menumarkup#cheat-sheet).
3. Set `@updated:` to the date you checked it and `@source:` to where you got it (`photo`, `website`, `in-person`).
4. Run `python3 build.py`. If it prints errors, fix them; the same check runs on every pull request.
5. Open a pull request.

Guidelines:

- Only add what the restaurant publishes. Don't add dietary tags the restaurant doesn't claim.
- If you can't read a price, leave a comment: `// price unclear in photo`.
- Don't copy photos, logos or artwork.
- By contributing a menu you agree to license it under the ODbL 1.0.

## Working on the site

- Keep it dependency-free: Python standard library only, no JavaScript frameworks.
- Pages must work without JavaScript; the filter box is the only script.
- Run `python3 -m unittest discover tests` before opening a pull request.
- Changes to the MenuMarkup format belong in the [spec repo](https://github.com/menumarkup/menumarkup), not here.
