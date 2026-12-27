"""The states of the example that the screenshots and the browser tests go through."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from playwright.sync_api import Page


def click(selector: str) -> Callable[[Page], None]:
    return lambda page: page.click(selector)


def wrong_password(page: Page) -> None:
    page.fill("[name=username]", "admin")
    page.fill("[name=password]", "wrong")
    page.click("form [type=submit]")
    page.wait_for_selector(".alert-danger, .invalid-feedback")
    page.wait_for_load_state()


def selection(page: Page) -> None:
    page.click("#select-all")
    page.click("#dropdownMenuButton")


def delete_dialog(page: Page) -> None:
    page.click("tbody tr:nth-child(2) [data-bs-target='#modal-delete']")
    page.wait_for_selector("#modal-delete.show")


def confirmation(page: Page) -> None:
    selection(page)
    page.click("#action-customconfirm-publish")
    page.wait_for_selector("#modal-confirmation-publish.show")


def import_dialog(page: Page) -> None:
    page.click("#action-import")
    page.wait_for_selector("#modal-import.show")


def import_result(page: Page) -> None:
    import_dialog(page)
    rows = b"id,name\n901,novel\nwrong,poem\n"
    page.set_input_files("#csvfile", {"name": "tags.csv", "mimeType": "text/csv", "buffer": rows})
    page.click("label:has(#continue-on-error)")
    page.click("#modal-import-button")
    page.wait_for_selector("#modal-import-result.show")


def secret(page: Page) -> None:
    page.fill("#name", "Tove Jansson")
    page.click("[name=save] >> nth=0")
    page.wait_for_selector("#modal-secret.show")


def select2(page: Page) -> None:
    page.click("#author + .select2-container .select2-selection")
    page.fill(".select2-container--open .select2-search__field", "a")
    page.wait_for_selector(".select2-results__option--selectable")


def calendar(page: Page) -> None:
    page.click("#published_on")
    page.wait_for_selector(".flatpickr-calendar.open")


def server_errors(page: Page) -> None:
    """What the server says, when the browser does not check the form first."""
    page.evaluate("document.querySelectorAll('form').forEach(form => form.noValidate = true)")
    page.click("[name=save] >> nth=0")
    page.wait_for_selector(".is-invalid, .invalid-feedback")
    page.wait_for_load_state()


def refused(page: Page) -> None:
    page.fill("#pages", "0")
    page.click("[name=save] >> nth=0")
    page.wait_for_selector(".alert-danger")
    page.wait_for_load_state()


def editors(page: Page) -> None:
    page.wait_for_selector(".ck-editor__editable")
    page.wait_for_selector(".tox-statusbar__wordcount:has-text('words')")
    page.wait_for_selector(".ql-editor")
    page.wait_for_selector(".note-editable")
    page.wait_for_selector(".jsoneditor")


# name -> (path, what to do there)
STATES: dict[str, tuple[str, Callable[[Page], None] | None]] = {
    "login": ("login", None),
    "login-invalid": ("login", wrong_password),
    "home": ("", None),
    "sidebar": ("", click("[data-sidebar-toggle]")),
    "language": ("book/list", click(".header-tools .dropdown:first-child > button")),
    "list": ("book/list", None),
    "list-actions": ("book/list", selection),
    "list-export": ("book/list", click("#dropdownMenuButton1")),
    "list-search": ("book/list?search=the&sortBy=title&sort=asc&page=2", None),
    "list-filters": ("book/list?status=draft&in_stock=true", None),
    "list-delete": ("book/list", delete_dialog),
    "list-confirm": ("book/list", confirmation),
    "import": ("book/list", import_dialog),
    "create": ("book/create", None),
    "create-errors": ("book/create", server_errors),
    "edit": ("book/edit/1", None),
    "edit-select2": ("book/edit/1", select2),
    "edit-calendar": ("book/edit/1", calendar),
    "edit-refused": ("book/edit/1", refused),
    "details": ("book/details/1", None),
    "error": ("book/details/9999", None),
    "author-list": ("author/list", None),
    "sample-list": ("sample/list", None),
    "sample-create": ("sample/create", None),
    "sample-edit": ("sample/edit/1", None),
    "sample-details": ("sample/details/1", None),
    "group": ("group/edit/1", None),
    "user": ("user/create", None),
    "report": ("report", None),
    "messages": ("messages", None),
    "editors": ("note/edit/1", editors),
    # The last ones change the data.
    "import-result": ("tag/list", import_result),
    "secret": ("author/create", secret),
    # The language is remembered.
    "language-ja": ("book/list?lang=ja", None),
}
# Those that are also looked at on a narrow screen
ON_MOBILE = {
    "login", "home", "sidebar", "list", "import", "edit", "details", "error", "sample-edit", "group", "messages",
    "editors",
}  # fmt: skip
