"""Every state of the screenshots: no script fails, no control is covered, dark is dark, and axe finds nothing new.

axe checks what can be checked automatically of WCAG 2.1, levels A and AA.
"""

import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from states import ON_MOBILE, STATES

OPTIONS = {"runOnly": ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"], "resultTypes": ["violations"]}
# Rule and element. All of it is markup of sqladmin or of a widget, and fails with sqladmin's own look too.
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


def problems(page) -> list[tuple[str, str]]:
    page.wait_for_load_state("load")
    page.evaluate(CALM)
    found = [
        (violation["id"], " ".join(map(str, node["target"])))
        for violation in Axe().run(page, options=OPTIONS).response["violations"]
        for node in violation["nodes"]
    ]
    return [(rule, element) for rule, element in found if not re.search(KNOWN.get(rule, "(?!)"), element)]


# The same as in the pictures: the sidebar is always open on a wide window.
CASES = [
    pytest.param(name, width, marks=[pytest.mark.cdn] if name == "editors" else [])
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
    assert problems(watched) == []
    assert watched.evaluate(COVERED) == []
    surfaces = watched.evaluate(BRIGHTNESS, SURFACES)
    assert surfaces
    assert [surface for surface in surfaces if (surface[1] < 0.5) != (scheme == "dark")] == []
