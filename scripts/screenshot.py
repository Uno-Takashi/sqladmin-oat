"""Screenshots of the example in light and dark mode, and an accessibility check of the same states with axe.

    uv run python scripts/screenshot.py OUT [--only list,edit] [--axe] [--theme core] [--browser webkit]

The browser tests go through the same states.
"""

import argparse
import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import uvicorn
from playwright.sync_api import Page, sync_playwright

sys.path.insert(0, str(Path(__file__).parent.parent / "example"))

PARTS = 2  # processes per variant
WORKERS = 4  # processes at a time; with more, pages time out in Firefox


def click(selector: str) -> Callable[[Page], None]:
    return lambda page: page.click(selector)


def wrong_password(page: Page) -> None:
    page.fill("#username", "admin")
    page.fill("#password", "wrong")
    page.click("form [type=submit]")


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


def refused(page: Page) -> None:
    page.fill("#pages", "0")
    page.click("[name=save] >> nth=0")
    page.wait_for_selector(".alert-danger")


def editors(page: Page) -> None:
    page.wait_for_selector(".ck-editor__editable")
    page.wait_for_selector(".tox-tinymce")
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
VARIANTS = ["light", "dark", "light-mobile", "dark-mobile"]
THEMES = ["oat", "core"]
BROWSERS = ["chromium", "firefox", "webkit"]
ON_MOBILE = {
    "login", "home", "sidebar", "list", "import", "edit", "details", "error", "sample-edit", "group", "messages",
    "editors",
}  # fmt: skip
WHOLE_PAGE = {
    "home",
    "create",
    "create-errors",
    "edit",
    "edit-refused",
    "details",
    "group",
    "editors",
    "report",
    "list",
}


def log_in(page: Page, base: str) -> None:
    page.goto(f"{base}/admin/login")
    page.fill("#username, [name=username]", "admin")
    page.fill("#password, [name=password]", "admin")
    page.click("form [type=submit]")
    page.wait_for_url(f"{base}/admin/")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", default="", help="names of states, with commas")
    parser.add_argument("--axe", action="store_true")
    parser.add_argument("--variant", choices=VARIANTS, help="one part of one variant in this process")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--theme", choices=THEMES, default="oat", help="`core`: sqladmin itself, to compare")
    parser.add_argument("--browser", choices=BROWSERS, default="chromium")
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=True)
    if options.variant:
        only = set(filter(None, options.only.split(",")))
        run_part(options.variant, options.part, options.out, only, options.axe, options.theme, options.browser)
        return
    for old in options.out.glob("axe-*.json"):
        old.unlink()
    # Several processes per variant, each with an example of its own.
    command = [sys.executable, __file__, str(options.out), "--only", options.only, "--theme", options.theme]
    command += ["--browser", options.browser]
    command += ["--axe"] * options.axe
    parts = [["--variant", variant, "--part", str(part)] for variant in VARIANTS for part in range(PARTS)]
    with ThreadPoolExecutor(WORKERS) as pool:
        failed = list(pool.map(lambda part: subprocess.run([*command, *part]).returncode, parts))
    if options.axe and not any(failed):
        summarise(options.out)
    sys.exit(max(failed))


def serve(themed: bool = True) -> str:
    """Starts the example in a thread and returns its address."""
    from app import build_app

    server = uvicorn.Server(uvicorn.Config(build_app(themed=themed), port=0, log_level="error"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.02)
    return f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}"


def run_part(variant: str, part: int, out: Path, only: set[str], axe: bool, theme: str, engine: str) -> None:
    scheme, _, device = variant.partition("-")
    base = serve(themed=theme == "oat")
    problems: list[str] = []
    violations: dict[str, list[dict]] = {}
    logged_in = False

    with sync_playwright() as playwright:
        browser = playwright[engine].launch()
        page = browser.new_page(
            color_scheme=scheme,
            viewport={"width": 390 if device else 1280, "height": 800},
            device_scale_factor=2 if device else 1,
            reduced_motion="reduce",
        )
        page.set_default_timeout(20000 if engine == "firefox" else 6000)
        page.on("console", lambda message: message.type == "error" and problems.append(f"{page.url}: {message.text}"))
        page.on("pageerror", lambda error: problems.append(f"{page.url}: {error}"))

        names = [name for name in STATES if name in ON_MOBILE or not device]
        names = [name for name in names if (not only or name in only) and (device or name != "sidebar")]
        for name in names[part::PARTS]:
            path, act = STATES[name]
            if not name.startswith("login") and not logged_in:
                log_in(page, base)
                logged_in = True
            try:
                page.goto(f"{base}/admin/{path}")
                if act:
                    act(page)
            except Exception as error:
                problems.append(f"{name}: {str(error).splitlines()[0]}")
            page.wait_for_timeout(300)
            whole = name in WHOLE_PAGE or name.startswith("sample-")
            page.screenshot(path=out / f"{name}-{variant}.png", full_page=whole)
            if axe:
                violations[f"{name}-{variant}"] = check(page)
        browser.close()
    for problem in dict.fromkeys(problems):
        print(f"PROBLEM {variant}: {problem}")
    if axe:
        (out / f"axe-{variant}-{part}.json").write_text(json.dumps(violations, indent=2))


def check(page: Page) -> list[dict]:
    from axe_playwright_python.sync_playwright import Axe

    return Axe().run(page).response["violations"]


def summarise(out: Path) -> None:
    violations = {}
    for file in sorted(out.glob("axe-*.json")):
        violations |= json.loads(file.read_text())
    rules: dict[str, dict] = {}
    for state, found in violations.items():
        for violation in found:
            rule = rules.setdefault(violation["id"], {"impact": violation["impact"], "states": [], "nodes": {}})
            rule["states"].append(state)
            for node in violation["nodes"]:
                rule["nodes"][node["html"][:160]] = node.get("failureSummary", "").split("\n")[-1].strip()[:200]
    print(f"axe: {len(violations)} states, {len(rules)} rules broken")
    for name, rule in rules.items():
        print(f"- {name} ({rule['impact']}), {len(rule['states'])} states: {', '.join(rule['states'][:4])}")
        for html, reason in list(rule["nodes"].items())[:6]:
            print(f"    {html}\n      {reason}")


if __name__ == "__main__":
    main()
