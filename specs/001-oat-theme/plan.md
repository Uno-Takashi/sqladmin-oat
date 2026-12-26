# Implementation Plan: Oat theme for sqladmin

**Branch**: `001-oat-theme` | **Date**: 2026-12-26 | **Spec**: [spec.md](./spec.md)

## Summary

A Python package with templates and static files that are put between those of the project and those of sqladmin. The
frame of the pages, the login and the error page are written for Oat. All other pages are sqladmin's own: Tabler's
script stays, Tabler's stylesheet is left out, and compatibility styles give its class names the look of Oat.

## Technical Context

**Language/Version**: Python 3.10 to 3.14; JavaScript and CSS without a build step for our own files

**Dependencies**: sqladmin 0.34. Vendored: @knadh/oat 1.1.1, Lucide 1.96. Development: uv, nox, ruff, Playwright, axe

**Testing**: pytest with requests against the example; Playwright in Chromium, Firefox and WebKit

**Constraints**: private repository with few CI minutes, so CI runs Chromium only

## Decision: how a theme is switched on

```python
admin = OatTheme(accent="teal").install(Admin(app, engine))
```

`install` works on the finished `Admin` and returns it. It does three things:

1. It puts the loaders of the theme into the Jinja environment, after the folder of the project and before sqladmin.
2. It adds the folder of the theme to the static files, in the same place.
3. It gives the templates three names: `theme_config`, `theme_text`, `theme_url`.

| Way | Why (not) |
|---|---|
| **A function on an existing `Admin`** | Chosen. Works with every subclass, also of other packages, with all backends and options, and per admin. It needs `admin.templates.env`, which sqladmin documents, and the route `statics`, which its templates use |
| A subclass or mixin with `init_templating_engine()` | The project changes its class, and two packages with subclasses do not fit together. sqladmin calls the method in `__init__`, so options have to be there before `super().__init__()` |
| A helper that returns `templates_dir` and `static_files_kwargs` | Both arguments hold one folder, so the project cannot have its own any more. Templates get no options |

**Order of templates**: project → `sqladmin_original/` (theme, then sqladmin) and `sqladmin_core/` → theme → sqladmin.
sqladmin documents `{% extends "sqladmin_original/layout.html" %}` for small changes to a page. For a project with a
theme the original is the theme. The theme itself extends `sqladmin_core/`.

**Order of static files**: project (`static_files_kwargs["directory"]`) → theme → sqladmin. The files of the theme are
under `sqladmin_oat/`, so they never replace one of sqladmin, and a project replaces one with the same path. Their
address has the version of the package, so a new release is loaded at once.

**Several admins**: `url_for("admin:statics")` leads to the first admin of an application, also on pages of the second
one. `theme_url` therefore uses the address where its own admin is mounted. The other links on the page are
sqladmin's.

**Fixed version**: `sqladmin>=0.34,<0.35`, because templates change in minor versions.

## Decision: styles

| File | Layer | Content | Shared |
|---|---|---|---|
| `vendor/oat.min.css` | Oat's own | Oat | no |
| `tokens.css` | `theme` | Oat's missing tokens, `--tblr-*` names | names only |
| `tabler-compat.css` | `compat` | Class names of Tabler and Bootstrap | yes, also with starlette-admin |
| `sqladmin-compat.css` | `compat` | Class names that only sqladmin uses | yes, sqladmin themes |
| `theme.css` | `admin` | Shell, login, Oat's look for single components | no |
| `widgets-compat.css` | none | Select2, flatpickr, TinyMCE, JSONEditor | yes, also with starlette-admin |
| `sqladmin-widgets.css` | none | `main.css` of sqladmin, CKEditor 5, Quill, Summernote | yes, sqladmin themes |

Stylesheets of widgets are in no layer, so corrections to them are in no layer either. Editors bring their stylesheets
with the form, so the two widget files are linked once more after them.

## Constitution Check

| Principle | How it is met |
|---|---|
| I. sqladmin stays | Tests for overrides of templates and static files, with and without `sqladmin_original/` |
| II. Extend | A test finds blocks of sqladmin that the theme lost |
| III. One place | `installation.py` |
| IV. Oat first | A test reads the tokens of the compatibility styles |
| V. Accessible | `scripts/screenshot.py --axe`, also with `--theme core`; browser tests |
| VI. Documented | `contracts/public-api.md`, `docs/` |

## Project Structure

```text
src/sqladmin_oat/
├── theme.py            # OatTheme
├── installation.py     # the internals of sqladmin
├── texts.py            # translations of the theme's own texts
├── domain/             # colours and options; plain Python
├── templates/sqladmin/        # same names as in sqladmin
├── templates/sqladmin_oat/    # own parts
├── statics/sqladmin_oat/      # css/, js/
└── translations/
example/                # every page, field and widget
scripts/                # screenshots with axe, class names without style, release, package check
frontend/               # build of the vendored files
tests/
```
