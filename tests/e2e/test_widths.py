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


# Pairs of buttons of which one covers the other
OVERLAPS = """() => {
    const buttons = document.querySelectorAll('main form > .row:last-child .btn');
    const boxes = [...buttons].map((button) => button.getBoundingClientRect());
    const cover = (a, b) => (
        a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1
    );
    return boxes.filter((a, i) => boxes.slice(i + 1).some((b) => cover(a, b))).length;
}"""


@pytest.mark.parametrize("path", ["book/list", "book/edit/2", "group/edit/1"])
def test_nothing_is_outside_of_its_card(goto, path):
    page = goto(path)
    for width in (320, 390, 600, 769, 800, 900, 993, 1024, 1100, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate(OUTSIDE) == [], width
        assert page.evaluate("document.documentElement.scrollWidth") <= width


@pytest.mark.parametrize("language", ["de", "fr", "ru"])
def test_the_buttons_of_a_form_have_room_for_every_language(goto, language):
    page = goto(f"book/edit/2?lang={language}")
    for width in (320, 360, 390, 768, 800, 1280):
        page.set_viewport_size({"width": width, "height": 800})
        assert page.evaluate(OUTSIDE) == [], width
        assert page.evaluate(OVERLAPS) == 0, width


def test_every_permission_can_be_seen(goto):
    page = goto("group/edit/1")
    table = page.locator(".permission-matrix")
    assert table.locator("input").count() > 10
    assert table.locator("..").evaluate("(frame) => frame.scrollWidth - frame.clientWidth") <= 1
