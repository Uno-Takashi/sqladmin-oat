# How it works

The pages of sqladmin are written for [Tabler](https://tabler.io/), which builds on Bootstrap. This theme does not copy
them:

- **The shell, the login and the error page** are templates of the theme, in plain HTML that Oat styles.
- **All other pages** are those of sqladmin. Their markup keeps Tabler's class names.
- **Tabler's script stays.** Menus, dialogs and tooltips work as before. Its stylesheet is left out.

## How the files get into the admin

sqladmin has no interface for themes. `OatTheme.install` changes three things of an `Admin`:

1. The Jinja environment looks for a template in the project, then in the theme, then in sqladmin.
2. The static files are searched in the same order.
3. The templates get `theme_config`, `theme_url` and `theme_text`.

`installation.py` is the only module that knows how sqladmin keeps these.

## The stylesheets

| File | What it is | Layer |
|---|---|---|
| `vendor/oat.min.css` | Oat, unchanged | `theme`, `base`, `components`, `animations`, `utilities` |
| `tokens.css` | Oat's tokens under the names of Tabler | `theme`, `base` |
| `tabler-compat.css` | Class names of Tabler and Bootstrap | `compat`, `compat-utilities` |
| `sqladmin-compat.css` | More of them, which only sqladmin uses | `compat`, `compat-utilities` |
| `theme.css` | The shell, the login page and Oat's look for single parts | `admin` |
| `icons.css` | The icons | `base`, their pictures none |
| `widgets-compat.css` | Select2, flatpickr, TinyMCE, the JSON editor | none |
| `sqladmin-widgets.css` | sqladmin's `main.css`, CKEditor 5, TinyMCE 6, Quill, Summernote | none |

From weak to strong the layers are Oat's, `compat`, `compat-utilities`, `admin`. The stylesheets of the widgets are in no
layer, so the rules for them are in none either and come last.

## For another theme

The four files for class names and widgets know nothing of Oat. They read only variables that start with `--tblr-`, and
`tokens.css` is the only file that gives these a value:

```css
:root {
  --tblr-body-color: var(--foreground);
  --tblr-bg-surface: var(--card);
  --tblr-primary: var(--primary);
}
```

A theme on another library takes the four files as they are and writes its own map. Tests keep this up: no other variable
may be read, every one that is read needs a value, and no colour is written down in these files.

All four are the same in [sqladmin-basecoat](https://github.com/Uno-Takashi/sqladmin-basecoat) and
[sqladmin-beercss](https://github.com/Uno-Takashi/sqladmin-beercss). `tabler-compat.css` and `widgets-compat.css` are also the same in
[starlette-admin-oat](https://github.com/Uno-Takashi/starlette-admin-oat),
[starlette-admin-basecoat](https://github.com/Uno-Takashi/starlette-admin-basecoat) and
[starlette-admin-beercss](https://github.com/Uno-Takashi/starlette-admin-beercss). Whoever changes a file changes it in every
repository.
