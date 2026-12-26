"""The database of the example, in a temporary folder."""

import tempfile
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase

_temporary = tempfile.TemporaryDirectory(prefix="sqladmin-oat-", ignore_cleanup_errors=True)
folder = Path(_temporary.name)
engine = create_engine(f"sqlite:///{folder / 'example.sqlite'}")


@event.listens_for(engine, "connect")
def do_not_wait_for_the_disk(connection, _record) -> None:
    connection.execute("PRAGMA synchronous = OFF")
    connection.execute("PRAGMA journal_mode = MEMORY")


class Base(DeclarativeBase):
    pass
