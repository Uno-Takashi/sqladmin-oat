"""Checks an installed package in an empty project: every page answers, and every file on it is there.

It needs nothing but sqladmin, so it speaks to the application itself.
"""

import asyncio
import re
from urllib.parse import urlsplit

from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool
from starlette.applications import Starlette
from starlette.requests import Request

import sqladmin_oat

PAGES = {
    "login": 200,
    "": 200,
    "book/list": 200,
    "book/create": 200,
    "book/edit/1": 200,
    "book/details/1": 200,
    "book/details/2": 404,
}


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]


class BookAdmin(ModelView, model=Book):
    column_list = [Book.id, Book.title]


class Login(AuthenticationBackend):
    """Everybody is logged in. There is no session, which needs another package."""

    def __init__(self) -> None:
        self.middlewares = []

    async def authenticate(self, request: Request) -> bool:
        return True


def build_app() -> Starlette:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Book(title="Kokoro"))
        session.commit()
    admin = Admin(Starlette(), engine, authentication_backend=Login())
    sqladmin_oat.OatTheme(accent="teal").install(admin)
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
    for path, expected in PAGES.items():
        status, body = await get(app, f"/admin/{path}")
        assert status == expected, path
        found = set(re.findall(r'(?:href|src)="([^"]*/statics/[^"]*)"', body.decode()))
        assert any("/sqladmin_oat/" in file for file in found), path
        files |= found
    for file in sorted(files):
        status, body = await get(app, file)
        assert status == 200, file
        assert body, file
    print(f"sqladmin-oat {sqladmin_oat.__version__}: {len(PAGES)} pages and {len(files)} files")


asyncio.run(main())
