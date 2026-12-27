"""The parts of a page that this theme brings itself: sidebar, colour scheme, login."""

import re

import pytest
from playwright.sync_api import expect


def test_colour_scheme_is_remembered(goto):
    page = goto()
    root = page.locator("html")
    page.emulate_media(color_scheme="light")
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    expect(root).to_have_attribute("data-bs-theme", "dark")
    page.reload()
    expect(root).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="System").click()
    expect(root).to_have_attribute("data-bs-theme", "light")
    page.emulate_media(color_scheme="dark")
    expect(root).to_have_attribute("data-bs-theme", "dark")


def test_the_page_is_dark_from_the_first_paint(goto):
    page = goto()
    page.emulate_media(color_scheme="dark")
    page.add_init_script("""new MutationObserver((_, observer) => {
        if (!document.body) return;
        window.schemeOfTheFirstPaint = document.documentElement.dataset.bsTheme;
        observer.disconnect();
    }).observe(document, { childList: true, subtree: true });""")
    page.reload()
    assert page.evaluate("window.schemeOfTheFirstPaint") == "dark"


def test_the_colour_scheme_changes_in_a_browser_that_stores_nothing(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    page.evaluate("() => { Storage.prototype.setItem = () => { throw new Error('refused'); }; }")
    page.get_by_role("button", name="Colour scheme").click()
    page.get_by_role("button", name="Dark").click()
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")


def test_the_colour_scheme_of_another_window(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    other = page.context.new_page()
    other.goto(page.url)
    other.get_by_role("button", name="Colour scheme").click()
    other.get_by_role("button", name="Dark").click()
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")
    expect(page.get_by_role("button", name="System")).to_have_attribute("aria-pressed", "false")


def test_a_page_from_the_cache_of_the_browser_has_the_new_state(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    # What the other pages have stored since. A page in the cache gets no event for it.
    page.evaluate("""() => {
        localStorage.setItem('sqladmin-theme.color-scheme', 'dark');
        localStorage.setItem('sqladmin-theme.sidebar', 'closed');
        localStorage.setItem(`sqladmin:menu:${document.querySelector('[data-menu]').dataset.menu}`, '["People"]');
        dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }));
    }""")
    expect(page.locator("html")).to_have_attribute("data-bs-theme", "dark")
    toggle = page.get_by_role("button", name="Toggle navigation")
    expect(toggle).to_have_attribute("aria-expanded", "false")
    toggle.click()
    expect(page.locator("#sidebar").get_by_role("link", name="Authors")).to_be_in_viewport()


def test_sidebar_is_remembered(goto):
    page = goto()
    sidebar = page.locator("#sidebar")
    toggle = page.get_by_role("button", name="Toggle navigation")
    expect(sidebar).to_be_visible()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    toggle.click()
    expect(sidebar).to_be_hidden()
    page.reload()
    expect(sidebar).to_be_hidden()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    toggle.click()
    expect(sidebar).to_be_visible()


def test_sidebar_is_a_drawer_on_phones(goto):
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.reload()
    toggle = page.get_by_role("button", name="Toggle navigation")
    link = page.locator("#sidebar").get_by_role("link", name="Books")
    expect(link).to_be_hidden()
    toggle.click()
    expect(link).to_be_visible()
    page.keyboard.press("Escape")
    expect(link).to_be_hidden()
    expect(toggle).to_be_focused()
    toggle.click()
    link.click()
    expect(page).to_have_url(re.compile("/book/list$"))


@pytest.fixture
def phone(goto):
    """A page on a phone, with its button for the menu and a link in the menu."""
    page = goto()
    page.set_viewport_size({"width": 390, "height": 800})
    page.emulate_media(reduced_motion="no-preference")
    page.reload()
    return page, page.get_by_role("button", name="Toggle navigation"), page.locator("#sidebar a", has_text="Books")


def test_the_drawer_takes_the_focus(phone):
    page, toggle, _ = phone
    toggle.focus()
    page.keyboard.press("Enter")
    expect(page.locator("#sidebar :focus")).to_have_count(1)


def test_the_page_behind_the_drawer_is_out_of_reach(phone):
    """For a screen reader too, which does not need the focus to read."""
    page, toggle, _ = phone
    behind = page.locator("#content")
    toggle.click()
    behind.focus()
    expect(behind).not_to_be_focused()
    page.keyboard.press("Escape")
    behind.focus()
    expect(behind).to_be_focused()


@pytest.mark.parametrize(
    "leave",
    [
        pytest.param(lambda page: page.locator("[data-sidebar-toggle]").dispatch_event("click"), id="button"),
        pytest.param(lambda page: page.mouse.click(380, 700), id="beside"),
        pytest.param(lambda page: page.locator("#sidebar a", has_text="Books").click(), id="link"),
        pytest.param(lambda page: page.locator(".skip-link").focus(), id="focus"),
        pytest.param(lambda page: page.set_viewport_size({"width": 1280, "height": 800}), id="wider"),
        pytest.param(
            lambda page: page.evaluate("dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true }))"),
            id="back",
        ),
    ],
)
def test_the_page_is_in_reach_again_without_the_drawer(phone, leave):
    page, toggle, _ = phone
    # An answer without a page: the browser stays where it is.
    page.route("**/book/list", lambda route: route.fulfill(status=204))
    toggle.click()
    behind = page.locator("#content")
    expect(behind).to_have_attribute("inert", "")
    leave(page)
    expect(behind).not_to_have_attribute("inert", "")
    behind.focus()
    expect(behind).to_be_focused()


def test_the_drawer_closes_by_a_click_beside_it(phone):
    page, toggle, link = phone
    page.set_viewport_size({"width": 1280, "height": 800})
    toggle.click()
    toggle.click()
    page.set_viewport_size({"width": 390, "height": 800})
    toggle.click()
    expect(link).to_be_in_viewport()
    page.mouse.click(380, 700)
    expect(link).not_to_be_in_viewport()


def test_the_drawer_closes_by_a_click_on_a_link(phone):
    page, toggle, link = phone
    # An answer without a page: the browser stays where it is.
    page.route("**/book/list", lambda route: route.fulfill(status=204))
    toggle.click()
    link.click()
    expect(link).not_to_be_in_viewport()
    expect(toggle).to_have_attribute("aria-expanded", "false")


def test_the_drawer_closes_when_the_focus_leaves_it(phone):
    page, toggle, link = phone
    toggle.click()
    page.locator("#sidebar a").last.focus()
    # The first one may leave the page.
    page.keyboard.press("Tab")
    page.keyboard.press("Tab")
    expect(link).not_to_be_in_viewport()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    expect(page.locator("#sidebar :focus")).to_have_count(0)


def test_the_drawer_is_closed_after_turning_the_phone(phone):
    page, toggle, link = phone
    toggle.click()
    expect(link).to_be_in_viewport()
    page.set_viewport_size({"width": 800, "height": 390})
    expect(link).to_be_in_viewport()
    page.set_viewport_size({"width": 390, "height": 800})
    expect(link).not_to_be_in_viewport()
    expect(toggle).to_have_attribute("aria-expanded", "false")


def test_the_keyboard_can_skip_the_navigation(goto):
    page = goto("report")
    page.keyboard.press("Tab")
    if page.context.browser.browser_type.name == "webkit":
        # Safari only reaches links with the keyboard when the user has turned that on.
        page.locator(".skip-link").focus()
    link = page.locator(".skip-link")
    expect(link).to_be_in_viewport()
    # Nothing covers it.
    link.click(trial=True)
    page.keyboard.press("Enter")
    expect(page.locator("#content")).to_be_focused()


def test_password_can_be_shown(watched, server):
    watched.goto(f"{server}/admin/login")
    field = watched.locator("#password")
    button = watched.get_by_role("button", name="Show password")
    button.click()
    expect(field).to_have_attribute("type", "text")
    expect(button).to_have_attribute("aria-pressed", "true")
    button.click()
    expect(field).to_have_attribute("type", "password")


def test_language_can_be_changed(goto):
    page = goto("book/list")
    page.get_by_role("button", name="Language").click()
    colours = [
        page.get_by_role("link", name=name, exact=True).evaluate("(link) => getComputedStyle(link).backgroundColor")
        for name in ("English", "Deutsch", "Français")
    ]
    assert colours[0] != colours[1] == colours[2]
    page.get_by_role("link", name="Deutsch").click()
    expect(page.locator("html")).to_have_attribute("lang", "de")
    expect(page.get_by_role("button", name="Farbschema")).to_be_visible()


def test_open_categories_are_remembered(goto):
    page = goto()
    opened = page.locator("#sidebar details[open] summary")
    people, settings = (page.locator("#sidebar summary", has_text=name) for name in ("People", "Settings"))
    expect(opened).to_have_count(0)
    people.click()
    settings.click()
    page.reload()
    expect(opened).to_have_text(["People", "Settings"])
    expect(page.locator("#sidebar").get_by_role("link", name="Authors")).to_be_visible()
    people.click()
    page.reload()
    expect(opened).to_have_text(["Settings"])


def test_a_category_that_only_its_page_opens_is_not_remembered(goto):
    page = goto()
    for path in ("author/list", "author/details/1", "author/edit/1", "sample/list", "sample/details/1"):
        page = goto(path)
        expect(page.locator("#sidebar [aria-current=page]")).to_be_visible()
    goto()
    expect(page.locator("#sidebar details")).not_to_have_count(0)
    expect(page.locator("#sidebar details[open]")).to_have_count(0)


def test_sign_out(goto):
    page = goto()
    page.get_by_role("link", name="Logout").click()
    expect(page.get_by_role("heading", name="Login to Oat Library")).to_be_visible()


def test_a_menu_that_was_closed_stays_closed_after_the_drawer_was_open(phone):
    page, toggle, _ = phone
    page.set_viewport_size({"width": 1280, "height": 800})
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "false")
    page.set_viewport_size({"width": 390, "height": 800})
    toggle.click()
    expect(toggle).to_have_attribute("aria-expanded", "true")
    page.set_viewport_size({"width": 1280, "height": 800})
    page.reload()
    expect(toggle).to_have_attribute("aria-expanded", "false")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_button_for_the_colour_scheme_has_one_icon(goto, scheme):
    page = goto()
    page.emulate_media(color_scheme=scheme)
    expect(page.get_by_role("button", name="Colour scheme").locator("i:visible")).to_have_count(1)


def test_the_top_bar_covers_no_field_to_which_the_page_scrolls(goto):
    page = goto("book/create")
    page.set_viewport_size({"width": 1280, "height": 400})
    page.add_style_tag(content="html { scroll-behavior: auto !important; }")
    page.evaluate("scrollTo(0, document.documentElement.scrollHeight)")
    page.locator("#title").evaluate("(field) => field.scrollIntoView()")
    bar = page.locator("header:has([data-sidebar-toggle])").bounding_box()
    label = page.locator("label[for=title]").bounding_box()
    assert 0 < bar["y"] + bar["height"] <= label["y"] < 400


@pytest.mark.parametrize("link", ["header a", "#sidebar a", ".page-item:not(.active, .disabled) > .page-link"])
def test_what_looks_like_a_button_has_no_line_under_the_pointer(goto, link):
    page = goto("book/list")
    page.locator(link).first.hover()
    expect(page.locator(link).first).to_have_css("text-decoration-line", "none")
