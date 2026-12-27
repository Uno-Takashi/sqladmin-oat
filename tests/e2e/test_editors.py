"""The editors, and their menus and dialogs, which are at the end of the page."""

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect
from states import editors

# What to click, and what opens
PARTS = {
    "TinyMCE, menu": ([".tox-mbtn:has-text('Format')", ".tox-collection__item:has-text('Blocks')"], ".tox-menu"),
    "TinyMCE, dialog": ([".tox-mbtn:has-text('View')", ".tox-collection__item:has-text('Source')"], ".tox-dialog"),
    "JSON, menu": ([".jsoneditor-modes button"], ".jsoneditor-contextmenu .jsoneditor-menu"),
    "JSON, sort": ([".jsoneditor-sort"], ".jsoneditor-modal"),
    "JSON, transform": ([".jsoneditor-transform"], ".jsoneditor-modal"),
    "Summernote, dialog": ([".note-toolbar button:has(.note-icon-link)"], ".note-modal .modal-content"),
}
# 0 is black, 1 is white. What has no background shows the one behind it.
BRIGHTNESS = """(elements) => elements.map((element) => {
    const canvas = document.createElement('canvas').getContext('2d');
    const paint = (colour) => {
        canvas.fillStyle = colour;
        canvas.fillRect(0, 0, 1, 1);
        return canvas.getImageData(0, 0, 1, 1).data;
    };
    let data = paint(getComputedStyle(element).backgroundColor);
    while (!data[3]) data = paint(getComputedStyle(element = element.parentElement).backgroundColor);
    return (data[0] + data[1] + data[2]) / 765;
})"""


@pytest.fixture
def opened(goto, cdn):
    def opened(name: str):
        page = goto("note/edit/1")
        clicks, part = PARTS[name]
        for control in clicks:
            page.click(control)
        page.wait_for_selector(part)
        return page

    return opened


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name", PARTS)
def test_the_colours_of_the_page(watched, opened, name, scheme):
    watched.emulate_media(color_scheme=scheme)
    page, part = opened(name), PARTS[name][1]
    brightness = page.locator(f"{part}, {part} :is(select, textarea)").evaluate_all(BRIGHTNESS)
    assert all(value < 0.2 if scheme == "dark" else value > 0.8 for value in brightness), brightness
    result = Axe().run(page, context=part, options={"runOnly": ["color-contrast"]})
    assert [node["html"] for violation in result.response["violations"] for node in violation["nodes"]] == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_menu_bar_looks_like_the_toolbar(watched, opened, scheme):
    watched.emulate_media(color_scheme=scheme)
    page = opened("TinyMCE, menu")
    [menu, tools] = page.locator(".tox-menubar, .tox-toolbar-overlord").evaluate_all(BRIGHTNESS)
    assert menu == tools
    colour = "(control) => getComputedStyle(control).backgroundColor"
    entry = page.locator(".tox-mbtn--active").evaluate(colour)
    page.keyboard.press("Escape")
    button = page.locator(".tox-tbtn[title=Bold]")
    button.hover()
    assert entry == button.evaluate(colour)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_undo_looks_disabled_until_there_is_something_to_undo(watched, goto, cdn, scheme):
    watched.emulate_media(color_scheme=scheme)
    page = goto("note/edit/1")
    page.wait_for_selector(".tox-tbtn")
    # The toolbar of sqladmin has no "Undo". A project can have its own.
    page.evaluate("""async () => {
        const { id } = tinymce.activeEditor;
        tinymce.remove();
        await tinymce.init({ selector: `#${id}`, toolbar: 'undo' });
    }""")
    undo = page.locator(".tox-tbtn[title=Undo]")
    expect(undo).to_have_attribute("aria-disabled", "true")
    disabled = undo.screenshot()
    page.frame_locator(".tox-edit-area iframe").locator("body").press_sequentially("New")
    expect(undo).to_have_attribute("aria-disabled", "false")
    assert undo.screenshot() != disabled


def test_the_page_behind_a_dialog_is_darker(watched, opened):
    watched.emulate_media(color_scheme="dark")
    assert opened("TinyMCE, dialog").locator(".tox-dialog-wrap__backdrop").evaluate_all(BRIGHTNESS) == [0]


def test_the_title_of_a_dialog_covers_nothing(opened):
    dialog = opened("JSON, sort").locator(".jsoneditor-modal")
    title = dialog.locator(".pico-modal-header").bounding_box()
    assert title["y"] + title["height"] <= dialog.locator("form").bounding_box()["y"]


def test_the_entries_of_a_menu_are_in_a_line(opened):
    texts = opened("JSON, menu").locator(".jsoneditor-type-modes .jsoneditor-text")
    assert len({round(text.bounding_box()["x"]) for text in texts.all()}) == 1
    colours = texts.evaluate_all("(all) => all.map((text) => getComputedStyle(text).backgroundColor)")
    assert set(colours) == {"rgba(0, 0, 0, 0)"}


def test_the_dialog_of_summernote_looks_like_the_others(opened):
    page = opened("Summernote, dialog")
    dialog = page.locator(".note-modal:visible")
    background = "(control) => getComputedStyle(control).backgroundColor"
    page.evaluate("document.querySelector('main').insertAdjacentHTML('beforeend', '<a class=\"btn btn-primary\">')")
    assert dialog.locator(".btn-primary").evaluate(background) == page.locator("main > .btn").evaluate(background)
    assert dialog.locator(".close").evaluate(background) == "rgba(0, 0, 0, 0)"
    box, label = (dialog.locator(f".form-check-{part}").first.bounding_box() for part in ("input", "label"))
    assert label["height"] < 2 * box["height"]


def test_the_icons_of_ckeditor_have_their_size(goto, cdn):
    page = goto("note/edit/1")
    page.set_viewport_size({"width": 1100, "height": 800})
    page.wait_for_selector(".ck-dropdown__arrow")
    for icon, size in ((".ck-button__icon", "--ck-icon-size"), (".ck-dropdown__arrow", "--ck-dropdown-arrow-size")):
        widths = page.locator(f".ck-toolbar__items {icon}:visible").evaluate_all(
            """(icons, size) => {
                const own = document.createElement('div');
                own.style = `position: absolute; width: var(${size})`;
                own.style.fontSize = getComputedStyle(icons[0]).fontSize;
                icons[0].parentElement.append(own);
                return [own, ...icons].map((element) => Math.round(element.getBoundingClientRect().width));
            }""",
            size,
        )
        assert len(widths) > 1
        assert len(set(widths)) == 1, widths


# Where one writes, and the bars of the editors
# What of an editor's bar is above the top bar, when the page is scrolled until the one is behind the other
ABOVE = """(bar) => {
    const topBar = document.querySelector('header.d-print-none').getBoundingClientRect();
    scrollBy({ top: bar.getBoundingClientRect().top - topBar.top - 10, behavior: 'instant' });
    const controls = [...bar.querySelectorAll('*')].map((control) => {
        const { x, y, width, height } = control.getBoundingClientRect();
        return [control, x + width / 2, y + height / 2, width];
    }).filter(([, , y, width]) => width && y > topBar.top && y < topBar.bottom);
    const above = controls.filter(([control, x, y]) => bar.contains(document.elementFromPoint(x, y)));
    return [controls.length > 0, above.map(([control]) => control.outerHTML)];
}"""


@pytest.mark.parametrize(
    "bar", [".tox-editor-header", ".ck-toolbar", ".ql-toolbar", ".note-toolbar", ".jsoneditor-menu"]
)
def test_the_bar_of_an_editor_goes_under_the_top_bar(goto, cdn, bar):
    page = goto("note/edit/1")
    page.wait_for_selector(bar)
    # Room to scroll, and icons that the mouse does not reach count too.
    page.add_style_tag(content="main { padding-block-end: 100vh !important; } * { pointer-events: auto !important; }")
    assert page.locator(bar).first.evaluate(ABOVE) == [True, []]


SURFACES = [".tox-menubar", ".tox-statusbar", ".ck-toolbar", ".ql-toolbar", ".note-toolbar"]
TEXTS = [
    ".tox-mbtn",
    ".tox-edit-area",
    ".ck-editor__editable",
    ".ql-picker-label",
    ".ql-editor",
    ".note-editable",
    ".jsoneditor-tree",
    ".jsoneditor-search input",
]
# The text in TinyMCE is in a document of its own.
FRAME = """(area) => [area, area.querySelector('iframe').contentDocument.body].map((element) => {
    const { color, backgroundColor } = getComputedStyle(element);
    return [color, backgroundColor];
})"""


def test_the_text_in_tinymce_is_dark_on_paper(goto, cdn):
    page = goto("note/edit/1")
    text = page.frame_locator(".tox-edit-area iframe").locator("body")
    colour = "(body) => getComputedStyle(body).color"
    page.emulate_media(color_scheme="light")
    page.wait_for_timeout(300)
    light = text.evaluate(colour)
    page.emulate_media(color_scheme="dark")
    expect(text).not_to_have_css("color", light)
    # The browser only changes the medium after this event.
    page.evaluate("dispatchEvent(new Event('beforeprint'))")
    assert text.evaluate(colour) == light


@pytest.mark.parametrize("name", [".jsoneditor-search input", ".jsoneditor-treepath"])
def test_the_focus_in_the_json_editor_can_be_seen(goto, cdn, name):
    page = goto("note/edit/1")
    page.add_style_tag(content="* { caret-color: transparent !important; }")
    control = page.locator(name).first
    control.scroll_into_view_if_needed()
    # A key first: the browser shows the focus to those who use the keyboard.
    page.keyboard.press("Tab")
    place = control.bounding_box()
    before = page.screenshot(clip=place)
    control.focus()
    assert page.screenshot(clip=place) != before


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("path", ["note/create", "note/edit/1"])
def test_editors_follow_the_page(watched, goto, cdn, contrast_script, path, scheme):
    watched.emulate_media(color_scheme=scheme)
    page = goto(path)
    editors(page)
    for shown in (scheme, "light" if scheme == "dark" else "dark"):
        if shown != scheme:
            page.get_by_role("button", name="Colour scheme").click()
            page.get_by_role("button", name=shown.capitalize(), exact=True).click()
        expect(page.locator("html")).to_have_attribute("data-bs-theme", shown)
        area, text = page.locator(".tox-edit-area").evaluate(FRAME)
        assert area == text
        brightness = {name: page.locator(name).evaluate_all(BRIGHTNESS) for name in [*SURFACES, *TEXTS]}
        assert all(brightness.values())
        wrong = {name: values for name, values in brightness.items() if (max(values) < 0.5) != (shown == "dark")}
        assert wrong == {}
        contrasts = {name: page.locator(name).first.evaluate(contrast_script) for name in TEXTS}
        assert {name: value for name, value in contrasts.items() if value < 4.5} == {}
