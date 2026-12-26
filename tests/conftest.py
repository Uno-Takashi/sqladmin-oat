"""A small application for the tests. The browser tests use the example."""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.testclient import TestClient

from sqladmin_oat import OatTheme


class Base(DeclarativeBase):
    pass


class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str]


class BookAdmin(ModelView, model=Book):
    column_list = [Book.id, Book.title]


class Login(AuthenticationBackend):
    async def login(self, request: Request) -> bool:
        form = await request.form()
        request.session["user_id"] = 1
        return form["password"] == "right"

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return "user_id" in request.session


@pytest.fixture
def login() -> Login:
    return Login(secret_key="secret")


@pytest.fixture
def engine():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Book(title="Kokoro"))
        session.commit()
    yield engine
    engine.dispose()


@pytest.fixture
def make_admin(engine) -> Callable[..., Admin]:
    """An admin with one model. The arguments are those of `Admin`; `kind` is its class."""

    def make_admin(app: Starlette | None = None, *, kind: type[Admin] = Admin, **options: Any) -> Admin:
        admin = kind(app or Starlette(), engine, **options)
        admin.add_view(BookAdmin)
        return admin

    return make_admin


@pytest.fixture
def client(make_admin) -> TestClient:
    """The theme without options."""
    return TestClient(OatTheme().install(make_admin()).app)


@pytest.fixture(scope="session")
def preview(tmp_path_factory) -> Path:
    """The example as static pages."""
    folder = tmp_path_factory.mktemp("preview")
    script = Path(__file__).parents[1] / "scripts/build_preview.py"
    subprocess.run([sys.executable, script, folder, "--objects", "1", "--languages", "en", "de", "ja"], check=True)
    return folder
