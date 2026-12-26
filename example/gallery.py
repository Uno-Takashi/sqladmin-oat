"""One model with every type of form field, and one for every editor of sqladmin."""

from __future__ import annotations

import enum
import uuid
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any

from database import Base, folder
from fastapi_storages import FileSystemStorage
from fastapi_storages.integrations.sqlalchemy import FileType
from sqladmin import ModelView
from sqladmin.editors import CKEditor5Field, FieldMedia, JSONEditorField, QuillField, SummernoteField, TinyMCEField
from sqladmin.fields import CDNURLField, Select2TagsField, file_display_formatter
from sqlalchemy import JSON, Column, DateTime, Enum, ForeignKey, Interval, Numeric, String, Table, Text, Uuid
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship
from wtforms.validators import Length

storage = FileSystemStorage(path=str(folder))


class Colour(enum.Enum):
    red = "red"
    green = "green"
    blue = "blue"


sample_friend = Table(
    "sample_friend",
    Base.metadata,
    Column("sample_id", ForeignKey("sample.id"), primary_key=True),
    Column("friend_id", ForeignKey("friend.id"), primary_key=True),
)


class Friend(Base):
    __tablename__ = "friend"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))

    def __str__(self) -> str:
        return self.name


class Sample(Base):
    """The columns are named after the field that sqladmin makes of them."""

    __tablename__ = "sample"

    id: Mapped[int] = mapped_column(primary_key=True)
    string: Mapped[str] = mapped_column(String(100))
    text: Mapped[str | None] = mapped_column(Text)
    integer: Mapped[int | None]
    number: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    switch: Mapped[bool] = mapped_column(default=False)
    maybe: Mapped[bool | None]
    choice: Mapped[Colour | None] = mapped_column(Enum(Colour))
    tags: Mapped[list | None] = mapped_column(JSON)
    day: Mapped[date | None]
    moment: Mapped[datetime | None]
    moment_with_zone: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    clock: Mapped[time | None]
    duration: Mapped[timedelta | None] = mapped_column(Interval)
    code: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    data: Mapped[dict | None] = mapped_column(JSON)
    file: Mapped[Any | None] = mapped_column(FileType(storage=storage))
    link: Mapped[str | None] = mapped_column(String(200))
    fixed: Mapped[str | None] = mapped_column(String(50))
    best_friend_id: Mapped[int | None] = mapped_column(ForeignKey("friend.id"))
    best_friend: Mapped[Friend | None] = relationship()
    friends: Mapped[list[Friend]] = relationship(secondary=sample_friend)

    def __str__(self) -> str:
        return self.string


class Note(Base):
    __tablename__ = "note"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    ckeditor: Mapped[str | None] = mapped_column(Text)
    # Not `tinymce`: the script would take the field with this id for itself.
    tiny_mce: Mapped[str | None] = mapped_column(Text)
    quill: Mapped[str | None] = mapped_column(Text)
    summernote: Mapped[str | None] = mapped_column(Text)
    data: Mapped[dict | None] = mapped_column(JSON)


class OpenTinyMCEField(TinyMCEField):
    """From another server: that of TinyMCE wants a key."""

    @property
    def media(self) -> FieldMedia:
        return FieldMedia(js=["https://cdn.jsdelivr.net/npm/tinymce@6/tinymce.min.js"])


class SampleAdmin(ModelView, model=Sample):
    icon = "fa-solid fa-table-cells"
    category = "Settings"
    column_list = [
        Sample.id, Sample.string, Sample.switch, Sample.maybe, Sample.choice, Sample.day, Sample.file, Sample.link,
        Sample.friends,
    ]  # fmt: skip
    column_details_list = "__all__"
    column_formatters = {Sample.file: file_display_formatter, Sample.link: file_display_formatter}
    column_formatters_detail = column_formatters
    form_excluded_columns = [Sample.best_friend_id]
    form_overrides = {"tags": Select2TagsField, "link": CDNURLField}
    form_args = {
        "string": {"description": "A help text below the field."},
        "tags": {"choices": ["one", "two", "three"]},
        "text": {"validators": [Length(max=200)]},
    }
    form_widget_args = {"fixed": {"readonly": True}}


class NoteAdmin(ModelView, model=Note):
    """The editors come from a CDN, so they need a network."""

    icon = "lu lu-file-text"
    category = "Settings"
    column_list = [Note.id, Note.title]
    form_overrides = {
        "ckeditor": CKEditor5Field,
        "tiny_mce": OpenTinyMCEField,
        "quill": QuillField,
        "summernote": SummernoteField,
        "data": JSONEditorField,
    }


VIEWS = [SampleAdmin, NoteAdmin]


def add_demo_data(session: Session) -> None:
    friends = [Friend(name=name) for name in ("Ada", "Grace", "Linus", "Margaret")]
    (storage._path / "notes.txt").write_text("A file of the example.\n")
    session.add_all(friends)
    session.add(
        Sample(
            string="A text",
            text="Several lines\nof text.",
            integer=42,
            number=Decimal("12.50"),
            switch=True,
            choice=Colour.green,
            tags=["one", "three"],
            day=date(2026, 12, 24),
            moment=datetime(2026, 12, 24, 18, 30),
            moment_with_zone=datetime(2026, 12, 24, 18, 30, tzinfo=timezone.utc),
            clock=time(18, 30),
            duration=timedelta(days=1, hours=2),
            code=uuid.UUID("12345678-1234-5678-1234-567812345678"),
            data={"size": 3, "colours": ["red", "blue"]},
            file="notes.txt",
            link="https://example.com/picture.png",
            fixed="Cannot be changed",
            best_friend=friends[0],
            friends=friends[1:3],
        )
    )
    session.add(Sample(string="Only what is required"))
    text = "<h2>A heading</h2><p>Some <strong>bold</strong> text and a <a href='https://example.com'>link</a>.</p>"
    session.add(
        Note(
            title="Editors", ckeditor=text, tiny_mce=text, quill=text, summernote=text, data={"a": 1, "b": [True, None]}
        )
    )
