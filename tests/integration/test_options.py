"""The options of the theme on a page."""

import pytest
from starlette.testclient import TestClient

from sqladmin_oat import OatTheme, ThemeError


def page(make_admin, **options) -> str:
    return TestClient(OatTheme(**options).install(make_admin()).app).get("/admin/").text


def test_without_options_there_is_no_style_element(client):
    assert "<style>" not in client.get("/admin/").text


def test_colours_and_radius(make_admin):
    text = page(make_admin, accent="teal", radius="0", tokens={"dark": {"card": "#101010"}})
    style = text.partition("<style>")[2].partition("</style>")[0]
    assert "--radius-medium:0px;" in style
    assert "--card:#101010;" in style
    assert "--primary:" in style
    assert "&" not in style


@pytest.mark.parametrize(
    "options", [{"accent": "bleu"}, {"tokens": {"light": {"primary": "</style>"}}}, {"color_scheme": "night"}]
)
def test_mistakes_are_reported_at_once(options):
    with pytest.raises(ThemeError):
        OatTheme(**options)
