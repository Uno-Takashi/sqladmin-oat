"""A small library as an example of the theme.

uv run python example/app.py            # http://localhost:8000/admin/, user "admin", password "admin"
ACCENT=teal BASE=slate uv run python example/app.py
"""

from __future__ import annotations

import enum
import os
from datetime import date, datetime

import gallery
import people
from database import Base, engine
from sqladmin import Admin, BaseView, Flash, ModelView, Secret, action, expose
from sqladmin.contrib.rbac import DBAuthorizationBackend
from sqladmin.exceptions import ModelValidationError
from sqladmin.filters import AllUniqueStringValuesFilter, BooleanFilter, ForeignKeyFilter, OperationColumnFilter
from sqladmin.formatters import copy_to_clipboard_formatter, datetime_formatter, str_enum_formatter
from sqladmin.i18n import SUPPORTED_LOCALES, I18nConfig
from sqlalchemy import Column, Enum, ForeignKey, String, Table, Text, func, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship, sessionmaker
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Route

from sqladmin_oat import OatTheme


class Status(str, enum.Enum):
    draft = "draft"
    published = "published"
    archived = "archived"

    def __str__(self) -> str:
        return self.value


book_tag = Table(
    "book_tag",
    Base.metadata,
    Column("book_id", ForeignKey("book.id"), primary_key=True),
    Column("tag_id", ForeignKey("tag.id"), primary_key=True),
)


class Author(Base):
    __tablename__ = "author"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(200))
    api_key: Mapped[str | None] = mapped_column(String(40))
    books: Mapped[list[Book]] = relationship(back_populates="author")

    def __str__(self) -> str:
        return self.name


class Tag(Base):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    def __str__(self) -> str:
        return self.name


class Book(Base):
    __tablename__ = "book"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[Status] = mapped_column(Enum(Status), default=Status.draft)
    in_stock: Mapped[bool] = mapped_column(default=True)
    pages: Mapped[int | None]
    isbn: Mapped[str | None] = mapped_column(String(20))
    published_on: Mapped[date | None]
    updated_at: Mapped[datetime | None]
    summary: Mapped[str | None] = mapped_column(Text)
    author_id: Mapped[int] = mapped_column(ForeignKey("author.id"))
    author: Mapped[Author] = relationship(back_populates="books")
    tags: Mapped[list[Tag]] = relationship(secondary=book_tag, order_by="Tag.id")

    def __str__(self) -> str:
        return self.title


class BookAdmin(ModelView, model=Book):
    icon = "lu lu-book"
    column_list = [
        Book.id, Book.title, Book.author, Book.status, Book.tags, Book.in_stock, Book.isbn, Book.updated_at,
    ]  # fmt: skip
    column_details_list = [*column_list, Book.pages, Book.published_on, Book.summary]
    column_searchable_list = [Book.title, Book.isbn]
    column_sortable_list = [Book.id, Book.title, Book.updated_at]
    column_labels = {Book.isbn: "ISBN", Book.in_stock: "In stock"}
    column_formatters = {
        Book.status: lambda book, name, request: str_enum_formatter(book.status),
        Book.isbn: lambda book, name, request: copy_to_clipboard_formatter(book.isbn),
        Book.updated_at: lambda book, name, request: datetime_formatter(book.updated_at),
    }
    column_formatters_detail = column_formatters
    column_filters = [
        BooleanFilter(Book.in_stock, title="In stock"),
        AllUniqueStringValuesFilter(Book.status, title="Status"),
        ForeignKeyFilter(Book.author_id, Author.name, title="Author"),
        OperationColumnFilter(Book.pages, title="Pages"),
    ]
    form_columns = [
        Book.title, Book.author, Book.status, Book.tags, Book.in_stock, Book.pages, Book.isbn, Book.published_on,
        Book.updated_at, Book.summary,
    ]  # fmt: skip
    form_args = {"title": {"description": "As it is printed on the cover."}}
    form_ajax_refs = {
        "author": {"fields": ("name", "email"), "order_by": "name"},
        "tags": {"fields": ("name",), "order_by": "name"},
    }
    export_types = ["csv", "json"]
    can_import = True
    page_size = 10
    page_size_options = [10, 25, 50]

    @action(name="publish", label="Publish", confirmation_message="Publish the selected books?", method="POST")
    async def publish(self, request: Request) -> Response:
        return self._set_status(request, Status.published)

    @action(name="archive", label="Archive", method="POST")
    async def archive(self, request: Request) -> Response:
        return self._set_status(request, Status.archived)

    def _set_status(self, request: Request, status: Status) -> Response:
        keys = [int(key) for key in request.query_params.get("pks", "").split(",") if key]
        with Session(engine) as session:
            for book in session.scalars(select(Book).where(Book.id.in_(keys))):
                book.status = status
            session.commit()
        Flash.success(request, f"{len(keys)} book(s) {status}.", title="Done")
        books = str(request.url_for("admin:list", identity="book"))
        return RedirectResponse(request.headers.get("referer", books), status_code=303)

    async def on_model_change(self, data: dict, model: Book, is_created: bool, request: Request) -> None:
        if data.get("pages") is not None and data["pages"] < 1:
            raise ModelValidationError("This book cannot be saved.", pages="A book has at least one page.")


class AuthorAdmin(ModelView, model=Author):
    icon = "lu lu-user"
    category = "People"
    category_icon = "fa-solid fa-users"
    name_plural = "Authors"
    column_list = [Author.id, Author.name, Author.email, Author.books]
    column_details_list = column_list
    form_columns = [Author.name, Author.email, Author.books]
    column_searchable_list = [Author.name]
    show_compact_lists = False

    async def after_model_change(self, data: dict, model: Author, is_created: bool, request: Request) -> None:
        if is_created:
            Secret.reveal_once(request, "not-a-real-key-0123456789", title="Key of the author")


class TagAdmin(ModelView, model=Tag):
    icon = "lu lu-tag"
    category = "Settings"
    category_icon = "lu lu-settings"
    column_list = [Tag.id, Tag.name]
    can_import = True


class ReportView(BaseView):
    name = "Report"
    icon = "fa-solid fa-chart-line"

    @expose("/report", methods=["GET"])
    async def report(self, request: Request) -> Response:
        with Session(engine) as session:
            rows = session.execute(select(Book.status, func.count()).group_by(Book.status)).all()
        context = {"title": "Report", "subtitle": "Books by status", "rows": rows}
        return await self.templates.TemplateResponse(request, "report.html", context)


class MessagesView(BaseView):
    """Shows one message of every kind."""

    name = "Messages"
    icon = "lu lu-bell"

    @expose("/messages", methods=["GET"])
    async def messages(self, request: Request) -> Response:
        Flash.info(request, "The export runs in the background.")
        Flash.success(request, "Three books are published.", title="Done")
        Flash.warning(request, "One book has no author.")
        Flash.error(request, "The shelf is full.", title="Error")
        return await self.templates.TemplateResponse(request, "sqladmin/index.html", {"title": "Messages"})


def add_demo_data() -> None:
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    names = ["Ursula K. Le Guin", "Natsume Sōseki", "Italo Calvino", "Octavia E. Butler", "Jorge Luis Borges"]
    titles = [
        "The Dispossessed", "Kokoro", "Invisible Cities", "Kindred", "Ficciones", "The Left Hand of Darkness",
        "I Am a Cat", "If on a winter's night a traveler", "Parable of the Sower", "The Aleph",
        "A Wizard of Earthsea", "Botchan", "The Baron in the Trees", "Dawn", "Labyrinths",
    ]  # fmt: skip
    with Session(engine) as session:
        tags = [Tag(name=name) for name in ("classic", "fiction", "science fiction", "essay")]
        authors = [Author(name=name, email=f"author{number}@example.com") for number, name in enumerate(names, 1)]
        session.add_all([*tags, *authors])
        for number, title in enumerate(titles * 4):
            session.add(
                Book(
                    title=title if number < len(titles) else f"{title}, edition {number // len(titles) + 1}",
                    author=authors[number % len(authors)],
                    status=list(Status)[number % 3],
                    in_stock=number % 4 != 0,
                    pages=120 + number * 7,
                    isbn=f"978-0-{number:03}-1",
                    published_on=date(1950 + number, number % 12 + 1, number % 28 + 1) if number % 5 else None,
                    updated_at=datetime(2026, 12, number % 26 + 1, 9, 30),
                    summary="A short text about the book.\nIt has a second line.",
                    tags=[tags[number % 4], tags[(number + 1) % 4]],
                )
            )
        gallery.add_demo_data(session)
        people.add_demo_data(session)
        session.commit()


def build_app(theme: OatTheme | None = None, *, themed: bool = True, **options: object) -> Starlette:
    """`themed=False` is the look of sqladmin itself, to compare."""
    add_demo_data()
    app = Starlette(routes=[Route("/", lambda request: RedirectResponse("/admin/"))])
    options = {
        "title": "Oat Library",
        "templates_dir": os.path.join(os.path.dirname(__file__), "templates"),
        "authentication_backend": people.Login(secret_key="only-for-this-example"),
        "authorization_backend": DBAuthorizationBackend(sessionmaker(engine), user_model=people.User),
        "i18n_config": I18nConfig(language_switcher=SUPPORTED_LOCALES),
        **options,
    }
    admin = Admin(app, engine, **options)
    if themed:
        (theme or OatTheme(**{name: os.environ.get(name.upper()) for name in ("accent", "base", "radius")})).install(
            admin
        )
    for view in [BookAdmin, AuthorAdmin, TagAdmin, people.UserAdmin, people.GroupView, *gallery.VIEWS]:
        admin.add_view(view)
    admin.add_view(ReportView)
    admin.add_view(MessagesView)
    return app


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(build_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
