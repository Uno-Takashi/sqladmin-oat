"""The names in `contracts/public-api.md` that scripts of a project use."""

from playwright.sync_api import expect

SCHEME = "() => { const { theme, bsTheme } = document.documentElement.dataset; return [theme, bsTheme]; }"


def test_a_script_hears_which_colour_scheme_was_chosen(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    page.evaluate("""() => {
        window.heard = [];
        addEventListener('sqladmin-theme:color-scheme', ({ detail }) => window.heard.push(detail));
    }""")
    expected = []
    for name, choice, shown in [("Dark", "dark", "dark"), ("System", "auto", "light"), ("Light", "light", "light")]:
        page.get_by_role("button", name="Colour scheme").click()
        page.get_by_role("button", name=name, exact=True).click()
        expected.append(choice)
        assert page.evaluate("window.heard") == expected
        assert page.evaluate(SCHEME) == [choice, shown]
        assert page.evaluate("document.documentElement.classList.contains('dark')") == (shown == "dark")
        assert page.evaluate("localStorage.getItem('sqladmin-theme.color-scheme')") == choice


def test_a_script_chooses_the_colour_scheme(goto):
    page = goto()
    page.emulate_media(color_scheme="light")
    page.evaluate("dispatchEvent(new CustomEvent('sqladmin-theme:color-scheme', { detail: 'dark' }))")
    assert page.evaluate(SCHEME) == ["dark", "dark"]
    page.get_by_role("button", name="Colour scheme").click()
    expect(page.get_by_role("button", name="Dark")).to_have_attribute("aria-pressed", "true")
    page.reload()
    assert page.evaluate(SCHEME) == ["dark", "dark"]


def test_the_state_of_the_menu_is_stored(goto):
    page = goto()
    toggle = page.get_by_role("button", name="Toggle navigation")
    for state in ("closed", "open"):
        toggle.click()
        assert page.evaluate("localStorage.getItem('sqladmin-theme.sidebar')") == state
