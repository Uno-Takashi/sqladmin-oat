"""The names in `contracts/public-api.md` that the templates of a project use."""

from pathlib import Path

import pytest
from starlette.testclient import TestClient

import sqladmin_oat
from sqladmin_oat import OatTheme, ThemeError

BLOCKS = ["navbar", "brand", "navbar_extra", "logout", "sidebar", "sidebar_menu", "sidebar_footer"]


@pytest.fixture
def client_with(make_admin, tmp_path):
    """The theme in a project with one template of its own."""

    def client_with(name: str, template: str, theme: OatTheme | None = None, **options) -> TestClient:
        file = tmp_path / "sqladmin" / name
        file.parent.mkdir(exist_ok=True)
        file.write_text(template, encoding="utf-8")
        admin = make_admin(templates_dir=str(tmp_path), **options)
        return TestClient((theme or OatTheme()).install(admin).app)

    return client_with


@pytest.mark.parametrize("block", BLOCKS)
def test_a_project_fills_a_block_of_the_frame(client_with, block):
    client = client_with(
        "layout.html",
        f'{{% extends "sqladmin_original/layout.html" %}}{{% block {block} %}}Part of the project{{% endblock %}}',
    )
    for path in ("", "book/list", "book/edit/1"):
        page = client.get(f"/admin/{path}").text
        assert page.count("Part of the project") == 1
        assert 'class="skip-link"' in page


def test_the_original_of_a_template_that_the_theme_does_not_have(client_with):
    assert not (Path(sqladmin_oat.__file__).parent / "templates/sqladmin/index.html").exists()
    client = client_with(
        "index.html", '{% extends "sqladmin_original/index.html" %}{% block content %}Own{% endblock %}'
    )
    page = client.get("/admin/").text
    assert "Own" in page
    assert 'class="skip-link"' in page


def test_the_template_of_sqladmin(client_with, login):
    """The one of the theme has a button that shows the password."""
    for name, count in [("original", 1), ("core", 0)]:
        client = client_with(
            "login.html", f'{{% extends "sqladmin_{name}/login.html" %}}', authentication_backend=login
        )
        page = client.get("/admin/login").text
        assert 'type="password"' in page
        assert page.count("data-password-toggle") == count


def test_names_for_own_templates(client_with):
    client = client_with(
        "index.html",
        '{{ theme_url("js/shell.js") }}|{{ theme_text("Dark") }}|'
        "{{ theme_config.color_scheme }}|{{ theme_config.css }}",
        OatTheme(radius="3px", color_scheme="dark"),
    )
    address, text, color_scheme, css = client.get("/admin/").text.split("|")
    assert client.get(address).status_code == 200
    assert (text, color_scheme) == ("Dark", "dark")
    assert "3px" in css


def test_a_mistake_is_a_value_error():
    assert issubclass(ThemeError, ValueError)
