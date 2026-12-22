import pytest

pytestmark = pytest.mark.api


@pytest.mark.smoke
def test_list_posts_returns_100(api):
    r = api.get("/posts")
    assert r.status_code == 200
    assert len(r.json()) == 100


@pytest.mark.parametrize("post_id", [1, 50, 100])
def test_get_post_by_id(api, post_id):
    r = api.get(f"/posts/{post_id}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == post_id
    assert {"userId", "title", "body"} <= body.keys()


def test_unknown_post_returns_404(api):
    assert api.get("/posts/9999").status_code == 404


def test_create_post(api):
    payload = {"title": "hello", "body": "world", "userId": 1}
    r = api.post("/posts", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "hello"
    assert "id" in body


def test_update_post(api):
    r = api.put("/posts/1", json={"id": 1, "title": "new", "body": "b", "userId": 1})
    assert r.status_code == 200
    assert r.json()["title"] == "new"


def test_delete_post(api):
    assert api.delete("/posts/1").status_code == 200


def test_filter_posts_by_user(api):
    r = api.get("/posts", params={"userId": 1})
    assert r.status_code == 200
    posts = r.json()
    assert posts, "expected at least one post"
    assert all(p["userId"] == 1 for p in posts)
