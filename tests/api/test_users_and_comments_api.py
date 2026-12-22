import pytest

pytestmark = pytest.mark.api


def test_list_users_returns_10(api):
    r = api.get("/users")
    assert r.status_code == 200
    assert len(r.json()) == 10


def test_user_schema(api):
    user = api.get("/users/1").json()
    assert {"id", "name", "username", "email", "address", "company"} <= user.keys()
    assert "@" in user["email"]
    assert {"street", "city", "zipcode"} <= user["address"].keys()


def test_comments_for_post_have_valid_emails(api):
    r = api.get("/posts/1/comments")
    assert r.status_code == 200
    comments = r.json()
    assert len(comments) > 0
    assert all(c["postId"] == 1 for c in comments)
    assert all("@" in c["email"] for c in comments)
