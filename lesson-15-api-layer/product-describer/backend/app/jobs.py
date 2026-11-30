"""Background generation of descriptions for a whole catalog.

TODO 6 (batch). 50 products × 3–5 seconds is minutes: an HTTP request cannot wait that long, and the browser
or a proxy will cut it off. So POST /api/batch answers 202 with job_id at once, the work runs in the background,
and the UI asks GET /api/jobs/{id} every second.

Job state lives in Redis as JSON under f"job:{job_id}" (TTL, for example, a day):
    {"status": "queued" | "running" | "done" | "failed", "total": N, "done": k, "results": [...]}
results: one item per product, {"id": ..., "description": ..., "cached": bool} or {"id": ..., "error": "..."}.
One failed product must not fail the whole job: write its error and go on.

run_batch goes through the same cache as POST /api/describe (TODO 4): a repeated batch of the same catalog
should finish almost instantly and cost nothing.

Run it with BackgroundTasks (app/main.py): background_tasks.add_task(run_batch, job_id, products, llm).
Think about it and write the answer in README: what happens to a running job if you restart uvicorn?
Docs: https://fastapi.tiangolo.com/tutorial/background-tasks/
"""
import json  # noqa: F401
import uuid  # noqa: F401

from app.cache import get_redis  # noqa: F401
from app.schemas import Product

JOB_TTL = 24 * 3600


async def create_job(total: int) -> str:
    """Write {"status": "queued", ...} and return job_id."""
    raise NotImplementedError("TODO 6: app/jobs.py create_job")


async def get_job(job_id: str) -> dict | None:
    raise NotImplementedError("TODO 6: app/jobs.py get_job")


async def run_batch(job_id: str, products: list[Product], llm) -> None:
    """running → for each product: cache or model, update done and results → done (or failed)."""
    raise NotImplementedError("TODO 6: app/jobs.py run_batch")
