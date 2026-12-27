"""Every state of the screenshots: no script fails, no control is covered, dark is dark, and axe finds nothing new.

axe checks what can be checked automatically of WCAG 2.1, levels A and AA.
"""

import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from states import ON_MOBILE, STATES

OPTIONS = {"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], "resultTypes": ["violations"]}
# Rule and element. Each is markup of sqladmin or of a widget, see `test_sqladmin_has_the_known_problems_too`.
KNOWN = {
    "aria-allowed-attr": r"^\.tox-",
    "aria-command-name": r"^\.ql-picker",
    "aria-input-field-name": r"^\.(select2-selection|note-editable)",
    "aria-prohibited-attr": r"^\.note-",
    "aria-valid-attr-value": r"^\.select2-",
    "button-name": r"^(#search-reset|\.btn-link|\.jsoneditor-|button\[data-copy-value)",
    "label": r"^(#modal-secret-value|\.jsoneditor-)",
    "label-content-name-mismatch": r"^\.ck-",
    # The link that downloads a file
    "link-name": r"^(td|tr):nth-child.* > a:nth-child\(2\)$",
    # Filters with an operation
    "select-name": r"^select$",
}

# Colours change slowly, and Safari starts with that some frames after a page is loaded. Firefox never ends what is in a
# closed <details>.
CALM = """async () => {
    const isMoving = ({ playState, effect }) => playState === 'running' && effect.target.checkVisibility();
    for (let quiet = 0, frames = 0; quiet < 5 && frames < 600; quiet++, frames++) {
        await new Promise(requestAnimationFrame);
        if (document.getAnimations().some(isMoving)) quiet = 0;
    }
}"""


# Controls with something else at their centre, unless it has opened above the page and can be seen. On a phone, the bar
# of the JSON editor is too narrow for its own buttons.
COVERED = """() => {
    const opened = '.modal.show, .modal-backdrop, .dropdown-menu.show, .select2-dropdown, .flatpickr-calendar, aside';
    const isVisible = (element) => element.checkVisibility({ opacityProperty: true, visibilityProperty: true });
    const ignored = ':disabled, .disabled, [inert], .skip-link, .jsoneditor-menu';
    const covered = [];
    for (const control of document.querySelectorAll('a, button, summary, input, select, textarea')) {
        if (!isVisible(control) || control.closest(ignored)) continue;
        control.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
        const [{ x, y, width, height }] = control.getClientRects();
        // A widget keeps the real field as a single point.
        if (width <= 1) continue;
        const top = document.elementFromPoint(x + width / 2, y + height / 2);
        const isFree = control.contains(top) || top?.contains(control) || top?.closest('label')?.contains(control);
        if (!isFree && !(top?.closest(opened) && isVisible(top))) {
            covered.push([control.outerHTML.slice(0, 80), top?.outerHTML.slice(0, 80)]);
        }
    }
    return covered;
}"""


SURFACES = (
    "body, #sidebar, #sidebar > nav, .card, .modal-content, .dropdown-menu, .form-control, .form-select, "
    ".select2-selection, .select2-dropdown, .flatpickr-calendar, .tox-editor-header, "
    ".ck-toolbar, .ck-editor__editable, .note-editable"
)
# How bright they are, from 0 (black) to 1 (white). A surface that one can see through has no colour of its own.
BRIGHTNESS = """(selector) => {
    const context = new OffscreenCanvas(1, 1).getContext('2d', { willReadFrequently: true });
    const found = [];
    for (const element of document.querySelectorAll(selector)) {
        context.clearRect(0, 0, 1, 1);
        context.fillStyle = getComputedStyle(element).backgroundColor;
        context.fillRect(0, 0, 1, 1);
        const [red, green, blue, alpha] = context.getImageData(0, 0, 1, 1).data;
        const isSeen = element.checkVisibility({ opacityProperty: true, visibilityProperty: true });
        if (alpha === 255 && isSeen) {
            found.push([element.className || element.tagName, (0.3 * red + 0.6 * green + 0.1 * blue) / 255]);
        }
    }
    return found;
}"""


def problems(page) -> list[dict]:
    """What axe finds: the rule, the element and its markup."""
    page.wait_for_load_state("load")
    page.evaluate(CALM)
    return [
        {"rule": violation["id"], "element": " ".join(map(str, node["target"])), "html": node["html"]}
        for violation in Axe().run(page, options=OPTIONS).response["violations"]
        for node in violation["nodes"]
    ]


# The name of an element, its id and its name in a form. The theme may add classes.
SIGNATURE = re.compile(r'<([\w-]+)(?=(?:[^>]*? id="([^"]*)")?)(?=(?:[^>]*? name="([^"]*)")?)')


def is_known(problem: dict) -> bool:
    return bool(re.search(KNOWN.get(problem["rule"], "(?!)"), problem["element"]))


def marks(name: str) -> list:
    return [pytest.mark.cdn] if name == "editors" else []


# The same as in the pictures: the sidebar is always open on a wide window.
CASES = [
    pytest.param(name, width, marks=marks(name))
    for width in (1280, 390)
    for name in STATES
    if (name in ON_MOBILE if width == 390 else name != "sidebar")
]


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize(("name", "width"), CASES)
def test_state(request, watched, server, name, scheme, width):
    watched.set_viewport_size({"width": width, "height": 800})
    watched.emulate_media(color_scheme=scheme)
    path, act = STATES[name]
    if name == "editors":
        request.getfixturevalue("cdn")
    if name.startswith("login"):
        watched.goto(f"{server}/admin/{path}")
    else:
        request.getfixturevalue("goto")(path)
    if act:
        act(watched)
    assert watched.evaluate("document.documentElement.scrollWidth") <= width
    assert [problem for problem in problems(watched) if not is_known(problem)] == []
    assert watched.evaluate(COVERED) == []
    surfaces = watched.evaluate(BRIGHTNESS, SURFACES)
    assert surfaces
    assert [surface for surface in surfaces if (surface[1] < 0.5) != (scheme == "dark")] == []


# sqladmin has no button for the menu, and none for the language in the bar.
PLAIN = [pytest.param(name, marks=marks(name)) for name in STATES if name not in ("sidebar", "language")]


@pytest.mark.parametrize("name", PLAIN)
def test_sqladmin_has_the_known_problems_too(request, browser, name):
    """`KNOWN` hides nothing that comes from the theme."""
    if browser.browser_type.name != "chromium":
        pytest.skip("axe finds the same in every browser.")
    if name == "editors":
        request.getfixturevalue("cdn")
    path, act = STATES[name]

    def found(goto: str) -> set[tuple[str, ...]]:
        page = request.getfixturevalue(goto)(path)
        if act:
            act(page)
        return {(problem["rule"], *SIGNATURE.match(problem["html"]).groups()) for problem in problems(page)}

    ours = found("goto")
    assert ours - found("goto_plain") == set()
