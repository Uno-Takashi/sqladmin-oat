"""The parts of a page that the theme writes itself: frame, menu, login and errors."""

import re
from importlib.resources import files

import pytest
from sqladmin import BaseView, ModelView, expose
from sqladmin.i18n import I18nConfig
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from starlette.testclient import TestClient

from sqladmin_oat import OatTheme


def headings(page: str) -> list[str]:
    return [" ".join(re.sub(r"<[^>]+>", "", text).split()) for text in re.findall(r"<h1.*?</h1>", page, re.DOTALL)]


@pytest.mark.parametrize(
    ("path", "heading"),
    [
        ("", "Admin"),
        ("book/list", "Books"),
        ("book/create", "New Book"),
        ("book/edit/1", "Edit Book"),
        ("book/details/1", "Book 1"),
        ("book/details/99", "404 Not Found"),
    ],
)
def test_every_page_has_one_heading(client, path, heading):
    assert headings(client.get(f"/admin/{path}").text) == [heading]


def test_title_and_subtitle_of_an_own_page(make_admin):
    class Report(BaseView):
        name = "Report"

        @expose("/report")
        async def report(self, request):
            context = {"title": "A report", "subtitle": "About <books>"}
            return await self.templates.TemplateResponse(request, "sqladmin/index.html", context)

    admin = OatTheme().install(make_admin())
    admin.add_view(Report)
    page = TestClient(admin.app).get("/admin/report").text
    assert headings(page) == ["A report"]
    assert "About &lt;books&gt;" in page


def test_title_of_an_own_page_of_a_model(make_admin):
    class Base(DeclarativeBase):
        pass

    class Tag(Base):
        __tablename__ = "tag"
        id: Mapped[int] = mapped_column(primary_key=True)

    class TagAdmin(ModelView, model=Tag):
        @expose("/report/{pk}")
        async def report(self, request):
            context = {"model_view": self, "title": "A report"}
            return await self.templates.TemplateResponse(request, "sqladmin/index.html", context)

    admin = OatTheme().install(make_admin())
    admin.add_view(TagAdmin)
    page = TestClient(admin.app).get("/admin/tag/report/1").text
    assert headings(page) == ["A report"]
    assert 'class="breadcrumb"' not in page


@pytest.mark.parametrize(("path", "heading"), [("create", "New Book"), ("edit/1", "Edit Book")])
def test_the_heading_of_a_copied_page(make_admin, tmp_path, path, heading):
    """A project may have complete copies of the templates of sqladmin."""
    (tmp_path / "sqladmin").mkdir()
    for name in ("create.html", "edit.html"):
        copy = files("sqladmin").joinpath("templates/sqladmin", name).read_text(encoding="utf-8")
        (tmp_path / "sqladmin" / name).write_text(copy, encoding="utf-8")
    client = TestClient(OatTheme().install(make_admin(templates_dir=str(tmp_path))).app)
    assert headings(client.get(f"/admin/book/{path}").text) == [heading]


def test_the_open_page_is_marked_in_the_menu(client):
    page = client.get("/admin/book/list").text
    assert re.findall(r'href="[^"]*(/admin/[^"]*)" aria-current="page"', page) == ["/admin/book/list"]
    assert 'aria-current="page"' not in client.get("/admin/").text


def test_breadcrumbs(client):
    assert 'class="breadcrumb"' not in client.get("/admin/book/list").text
    for path, last in {"create": "New Book", "edit/1": "Edit Book", "details/1": "1"}.items():
        page = client.get(f"/admin/book/{path}").text
        assert re.search(rf'<li class="breadcrumb-item active" aria-current="page">{last}\s*</li>', page), path


def test_authentication(make_admin, login):
    client = TestClient(OatTheme().install(make_admin(authentication_backend=login)).app)
    page = client.get("/admin/")
    assert page.url.path == "/admin/login"
    assert 'autocomplete="current-password"' in page.text
    assert 'id="sidebar"' not in page.text
    assert "/admin/logout" not in page.text

    page = client.post("/admin/login", data={"username": "a", "password": "wrong"})
    assert page.status_code == 400
    assert re.search(r'role="alert">(?:<i [^>]*></i>)?Invalid credentials', page.text)
    assert 'aria-invalid="true"' in page.text

    page = client.post("/admin/login", data={"username": "a", "password": "right"})
    assert page.url.path == "/admin/"
    assert 'id="sidebar"' in page.text
    assert "/admin/logout" in page.text

    page = client.get("/admin/book/details/99")
    assert page.status_code == 404
    assert 'id="sidebar"' not in page.text
    assert "/admin/logout" not in page.text


def test_languages(make_admin):
    config = I18nConfig(language_switcher=["en", "de", "ja"])
    client = TestClient(OatTheme().install(make_admin(i18n_config=config)).app)
    page = client.get("/admin/book/list?lang=de").text
    assert 'data-lang="de"' in page
    assert "Zum Hauptinhalt springen" in page
    assert "Neu" in page
    choices = re.findall(r'<a class="dropdown-item( active)?" lang="(\w+)"\s+(aria-current="true")?\s+href', page)
    assert choices == [("", "en", ""), (" active", "de", 'aria-current="true"'), ("", "ja", "")]


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_a_fixed_colour_scheme_has_no_switch(make_admin, client, scheme):
    assert "data-theme-choice" in client.get("/admin/").text
    page = TestClient(OatTheme(color_scheme=scheme).install(make_admin()).app).get("/admin/").text
    assert "data-theme-choice" not in page
    assert f'data-color-scheme="{scheme}"' in page


def test_logo(make_admin, login):
    options = {"logo_url": "/logo.svg", "logo_width": 120, "logo_height": 40, "title": "Library"}
    client = TestClient(OatTheme().install(make_admin(authentication_backend=login, **options)).app)
    assert re.search(r'<img src="/logo.svg"[^>]*alt=""', client.get("/admin/login").text)
    page = client.post("/admin/login", data={"username": "a", "password": "right"}).text
    [logo] = re.findall(r'<img src="/logo.svg"[^>]*>', page)
    assert {'width="120"', 'height="40"', 'alt="Library"'} <= set(re.findall(r'[\w-]+="[^"]*"', logo))


def test_a_category_in_the_menu(make_admin):
    """It is open on its own pages, and has what the user may see."""

    def view(title: str, **attributes) -> type[BaseView]:
        async def page(self, request):
            return await self.templates.TemplateResponse(request, "sqladmin/index.html")

        route = expose(f"/{title.lower()}", identity=title.lower())(page)
        return type(title, (BaseView,), {"name": title, "category": "Office", "page": route, **attributes})

    admin = make_admin()
    admin.add_view(view("Open"))
    admin.add_view(view("Closed", is_accessible=lambda self, request: False))
    admin.add_view(view("Hidden", is_visible=lambda self, request: False))
    client = TestClient(OatTheme().install(admin).app)
    for path, is_open in [("/admin/", False), ("/admin/open", True)]:
        page = client.get(path).text
        [category] = re.findall(r"<details.*?</details>", page, re.DOTALL)
        assert category.startswith('<details data-menu-category="Office" open>') == is_open
        assert re.findall(r'<a href="[^"]*(/admin/\w+)"', category) == ["/admin/open"]


def test_each_admin_remembers_its_own_menu(make_admin):
    """The browser keeps it under the address of the admin, as it does for sqladmin's own menu."""
    for address in ("/staff", "/support"):
        page = TestClient(OatTheme().install(make_admin(base_url=address)).app).get(f"{address}/").text
        assert f'data-menu="{address}"' in page
