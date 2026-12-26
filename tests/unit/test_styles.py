"""The contract of the stylesheets that are written for any theme: they know Tabler's tokens and nothing of Oat."""

import re
from pathlib import Path

import pytest
from class_coverage import uncovered

import sqladmin_oat

CSS = Path(sqladmin_oat.__file__).parent / "statics/sqladmin_oat/css"
SHARED = ["tabler-compat.css", "widgets-compat.css", "sqladmin-compat.css", "sqladmin-widgets.css"]


def read(name: str) -> str:
    return re.sub(r"/\*.*?\*/", "", (CSS / name).read_text(encoding="utf-8"), flags=re.S)


@pytest.mark.parametrize("name", SHARED)
def test_only_tokens_of_tabler_are_read(name):
    used = set(re.findall(r"var\(\s*(--[\w-]+)", read(name)))
    assert used
    assert not {token for token in used if not token.startswith(("--tblr-", "--_"))}


def test_every_token_is_defined():
    """One with a value for the other case may be missing."""
    used = {token for name in SHARED for token in re.findall(r"var\(\s*(--tblr-[\w-]+)\s*\)", read(name))}
    assert used - set(re.findall(r"(--tblr-[\w-]+)\s*:", read("tokens.css"))) == set()


@pytest.mark.parametrize("name", SHARED)
def test_no_colour_is_written_down(name):
    """Every colour comes from a token, so dark mode and the options reach everything. Only shade is black."""
    names = "black|white|gr[ae]y|silver|red|green|blue|navy|teal|yellow|orange|brown|purple|pink|gold|crimson"
    functions = r"(?:rgb|hsl|hwb|lab|lch|oklab|oklch)a?\((?!0 0 0 /|from var)[^)]*\)"
    value = rf"[:\s,(](#[0-9a-f]{{3,8}}|(?:{names})|{functions})(?=[\s,);])(?=[^{{}}]*[;}}])"
    assert re.findall(value, read(name), re.IGNORECASE) == []


def test_the_order_of_the_layers():
    """The first time that a page names a layer decides about its place."""
    page = (CSS.parents[2] / "templates/sqladmin/base.html").read_text(encoding="utf-8")
    files = re.findall(r"theme_url\('css/([^']+\.css)'\)", page)
    css = "".join(read(name) for name in files)
    names = [name.strip() for group in re.findall(r"@layer ([\w,. -]+)[{;]", css) for name in group.split(",")]
    order = ["theme", "base", "components", "animations", "utilities", "compat", "compat-utilities", "admin"]
    assert [name for name in dict.fromkeys(names) if name in order] == order


def test_a_class_name_is_in_one_of_the_two_files():
    """Otherwise the order of the files decides."""

    def names(name: str) -> set[str]:
        return set(re.findall(r"^\s{2}\.([\w-]+) \{", read(name), re.M))

    assert names("tabler-compat.css") & names("sqladmin-compat.css") == set()


def test_every_class_name_of_sqladmin_has_a_style():
    assert uncovered() == []
