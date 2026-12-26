"""Checks an installed package in an empty project: every page answers, and every file on it is there.

It needs nothing but sqladmin, so it speaks to the application itself.
"""

import asyncio
import re
from urllib.parse import urlsplit

from sqladmin import Admin, ModelView
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import StaticPool
from starlette.applications import Starlette

import sqladmin_oat


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]


class BookAdmin(ModelView, model=Book):
    column_list = [Book.id, Book.title]


def build_app() -> Starlette:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    admin = sqladmin_oat.OatTheme(accent="teal").install(Admin(Starlette(), engine))
    admin.add_view(BookAdmin)
    return admin.app


async def get(app: Starlette, address: str) -> tuple[int, bytes]:
    url = urlsplit(address)
    sent = []

    request = iter([{"type": "http.request", "body": b"", "more_body": False}])

    async def receive() -> dict:
        # After the request the client waits.
        return next(request, None) or await asyncio.Future()

    async def send(message: dict) -> None:
        sent.append(message)

    scope = {
        "type": "http",
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": url.path,
        "raw_path": url.path.encode(),
        "query_string": url.query.encode(),
        "root_path": "",
        "headers": [(b"host", b"localhost")],
        "server": ("localhost", 80),
        "client": ("localhost", 1),
    }
    await app(scope, receive, send)
    return sent[0]["status"], b"".join(message.get("body", b"") for message in sent[1:])


async def main() -> None:
    assert "site-packages" in sqladmin_oat.__file__, "This is not the installed package"
    app = build_app()
    files = set()
    for path in ("", "book/list", "book/create"):
        status, body = await get(app, f"/admin/{path}")
        assert status == 200, path
        files |= set(re.findall(r'(?:href|src)="([^"]*/statics/[^"]*)"', body.decode()))
    assert any("/sqladmin_oat/" in file for file in files)
    for file in sorted(files):
        status, body = await get(app, file)
        assert status == 200, file
        assert body, file
    print(f"sqladmin-oat {sqladmin_oat.__version__}: 3 pages and {len(files)} files")


asyncio.run(main())
