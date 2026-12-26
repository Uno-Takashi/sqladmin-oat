"""Users, groups and the login of the example."""

from __future__ import annotations

from database import Base, engine
from sqladmin import ModelView
from sqladmin.authentication import AuthenticationBackend
from sqladmin.contrib.rbac import GroupAccessMixin, GroupAdmin, GroupMixin, user_group_table
from sqlalchemy import String, select
from sqlalchemy.orm import Mapped, Session, mapped_column, relationship
from starlette.requests import Request
from wtforms import PasswordField

PASSWORD = "admin"


class Group(GroupMixin, Base):
    __tablename__ = "admin_groups"


class GroupAccess(GroupAccessMixin, Base):
    __tablename__ = "admin_group_accesses"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    password: Mapped[str] = mapped_column(String(100), default="")
    is_superuser: Mapped[bool] = mapped_column(default=False)
    groups: Mapped[list[Group]] = relationship(secondary=user_group_table(Base, user_table="users"))

    def __str__(self) -> str:
        return self.name


class UserAdmin(ModelView, model=User):
    icon = "fa-solid fa-user"
    category = "People"
    category_icon = "fa-solid fa-users"
    column_list = [User.id, User.name, User.is_superuser, User.groups]
    column_details_list = column_list
    form_columns = [User.name, User.password, User.is_superuser, User.groups]
    form_overrides = {"password": PasswordField}


class GroupView(GroupAdmin, model=Group):
    category = "People"
    category_icon = "fa-solid fa-users"


class Login(AuthenticationBackend):
    """The same password for everybody. Only for this example."""

    async def login(self, request: Request) -> bool:
        form = await request.form()
        with Session(engine) as session:
            user = session.scalar(select(User).where(User.name == str(form["username"])))
        if user is None or form["password"] != PASSWORD:
            return False
        request.session["user_id"] = user.id
        return True

    async def logout(self, request: Request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request: Request) -> bool:
        return "user_id" in request.session


def add_demo_data(session: Session) -> None:
    editors = Group(name="Editors")
    editors.accesses = [
        GroupAccess(identity=identity, action=action)
        for identity in ("book", "author")
        for action in ("list", "details", "edit")
    ]
    session.add_all(
        [User(name="admin", is_superuser=True), User(name="editor", groups=[editors]), Group(name="Guests")]
    )
