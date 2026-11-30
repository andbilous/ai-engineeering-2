"""TODO 5: 10 requests per minute per key."""
from conftest import PRODUCT

from app.ratelimit import RATE_LIMIT


def test_limit_gives_429_with_retry_after(client):
    h = {"X-API-Key": "dev-key-2"}
    codes = [client.post("/api/describe", json={"product": PRODUCT}, headers=h).status_code for _ in range(RATE_LIMIT)]
    assert codes == [200] * RATE_LIMIT
    r = client.post("/api/describe", json={"product": PRODUCT}, headers=h)
    assert r.status_code == 429, f"запит №{RATE_LIMIT + 1} має отримати 429"
    retry = int(r.headers.get("Retry-After", "0"))
    assert 1 <= retry <= 60, "429 має мати заголовок Retry-After у секундах"


def test_limit_is_per_key(client):
    for _ in range(RATE_LIMIT + 1):
        client.post("/api/describe", json={"product": PRODUCT}, headers={"X-API-Key": "dev-key-2"})
    r = client.post("/api/describe", json={"product": PRODUCT}, headers={"X-API-Key": "dev-key-3"})
    assert r.status_code == 200, "ліміт одного ключа не має блокувати інший"


def test_stream_is_limited_too(client):
    h = {"X-API-Key": "dev-key-3"}
    for _ in range(RATE_LIMIT):
        client.post("/api/describe", json={"product": PRODUCT}, headers=h)
    r = client.post("/api/describe/stream", json={"product": PRODUCT}, headers=h)
    assert r.status_code == 429, "стрім теж рахується в ліміт, і 429 має прийти до початку стріму"
