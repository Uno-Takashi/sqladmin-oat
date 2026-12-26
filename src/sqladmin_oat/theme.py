"""`OatTheme`, the one name that a project needs."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypeVar, get_args

from markupsafe import Markup
from sqladmin.application import BaseAdmin

from . import __version__, installation
from .domain.errors import ThemeError
from .domain.theme import build_theme, render_css
from .texts import theme_text

PACKAGE = "sqladmin_oat"

ColorScheme = Literal["auto", "light", "dark"]
AdminT = TypeVar("AdminT", bound=BaseAdmin)


@dataclass(frozen=True)
class ThemeConfig:
    """What the templates read as `theme_config`."""

    color_scheme: ColorScheme
    css: Markup


class OatTheme:
    """sqladmin in the design of Oat UI."""

    def __init__(
        self,
        *,
        accent: str | None = None,
        base: str | None = None,
        radius: str | None = None,
        tokens: Mapping[str, Mapping[str, object]] | None = None,
        color_scheme: ColorScheme = "auto",
    ) -> None:
        """All options are optional; without any the theme has Oat's own colours.

        Args:
            accent: Name of a Tailwind colour for buttons and links, such as `"teal"`.
            base: Name of a Tailwind grey for backgrounds, text and borders, such as `"slate"`.
            radius: Corner radius as a CSS length.
            tokens: Single Oat tokens per mode, such as `{"light": {"primary": "#0f766e"}}`.
            color_scheme: `"auto"` lets each user choose; the others are fixed.

        Raises:
            ThemeError: An option has a value that is not known or not safe in a stylesheet.
        """
        if color_scheme not in get_args(ColorScheme):
            raise ThemeError(f"color_scheme is one of {', '.join(get_args(ColorScheme))}, not {color_scheme!r}.")
        # `render_css` only writes values that `build_theme` has checked, so they cannot close the <style>.
        css = Markup(render_css(build_theme(accent=accent, base=base, radius=radius, tokens=tokens)))  # noqa: S704
        self.config = ThemeConfig(color_scheme=color_scheme, css=css)

    def install(self, admin: AdminT) -> AdminT:
        """Gives `admin` this look and returns it. Works for every subclass of `Admin`.

        Templates and static files of the project still win over those of the theme.

        Raises:
            ThemeError: `admin` has a theme already, or does not load the templates of sqladmin.
        """
        names = admin.templates.env.globals
        if "theme_config" in names:
            raise ThemeError("This admin has a theme already.")
        installation.add_templates(admin, PACKAGE)
        installation.add_statics(admin, Path(__file__).parent / "statics")
        names["theme_config"] = self.config
        names["theme_text"] = theme_text
        names["theme_url"] = installation.static_url(admin, PACKAGE, __version__)
        return admin
