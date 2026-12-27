# Installation

## Requirements

| | |
|---|---|
| sqladmin | 0.34 |
| Python | 3.10, 3.11, 3.12, 3.13, 3.14, 3.15 |

sqladmin is the only dependency. The templates of sqladmin change in minor versions, so the package allows only the
versions that it was tested with.

The styles use CSS nesting, `:has()`, `light-dark()`, relative colours and cascade layers. That means about Chrome 123,
Safari 18, Firefox 128 or newer.

## Set up

Install the theme on the admin, before or after its views are added:

```python
from sqladmin import Admin

from sqladmin_oat import OatTheme

admin = Admin(app, engine)
OatTheme().install(admin)
```

`install` returns the same admin, so one line is enough too:

```python
admin = OatTheme().install(Admin(app, engine))
```

Every option of `Admin` works as before: `base_url`, `title`, `logo_url`, `authentication_backend`,
`authorization_backend`, `i18n_config`, `templates_dir` and `static_files_kwargs`. So does an own subclass of `Admin`.
Without the line, the admin has sqladmin's own look again.

## Several admins

Each admin gets its own theme. Those without one keep sqladmin's look.

```python
OatTheme(accent="teal").install(staff)
OatTheme(accent="rose", color_scheme="dark").install(support)
```

## Own templates

Files in `templates_dir` win over those of the theme. To change a part of a page, extend the original, as sqladmin
[documents](https://smithyhq.github.io/sqladmin/working_with_templates/) it. The original then is the one of the
theme:

```jinja
{# templates/sqladmin/layout.html #}
{% extends "sqladmin_original/layout.html" %}
{% block sidebar_footer %}<p>Version 4.2</p>{% endblock %}
```

`layout.html` has all blocks of sqladmin and these:

| Block | Part of the page |
|---|---|
| `navbar` | The bar at the top, with the blocks `brand`, `navbar_extra`, `topbar` (languages) and `logout` |
| `sidebar` | The menu, with the blocks `sidebar_menu` and `sidebar_footer` |

`sqladmin_core/<template>` is always the version of sqladmin.

These names help in own templates:

| Name | Meaning |
|---|---|
| `theme_url("js/shell.js")` | Address of a file of the theme |
| `theme_text("Dark")` | A text of the theme in the language of the page |
| `theme_config.color_scheme`, `theme_config.css` | The options, `css` as the text of a stylesheet |

A complete copy of a template of sqladmin works for the pages, such as `list.html`. A copy of `layout.html` or
`login.html` brings back sqladmin's frame, for which the theme has no styles.

## Own styles

An own stylesheet is in no cascade layer, so it wins over the theme without `!important`. Link it in the block `head_tail`:

```jinja
{# templates/sqladmin/base.html #}
{% extends "sqladmin_original/base.html" %}
{% block head_tail %}<link rel="stylesheet" href="/static/admin.css">{% endblock %}
```

Use the [tokens](options.md#tokens) for its colours, and it follows the colour scheme. The names of Tabler, `--tblr-*`,
work too, such as `var(--tblr-primary)` or `var(--tblr-border-color)`. They are the same in the other designs.

The class names of Tabler and Bootstrap that sqladmin itself uses have a style, such as `card`, `btn`, `badge`, `row` and
`d-flex`. Others do not: the stylesheet of Tabler is not loaded.

A file of the theme is replaced by one with the same path in the folder of `static_files_kwargs`:

```python
admin = Admin(app, engine, static_files_kwargs={"directory": "statics"})  # statics/sqladmin_oat/css/theme.css
```

## Own scripts

| Name | Meaning |
|---|---|
| `<html data-theme>` | What the user has chosen: `light`, `dark` or `auto` |
| `<html data-bs-theme>`, class `dark` | What is shown: `light` or `dark` |
| `sqladmin-theme:color-scheme` | An event on `window` with the new choice in `detail`. A script can send it too |
| `sqladmin-theme.color-scheme`, `sqladmin-theme.sidebar` | What the browser remembers, in `localStorage` |

A chart that follows the colour scheme:

```js
new MutationObserver(draw).observe(document.documentElement, { attributeFilter: ['data-bs-theme'] });
```
