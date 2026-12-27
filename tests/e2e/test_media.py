"""Paper, forced colours (the contrast themes of Windows) and less motion."""

import base64
import re

import pytest
from playwright.sync_api import Page, expect
from states import STATES

A4 = {"width": 794, "height": 1123}
# How many colours a picture has
COLOURS = """async (picture) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${picture}`)).blob());
    const canvas = new OffscreenCanvas(image.width, image.height).getContext('2d');
    canvas.drawImage(image, 0, 0);
    return new Set(new Uint32Array(canvas.getImageData(0, 0, image.width, image.height).data.buffer)).size;
}"""
# The contrast between the lightest and the darkest place of a picture
CONTRAST = """async (picture) => {
    const image = await createImageBitmap(await (await fetch(`data:image/png;base64,${picture}`)).blob());
    const canvas = new OffscreenCanvas(image.width, image.height).getContext('2d');
    canvas.drawImage(image, 0, 0);
    const { data } = canvas.getImageData(0, 0, image.width, image.height);
    const light = (value) => (value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4);
    const seen = [];
    for (let i = 0; i < data.length; i += 4) {
        const [red, green, blue] = [...data.slice(i, i + 3)].map((value) => light(value / 255));
        seen.push(0.2126 * red + 0.7152 * green + 0.0722 * blue);
    }
    return (Math.max(...seen) + 0.05) / (Math.min(...seen) + 0.05);
}"""


def only(page: Page, *browsers: str) -> None:
    if (name := page.context.browser.browser_type.name) not in browsers:
        pytest.skip(f"not in {name}")


def test_the_menu_and_the_top_bar_are_not_on_paper(goto):
    page = goto("book/list")
    parts = [page.locator("#sidebar"), page.get_by_role("button", name="Toggle navigation")]
    for part in parts:
        expect(part).to_be_visible()
    page.emulate_media(media="print")
    for part in parts:
        expect(part).to_be_hidden()


def test_the_page_is_as_wide_as_the_paper(goto):
    page = goto("book/list")
    page.set_viewport_size(A4)
    page.emulate_media(media="print")
    box = page.locator("main").bounding_box()
    assert (box["x"], box["width"]) == (0, A4["width"])


def test_a_dark_page_is_light_on_paper(goto):
    page = goto("book/list")
    colours = "[document.body, document.querySelector('td a')].map((element) => getComputedStyle(element).color)"
    page.emulate_media(color_scheme="light", reduced_motion="no-preference")
    page.reload()
    light = page.evaluate(colours)
    page.evaluate("dispatchEvent(new CustomEvent('sqladmin-theme:color-scheme', { detail: 'dark' }))")
    page.reload()
    page.emulate_media(media="print")
    page.evaluate("dispatchEvent(new Event('beforeprint'))")
    assert page.evaluate(colours) == light
    page.evaluate("dispatchEvent(new Event('afterprint'))")
    assert page.locator("html").get_attribute("data-bs-theme") == "dark"


def test_the_browser_says_when_it_prints(goto):
    page = goto("book/list")
    only(page, "chromium")
    page.emulate_media(color_scheme="dark")
    page.evaluate("""addEventListener('beforeprint', () => {
        window.printed = document.documentElement.dataset.bsTheme;
    })""")
    page.pdf()
    assert page.evaluate("window.printed") == "light"
    assert page.locator("html").get_attribute("data-bs-theme") == "dark"


def hide(page: Page, selector: str) -> None:
    page.add_style_tag(content=f"{selector} {{ visibility: hidden !important; }}")


def test_icons_are_on_paper(goto):
    page = goto("book/list")
    only(page, "chromium")

    def pdf() -> bytes:
        return re.sub(rb"Date \(.*?\)", b"", page.pdf())

    assert pdf() == pdf()
    before = pdf()
    page.add_style_tag(content="td i { color: red !important; }")
    assert pdf() != before


@pytest.fixture
def forced(goto):
    """`forced("book/list")` opens a page with forced colours."""

    def forced(path: str):
        page = goto(path)
        only(page, "chromium", "firefox")
        page.emulate_media(forced_colors="active")
        return page

    return forced


@pytest.mark.parametrize(
    ("place", "icon"),
    [
        ("[data-sidebar-toggle]", " i"),
        ("#sidebar summary", "::after"),
        ("td:has(> i)", " i"),
        ("td a", " i"),
        (".dropdown-toggle", "::after"),
        (".modal.show .btn-close", "::before"),
    ],
)
def test_icons_can_be_seen_in_forced_colours(forced, place, icon):
    page = forced("book/list")
    if ".modal" in place:
        page.click("#action-import")
        page.wait_for_selector("#modal-import.show")
        page.wait_for_timeout(400)
    seen = page.locator(place).first.screenshot()
    hide(page, f"{place}{icon}")
    assert page.locator(place).first.screenshot() != seen


@pytest.mark.parametrize(("path", "field"), [("book/create", "#status"), ("book/list", ".form-select")])
def test_the_arrow_of_a_select_field_can_be_seen_in_forced_colours(forced, path, field):
    page = forced(path)
    field = page.locator(field).first
    field.scroll_into_view_if_needed()
    x, y, width, height = field.bounding_box().values()
    # Without the edge of the field
    end = {"x": x + width - 32, "y": y + 4, "width": 28, "height": height - 8}
    picture = base64.b64encode(page.screenshot(clip=end)).decode()
    # 1 is no arrow at all.
    assert page.evaluate(CONTRAST, picture) > 1.5


def test_the_icons_of_the_json_editor_can_be_seen_in_forced_colours(forced, cdn):
    page = forced("note/edit/1")
    icon = page.locator(".jsoneditor-expand-all").first
    icon.scroll_into_view_if_needed()
    x, y, width, height = icon.bounding_box().values()
    # Without the edge of the button
    inside = {"x": x + 4, "y": y + 4, "width": width - 8, "height": height - 8}
    picture = base64.b64encode(page.screenshot(clip=inside)).decode()
    assert page.evaluate(CONTRAST, picture) > 3


@pytest.mark.parametrize("kind", ["type=checkbox", "type=radio", "type=checkbox role=switch"])
def test_a_box_of_an_own_page_shows_its_state_in_forced_colours(forced, kind):
    page = forced("report")
    page.locator("main").evaluate("(main, box) => main.insertAdjacentHTML('beforeend', box)", f"<input {kind} id=own>")
    box = page.locator("#own")
    off = box.screenshot()
    box.evaluate("(box) => { box.checked = true; }")
    assert box.screenshot() != off


def test_a_switch_shows_its_state_in_forced_colours(forced):
    page = forced("book/create")
    switch = page.locator(".form-switch > input").first
    states = {}
    for state in (True, False):
        switch.set_checked(state)
        page.mouse.move(0, 0)
        page.evaluate("document.activeElement.blur()")
        states[state] = switch.screenshot()
    assert states[True] != states[False]


@pytest.mark.parametrize(
    ("path", "field"),
    [
        ("book/create", "#title"),
        ("book/create", "#author + .select2 .select2-selection"),
        ("book/list", "#search-input"),
    ],
)
def test_the_focus_of_a_field_can_be_seen_in_forced_colours(forced, path, field):
    page = forced(path)
    page.add_style_tag(content="* { caret-color: transparent !important; }")
    page.locator(field).scroll_into_view_if_needed()
    seen = page.screenshot()
    page.locator(field).focus()
    assert page.screenshot() != seen


def test_the_current_entry_of_the_menu_can_be_seen_in_forced_colours(forced):
    page = forced("book/list")
    entry = page.locator("#sidebar a[aria-current=page]")
    edge = {**entry.bounding_box(), "width": 4}
    current = page.screenshot(clip=edge)
    entry.evaluate("(entry) => entry.removeAttribute('aria-current')")
    assert page.screenshot(clip=edge) != current


@pytest.mark.parametrize(
    ("path", "state", "current"),
    [
        ("book/list", "list", ".page-item.active > .page-link"),
        ("book/edit/1", "edit-select2", ".select2-results__option--highlighted"),
        ("book/edit/2", "edit-calendar", ".flatpickr-calendar.open .flatpickr-day.selected"),
    ],
)
def test_what_is_current_has_the_colours_of_the_system(forced, path, state, current):
    page = forced(path)
    if act := STATES[state][1]:
        act(page)
    colours = """(current) => {
        const filled = document.createElement('i');
        filled.style = 'color: HighlightText; background: Highlight; forced-color-adjust: none';
        document.body.append(filled);
        return [current, filled].map((element) => {
            const { color, backgroundColor } = getComputedStyle(element);
            return [color, backgroundColor];
        });
    }"""
    current, filled = page.locator(current).first.evaluate(colours)
    assert current == filled


@pytest.mark.parametrize(
    ("state", "opened"),
    [
        ("list", ".card"),
        ("list-actions", ".dropdown-menu.show"),
        ("list-delete", ".modal.show .modal-content"),
        ("edit-select2", ".select2-dropdown"),
        ("edit-calendar", ".flatpickr-calendar.open"),
        ("messages", ".toast.show"),
    ],
)
def test_boxes_have_an_edge_in_forced_colours(forced, state, opened):
    path, act = STATES[state]
    page = forced(path)
    if act:
        act(page)
    page.wait_for_timeout(300)
    box = page.locator(opened).first.bounding_box()
    # Where the edge crosses a line of the page, one place has it by chance.
    for part in (0.3, 0.5, 0.7):
        across = {"x": box["x"] - 2, "y": box["y"] + part * box["height"], "width": 4, "height": 1}
        picture = base64.b64encode(page.screenshot(clip=across)).decode()
        assert page.evaluate(COLOURS, picture) > 1


def test_nothing_moves_for_users_who_want_less_motion(goto):
    page = goto("book/list")
    page.wait_for_timeout(500)
    for control in ("[data-sidebar-toggle]", "[data-sidebar-toggle]", "#sidebar summary", "tbody [type=checkbox]"):
        moving = page.locator(control).first.evaluate("""(control) => {
            control.click();
            const isLong = (animation) => animation.effect.getComputedTiming().duration > 1;
            return document.getAnimations().filter(isLong).map(({ effect }) => effect.target.outerHTML.slice(0, 80));
        }""")
        assert moving == []
