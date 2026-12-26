"""The version matrix. `uv run nox` runs everything except the browsers."""

import os
import shutil
from pathlib import Path

import nox

nox.options.default_venv_backend = "uv"
nox.options.sessions = ["lint", "tests", "lowest", "package"]


def install(session: nox.Session, *groups: str, resolution: str = "highest") -> None:
    """The built package, and the groups of `pyproject.toml`."""
    project = nox.project.load_toml("pyproject.toml")
    # Always build it again: uv does not notice changes in the sources.
    session.install(f"--resolution={resolution}", "--reinstall-package", project["project"]["name"], ".")
    session.install(*nox.project.dependency_groups(project, *groups))


@nox.session(python=["3.10", "3.11", "3.12", "3.13", "3.14"])
def tests(session: nox.Session) -> None:
    install(session, "test")
    session.run("pytest", "tests", "--ignore=tests/e2e", *session.posargs)


@nox.session(python="3.10")
def lowest(session: nox.Session) -> None:
    """The oldest version of sqladmin that `pyproject.toml` allows."""
    install(session, "test", resolution="lowest-direct")
    session.run("pytest", "tests", "--ignore=tests/e2e", *session.posargs)


@nox.session(python="3.14")
@nox.parametrize("browser", ["chromium", "firefox", "webkit"])
def e2e(session: nox.Session, browser: str) -> None:
    """The scripts of sqladmin and of the theme in the engines of Chrome, Firefox and Safari."""
    install(session, "test", "e2e")
    session.run("playwright", "install", *(["--with-deps"] if "CI" in os.environ else []), "--only-shell", browser)
    session.run("pytest", "tests/e2e", "-n", "4", "--dist", "loadgroup", *session.posargs, env={"E2E_BROWSER": browser})


@nox.session(python="3.14")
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
