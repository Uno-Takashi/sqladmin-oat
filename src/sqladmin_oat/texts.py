"""The few texts of the theme that sqladmin does not have, in the languages of sqladmin."""

from __future__ import annotations

import gettext
from functools import cache
from pathlib import Path

from sqladmin.i18n import get_locale

FOLDER = Path(__file__).parent / "translations"


def theme_text(message: str) -> str:
    """`message` in the language of the request."""
    return _catalogue(get_locale()).gettext(message)


@cache
def _catalogue(locale: str) -> gettext.NullTranslations:
    return gettext.translation("theme", FOLDER, [locale], fallback=True)
