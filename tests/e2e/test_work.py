"""The scripts of sqladmin do their work on the pages of the theme."""

import re

from playwright.sync_api import Page, expect
from states import server_errors


def rows(page: Page):
    return page.locator("tbody tr")


def test_delete_a_row(goto):
    page = goto("tag/list")
    expect(rows(page)).to_have_count(4)
    rows(page).nth(1).locator("[data-bs-target='#modal-delete']").click()
    expect(page.locator("#modal-delete-text")).to_contain_text("Tag")
    page.locator("#modal-delete-button").click()
    expect(rows(page)).to_have_count(3)


def test_action_on_selected_rows(goto):
    page = goto("book/list")
    page.locator(".select-box").nth(0).check()
    page.locator(".select-box").nth(1).check()
    page.get_by_role("button", name="Actions").click()
    page.get_by_role("link", name="Publish", exact=True).click()
    page.locator("#modal-confirmation-publish").get_by_text("Yes").click()
    expect(page.locator(".toast.show")).to_contain_text("2 book(s) published")
    page.locator(".toast.show .btn-close").click()
    expect(page.locator(".toast.show")).to_have_count(0)


def test_everything_on_the_page_of_a_record_can_be_clicked(goto):
    page = goto("book/details/2")
    controls = page.locator("a:visible:not(.skip-link), button:visible, summary:visible")
    assert controls.count() > 15
    for control in controls.all():
        control.click(trial=True)
    page.locator(".card-footer").get_by_role("link", name="Edit").click()
    expect(page).to_have_url(re.compile("/book/edit/2$"))


def test_delete_from_the_page_of_a_record(goto):
    page = goto("tag/details/2")
    page.locator(".card-footer").get_by_role("link", name="Delete").click()
    page.locator("#modal-delete-button").click()
    page.wait_for_url(re.compile("/tag/list"))
    expect(rows(page)).to_have_count(3)


def test_search_and_reset(goto):
    page = goto("book/list")
    page.fill("#search-input", "kokoro")
    page.click("#search-button")
    page.wait_for_url(re.compile("search=kokoro"))
    expect(rows(page).first).to_contain_text("Kokoro")
    page.click("#search-reset")
    expect(page.locator("#search-input")).to_have_value("")


def test_filter_with_an_operation(goto):
    page = goto("book/list")
    sidebar = page.locator("#filter-sidebar")
    sidebar.locator("select").first.select_option(index=1)
    sidebar.locator("input[type=text], input[type=number]").first.fill("127")
    sidebar.get_by_role("button", name="Apply").click()
    page.wait_for_url(re.compile("pages"))
    expect(rows(page)).to_have_count(1)
    expect(rows(page)).to_contain_text("Kokoro")


def test_there_is_no_page_before_the_first(goto):
    pages = goto("book/list").locator(".pagination")
    expect(pages.get_by_role("link", name="prev")).to_be_disabled()
    expect(pages.get_by_role("link", name="next")).to_be_enabled()


def test_edit_a_book(goto):
    page = goto("book/edit/1")
    page.fill("#title", "The Word for World Is Forest")
    page.click("#author + .select2-container .select2-selection")
    page.locator(".select2-search__field").last.fill("Calvino")
    page.get_by_role("option", name="Italo Calvino").click()
    page.click("#published_on")
    page.locator(".flatpickr-calendar.open .flatpickr-day:not(.prevMonthDay)").first.click()
    page.get_by_role("button", name="Save", exact=True).click()
    page.wait_for_url(re.compile("/book/list"))
    page.goto(page.url.partition("/list")[0] + "/details/1")
    expect(page.locator("table")).to_contain_text("The Word for World Is Forest")
    expect(page.locator("table")).to_contain_text("Italo Calvino")


def test_every_wrong_field_is_marked(goto):
    page = goto("book/create")
    server_errors(page)
    fields = ["#title", "#author + .select2-container .select2-selection", "#pages"]
    title, author, pages = (
        page.locator(field).evaluate("(field) => getComputedStyle(field).borderTopColor") for field in fields
    )
    assert pages not in (title, author)


def test_import(goto):
    page = goto("tag/list")
    page.click("#action-import")
    page.wait_for_selector("#modal-import.show")
    file = {"name": "tags.csv", "mimeType": "text/csv", "buffer": b"id,name\n901,novel\n902,poem\n"}
    page.set_input_files("#csvfile", file)
    expect(page.locator("#csvfile-name")).to_have_text("tags.csv")
    page.click("#modal-import-button")
    expect(page.locator("#modal-import-result")).to_contain_text("2")
    page.click("#modal-import-refresh")
    expect(rows(page)).to_have_count(6)
    expect(page.locator("tbody")).to_contain_text("novel")


def test_copy_button_answers(goto):
    page = goto("book/list")
    cell = rows(page).first.locator("td:has([data-copy-value])")
    expect(cell.locator(".alert")).to_have_css("opacity", "0")
    if page.context.browser.browser_type.name == "chromium":
        page.context.grant_permissions(["clipboard-write"])
    cell.locator("[data-copy-value]").click()
    expect(cell.locator(".alert")).to_have_css("opacity", "1")


def test_the_file_of_a_form_can_be_removed(goto):
    page = goto("sample/edit/1")
    field = page.locator("[data-role=file-input-container]")
    expect(field).to_contain_text("notes.txt")
    field.get_by_role("button", name="Clear").click()
    expect(field.locator("[data-role=file-current-value]")).to_have_css("text-decoration-line", "line-through")
