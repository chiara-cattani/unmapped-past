# Unmapped Past

A detective-game style casebook for old photographs whose location nobody has identified. Each case page shows the exhibits, clue cards, a Where/What/When solution envelope, suspects, and the full trail of reasoning, including dead ends.

Live site: https://chiara-cattani.github.io/unmapped-past/ (English) and https://chiara-cattani.github.io/unmapped-past/nl/ (Nederlands). A project by Chiara Cattani.

- Every finding is a hypothesis unless it carries the SOLVED stamp, which needs an independent check by an archive or local expert.
- Images are historical items shown for identification and research, each with its credit and a link to its source. We have not verified the rights to every image individually. If you hold rights and want something removed, open an issue and it will be taken down.
- Tips and sources are welcome: open an issue.

## How the site is built

Everything the site needs lives in this repo:

- `site/cases.json`: all case files (exhibits, evidence board, envelope, suspects, trail, sources, log)
- `site/style.css`, `site/game.js`: the look and the lightbox/notebook
- `site/img/`: web-sized images (each credited in `cases.json`)
- `site/nl.json`, `site/nl_ui.json`, `site/it.json`, `site/it_ui.json`: the Dutch and Italian translations of the case texts and of the interface (a test fails if a text has no translation)
- `build_site.py`: turns the data into the static site, English at the root, Dutch under `nl/` and Italian under `it/`, plus `sitemap.xml` (no dependencies)
- `test_site.py`: checks the data and the built pages

On every push to `main`, GitHub Actions runs the tests, builds the site and publishes it to GitHub Pages. To preview locally: `python build_site.py` then open `site/dist/index.html` through a local web server, and run `python -m unittest -v`.

The case data is free to reuse: it is also served at `/data/cases.json` and `/data/sources.csv`. Images keep the rights of their owners.
