"""Browser tests against the example on a running server.

`E2E_BROWSER=firefox` or `E2E_BROWSER=webkit` (the engine of Safari) runs them in another browser.
"""

import os
import re
import threading
import time
from collections.abc import Callable

import pytest
import uvicorn
from app import build_app
from playwright.sync_api import Browser, ConsoleMessage, Error, Page, Response, Route, expect, sync_playwright

BROWSER = os.environ.get("E2E_BROWSER", "chromium")
# Milliseconds. Several browsers at once are slow.
PATIENCE = 8_000 if BROWSER == "chromium" else 20_000
expect.set_options(timeout=PATIENCE)


def pytest_collection_modifyitems(items):
    for item in items:
        if "/e2e/" in item.path.as_posix():
            item.add_marker(pytest.mark.e2e)
        if "cdn" in item.fixturenames:
            item.add_marker(pytest.mark.cdn)


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright[BROWSER].launch()
        yield browser
        browser.close()


@pytest.fixture
def server():
    """The address of the example, with its first data."""
    server = uvicorn.Server(uvicorn.Config(build_app(), port=0, log_level="critical"))
    thread = threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        time.sleep(0.01)
    yield f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"
    server.should_exit = True
    server.force_exit = True
    thread.join()


def is_problem(message: ConsoleMessage) -> bool:
    # Pages may answer with an error on purpose, such as a form with mistakes.
    return message.type == "error" and "Failed to load resource" not in message.text


def is_missing(answer: Response) -> bool:
    return answer.status >= 400 and answer.request.resource_type != "document"


def load(route: Route) -> dict:
    for _ in range(4):
        try:
            answer = route.fetch()
            break
        except Error as error:
            failure = error
    else:
        raise failure
    # The body is no longer compressed.
    headers = {
        name: value for name, value in answer.headers.items() if name not in ("content-encoding", "content-length")
    }
    return {"status": answer.status, "headers": headers, "body": answer.body()}


@pytest.fixture(scope="session")
def cdn_files() -> dict[str, dict]:
    """The files of the editors, by address."""
    return {}


@pytest.fixture
def cdn(watched: Page, cdn_files: dict[str, dict]):
    """Loads each file of the editors once. Without its stylesheet an editor shows axe what it normally hides."""

    def answer(route: Route) -> None:
        url = route.request.url
        if url not in cdn_files:
            cdn_files[url] = load(route)
        route.fulfill(**cdn_files[url])

    watched.route(re.compile("^https://"), answer)
    yield
    watched.wait_for_load_state()
    watched.unroute_all(behavior="ignoreErrors")


@pytest.fixture
def watched(browser: Browser, server: str):
    """A new page. Every error on it fails the test, and every file that does not load.

    It needs `server`, because the server has to be there until the page is closed.
    """
    context = browser.new_context(viewport={"width": 1280, "height": 800}, locale="en", reduced_motion="reduce")
    page = context.new_page()
    problems: list[str] = []
    page.on("pageerror", lambda error: problems.append(f"{error}"))
    page.on("console", lambda message: is_problem(message) and problems.append(message.text))
    page.on("response", lambda answer: is_missing(answer) and problems.append(f"{answer.status} {answer.url}"))
    page.set_default_timeout(PATIENCE)
    # The first page of a fresh Firefox is slow.
    page.set_default_navigation_timeout(3 * PATIENCE)
    yield page
    # Closing a page that still loads leaves its scripts without the files they need.
    page.wait_for_load_state()
    context.close()
    assert problems == []


@pytest.fixture
def goto(watched: Page, server: str) -> Callable[..., Page]:
    """`goto("book/list")` opens a page of the admin as the user "admin"."""
    watched.goto(f"{server}/admin/login")
    watched.fill("#username", "admin")
    watched.fill("#password", "admin")
    watched.click("form [type=submit]")
    watched.wait_for_url(f"{server}/admin/")

    def goto(path: str = "") -> Page:
        watched.goto(f"{server}/admin/{path}")
        return watched

    return goto


# How well the text of an element can be read on everything that is behind it, as WCAG computes it
CONTRAST = """(element, part) => {
    const context = (window.paper ??= document.createElement('canvas').getContext('2d', { willReadFrequently: true }));
    const paint = (color) => {
        context.fillStyle = color;
        context.fillRect(0, 0, 1, 1);
        const [r, g, b] = [...context.getImageData(0, 0, 1, 1).data].map((value) => {
            const share = value / 255;
            return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
        });
        return 0.2126 * r + 0.7152 * g + 0.0722 * b;
    };
    const behind = [];
    for (let box = element; box; box = box.parentElement) behind.unshift(getComputedStyle(box).backgroundColor);
    const ground = ['white', ...behind].map(paint).at(-1);
    const text = paint(getComputedStyle(element, part).color);
    return (Math.max(ground, text) + 0.05) / (Math.min(ground, text) + 0.05);
}"""


@pytest.fixture
def contrast_script() -> str:
    return CONTRAST
