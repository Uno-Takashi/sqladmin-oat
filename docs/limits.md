# Limits

## What still looks different from Oat

| | Why |
|---|---|
| The names of a relation with several values are in brackets, without a comma | The markup of sqladmin |
| Icons of Font Awesome, which a view can still use, are a little heavier than those of Lucide | Two sets of icons |
| The bar of the JSON editor is dark in light mode | Its icons are white pictures |
| Links in TinyMCE have the colour of the browser | The text of the editor is a page of its own |
| The marked lines in a field with several choices have the colour of the browser | Firefox does not let a page change it |

## What is not included

| Not included | Instead |
|---|---|
| Class names of Tabler and Bootstrap that sqladmin does not use itself | Plain HTML has Oat's style. For more, add an own stylesheet |
| A colour for every name of Tabler on a `badge` | `bg-primary`, `bg-success`, `bg-danger`, `bg-blue`, `text-bg-primary`, `text-bg-success`, `text-bg-warning` and `text-bg-danger` have one. The others, such as `bg-green`, are shown as a grey badge |
| Languages that are written from right to left | sqladmin has none and never sets `dir`. Not tested |
| A strict Content Security Policy | sqladmin itself has scripts and styles in its pages |

## What comes from sqladmin

These are the same with its own look:

- **Several admins in one application.** The links inside the pages of the second admin lead to the first one
  ([smithyhq/sqladmin#738](https://github.com/smithyhq/sqladmin/issues/738)). Each admin has its own theme, and the files
  of the theme come from the right one.
- The page says `lang="en"` in every language. The theme corrects this with a script.
- Some texts have no translation, such as those of the filters with an operation.
- The editors are loaded from a CDN, and TinyMCE wants a key.
- The fields for a date with a time show a single digit for the seconds.
- axe finds faults in the markup of lists, forms and widgets, such as buttons and fields without a name. The tests make
  sure that the theme adds none. What sqladmin's own look adds to them, such as weak contrasts, is gone.

Browsers older than those in [Installation](installation.md#requirements) are not supported.
