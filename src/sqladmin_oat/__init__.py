"""A theme for sqladmin in the design of Oat UI."""

__version__ = "1.0.0"

from .domain.errors import ThemeError
from .theme import OatTheme

__all__ = ["OatTheme", "ThemeError", "__version__"]
