"""The texts that the theme adds, in the languages of sqladmin."""

import re
from pathlib import Path

import pytest
from babel.messages.pofile import read_po
from sqladmin.i18n import SUPPORTED_LOCALES

import sqladmin_oat
from sqladmin_oat.texts import _catalogue

THEME = Path(sqladmin_oat.__file__).parent
LANGUAGES = sorted(set(SUPPORTED_LOCALES) - {"en"})


def texts() -> set[str]:
    source = "".join(file.read_text(encoding="utf-8") for file in (THEME / "templates").rglob("*.html"))
    literal = set(re.findall(r"theme_text\(['\"]([^'\"]+)['\"]\)", source))
    return literal | {"Light", "Dark", "System"}


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_text_is_translated(language):
    with (THEME / f"translations/{language}/LC_MESSAGES/theme.po").open("rb") as file:
        messages = {message.id: message.string for message in read_po(file) if message.id}
    assert messages.keys() == texts()
    # The compiled file is the one that is read.
    assert {text: _catalogue(language).gettext(text) for text in messages} == messages


def test_an_unknown_language_has_the_english_text():
    assert _catalogue("xx").gettext("Dark") == "Dark"
