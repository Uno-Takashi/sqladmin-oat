# sqladmin-oat Constitution

## Core Principles

### I. sqladmin Stays sqladmin

The theme changes how sqladmin looks, not what it does. Block names, element ids, URLs, permissions and form handling
stay intact, and sqladmin's own scripts keep working. A project MUST be able to override every template and every
static file as it can without the theme, and removing one line MUST bring back the original look.

### II. Extend, Do Not Copy

A page of sqladmin is extended, never copied. Own templates are only written for the frame of a page, the login and
the error page. Markup that sqladmin generates is reached with CSS.

### III. One Place Knows the Internals

sqladmin has no theme interface. How it finds templates and static files is known to `installation.py` only. The
supported versions of sqladmin have an upper limit, and tests go through real requests.

### IV. Oat First

Visual components use the plain HTML that Oat styles, and its tokens. Compatibility styles read only `--tblr-*` tokens,
so other designs can use them. Colours come from tokens, so options and dark mode reach everything.

### V. Accessible

The theme adds no accessibility problem that sqladmin's own look does not have. An automated check compares them.

### VI. Few Options, All Documented

Every public name is in `contracts/public-api.md` and in the documentation. Limits are in `docs/limits.md`.

## Technology Constraints

- Runtime dependency: sqladmin only. Node.js is a development tool; built files ship inside the wheel.
- Third-party assets are vendored at pinned versions, with their licences in `THIRD_PARTY_NOTICES.md`.

## Development Workflow

- Work happens in the Dev Container. Specifications live in `specs/` (Spec Kit).
- One pull request has one topic, with screenshots when the look changes. It is merged when its checks have passed.
- Gates: `ruff check`, `ruff format --check`, the tests, the asset build check, and the browser tests in Chromium.
  Firefox and WebKit run before a change of styles or scripts is merged.

## Governance

This constitution takes precedence over other conventions in the repository. Amendments are made in this file with a
version bump (major: a principle is removed or redefined; minor: one is added; patch: wording).

**Version**: 1.0.0 | **Ratified**: 2026-12-26 | **Last Amended**: 2026-12-26
