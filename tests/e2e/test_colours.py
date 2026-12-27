"""Every accent on every base, light and dark: text can be read, also under the pointer."""

from collections.abc import Callable
from itertools import product

import pytest

from sqladmin_oat.domain._palettes import PALETTES
from sqladmin_oat.domain.theme import build_theme, render_css

GREYS = ["slate", "gray", "zinc", "neutral", "stone", "mauve", "olive", "mist", "taupe"]
SAMPLE = """<div class="card"><div class="card-body">
    <p><a href="#sample">Link</a> <a href="#sample" class="btn btn-primary">Button</a>
        <a href="#sample" class="btn btn-outline-primary">Button</a> <span class="badge bg-primary-lt">Text</span></p>
    <p><a href="#sample" class="btn">Button</a> <a href="#sample" class="btn btn-danger">Button</a></p>
    <p class="text-primary">Text</p><p class="text-muted">Text</p>
    <table class="table table-hover"><tbody><tr><td><a href="#sample">Link</a></td><td class="text-muted">Text</td>
        <td><a href="#sample" class="btn">Button</a> <button class="btn btn-link">Button</button></td></tr>
    </tbody></table>
    <p class="text-danger">Text</p><p class="text-success">Text</p><p class="text-warning">Text</p>
    <p class="text-info">Text</p>
    <div class="btn-group"><input type="submit" class="btn" value="Save"></div>
</div><div class="card-footer"><a href="#sample">Link</a> <span class="text-muted">Text</span></div></div>
<p><a href="#sample" class="btn btn-primary" id="action-import">Button</a></p><p class="text-muted">Text</p>"""
TEXTS = "main :is(a:not(.btn-danger), .btn-link, .btn-group > .btn, .badge, .text-primary, .text-muted)"
MARKS = "main :is(.btn-danger, .text-danger, .text-success, .text-warning, .text-info)"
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


def sheets(bases: list[str | None]) -> list[tuple[str, str]]:
    return [
        (f"{accent} on {base}", render_css(build_theme(accent=accent, base=base)))
        for accent, base in product(PALETTES, bases)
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


TARGETS = [
    "p > a:not([class])",
    ".card .btn-primary",
    "#action-import",
    ".btn-group > .btn",
    ".btn-outline-primary",
    "p > .btn-danger",
    "td > a:not([class])",
    "td > a.btn",
    "td > .btn-link",
]


@pytest.mark.parametrize("target", TARGETS)
def test_text_under_the_pointer(page, unreadable, target):
    page.hover(f"main {target}")
    assert unreadable(sheets([None, *GREYS]), f"main {target}") == []


def test_text_in_the_row_under_the_pointer(page, unreadable):
    page.hover("main td.text-muted")
    assert unreadable(sheets([None, *sorted(PALETTES)]), "main td :is(a, .text-muted)") == []
