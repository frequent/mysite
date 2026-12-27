# Programming Rules

Add examples as development proceeds. Examples may be subjective; discuss why something is good or bad before turning it into a rule.

## Rule: Keep it simple - Don't add complexity if not required and ask first if you think it is required.

### Good examples:

- Fonts, images and libraries are served from the same server the site is hosted on.
- Don't introduce anything that requires complex dependency trees (I was once told, it's called "downloading half the internet for no reason"), which can be a big security surface.

### Bad examples:

- Fonts are pulled from Google Fonts and images from a 3rd party site that may not be available.

## Rule: Only define global constants or variables if they are used more than once in the source code.

### Good examples:

- Use `RSVP.timeout(5000)` directly when the value is needed only once.
- Define a shared global constant when the same value is referenced in multiple places.

### Bad examples:

- Declare `FALLBACK_CSS_TIMEOUT = 5000` at global scope for a single use.

## Rule: Keep pull requests topic specific.

### Good examples:

- Submit a `jsstyle.js` rendering change and an `AGENTS.md` rule change in separate pull requests.
- Keep each pull request focused on one problem or decision so it can be reviewed and reverted independently.

### Bad examples:

- Modify `jsstyle.js` and add a programming rule in the same pull request.

## Rule: Do not use plural names for collections or collection-returning helpers; add a type suffix.

### Good examples:

- Use `self.reference_list = []` and `result_list = []` for lists.
- Use `foo_dict = {}` and `attr_dict = {}` for dictionaries.
- Use `covered_url_set = set()` for sets and `HTML_FILE_LIST` for constant lists.
- Use `get_reference_list()` for a collection-returning helper.

### Bad examples:

- Use `self.references = []` and `result = []` for lists.
- Use `foo = {}` and `attrs = {}` for dictionaries.
- Use `covered = set()` and `HTML_FILES` for sets or constant lists.
- Use `references()` for a collection-returning helper.

## Rule: Publish only runtime static-site files to gh-pages; keep development-only files on main.

### Good examples:

- Keep `tests/`, `AGENTS.md`, `.github/`, development scripts, and temporary drafts on `main`.
- Keep development documentation such as `README.md` off `gh-pages` unless it is intentional site content.
- Deploy only public static assets and preserve `CNAME`.

### Bad examples:

- Cherry-pick test-suite, programming-rule, or CI commits to `gh-pages`.
- Publish the repository root without reviewing whether every file is intended to be public.
- Commit secrets or local credentials to either branch.

## Rule: Keep the site, tests, and local development workflow independent of the hosting provider.

### Good examples:

- Preview and test the site with standard local commands that do not require GitHub or another hosting provider.
- Serve runtime assets from the site's own files and avoid provider-specific APIs in site code.
- Keep CI and deployment configurations small, documented, and adaptable to another provider.

### Bad examples:

- Require GitHub Actions, GitHub Pages, `gh`, or provider-specific APIs to preview, test, build, or run the site.
- Assume CI syntax, action references, runners, or deployment settings will work unchanged on another provider without verifying them.
- Use provider-specific includes, environment variables, or runtime requests that prevent the static site from working elsewhere.

## Rule: Avoid having and having to maintain duplicate code.

### Good examples:

- Keep one editable source for each page in `pages/` and generate its public HTML at build time.
- Define shared header and footer markup once in `templates/`.

### Bad examples:

- Independently maintain the same page in `pages/de/` and `de/`.
- Copy the same header or footer into every HTML file and update each copy separately.
