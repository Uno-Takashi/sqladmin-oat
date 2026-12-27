"""Pages and templates of a project, as `docs/installation.md` shows them."""

import pytest
from playwright.sync_api import expect

TITLE = "Administration of the library of the old town"
LAYOUT = """{% extends "sqladmin_original/layout.html" %}
{% block sidebar_footer %}<p>Version 4.2</p>{% endblock %}"""
TABLE = """<div class="card" style="inline-size: 12rem"><table class="table card-table">
    <tr><td>Books</td><td>60</td></tr>
</table></div>"""


@pytest.fixture
def own(open_admin, tmp_path):
    """`own("book/list")` opens a page of an admin with a long title and a template of its own."""
    (tmp_path / "sqladmin").mkdir()
    (tmp_path / "sqladmin/layout.html").write_text(LAYOUT)
    return open_admin(title=TITLE, templates_dir=str(tmp_path))


def test_the_text_below_the_menu_belongs_to_the_menu(own):
    page = own("book/list")
    text = page.locator("#sidebar").get_by_text("Version 4.2")
    size = "(element) => getComputedStyle(element).fontSize"
    assert text.evaluate(size) == page.locator("#sidebar li a").first.evaluate(size)
    box = text.bounding_box()
    assert box["x"] >= 8
    assert page.viewport_size["height"] - box["y"] - box["height"] >= 8


def test_a_menu_without_a_text_below_it_has_no_empty_space(goto):
    expect(goto().locator("#sidebar footer")).to_be_hidden()


def test_a_title_that_is_too_long_ends_with_dots(own):
    page = own("book/list")
    page.set_viewport_size({"width": 390, "height": 800})
    title = page.get_by_text(TITLE)
    assert title.evaluate("(title) => title.scrollWidth > title.clientWidth")
    # The dots do not work in a flex container.
    style = title.evaluate("(title) => [getComputedStyle(title).display, getComputedStyle(title).textOverflow]")
    assert style == ["block", "ellipsis"]
    assert page.get_by_role("button", name="Toggle navigation").bounding_box()["width"] >= 24


def test_a_table_is_inside_of_a_narrow_card(goto):
    page = goto("report")
    page.locator("main").evaluate("(main, table) => { main.innerHTML = table; }", TABLE)
    table, card = page.locator("main .table").bounding_box(), page.locator("main .card").bounding_box()
    assert table["width"] <= card["width"]
