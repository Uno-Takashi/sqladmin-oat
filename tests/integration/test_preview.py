"""The static pages of `scripts/build_preview.py`. The browser tests open them."""

import re
import subprocess
import sys
from html import unescape
from pathlib import Path

# Only forms that lead on; the script of the preview stops the others.
ADDRESS = re.compile(r'\s(?:href|src|data-url|action(?=="[^"]*\.html"))="([^"]*)"')


def test_pages(preview):
    for language, save in [("en", "Save"), ("de", "Speichern"), ("ja", "保存")]:
        assert save in (preview / language / "admin/book/create/index.html").read_text(encoding="utf-8")
    assert "url=en/admin/index.html" in (preview / "index.html").read_text(encoding="utf-8")
    assert "Octavia E. Butler" in (preview / "ja/answers.js").read_text(encoding="utf-8")


def test_every_address_leads_to_a_file(preview):
    pages = list(preview.rglob("*.html"))
    assert {page.parent.name for page in pages} >= {"admin", "list", "create", "1", "login", "report", "messages"}
    broken = set()
    for page in pages:
        html = page.read_text(encoding="utf-8")
        assert "testserver" not in html
        for address in map(unescape, ADDRESS.findall(html)):
            assert not address.startswith("/")
            # The script of the preview answers for the search in relations.
            if not address.startswith(("https://", "#", "data:")) and not address.endswith("/ajax/lookup"):
                file = page.parent / re.split(r"[?#]", address)[0]
                if address and not file.is_file():
                    broken.add(address)
    assert broken == set()


def test_a_language_without_pages_needs_a_server(preview):
    html = (preview / "en/admin/book/list/index.html").read_text(encoding="utf-8")
    addresses = dict(re.findall(r'lang="(\w+)"[^>]*? href="([^"]*)"', html))
    assert addresses["de"].endswith("/de/admin/book/list/index.html")
    assert addresses["fr"] == "#static-preview"


def test_the_preview_does_not_replace_other_files(tmp_path):
    (tmp_path / "work.txt").write_text("mine", encoding="utf-8")
    script = Path(__file__).parents[2] / "scripts/build_preview.py"
    result = subprocess.run([sys.executable, script, tmp_path], capture_output=True, text=True, check=False)
    assert result.returncode == 2
    assert "is not empty" in result.stderr
    assert (tmp_path / "work.txt").read_text(encoding="utf-8") == "mine"
