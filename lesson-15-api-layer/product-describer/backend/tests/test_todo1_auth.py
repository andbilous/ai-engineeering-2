"""TODO 1: X-API-Key."""
from conftest import KEY, PRODUCT


def test_no_key_is_401(client):
    r = client.post("/api/describe", json={"product": PRODUCT})
    assert r.status_code == 401, "запит без X-API-Key має отримати 401 (app/deps.py require_api_key)"


def test_unknown_key_is_401(client):
    r = client.post("/api/describe", json={"product": PRODUCT}, headers={"X-API-Key": "stolen-key"})
    assert r.status_code == 401, "ключ не з API_KEYS має отримати 401"


def test_valid_key_passes(client):
    assert client.post("/api/describe", json={"product": PRODUCT}, headers=KEY).status_code == 200
