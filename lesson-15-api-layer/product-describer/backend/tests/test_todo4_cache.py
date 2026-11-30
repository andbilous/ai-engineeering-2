"""TODO 4: Redis cache."""
from conftest import KEY, PRODUCT

from app.cache import cache_key
from app.schemas import Product


def test_key_ignores_attribute_order_and_spaces():
    a = Product(name="Термос Тиса", attributes={"колір": "хакі", "об'єм_л": 0.5})
    b = Product(name="  Термос Тиса ", attributes={"об'єм_л": 0.5, "колір": "хакі"})
    assert cache_key(a, "m", "v1") == cache_key(b, "m", "v1")


def test_key_depends_on_model_and_prompt_version():
    p = Product(name="Термос Тиса")
    assert cache_key(p, "m", "v1") != cache_key(p, "m", "v2"), "після зміни промпту ключ має змінитись"
    assert cache_key(p, "m1", "v1") != cache_key(p, "m2", "v1")


def test_second_request_comes_from_cache(client, fake_llm):
    first = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).json()
    second = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).json()
    assert second["cached"] is True
    assert second["description"] == first["description"]
    assert fake_llm.calls == 1, "другий однаковий запит не має йти в модель"


def test_fresh_skips_cache_and_overwrites_it(client, fake_llm):
    client.post("/api/describe", json={"product": PRODUCT}, headers=KEY)
    fresh = client.post("/api/describe", json={"product": PRODUCT, "fresh": True}, headers=KEY).json()
    assert fresh["cached"] is False and fake_llm.calls == 2
    after = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).json()
    assert after["description"] == fresh["description"], "fresh має перезаписати кеш новим текстом"


def test_errors_are_not_cached(client, fake_llm):
    fake_llm.fail = True
    assert client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).status_code == 502
    fake_llm.fail = False
    r = client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).json()
    assert r["cached"] is False
