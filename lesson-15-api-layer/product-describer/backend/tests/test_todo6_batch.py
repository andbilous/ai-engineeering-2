"""TODO 6: background batch with job status."""
from conftest import KEY, not_todo

IDS = ["P-001", "P-002", "P-003", "P-004", "P-005"]


def test_batch_returns_202_and_finishes(client, fake_llm):
    r = client.post("/api/batch", json={"product_ids": IDS}, headers=KEY)
    not_todo(r, 6)
    assert r.status_code == 202
    job_id = r.json()["job_id"]
    # TestClient runs BackgroundTasks before returning, so the job is already finished here.
    job = client.get(f"/api/jobs/{job_id}", headers=KEY).json()
    assert job["status"] == "done"
    assert len(job["results"]) == len(IDS)
    assert fake_llm.calls == len(IDS)


def test_repeated_batch_uses_cache(client, fake_llm):
    not_todo(client.post("/api/batch", json={"product_ids": IDS}, headers=KEY), 6)
    r = client.post("/api/batch", json={"product_ids": IDS}, headers=KEY)
    job = client.get(f"/api/jobs/{r.json()['job_id']}", headers=KEY).json()
    assert fake_llm.calls == len(IDS), "повторний batch має брати все з кешу"
    assert all(item["cached"] for item in job["results"])


def test_one_failure_does_not_fail_the_job(client, fake_llm):
    fake_llm.fail = True
    r = client.post("/api/batch", json={"product_ids": IDS[:2]}, headers=KEY)
    not_todo(r, 6)
    job = client.get(f"/api/jobs/{r.json()['job_id']}", headers=KEY).json()
    assert job["status"] in ("done", "failed")
    assert all("error" in item for item in job["results"])


def test_unknown_job_is_404(client):
    r = client.get("/api/jobs/no-such-job", headers=KEY)
    not_todo(r, 6)
    assert r.status_code == 404


def test_unknown_product_is_404(client):
    r = client.post("/api/batch", json={"product_ids": ["P-999"]}, headers=KEY)
    not_todo(r, 6)
    assert r.status_code == 404
