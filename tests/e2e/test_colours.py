"""Every accent on every base, light and dark: text can be read, also under the pointer."""

from collections.abc import Callable, Iterable
from itertools import product

import pytest

from sqladmin_oat.domain._palettes import PALETTES
from sqladmin_oat.domain.theme import build_theme, render_css

GREYS = ["slate", "gray", "zinc", "neutral", "stone", "mauve", "olive", "mist", "taupe"]
# In the colour of the accent, and in others
ACCENTED = ["btn-primary", "btn-outline-primary", "btn-link", "btn-ghost-primary"]
OTHERS = ["btn", "btn-secondary", "btn-success", "btn-info", "btn-warning", "btn-danger", "btn-ghost-danger"]
OTHERS += [
    "btn-outline-secondary",
    "btn-outline-success",
    "btn-outline-info",
    "btn-outline-warning",
    "btn-outline-danger",
]
BADGES = ["bg-primary", "bg-primary-lt", "bg-secondary", "bg-secondary-lt", "bg-blue", "text-bg-primary"]
MEANINGS = ["bg-success", "bg-danger", "text-bg-success", "text-bg-warning", "text-bg-danger"]
# Names of Tabler that have no colour in the theme
OTHER_BADGES = ["info", "warning", "light", "dark", "azure", "indigo", "purple", "pink", "red", "orange", "yellow"]
OTHER_BADGES += ["lime", "green", "teal", "cyan", "black"]
# People also add a class for the text, as sqladmin's own look needs it.
MARKUP = [
    " ".join(filter(None, ["badge", name, text]))
    for name in [*BADGES, *MEANINGS, *(f"bg-{name}" for name in OTHER_BADGES)]
    for text in ("", "text-white", "text-dark", "text-light")
]
SAMPLE = f"""<div class="card"><div class="card-body">
    <p>{"".join(f'<button class="btn {name}">Button</button> ' for name in ACCENTED + OTHERS)}</p>
    <p><a href="#sample">Link</a> <span class="badge">Text</span></p>
    <p>{"".join(f'<span class="{names}">Text</span> ' for names in MARKUP)}</p>
    <style>.own, .bg-brand {{ background: #900; }}</style>
    <p><span class="badge text-white own">Text</span> <span class="badge text-white bg-brand">Text</span></p>
    <p><span class="badge text-white" style="background: #900">Text</span></p>
    <p class="text-primary">Text</p><p class="text-muted">Text</p>
    <table class="table table-hover"><tbody><tr>
        <td><a href="#sample">Link</a></td><td class="text-muted">Text</td><td>
        <button class="btn">Button</button> <button class="btn btn-link">Button</button></td>
    </tr></tbody></table>
    <p class="text-danger">Text</p><p class="text-success">Text</p><p class="text-warning">Text</p>
    <p class="text-info">Text</p>
    <div class="btn-group"><input type="submit" class="btn" value="Save"></div>
</div><div class="card-footer"><a href="#sample">Link</a> <span class="text-muted">Text</span></div></div>
<p class="text-muted">Text</p><button class="btn btn-primary" id="action-import">Button</button>"""
TEXTS = f"main :is(a, input, .text-primary, .text-muted, .badge:not(.{', .'.join(MEANINGS)}), .{', .'.join(ACCENTED)})"
MARKS = f"main :is(.text-danger, .text-success, .text-warning, .text-info, .{', .'.join(MEANINGS + OTHERS)})"
# The options of the theme are one stylesheet, so one page can show all of them, one after the other.
UNREADABLE = """([sheets, selector]) => {
    const contrast = CONTRAST;
    const root = document.documentElement;
    const options = document.head.appendChild(document.createElement('style'));
    const found = [];
    for (const [name, sheet] of sheets) {
        options.textContent = sheet + '* { transition: none !important }';
        for (const scheme of ['light', 'dark']) {
            root.classList.toggle('dark', scheme === 'dark');
            root.dataset.theme = root.dataset.bsTheme = scheme;
            for (const element of document.querySelectorAll(selector)) {
                const ratio = contrast(element);
                if (ratio < 4.5) found.push(`${name}, ${scheme}: ${element.outerHTML} ${ratio.toFixed(2)}`);
            }
        }
    }
    options.remove();
    return found;
}"""


def sheets(bases: list[str | None], accents: Iterable[str | None] = PALETTES) -> list[tuple[str, str]]:
    return [
        (f"{accent} on {base}", render_css(build_theme(accent=accent, base=base)))
        for accent, base in product(accents, bases)
    ]


@pytest.fixture
def page(goto):
    page = goto("report")
    page.locator("main").evaluate("(main, sample) => { main.innerHTML = sample; }", SAMPLE)
    return page


@pytest.fixture
def unreadable(page, contrast_script) -> Callable[..., list[str]]:
    """`unreadable(sheets, selector)`: what has a contrast below 4.5 with one of these options."""
    script = UNREADABLE.replace("CONTRAST", contrast_script)
    return lambda sheets, selector: page.evaluate(script, [sheets, selector])


def test_text_on_a_grey_base(unreadable):
    assert unreadable(sheets([None, *GREYS]), f"{TEXTS}, {MARKS}") == []


def test_text_on_a_coloured_base(unreadable):
    assert unreadable(sheets(sorted(PALETTES.keys() - GREYS)), TEXTS) == []


@pytest.mark.parametrize(
    ("targets", "accents"),
    [
        (
            [
                "p > a",
                "td > a",
                "td > .btn",
                "td > .btn-link",
                "input",
                "#action-import",
                *(f'[class="btn {name}"]' for name in ACCENTED),
            ],
            PALETTES,
        ),
        ([f'[class="btn {name}"]' for name in OTHERS], [None]),
    ],
    ids=["accent", "others"],
)
def test_text_under_the_pointer(page, unreadable, targets, accents):
    found = []
    for target in targets:
        page.hover(f"main {target}")
        found += unreadable(sheets([None, *GREYS], accents), f"main {target}")
    assert found == []


def test_a_badge_has_the_colour_of_its_meaning(page):
    def colour(name: str) -> str:
        return page.locator(f'main [class="{name}"]').evaluate("(badge) => getComputedStyle(badge).backgroundColor")

    names = ["badge", "badge bg-success", "badge text-bg-warning", "badge bg-danger"]
    assert len({colour(name) for name in names}) == len(names)
    assert colour("badge text-bg-success") == colour("badge bg-success")
    assert colour("badge text-bg-danger") == colour("badge bg-danger")


def test_text_in_the_row_under_the_pointer(page, unreadable):
    page.hover("main td.text-muted")
    assert unreadable(sheets([None, *sorted(PALETTES)]), "main td :is(a, .text-muted)") == []
