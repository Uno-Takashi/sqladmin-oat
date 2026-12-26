"""Errors for options that cannot be used."""


class ThemeError(ValueError):
    """The theme cannot be used like this: an option has a wrong value, or the admin has a theme already."""
