"""Puts the files of a theme into an `Admin` of sqladmin, behind those of the project and before those of sqladmin.

sqladmin has no theme interface. This module is the only one that knows how it finds templates and static files.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import quote

from jinja2 import BaseLoader, ChoiceLoader, PackageLoader, PrefixLoader, pass_context
from sqladmin.application import BaseAdmin
from starlette.requests import Request
from starlette.staticfiles import StaticFiles

from .domain.errors import ThemeError

CORE = "sqladmin"


def add_templates(admin: BaseAdmin, package: str) -> None:
    """Later changes of `admin.templates` stay possible: the environment is the same object."""
    env = admin.templates.env
    loaders = _flat(env.loader)
    position = next((index for index, loader in enumerate(loaders) if _is_of_core(loader)), None)
    if position is None:
        raise ThemeError("This admin does not load the templates of sqladmin, so the theme has no place before them.")
    loaders[position:position] = _loaders(package)
    env.loader = ChoiceLoader(loaders)


def _flat(loader: BaseLoader | None) -> list[BaseLoader]:
    """An own `Admin` may have put the loaders of sqladmin into another choice."""
    if isinstance(loader, ChoiceLoader):
        return [part for inner in loader.loaders for part in _flat(inner)]
    return [loader] if loader else []


def _is_of_core(loader: BaseLoader) -> bool:
    if isinstance(loader, PrefixLoader):
        return any(_is_of_core(part) for part in loader.mapping.values())
    return isinstance(loader, PackageLoader) and loader.package_name == CORE


def _loaders(package: str) -> list[BaseLoader]:
    """`sqladmin_original/` is what a page looks like without the project, so here it is the theme.

    The theme itself extends `sqladmin_core/`.
    """
    return [
        PrefixLoader(
            {
                "sqladmin_original": PackageLoader(package, "templates/sqladmin"),
                "sqladmin_core": PackageLoader(CORE, "templates/sqladmin"),
            }
        ),
        PackageLoader(package, "templates"),
    ]


def add_statics(admin: BaseAdmin, folder: Path) -> None:
    """The last folder is the one of sqladmin. One of the project, from `static_files_kwargs`, comes first."""
    _statics(admin).all_directories.insert(-1, folder)


def _statics(admin: BaseAdmin) -> StaticFiles:
    return next(route.app for route in admin.admin.routes if getattr(route, "name", None) == "statics")


def static_url(admin: BaseAdmin, package: str, version: str) -> Callable[..., str]:
    """The template function for the address of a file of the theme.

    `url_for("admin:statics")` leads to the first admin of an application, also on the pages of the second one. On its
    own pages an admin knows where it is mounted.
    """

    @pass_context
    def theme_url(context: Any, path: str) -> str:
        request: Request = context["request"]
        name = f"{package}/{path}"
        if request.scope.get("app") is admin.admin:
            address = quote(request.scope.get("root_path", "")) + admin.admin.url_path_for("statics", path=name)
        else:
            address = str(request.url_for("admin:statics", path=name))
        return f"{address}?v={version}"

    return theme_url
