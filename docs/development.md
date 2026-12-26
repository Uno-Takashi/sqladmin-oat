# Development

## Set up

Everything runs in the Dev Container. It has uv, every supported Python, Node.js and the browsers.

```bash
devcontainer up --workspace-folder .
devcontainer exec --workspace-folder . bash
```

In VS Code: "Reopen in Container". The commands below are run inside.

## The example

```bash
uv run python example/app.py
ACCENT=teal BASE=slate RADIUS=0.5rem uv run python example/app.py
```

Open http://localhost:8000/admin/ and sign in as `admin` with the password `admin`. `app.py` is a library of books,
`people.py` has users and groups with their permissions, and `gallery.py` every field and editor. The user `editor`, with
the same password, may only do a part of it.

## Tests

| Command | |
|---|---|
| `uv run pytest -m "not e2e"` | Without the browser |
| `uv run pytest tests/e2e -n 4` | The browser tests in Chromium |
| `E2E_BROWSER=firefox uv run pytest tests/e2e -n 4` | In another browser: `firefox` or `webkit`, the engine of Safari |
| `uv run pytest -n0 -k name` | One test, without parallel processes, for debugging |
| `uv run nox` | Every supported Python, the lowest version of sqladmin and the wheel, against the built package |
| `uv run nox -s e2e` | The browser tests in all three browsers |
| `uv run ruff check . && uv run ruff format --check .` | Style |

The browser tests go through every state of the screenshots, light and dark, on a wide window and on a phone, and check
each with axe. A test fails when a page reports an error in the console.

**CI runs Chromium only.** Run Firefox and WebKit before a change of styles, scripts or templates is merged. No more than
four browsers at a time: with more, pages time out.

CI also looks for keys and tokens in the whole history with [gitleaks](https://github.com/gitleaks/gitleaks). To check
before a push, run it outside the container:

```bash
docker run --rm -v "$PWD:/repo:ro" ghcr.io/gitleaks/gitleaks:v8.30.1 git /repo --redact --verbose
```

## Assets

Oat's stylesheet, the icons, the colour scales and `THIRD_PARTY_NOTICES.md` are built from npm packages and committed, so
that users need no Node.js.

```bash
npm --prefix frontend run build
npm --prefix frontend run check   # fails when the committed files are out of date
```

Build after a change of a version in `frontend/package.json`, of `icons.txt` (icons for views) or of `core-icons.json`
(the names of Font Awesome that sqladmin uses). The other stylesheets are written by hand and need no build.

## Translations

`src/sqladmin_oat/translations/` contains only the texts that sqladmin does not have. Add new texts to every `theme.po` by
hand and compile them:

```bash
uv run pybabel compile -d src/sqladmin_oat/translations -D theme -l de
```

A test names every text without a translation, and fails when a compiled file is out of date.

## Architecture

```text
src/sqladmin_oat/
  theme.py          OatTheme, the interface
  installation.py   how sqladmin finds templates and static files
  texts.py          the texts of the theme in the language of the page
  domain/           rules in plain Python: colours, contrast, tokens
  templates/        sqladmin/ has the names of sqladmin, sqladmin_oat/ the shell and its parts
  statics/          see "How it works"
  translations/
```

`domain` does not import sqladmin; a test makes sure of that. [How it works](stylesheets.md) describes the stylesheets
and their order.

## Changes

Specifications are kept in `specs/`. Every change is a small pull request with an entry under `## Unreleased` in
`CHANGELOG.md`. A new option needs a test and a line in these documents.

If a change alters the look, screenshots belong to it as an artifact:

```bash
uv run python scripts/screenshot.py artifacts/after --only list,edit
uv run python scripts/screenshot.py artifacts/core --theme core          # sqladmin's own look, to compare
```

## A new version of sqladmin

1. Raise the limit in `pyproject.toml`, `uv lock --upgrade-package sqladmin && uv sync`, then run all tests. They fail
   when a template has a new block, when there is a new stylesheet or icon, and when the markup has a class name without
   a style.
2. `uv run python scripts/class_coverage.py` lists those class names. Style them in `sqladmin-compat.css`, or add them to
   `KNOWN` in the script when there is nothing to do.
3. Take screenshots before and after, in light and dark, and look at them.
4. Change the version in `README.md` and `docs/`.
