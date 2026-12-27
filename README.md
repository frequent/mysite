# Sven Franck's website

Static personal website published at [svenfranck.eu](https://svenfranck.eu/). `main` contains the site source, tests, and development documentation. `gh-pages` contains only files intended for public hosting.

## Project layout

- `pages/` contains the editable HTML page sources, and `templates/` contains the shared headers and footers.
- `static/` contains runtime assets, feeds, and other support files. Their paths relative to `static/` are their public URL paths.
- `tools/build_site.py` renders the pages and copies the static files into `dist/`, creating the complete deployable site.
- Development-only files include `tests/`, `AGENTS.md`, `README.md`, and `.github/`.
- Programming and publishing conventions are documented in [AGENTS.md](AGENTS.md).

## Local preview

Python 3 is required for the build, local preview, and tests; no third-party Python packages are needed.

```sh
python3 tools/build_site.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Some absolute URLs still point to the production site.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The standard-library suite builds a fresh `dist/` and checks the generated pages and static files, internal links, local resources, canonical and social URLs, hreflang clusters, HTML languages, feeds, and sitemap references.

## Pull requests

- Keep each pull request topic-specific and follow [AGENTS.md](AGENTS.md).
- Run the test suite before submitting changes.
- When adding or changing a page, review its canonical URL, `og:url`, `twitter:url`, hreflang alternates, HTML language, feed entries, and sitemap entries as applicable.

## Deployment

Deployment is manual and requires explicit approval. No automatic deployment is configured.

1. Run the tests on `main` and review the fresh `dist/` output.
2. Publish only the contents of `dist/` to `gh-pages`. Do not publish the source directories or merge or reset `main` into `gh-pages`.
3. Preserve `CNAME` and review the resulting diff for unintended public files or deletions.
4. Push `gh-pages`, then verify the Pages build and the live files.

Never commit secrets or local credentials to either branch.
