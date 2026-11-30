"""API of the product description generator. The frontend (../frontend) calls it through /api/*.

    cd backend && uvicorn app.main:app --reload --port 8000      # docs: http://127.0.0.1:8000/docs

What works now: GET /api/products and a naive POST /api/describe (no auth, a sync model call inside async def,
no cache, no limit).
Endpoints that are not written yet answer 501 with the TODO number, and the UI shows it instead of failing.
"""
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException  # noqa: F401  (BackgroundTasks: TODO 6)

ROOT = Path(__file__).resolve().parents[2]  # product-describer/
load_dotenv(ROOT / ".env")

from app import llm as llm_module  # noqa: E402
from app.deps import get_llm, require_api_key  # noqa: E402
from app.llm import LLMError  # noqa: E402
from app.ratelimit import rate_limited  # noqa: E402
from app.schemas import BatchRequest, DescribeRequest, DescribeResponse, Product  # noqa: E402

DATA = Path(os.getenv("PRODUCTS_PATH", ROOT / "data" / "products.jsonl"))
PRODUCTS = {p["id"]: Product(**p) for p in map(json.loads, DATA.read_text(encoding="utf-8").splitlines()) if p}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # TODO 2 (async): create the model client once, before the first request, and close it on shutdown:
    #     app.state.llm = llm_module.LLM()
    #     yield
    #     await app.state.llm.aclose()
    yield


app = FastAPI(title="Генератор описів товарів", lifespan=lifespan)


def todo(n: int, where: str):
    raise HTTPException(status_code=501, detail={"todo": n, "where": where, "message": f"Ще не реалізовано: TODO {n}"})


@app.get("/api/health")
def health():
    return {"ok": True, "model": llm_module.MODEL}


@app.get("/api/products", response_model=list[Product])
def products():
    return list(PRODUCTS.values())


@app.post("/api/describe", response_model=DescribeResponse)
async def describe(req: DescribeRequest, api_key: str = Depends(rate_limited), llm=Depends(get_llm)):
    # TODO 2: the endpoint is `async def`, but llm.describe below is synchronous. While it waits for OpenRouter,
    # the whole event loop waits with it, and the server serves requests one at a time. Check it on the
    # «Перевірки» tab: 5 parallel requests take as long as 5 sequential ones. After TODO 2: `await llm.describe(...)`.
    # TODO 4: unless req.fresh, look into the cache and return cached=True on a hit;
    #         after a successful model call write the answer with cache_set.
    try:
        result = llm.describe(req.product)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=f"Модель недоступна: {e}")
    return DescribeResponse(description=result.text, cached=False, model=llm_module.MODEL, usage=result.usage or None)


@app.post("/api/describe/stream")
async def describe_stream(req: DescribeRequest, api_key: str = Depends(rate_limited), llm=Depends(get_llm)):
    # TODO 3 (stream). The manager stares at an empty card for 4 seconds; with a stream the first words
    # appear almost at once. Answer with Server-Sent Events (media type text/event-stream):
    #     event: token   data: {"text": "..."}        for every piece from llm.stream(req.product)
    #     event: done    data: {"cached": false}       at the end
    #     event: error   data: {"message": "..."}      on LLMError: status 200 has already been sent,
    #                                                  so the error can only travel inside the stream
    # The data field is JSON so that line breaks in the text do not break the event format.
    # In FastAPI ≥ 0.135 the endpoint itself becomes the generator:
    #     from fastapi.sse import EventSourceResponse, ServerSentEvent
    #     @app.post("/api/describe/stream", response_class=EventSourceResponse)
    #     async def describe_stream(...):
    #         ... yield ServerSentEvent(event="token", data={"text": piece})
    # Once the body runs, status 200 is already sent: that is why auth and the limit live in dependencies.
    # The frontend uses POST + fetch, not EventSource: EventSource cannot send the X-API-Key header.
    # Docs: https://fastapi.tiangolo.com/tutorial/server-sent-events/
    todo(3, "app/main.py describe_stream, app/llm.py LLM.stream")


@app.post("/api/batch", status_code=202)
async def batch(req: BatchRequest, background_tasks: BackgroundTasks, api_key: str = Depends(rate_limited),
                llm=Depends(get_llm)):
    # TODO 6 (batch): unknown product_ids → 404; create_job, background_tasks.add_task(run_batch, ...),
    # return {"job_id": ...} at once. The whole batch counts as one request for the limit.
    todo(6, "app/main.py batch, app/jobs.py")


@app.get("/api/jobs/{job_id}")
async def job_status(job_id: str, api_key: str = Depends(require_api_key)):
    # TODO 6: get_job(job_id) or 404.
    todo(6, "app/main.py job_status, app/jobs.py")
