"""Lists the class names of sqladmin's templates, scripts and Python code that no stylesheet of the theme mentions.

    uv run python scripts/class_coverage.py

A new name here, after an update of sqladmin, is markup that the theme may have to style. A test fails then. Look at the
element, and write a rule or add the name to `KNOWN`.
"""

import re
from pathlib import Path

import sqladmin

import sqladmin_oat

CORE = Path(sqladmin.__file__).parent
THEME = Path(sqladmin_oat.__file__).parent
STYLES = THEME / "statics/sqladmin_oat/css"
# sqladmin's versions of these are not used.
REPLACED = {"layout.html", "login.html", "error.html"}

# Looked at, and nothing to do: hooks of sqladmin's scripts, defaults of Oat, names that Tabler has no rule for either,
# the beginnings of names that a template completes, and the macros for the menu of `layout.html`.
KNOWN = frozenset(
    """
    alert- btn-close-white file-input-container form-check-label form-group modal-blur permission-matrix select-box
    text-bg- toast-body
    d-lg-inline-block d-md-none dropdown-menu-column dropdown-menu-columns nav-link-icon nav-link-title navbar-nav
    ps-lg-3
    """.split()  # noqa: SIM905
)


def _without_code(value: str) -> list[str]:
    return re.sub(r"\{\{.*?\}\}|\{%.*?%\}|\{\w*\}", " ", value, flags=re.DOTALL).split()


def classes_of_templates() -> set[str]:
    found: set[str] = set()
    for file in (CORE / "templates").rglob("*.html"):
        if file.name in REPLACED:
            continue
        text = re.sub(r"\{#.*?#\}", "", file.read_text(encoding="utf-8"), flags=re.DOTALL)
        for value in re.findall(r'class="((?:\{\{.*?\}\}|\{%.*?%\}|[^"])*)"', text, flags=re.DOTALL):
            found.update(_without_code(value))
        for value in re.findall(r'class_="([^"]*)"(?: \+ \(\' ([\w-]+)\')?', text):
            found.update(" ".join(value).split())
    return found


def classes_of_scripts() -> set[str]:
    text = (CORE / "statics/js/main.js").read_text(encoding="utf-8")
    names: set[str] = set()
    for value in re.findall(r"(?:add|remove|toggle)Class\(['\"]([^'\"]+)['\"]", text):
        names.update(value.split())
    for call in re.findall(r"classList\.(?:add|remove|toggle)\(([^)]*)\)", text):
        names.update(re.findall(r"['\"]([\w-]+)['\"]", call))
    for value in re.findall(r"className = ['\"`]([^'\"`]+)['\"`]", text):
        names.update(re.sub(r"\$\{.*?\}", " ", value).split())
    return names


def classes_of_python() -> set[str]:
    """Only whole attributes. A value over several strings of Python is put together first."""
    names: set[str] = set()
    for file in CORE.rglob("*.py"):
        text = re.sub(r"[\"']\s*\n\s*f?[\"']", "", file.read_text(encoding="utf-8"))
        for value in re.findall(r"class=\\?[\"']([^\"'\\]+)", text):
            names.update(_without_code(value))
        for value in re.findall(r"[\"']class_?[\"'](?:: |, )[\"']([^\"']+)[\"']", text):
            names.update(_without_code(value))
    return names


def used_classes() -> set[str]:
    return classes_of_templates() | classes_of_scripts() | classes_of_python()


def styled_classes() -> set[str]:
    files = [*STYLES.rglob("*.css"), *(CORE / "statics/css").glob("*.css")]
    names = set()
    for file in files:
        # The theme does not load this one.
        if file.name != "tabler.min.css":
            names.update(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", file.read_text(encoding="utf-8")))
    return names


def uncovered() -> list[str]:
    return sorted(used_classes() - styled_classes() - KNOWN)


if __name__ == "__main__":
    print(f"{len(used_classes())} class names, new and not styled: {' '.join(uncovered()) or 'none'}")
