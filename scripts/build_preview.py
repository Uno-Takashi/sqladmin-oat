"""The example as static pages, to look at the theme without a server.

    uv run python scripts/build_preview.py build/preview [--languages en de] [--objects 3]
    python -m http.server --directory build/preview

`index.html` leads to the pages in the language of the browser. The pages are real answers of the admin. What needs a
server, such as saving or running an action, says so. `preview/preview.js` answers the search in relations from what was
stored here.
"""

import argparse
import hashlib
import json
import multiprocessing
import os
import posixpath
import re
import shutil
import string
import sys
from collections import Counter, deque
from html import escape, unescape
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit

HERE = Path(__file__).resolve().parent
SERVER = "http://testserver"
START = "/admin/"
LOGIN = "/admin/login"
STATICS = "/admin/statics/"
MISSING = "#static-preview"
ATTRIBUTE = re.compile(rf'(\s(?:href|src|data-url)=")((?:{SERVER})?/[^"]*)"')
FORM = re.compile(rf'(<form\s[^>]*?action="){SERVER}([^"]*)"')
LINK = re.compile(rf'<a\s[^>]*?href="({SERVER}[^"#]*)"')
SELECT = re.compile(r"<select[^>]*select2-ajax[^>]*>")
# Pages of one object
OBJECT = re.compile(r"/(details|edit)/[^/]+$")
INDEX = """<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<title>sqladmin-oat</title>
<script>
  const languages = LANGUAGES;
  const known = navigator.languages.map((tag) => tag.toLowerCase().split('-')[0]);
  location.replace(`${known.find((code) => languages.includes(code)) ?? languages[0]}/START`);
</script>
<noscript><meta http-equiv="refresh" content="0; url=FIRST/START"></noscript>
<a href="FIRST/START">Preview</a>
"""


def page_of(address: str) -> tuple[str, str | None]:
    """Path and query of a page, and the language that the address changes to."""
    parts = urlsplit(address)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    language = query.pop("lang", None)
    return f"{parts.path}?{urlencode(query)}" if query else parts.path, language


def file_of(page: str) -> str:
    """`/admin/book/list?page=2` is `admin/book/list/index-3f2a81c0.html`."""
    path, _, query = page.partition("?")
    suffix = f"-{hashlib.sha256(query.encode()).hexdigest()[:8]}" if query else ""
    return posixpath.join(unquote(path).strip("/"), f"index{suffix}.html")


class Builder:
    def __init__(self, out: Path, languages: list[str], objects: int) -> None:
        self.out = out
        self.languages = languages
        self.objects = objects

    def build(self) -> int:
        import sqladmin

        import sqladmin_oat

        for package in (sqladmin, sqladmin_oat):
            shutil.copytree(Path(package.__file__).parent / "statics", self.out / "statics", dirs_exist_ok=True)
        shutil.copytree(HERE / "preview", self.out / "statics/preview")
        self.write_index()
        processes = min(len(self.languages), os.cpu_count() or 1)
        # A process for each language: the example has one database in each process.
        with multiprocessing.get_context("spawn").Pool(processes, maxtasksperchild=1) as pool:
            return sum(pool.map(self.build_language, self.languages, chunksize=1))

    def write_index(self) -> None:
        index = INDEX.replace("LANGUAGES", json.dumps(self.languages))
        index = index.replace("FIRST", self.languages[0]).replace("START", file_of(START))
        (self.out / "index.html").write_text(index, encoding="utf-8")

    def build_language(self, language: str) -> int:
        sys.path.insert(0, str(HERE.parent / "example"))
        import database
        from app import build_app
        from starlette.testclient import TestClient

        self.language = language
        self.pages: dict[str, str] = {}
        self.answers: dict[str, list] = {}
        self.client = TestClient(build_app(), base_url=SERVER, headers={"accept-language": language})
        self.pages[LOGIN] = self.client.get(LOGIN).text
        self.client.post(LOGIN, data={"username": "admin", "password": "admin"})
        self.crawl()
        for page, html in self.pages.items():
            self.write(file_of(page), self.rewrite(page, html))
        self.write("answers.js", f"window.PREVIEW = {json.dumps(self.answers, ensure_ascii=False)};\n")
        database.engine.dispose()
        shutil.rmtree(database.folder, ignore_errors=True)
        return len(self.pages)

    # Collecting

    def crawl(self) -> None:
        """Every page that can be reached, but only the first objects of each list."""
        seen: Counter[tuple[str, str]] = Counter()
        waiting = deque([START])
        known = {START, LOGIN}
        while waiting:
            page = waiting.popleft()
            response = self.client.get(page)
            if response.status_code != 200 or not response.headers["content-type"].startswith("text/html"):
                continue
            html = self.pages[page] = response.text
            for target, language in map(page_of, map(unescape, LINK.findall(html))):
                if language is None and target not in known and self.is_wanted(target, page, seen):
                    known.add(target)
                    waiting.append(target)
            self.store_answers(html)

    def is_wanted(self, page: str, source: str, seen: Counter[tuple[str, str]]) -> bool:
        path, _, query = page.partition("?")
        if not path.startswith(START) or path == "/admin/logout" or "/export/" in path:
            return False
        if match := OBJECT.search(path):
            if "?" in source:
                return False
            kind = path[: match.start()] + match[1]
            seen[source, kind] += 1
            return seen[source, kind] <= self.objects
        # A list that is sorted or on its second page, but no combinations
        return not query or source == path

    def store_answers(self, html: str) -> None:
        """What a relation finds. sqladmin wants at least one letter and answers with ten objects."""
        for select in SELECT.findall(html):
            address = page_of(unescape(re.search(r'data-url="([^"]*)"', select)[1]))[0]
            name = re.search(r'\sname="([^"]*)"', select)[1]
            key = f"{address.strip('/')}?{name}"
            if key in self.answers:
                continue
            found: dict[str, dict] = {}
            for letter in string.ascii_lowercase + string.digits:
                response = self.client.get(address, params={"name": name, "term": letter})
                found |= {str(item["id"]): item for item in response.json()["results"]}
            self.answers[key] = list(found.values())

    # Writing

    def rewrite(self, page: str, html: str) -> str:
        """Relative addresses of files."""
        html = ATTRIBUTE.sub(lambda match: f'{match[1]}{escape(self.target(page, unescape(match[2])))}"', html)
        # Signing in leads to the first page. The script stops every other form.
        start = self.relative(page, file_of(START))
        html = FORM.sub(lambda match: f'{match[1]}{start if match[2] == LOGIN else MISSING}"', html)
        return html.replace("</head>", f"{self.scripts(page)}\n</head>", 1)

    def target(self, source: str, address: str) -> str:
        page, language = page_of(address)
        path = page.partition("?")[0]
        if path.startswith(STATICS):
            return self.relative(source, f"../statics/{page.removeprefix(STATICS)}")
        if path.endswith("/ajax/lookup"):
            return self.relative(source, path.strip("/"))
        if language:
            return self.relative(source, f"../{language}/{file_of(source)}") if language in self.languages else MISSING
        page = LOGIN if path == "/admin/logout" else page
        return self.relative(source, file_of(page)) if page in self.pages else MISSING

    def scripts(self, source: str) -> str:
        folder = self.relative(source, "../statics/preview")
        return (
            f'<link rel="stylesheet" href="{folder}/preview.css">\n'
            f'<script src="{self.relative(source, "answers.js")}"></script>\n'
            f'<script src="{folder}/preview.js"></script>'
        )

    @staticmethod
    def relative(source: str, target: str) -> str:
        return posixpath.relpath(target, posixpath.dirname(file_of(source)))

    def write(self, name: str, text: str) -> None:
        file = self.out / self.language / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")


def main() -> None:
    from sqladmin.i18n import SUPPORTED_LOCALES

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("--languages", nargs="+", choices=SUPPORTED_LOCALES, default=SUPPORTED_LOCALES)
    parser.add_argument("--objects", type=int, default=3, help="how many objects of each list get their pages")
    options = parser.parse_args()
    out = options.out.resolve()
    if out.exists() and any(out.iterdir()) and not (out / "statics/preview").is_dir():
        parser.error(f"{out} is not empty, and not an earlier preview.")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    count = Builder(out, options.languages, options.objects).build()
    print(f"{count} pages in {out}")


if __name__ == "__main__":
    main()
