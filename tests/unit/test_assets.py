"""What frontend/build.mjs puts into the package."""

import json
import re
from pathlib import Path

import sqladmin

import sqladmin_oat

ROOT = Path(__file__).parents[2]
STATIC = Path(sqladmin_oat.__file__).parent / "statics/sqladmin_oat"


def read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def test_the_stylesheet_of_oat_is_complete():
    css = read("css/vendor/oat.min.css")
    assert css.startswith("@layer theme,base,components,animations,utilities;")
    assert "ot-dropdown" in css
    assert not re.findall(r"url\((?!.?data:)", css), "It refers to a file that is not in the package"


def names_of_core() -> dict[str, str]:
    return json.loads((ROOT / "frontend/core-icons.json").read_text(encoding="utf-8"))


def test_every_icon_is_in_the_stylesheet():
    extra = re.sub(r"^#.*$", "", (ROOT / "frontend/icons.txt").read_text(encoding="utf-8"), flags=re.M).split()
    css = read("css/icons.css")
    icons = dict(re.findall(r'^\.lu-([\w-]+)\{--lu:url\("data:image/svg\+xml,(.+)"\)\}$', css, re.M))
    assert icons.keys() == set(extra)
    assert not [name for name, picture in icons.items() if re.search(r"[<>\"#]", picture)]
    assert set(re.findall(r"^\.(fa-[\w-]+)[^{]*\{--lu:", css, re.M)) == names_of_core().keys()


def test_every_icon_that_is_used_is_there():
    files = [*(Path(sqladmin_oat.__file__).parent / "templates").rglob("*.html"), *(ROOT / "example").glob("*.py")]
    used = {name for file in files for name in re.findall(r"lu lu-([a-z][\w-]*)", file.read_text(encoding="utf-8"))}
    assert used
    assert used <= set(re.findall(r"^\.lu-([\w-]+)", read("css/icons.css"), re.M))


def test_every_icon_of_sqladmin_has_one_of_lucide():
    core = Path(sqladmin.__file__).parent
    files = [*core.rglob("*.html"), *core.rglob("*.py"), *(core / "statics/js").glob("main.js")]
    used = {name for file in files for name in re.findall(r"\bfa-[a-z][\w-]*", file.read_text(encoding="utf-8"))}
    style_size_and_examples = {"fa-solid", "fa-2x", "fa-user", "fa-chart-line"}
    assert used - style_size_and_examples == names_of_core().keys()


def test_the_notices_name_the_versions():
    packages = json.loads((ROOT / "frontend/package.json").read_text(encoding="utf-8"))["devDependencies"]
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    headings = set(re.findall(r"^## (.+)$", notices, re.M))
    names = {"@knadh/oat": "Oat", "tailwindcss": "Tailwind CSS", "lucide-static": "Lucide"}
    assert headings == {f"{names[package]} {version}" for package, version in packages.items()}
