"""The static preview on a server that only knows files, as GitHub Pages."""

import re
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

import pytest
from playwright.sync_api import expect

# One process, so that the preview is only built once
pytestmark = pytest.mark.xdist_group("preview")
MISSING = "This needs a server."


class Files(SimpleHTTPRequestHandler):
    def log_message(self, *_arguments):
        pass


@pytest.fixture(scope="module")
def address(preview):
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Files, directory=preview)) as server:
        threading.Thread(target=server.serve_forever).start()
        yield f"http://127.0.0.1:{server.server_port}/"
        server.shutdown()


@pytest.fixture
def books(watched, address):
    """The list of the books."""
    # The page leads on before it has loaded, so its own `load` may never come.
    watched.goto(address, wait_until="commit")
    watched.wait_for_url("**/en/admin/index.html")
    watched.locator("#sidebar").get_by_role("link", name="Books").click()
    watched.wait_for_url("**/en/admin/book/list/index.html")
    return watched


@pytest.fixture
def status(books):
    return books.locator(".preview-bar [role=status]")


def test_pages_and_language(books):
    expect(books.locator("tbody tr")).to_have_count(10)
    books.get_by_role("link", name="2", exact=True).click()
    expect(books.locator("tbody tr").first).to_contain_text("A Wizard of Earthsea")
    books.wait_for_load_state()
    page = books.url.rpartition("/en/")[2]
    books.get_by_role("button", name="Language").click()
    books.get_by_role("link", name="Deutsch").click()
    expect(books).to_have_url(re.compile(f"/de/{re.escape(page)}$"))
    expect(books.locator("html")).to_have_attribute("lang", "de")


@pytest.mark.parametrize(
    ("languages", "folder"),
    [(["de-AT"], "de"), (["sv-SE", "ja"], "ja"), (["sv-SE"], "en")],
)
def test_the_language_of_the_browser(watched, address, languages, folder):
    watched.add_init_script(f"Object.defineProperty(navigator, 'languages', {{ value: {languages} }})")
    watched.goto(address, wait_until="commit")
    expect(watched).to_have_url(re.compile(f"/{folder}/admin/index.html$"))


def test_the_search_in_relations(books):
    books.get_by_role("link", name="New Book").click()
    books.wait_for_url("**/book/create/index.html")
    books.click("#author + .select2-container .select2-selection")
    books.locator(".select2-dropdown .select2-search__field").fill("octavia")
    expect(books.locator(".select2-results__option")).to_have_text(["Octavia E. Butler"])


def test_forms_need_a_server(books, status):
    books.goto(books.url.replace("/list/", "/edit/1/"))
    books.get_by_role("button", name="Save", exact=True).click()
    expect(status).to_contain_text(MISSING)


def test_deleting_needs_a_server(books, status):
    books.locator("tbody tr").first.get_by_label("Delete").click()
    books.locator("#modal-delete-button").click()
    expect(status).to_contain_text(MISSING)


@pytest.mark.parametrize("action", ["Archive", "Publish"])
def test_actions_need_a_server(books, status, action):
    books.locator("tbody .select-box").first.check()
    books.get_by_role("button", name="Actions").click()
    books.locator(".dropdown-menu.show").get_by_text(action).click()
    if action == "Publish":
        books.locator(".modal.show").get_by_text("Yes").click()
    expect(status).to_contain_text(MISSING)
    expect(books).to_have_url(re.compile(r"/list/index\.html#?$"))


def test_searching_a_list_needs_a_server(books, status):
    books.fill("#search-input", "Kokoro")
    books.click("#search-button")
    expect(status).to_contain_text(MISSING)


def test_signing_out_and_in(books):
    books.get_by_role("link", name="Logout").click()
    books.wait_for_url("**/login/index.html")
    books.get_by_role("button", name="Login").click()
    expect(books).to_have_url(re.compile("/en/admin/index.html$"))
