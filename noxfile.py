"""The version matrix. `uv run nox` runs everything except the browsers."""

import json
import os
import shutil
from pathlib import Path

import nox

nox.options.default_venv_backend = "uv"
nox.options.sessions = ["lint", "tests", "lowest", "package"]

PYTHON = ["3.10", "3.11", "3.12", "3.13", "3.14", "3.15"]
NEWEST = "3.14"
BROWSERS = ["chromium", "firefox", "webkit"]
# Options of the example that change every colour
OPTIONS = {"ACCENT": "blue", "BASE": "olive"}


def install(session: nox.Session, *groups: str, resolution: str = "highest") -> None:
    """The built package, and the groups of `pyproject.toml`."""
    project = nox.project.load_toml("pyproject.toml")
    # Always build it again: uv does not notice changes in the sources.
    session.install(f"--resolution={resolution}", "--reinstall-package", project["project"]["name"], ".")
    session.install(*nox.project.dependency_groups(project, *groups))


@nox.session(python=PYTHON)
def tests(session: nox.Session) -> None:
    install(session, "test")
    session.run(
        *("pytest", "tests", "--ignore=tests/e2e", "--cov", "--cov-report=", *session.posargs),
        env={"COVERAGE_FILE": f".coverage.{session.python}"},
    )


@nox.session(python=PYTHON[0])
def lowest(session: nox.Session) -> None:
    """The oldest version of sqladmin that `pyproject.toml` allows."""
    install(session, "test", resolution="lowest-direct")
    session.run("pytest", "tests", "--ignore=tests/e2e", *session.posargs)


@nox.session(python=NEWEST)
def coverage(session: nox.Session) -> None:
    """One report of all the versions that `tests` has run on, in `build/coverage`."""
    folder = Path("build/coverage")
    session.install("coverage>=7.10")
    session.run("coverage", "combine", "--keep")
    session.run("coverage", "html", "--quiet", "--directory", str(folder))
    total = session.run("coverage", "report", "--format=total", silent=True).strip()
    badge = {"schemaVersion": 1, "label": "coverage", "message": f"{total}%", "color": "brightgreen"}
    (folder / "badge.json").write_text(json.dumps(badge), encoding="utf-8")
    session.run("coverage", "report", "--fail-under=95")


def run_browser(session: nox.Session, browser: str, *arguments: str, **options: str) -> None:
    install(session, "test", "e2e")
    session.run("playwright", "install", *(["--with-deps"] if "CI" in os.environ else []), "--only-shell", browser)
    # Not more browsers than cores: pages would time out.
    workers = ["-n", "auto", "--maxprocesses", "4", "--dist", "loadgroup"]
    session.run("pytest", *workers, *arguments, *session.posargs, env={"E2E_BROWSER": browser, **options})


@nox.session(python=NEWEST)
@nox.parametrize("browser", BROWSERS)
def e2e(session: nox.Session, browser: str) -> None:
    """The scripts of sqladmin and of the theme in the engines of Chrome, Firefox and Safari."""
    run_browser(session, browser, "tests/e2e", "-m", "not cdn")


@nox.session(python=NEWEST)
def options(session: nox.Session) -> None:
    """Every state of the example with other options of the theme."""
    run_browser(session, "chromium", "tests/e2e/test_states.py::test_state", "-m", "not cdn", **OPTIONS)


@nox.session(python=NEWEST)
@nox.parametrize("browser", BROWSERS)
def editors(session: nox.Session, browser: str) -> None:
    """The editors, which come from the servers of others."""
    run_browser(session, browser, "tests/e2e", "-m", "cdn")


@nox.session(python=NEWEST)
def package(session: nox.Session) -> None:
    """The wheel with nothing but sqladmin, in an empty project. Argument: a wheel that is already built."""
    folder = Path(session.create_tmp())
    for old in ("dist", "project"):
        shutil.rmtree(folder / old, ignore_errors=True)
    if session.posargs:
        [wheel] = session.posargs
    else:
        session.run("uv", "build", "--quiet", "--out-dir", str(folder / "dist"), external=True)
        [wheel] = map(str, (folder / "dist").glob("*.whl"))
    session.install(wheel)
    script = Path("scripts/check_package.py").resolve()
    project = folder / "project"
    project.mkdir()
    session.chdir(project)
    session.run("python", str(script))


@nox.session(venv_backend="none")
def lint(session: nox.Session) -> None:
    """With the version of ruff in `uv.lock`, as in CI."""
    session.run("ruff", "check", ".")
    session.run("ruff", "format", "--check", ".")
