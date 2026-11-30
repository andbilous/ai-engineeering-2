"""What already works in the starter. These tests are green from the start and must stay green."""
from conftest import KEY, PRODUCT


def test_products_list(client):
    r = client.get("/api/products")
    assert r.status_code == 200
    assert len(r.json()) == 50


def test_describe_returns_text(client, fake_llm):
    r = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY)
    assert r.status_code == 200
    body = r.json()
    assert body["description"].startswith("Опис №1")
    assert body["cached"] is False
    assert fake_llm.calls == 1


def test_empty_name_is_422(client):
    r = client.post("/api/describe", json={"product": {"name": "   "}}, headers=KEY)
    assert r.status_code == 422


def test_provider_error_is_502(client, fake_llm):
    fake_llm.fail = True
    r = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY)
    assert r.status_code == 502
