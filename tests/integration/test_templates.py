"""The templates of the theme against those of sqladmin."""

import re
from pathlib import Path

import pytest
import sqladmin

import sqladmin_oat

CORE = Path(sqladmin.__file__).parent / "templates/sqladmin"
THEME = Path(sqladmin_oat.__file__).parent / "templates"
OWN = ["layout", "login", "error"]


def blocks(env, name: str) -> set[str]:
    """Of a template and all that it extends."""
    template = env.get_template(name)
    return set(template.new_context().blocks) | {
        block
        for parent in re.findall(r'{% extends "(.+?)" %}', env.loader.get_source(env, name)[0])
        for block in blocks(env, parent)
    }


@pytest.fixture
def env(make_admin):
    return sqladmin_oat.OatTheme().install(make_admin()).templates.env


@pytest.mark.parametrize("name", sorted(file.stem for file in CORE.glob("*.html")))
def test_no_block_of_sqladmin_is_lost(env, name):
    assert blocks(env, f"sqladmin_core/{name}.html") <= blocks(env, f"sqladmin/{name}.html")


def test_the_theme_only_replaces_the_frame_of_a_page():
    replaced = [file.stem for file in (THEME / "sqladmin").glob("*.html") if "sqladmin_core/" not in file.read_text()]
    assert sorted(replaced) == sorted(OWN)


def test_the_order_of_the_stylesheets(client):
    """The files of the widgets and icons are in no layer, so the last one decides."""
    page = client.get("/admin/book/list").text
    names = re.findall(r'<link rel="stylesheet" href="[^"]*/([\w.-]+?)(?:\.min)?\.css', page)
    for first, last in [
        ("tabler-icons", "icons"),
        ("fontawesome-all", "icons"),
        ("select2", "widgets-compat"),
        ("flatpickr", "widgets-compat"),
        ("main", "sqladmin-widgets"),
    ]:
        assert names.index(first) < names.index(last)


def test_the_stylesheets_of_sqladmin_are_known():
    """The theme writes this list itself. A new stylesheet has to be looked at."""
    base = (CORE / "base.html").read_text(encoding="utf-8")
    core = set(re.findall(r"path='(css/[^']+)'", base)) - {"css/tabler.min.css"}
    assert core
    assert core == set(re.findall(r"path='(css/[^']+)'", (THEME / "sqladmin/base.html").read_text(encoding="utf-8")))
