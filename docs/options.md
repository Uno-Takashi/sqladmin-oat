# Options

```python
from sqladmin_oat import OatTheme

theme = OatTheme(
    accent="teal",
    base="slate",
    radius="0.5rem",
    tokens={"light": {"primary": "#0f766e"}},
    color_scheme="auto",
)
```

| Option | Meaning |
|---|---|
| `accent` | The colour of buttons, links and marks: a name from the list below |
| `base` | The colour of backgrounds, text and borders: a name from the list, usually a grey |
| `radius` | The corners, as a CSS length: `"0"`, `"6px"`, `"0.5rem"` |
| `tokens` | Single tokens for `"light"` and `"dark"`. They win over `accent` and `base` |
| `color_scheme` | `"auto"`: each user chooses between light, dark and the system. `"light"` or `"dark"`: fixed, without the menu |

Without options the theme has Oat's own colours. A value that is not known, or not safe in a stylesheet, raises a
`ThemeError` when the application starts.

## Colours

The names are those of Tailwind CSS: `red`, `orange`, `amber`, `yellow`, `lime`, `green`, `emerald`, `teal`, `cyan`,
`sky`, `blue`, `indigo`, `violet`, `purple`, `fuchsia`, `pink`, `rose`, and the greys `slate`, `gray`, `zinc`,
`neutral`, `stone`, `mauve`, `olive`, `mist` and `taupe`.

An accent uses step 600 of its scale in light mode and step 500 in dark mode. The text on it becomes light or dark,
whichever has a contrast of at least 4.5:1. Links, and buttons under the pointer, take another step where the accent alone
cannot be read well enough.

With a colour as the base, texts and links can be read as well. The red of an error or the green of a success may not stand
out enough there, so a grey is the better choice.

## Tokens

The tokens are the CSS variables of Oat, without the two dashes: `background`, `foreground`, `card`, `card-foreground`,
`primary`, `primary-foreground`, `secondary`, `secondary-foreground`, `muted`, `muted-foreground`, `faint`,
`faint-foreground`, `accent`, `border`, `input`, `ring`, `danger`, `success`, `warning` and `info`. The theme adds
`link` and `primary-hover`, the colour of a filled button under the pointer.

A value is a CSS colour: a name such as `teal`, a hex colour, `rgb()`, `hsl()`, `hwb()`, `lab()`, `lch()`, `oklab()`, `oklch()`
or `color()` with plain numbers, or another variable such as `var(--primary)`. Everything else is a `ThemeError`, such as
`color-mix()`, `light-dark()`, `calc()` and the colours of the system.

In an own stylesheet the tokens are `var(--primary)` and so on. The theme does not check whether text can be read on a
colour that is set this way, and a name that is not in this list raises no error.

## Icons

The theme draws sqladmin's own icons with [Lucide](https://lucide.dev/icons/). For your views, about 100 of them have a
class:

```python
class BookAdmin(ModelView, model=Book):
    icon = "lu lu-book"
```

The names are in [icons.txt](../frontend/icons.txt). Font Awesome and Tabler Icons, which sqladmin brings along, still
work: `icon = "fa-solid fa-book"`.
