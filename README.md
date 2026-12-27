# sqladmin-oat

[![CI](https://github.com/Uno-Takashi/sqladmin-oat/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Uno-Takashi/sqladmin-oat/actions/workflows/ci.yml?query=branch%3Amain)
[![PyPI](https://img.shields.io/pypi/v/sqladmin-oat)](https://pypi.org/project/sqladmin-oat/)
[![Coverage](https://img.shields.io/endpoint?url=https://uno-takashi.github.io/sqladmin-oat/coverage/badge.json)](https://uno-takashi.github.io/sqladmin-oat/coverage/)

A theme for [sqladmin](https://github.com/smithyhq/sqladmin), the admin for SQLAlchemy models in FastAPI and Starlette
applications, built on [Oat UI](https://oat.ink/), a very small library that styles plain HTML.

![A list with filters and a menu](docs/images/list.png)

**[Look at the preview](https://uno-takashi.github.io/sqladmin-oat/)**: the example as static pages, in all languages of
sqladmin.

- **One line.** `OatTheme().install(admin)`. Views, forms, actions, login and permissions stay as they are.
- **sqladmin only.** No other Python dependency, and no Node.js in your project: the stylesheets are in the package.
- **Light and dark.** The page follows the system, and each user can choose. It has its colours before it is drawn.
- **Your files still win.** Templates and static files of your project replace those of the theme.
- **Every field and editor.** Also Select2, flatpickr, CKEditor 5, TinyMCE, Quill, Summernote and the JSON editor.
- **Works in Chrome, Firefox and Safari.** The browser tests run in the engines of all three.

## Installation

```bash
pip install sqladmin-oat
```

Install the theme on the admin:

```python
from fastapi import FastAPI
from sqladmin import Admin, ModelView

from sqladmin_oat import OatTheme

app = FastAPI()
admin = OatTheme().install(Admin(app, engine, title="Bookshop"))


class BookAdmin(ModelView, model=Book):
    icon = "lu lu-book"
    column_list = [Book.id, Book.title]


admin.add_view(BookAdmin)
```

That is all. The colours are options:

```python
theme = OatTheme(accent="teal", base="slate", radius="0.5rem")
```

![A form in dark mode](docs/images/form-dark.png)

## Documentation

- [Installation](docs/installation.md): requirements, several admins, own templates and styles
- [Options](docs/options.md): colours, corners, colour scheme, icons
- [How it works](docs/stylesheets.md): the stylesheets, and how another theme can use them
- [Limits](docs/limits.md): what looks different or is not included
- [Development](docs/development.md): the Dev Container, tests, architecture, releases
- [Changelog](CHANGELOG.md)

## Licence

MIT. Oat, Lucide and the colour scales of Tailwind CSS are included; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). This project is not connected with Oat or sqladmin.
