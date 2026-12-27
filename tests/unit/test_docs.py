"""The documents name everything that exists, and nothing that does not."""

import ast
import importlib
import inspect
import re
import textwrap
from pathlib import Path

import pytest

import sqladmin_oat
from sqladmin_oat import OatTheme, ThemeError
from sqladmin_oat.domain._palettes import PALETTES
from sqladmin_oat.domain.colors import css_color

ROOT = Path(__file__).parents[2]
DOCUMENTS = [ROOT / "README.md", ROOT / "CHANGELOG.md", *sorted((ROOT / "docs").glob("*.md"))]
BLOCK = re.compile(r"^( *)```(\w+)\n(.*?)^\1```$", re.MULTILINE | re.DOTALL)


def text(name: str) -> str:
    return (ROOT / "docs" / name).read_text(encoding="utf-8")


def blocks(document: Path, language: str) -> list[str]:
    return [
        textwrap.dedent(code)
        for _, found, code in BLOCK.findall(document.read_text(encoding="utf-8"))
        if found == language
    ]


def anchors(document: Path) -> set[str]:
    """The names that GitHub gives to headings."""
    headings = re.findall(r"^#+ (.+)$", document.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda document: document.name)
def test_links(document):
    for target in re.findall(r"\]\(([^)\s]+)\)", document.read_text(encoding="utf-8")):
        if not target.startswith("http"):
            path, _, anchor = target.partition("#")
            linked = (document.parent / path).resolve() if path else document
            assert linked.exists(), target
            assert not anchor or anchor in anchors(linked), target


@pytest.mark.parametrize("document", DOCUMENTS, ids=lambda document: document.name)
def test_python_examples(document):
    for code in blocks(document, "python"):
        for node in ast.walk(ast.parse(code)):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("sqladmin_oat"):
                module = importlib.import_module(node.module)
                for name in node.names:
                    assert hasattr(module, name.name), f"{node.module}.{name.name}"


def options() -> list[str]:
    return [name for name in inspect.signature(OatTheme).parameters if name != "self"]


def test_every_option_is_described():
    described = re.findall(r"^\| `(\w+)` \|", text("options.md").partition("\n## ")[0], re.MULTILINE)
    assert described == options()


def test_every_colour_and_token_is_described():
    [colours] = re.findall(r"^## Colours$(.*?)^An accent uses", text("options.md"), re.MULTILINE | re.DOTALL)
    assert set(re.findall(r"`(\w+)`", colours)) == PALETTES.keys()
    [tokens] = re.findall(r"^The tokens are.*?dashes:(.*?)^A value is", text("options.md"), re.MULTILINE | re.DOTALL)
    static = Path(sqladmin_oat.__file__).parent / "statics/sqladmin_oat/css"
    css = "".join((static / name).read_text(encoding="utf-8") for name in ("tokens.css", "vendor/oat.min.css"))
    names = re.findall(r"`([\w-]+)`", tokens)
    assert names
    assert [name for name in names if not re.search(rf"--{name}:", css)] == []


def test_every_stylesheet_is_described():
    static = Path(sqladmin_oat.__file__).parent / "statics/sqladmin_oat/css"
    for file in static.rglob("*.css"):
        assert f"`{file.relative_to(static).as_posix()}`" in text("stylesheets.md"), file


def test_the_contract_is_complete():
    contract = (ROOT / "specs/001-oat-theme/contracts/public-api.md").read_text(encoding="utf-8")
    assert re.findall(r"^    (\w+): ", contract, re.MULTILINE) == options()
    assert {*re.findall(r"\b(OatTheme|ThemeError|__version__)\b", contract)} == set(sqladmin_oat.__all__)


def test_every_public_name_is_described():
    contract = (ROOT / "specs/001-oat-theme/contracts/public-api.md").read_text(encoding="utf-8")
    documents = "".join(document.read_text(encoding="utf-8") for document in DOCUMENTS)
    rows = re.findall(r"^\| (`.+?`) \|", contract.partition("## Templates")[2], re.MULTILINE)
    names = {re.split(r"[(<]\w+[)>]", name)[0] for row in rows for name in re.findall(r"`(.+?)`", row)}
    assert len(names) > 10
    assert [name for name in sorted(names) if name not in documents] == []


def test_the_notations_of_a_colour():
    pattern = r"^A value is (.*?)\. Anything else, (.*?), raises"
    [(accepted, refused)] = re.findall(pattern, text("options.md"), re.MULTILINE | re.DOTALL)
    examples = {"var": "--primary", "color": "srgb 1 0 0"}
    assert "a `var()` without a fallback" in accepted
    accepted, refused = (re.findall(r"`([\w-]+)\(\)`", names) for names in (accepted, refused))
    assert accepted
    assert refused
    for name in accepted:
        assert css_color(f"{name}({examples.get(name, '10 20 30')})")
    for name in refused:
        with pytest.raises(ThemeError):
            css_color(f"{name}(red, blue)")
    with pytest.raises(ThemeError):
        css_color("var(--primary, red)")
