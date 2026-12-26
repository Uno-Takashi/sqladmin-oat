"""The example, which the screenshots and the browser tests use, answers on every page."""

import pytest
from app import build_app
from starlette.testclient import TestClient
from states import STATES

PATHS = sorted({path for path, _ in STATES.values()})


@pytest.fixture(scope="module")
def example() -> TestClient:
    client = TestClient(build_app())
    client.post("/admin/login", data={"username": "admin", "password": "admin"})
    return client


@pytest.mark.parametrize("path", PATHS)
def test_every_page_answers(example, path):
    assert example.get(f"/admin/{path}").status_code == (404 if "9999" in path else 200)


def test_a_user_without_rights_sees_less(example):
    client = TestClient(build_app())
    client.post("/admin/login", data={"username": "editor", "password": "admin"})
    menus = [user.get("/admin/").text for user in (example, client)]
    assert ["/admin/author/list" in menu for menu in menus] == [True, True]
    assert ["/admin/user/list" in menu for menu in menus] == [True, False]
    assert client.get("/admin/book/create").status_code == 403
