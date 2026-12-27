# Sven Franck's website

Static personal website published at [svenfranck.eu](https://svenfranck.eu/). `main` contains the site source, tests, and development documentation. `gh-pages` contains only files intended for public hosting.

## Project layout

- Public site files include the HTML pages, `lib/`, `img/`, `font/`, `mov/`, `doc/`, the feeds, and `sitemap.xml`.
- Development-only files include `tests/`, `temp/`, `AGENTS.md`, `README.md`, and `.github/`.
- Programming and publishing conventions are documented in [AGENTS.md](AGENTS.md).

## Local preview

Python 3 is required for the local preview and tests; no third-party Python packages are needed. The site itself has no build step.

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Some absolute URLs still point to the production site.

## Tests

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

The standard-library suite checks internal links, local resources, canonical and social URLs, hreflang clusters, HTML languages, feeds, and sitemap references.

## Pull requests

- Keep each pull request topic-specific and follow [AGENTS.md](AGENTS.md).
- Run the test suite before submitting changes.
- When adding or changing a page, review its canonical URL, `og:url`, `twitter:url`, hreflang alternates, HTML language, feed entries, and sitemap entries as applicable.

## Deployment

Deployment is manual and requires explicit approval. No automatic deployment is configured.

1. Run the tests on `main`.
2. On `gh-pages`, cherry-pick only commits that change public runtime files. Do not merge or reset `main` into `gh-pages`.
3. Do not cherry-pick tests, documentation, programming rules, CI files, or temporary drafts.
4. Preserve `CNAME` and review the resulting diff for unintended public files.
5. Push `gh-pages`, then verify the Pages build and the live files.

Never commit secrets or local credentials to either branch.
