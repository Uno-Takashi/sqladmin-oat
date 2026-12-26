# Public Names

The names in this file only change with a new major version. All designs for sqladmin share them; only `OatTheme`,
`sqladmin_oat` and the available tokens are different.

## Python

```python
from sqladmin_oat import OatTheme, ThemeError, __version__

OatTheme(
    *,
    accent: str | None = None,        # Tailwind colour for buttons and links
    base: str | None = None,          # Tailwind grey for backgrounds, text and borders
    radius: str | None = None,        # CSS length
    tokens: Mapping[str, Mapping[str, object]] | None = None,   # {"light": {...}, "dark": {...}}
    color_scheme: Literal["auto", "light", "dark"] = "auto",
)
OatTheme.install(admin) -> admin      # the same object
```

- One theme can be installed on several admins. Installing on an admin that has a theme raises `ThemeError`.
- `ThemeError` is a `ValueError`.

## Templates

| Name | Meaning |
|---|---|
| `sqladmin/<template>` | The template that is used. A project overrides it with a file of the same name |
| `sqladmin_original/<template>` | The version without the project: that of the theme, or of sqladmin if the theme has none |
| `sqladmin_core/<template>` | sqladmin's version |
| `theme_url(path)` | Address of a file of the theme |
| `theme_text(message)` | A text of the theme in the language of the page |
| `theme_config.color_scheme`, `theme_config.css` | The options as the templates need them |

`sqladmin/layout.html` has all blocks of sqladmin's own version, and `navbar`, `brand`, `navbar_extra`, `logout`,
`sidebar`, `sidebar_menu` and `sidebar_footer`.

## Static files

`<static_files_kwargs["directory"]>/sqladmin_oat/<path>` replaces a file of the theme, for example
`sqladmin_oat/css/theme.css`.

## Browser

| Name | Meaning |
|---|---|
| `<html data-theme>` | Choice: `light`, `dark` or `auto` |
| `<html data-bs-theme>`, class `dark` | What is shown: `light` or `dark` |
| `sqladmin-theme:color-scheme` | Event on `window`; `detail` is the new choice |
| `sqladmin-theme.color-scheme`, `sqladmin-theme.sidebar` | Keys in `localStorage` |
| `lu lu-<name>` | Class names for the included Lucide icons |
| `--tblr-*` | Tokens for own components that fit every design |
