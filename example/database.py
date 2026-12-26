"""The database of the example, in a temporary folder."""

import tempfile
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase

_temporary = tempfile.TemporaryDirectory(prefix="sqladmin-oat-", ignore_cleanup_errors=True)
folder = Path(_temporary.name)
engine = create_engine(f"sqlite:///{folder / 'example.sqlite'}")


class Base(DeclarativeBase):
    pass
