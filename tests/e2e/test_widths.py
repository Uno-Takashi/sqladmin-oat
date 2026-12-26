"""Every control of a list and of a form is inside of its card, in windows of any width."""

import pytest

OUTSIDE = """() => {
    const outside = [];
    for (const control of document.querySelectorAll('main :is(a, button, input, select, textarea)')) {
        const card = control.closest('.card');
        // A wide table scrolls. A widget keeps the real field as a single point.
        if (!card || !control.checkVisibility() || control.closest('.table-responsive, .modal, .dropdown-menu')) {
            continue;
        }
        const [inner, outer] = [control.getBoundingClientRect(), card.getBoundingClientRect()];
        if (inner.width > 1 && (inner.right > outer.right + 1 || inner.left < outer.left - 1)) {
            outside.push([control.outerHTML.slice(0, 80), Math.round(inner.right - outer.right)]);
        }
    }
    return outside;
}"""


@pytest.mark.parametrize("path", ["book/list", "book/edit/2", "group/edit/1"])
def test_nothing_is_outside_of_its_card(goto, path):
    page = goto(path)
    for width in (320, 390, 600, 769, 800, 900, 993, 1024, 1100, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate(OUTSIDE) == [], width
        assert page.evaluate("document.documentElement.scrollWidth") <= width


def test_every_permission_can_be_seen(goto):
    page = goto("group/edit/1")
    table = page.locator(".permission-matrix")
    assert table.locator("input").count() > 10
    assert table.locator("..").evaluate("(frame) => frame.scrollWidth - frame.clientWidth") <= 1
