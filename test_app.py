import os
import tempfile

os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(tempfile.mkdtemp(), "test.db")

import pytest
from fastapi.testclient import TestClient

from app import app, engine
from models import Base

client = TestClient(app)


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def product(name, **extra):
    res = client.post("/products/", json={"name": name, "description": "d", "price": 10, **extra})
    assert res.status_code == 200
    return res.json()["id"]


def user(name):
    res = client.post("/users/", json={"name": name, "email": f"{name}@example.com"})
    assert res.status_code == 200
    return res.json()["id"]


def buy(user_id, product_id):
    return client.post("/purchases/", json={"user_id": user_id, "product_id": product_id}).status_code


def recommended(user_id):
    return [p["name"] for p in client.get(f"/recommendations/{user_id}").json()]


def test_similar_users_outrank_overall_popularity():
    shared, popular, match = product("shared"), product("popular"), product("match")
    me, twin = user("me"), user("twin")
    buy(me, shared), buy(twin, shared), buy(twin, match)
    for name in ("a", "b", "c"):
        buy(user(name), popular)
    assert recommended(me) == ["match", "popular"]


def test_new_user_gets_most_popular_first():
    product("unsold")
    hit = product("hit")
    buy(user("someone"), hit)
    assert recommended(user("newbie")) == ["hit", "unsold"]


def test_out_of_stock_is_not_recommended_or_sold():
    gone = product("gone", in_stock=False)
    me = user("me")
    assert recommended(me) == []
    assert buy(me, gone) == 409


def test_bad_input():
    me, item = user("me"), product("item")
    assert client.post("/users/", json={"name": "me", "email": "other@example.com"}).status_code == 409
    assert buy(999, item) == 404
    assert buy(me, 999) == 404
    assert client.get("/recommendations/999").status_code == 404
    assert client.post("/products/", json={"name": "x", "description": "d", "price": -1}).status_code == 422
