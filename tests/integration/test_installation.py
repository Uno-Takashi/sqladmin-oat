"""How a project switches the theme on, and what it can still do itself."""

import re

import pytest
from jinja2 import ChoiceLoader, DictLoader
from sqladmin import Admin, BaseView, expose
from sqladmin.authorization import AuthorizationBackend
from starlette.applications import Starlette
from starlette.responses import HTMLResponse
from starlette.routing import Mount, Route
from starlette.testclient import TestClient

from sqladmin_oat import OatTheme, ThemeError, __version__

STYLESHEET = "sqladmin_oat/css/tokens.css"
PAGES = ["", "book/list", "book/create", "book/details/1", "book/edit/1"]


def addresses(page: str) -> list[str]:
    """All files of the theme that a page loads."""
    return re.findall(r'(?:href|src)="([^"]*/sqladmin_oat/[^"]*)"', page)


@pytest.fixture
def project(tmp_path):
    """Folders for the templates and static files of a project."""
    (tmp_path / "templates/sqladmin").mkdir(parents=True)
    (tmp_path / "statics/sqladmin_oat/css").mkdir(parents=True)
    return tmp_path


@pytest.fixture
def options(project):
    return {
        "templates_dir": str(project / "templates"),
        "static_files_kwargs": {"directory": str(project / "statics")},
    }


def test_install_returns_the_same_admin(make_admin):
    admin = make_admin()
    assert OatTheme().install(admin) is admin


@pytest.mark.parametrize("path", PAGES)
def test_every_file_of_a_page_is_found(client, path):
    answer = client.get(f"/admin/{path}")
    assert answer.status_code == 200
    assert "tabler.min.css" not in answer.text
    assert addresses(answer.text)
    for address in addresses(answer.text):
        assert address.endswith(f"?v={__version__}")
        assert client.get(address).status_code == 200, address


def test_without_the_theme_nothing_changes(make_admin):
    OatTheme().install(make_admin())
    page = TestClient(make_admin().app).get("/admin/").text
    assert "tabler.min.css" in page
    assert addresses(page) == []


def test_an_admin_has_one_theme(make_admin):
    admin = OatTheme().install(make_admin())
    with pytest.raises(ThemeError, match="already"):
        OatTheme().install(admin)


def test_an_admin_with_a_theme_of_another_design(make_admin):
    admin = make_admin()
    admin.templates.env.globals["theme_config"] = object()
    before = admin.templates.env.loader
    with pytest.raises(ThemeError, match="already"):
        OatTheme().install(admin)
    assert admin.templates.env.loader is before


def test_a_subclass_of_admin(make_admin):
    class OwnAdmin(Admin):
        def init_templating_engine(self):
            templates = super().init_templating_engine()
            templates.env.globals["own"] = "own value"
            return templates

    admin = OatTheme().install(make_admin(kind=OwnAdmin))
    assert admin.templates.env.globals["own"] == "own value"
    assert STYLESHEET in TestClient(admin.app).get("/admin/").text


def test_a_subclass_of_admin_with_another_loader(make_admin):
    class OwnAdmin(Admin):
        def init_templating_engine(self):
            templates = super().init_templating_engine()
            own = DictLoader({"sqladmin/index.html": "Only this"})
            templates.env.loader = ChoiceLoader([own, templates.env.loader])
            return templates

    client = TestClient(OatTheme().install(make_admin(kind=OwnAdmin)).app)
    assert client.get("/admin/").text == "Only this"
    page = client.get("/admin/book/list").text
    assert STYLESHEET in page
    assert "tabler.min.css" not in page


def test_an_admin_without_the_templates_of_sqladmin(make_admin):
    admin = make_admin()
    admin.templates.env.loader = DictLoader({})
    with pytest.raises(ThemeError, match="templates of sqladmin"):
        OatTheme().install(admin)


def test_views_can_be_added_before_and_after(make_admin):
    class Report(BaseView):
        name = "Report"

        @expose("/report")
        async def report(self, request):
            return await self.templates.TemplateResponse(request, "sqladmin/index.html", {"title": "A report"})

    admin = OatTheme().install(make_admin())
    admin.add_view(Report)
    page = TestClient(admin.app).get("/admin/report").text
    assert "A report" in page
    assert STYLESHEET in page


# ---- Files of the project


def test_a_template_of_the_project_wins(make_admin, options, project):
    (project / "templates/sqladmin/index.html").write_text("Only this")
    client = TestClient(OatTheme().install(make_admin(**options)).app)
    assert client.get("/admin/").text == "Only this"
    assert STYLESHEET in client.get("/admin/book/list").text


@pytest.mark.parametrize("name", ["layout", "list"])
def test_the_original_of_a_template_has_the_theme(make_admin, options, project, name):
    """The way that sqladmin documents for a small change to a page."""
    (project / f"templates/sqladmin/{name}.html").write_text(
        f'{{% extends "sqladmin_original/{name}.html" %}}'
        "{% block content_header %}Before the title {{ super() }}{% endblock %}"
    )
    page = TestClient(OatTheme().install(make_admin(**options)).app).get("/admin/book/list").text
    assert "Before the title" in page
    assert 'class="skip-link"' in page


def test_a_static_file_of_the_project_wins(make_admin, options, project):
    (project / f"statics/{STYLESHEET}").write_text("/* own */")
    client = TestClient(OatTheme().install(make_admin(**options)).app)
    assert client.get(f"/admin/statics/{STYLESHEET}").text == "/* own */"
    assert "@layer theme" in client.get("/admin/statics/sqladmin_oat/css/vendor/oat.min.css").text
    assert client.get("/admin/statics/js/main.js").status_code == 200


# ---- Options of sqladmin


@pytest.mark.parametrize("base_url", ["/", "/office", "/a b/admin"])
def test_base_url(make_admin, base_url):
    client = TestClient(OatTheme().install(make_admin(base_url=base_url)).app)
    page = client.get(f"{base_url.rstrip('/')}/book/list")
    assert page.status_code == 200
    assert {client.get(address).status_code for address in addresses(page.text)} == {200}


def test_authentication(make_admin, login):
    client = TestClient(OatTheme().install(make_admin(authentication_backend=login)).app)
    page = client.get("/admin/")
    assert page.url.path == "/admin/login"
    assert STYLESHEET in page.text
    page = client.post("/admin/login", data={"username": "a", "password": "right"})
    assert page.url.path == "/admin/"


def test_authorization(make_admin):
    """What a user may not see is not in the menu."""

    class NoBooks(AuthorizationBackend):
        def has_permission(self, request, identity, action, obj=None):
            return identity != "book"

    client = TestClient(OatTheme().install(make_admin(authorization_backend=NoBooks())).app)
    assert "/admin/book/list" not in client.get("/admin/").text
    answer = client.get("/admin/book/list")
    assert answer.status_code == 403
    assert STYLESHEET in answer.text


# ---- Several admins


def test_each_admin_has_its_own_options(make_admin):
    app = Starlette()
    blue = OatTheme(accent="blue").install(make_admin(app, base_url="/blue"))
    OatTheme(accent="teal").install(make_admin(app, base_url="/teal"))
    make_admin(app, base_url="/plain")
    client = TestClient(blue.app)

    pages = {name: client.get(f"/{name}/").text for name in ("blue", "teal", "plain")}
    primary = {name: re.search(r"--primary:([^;]+);", pages[name]) for name in ("blue", "teal")}
    assert primary["blue"][1] != primary["teal"][1]
    assert "tabler.min.css" in pages["plain"]
    for name in ("blue", "teal"):
        assert {address.split("/")[1] for address in addresses(pages[name])} == {name}


def test_one_theme_for_several_admins(make_admin):
    app, theme = Starlette(), OatTheme()
    for name in ("one", "two"):
        theme.install(make_admin(app, base_url=f"/{name}"))
    client = TestClient(app)
    for name in ("one", "two"):
        assert all(address.startswith(f"/{name}/") for address in addresses(client.get(f"/{name}/").text))


def test_a_page_outside_of_the_admin_finds_the_files(make_admin):
    def about(request):
        page = admin.templates.env.from_string('<script src="{{ theme_url("js/shell.js") }}"></script>')
        return HTMLResponse(page.render(request=request))

    admin = OatTheme().install(make_admin(Starlette(routes=[Route("/about", about)])))
    client = TestClient(admin.app)
    [address] = addresses(client.get("/about").text)
    assert client.get(address).status_code == 200


def test_an_application_behind_a_prefix(make_admin):
    inner = OatTheme().install(make_admin()).app
    client = TestClient(Starlette(routes=[Mount("/office", inner)]), root_path="/proxy")
    page = client.get("/proxy/office/admin/")
    assert page.status_code == 200
    assert all(address.startswith("/proxy/office/admin/statics/") for address in addresses(page.text))
    assert {client.get(address).status_code for address in addresses(page.text)} == {200}
