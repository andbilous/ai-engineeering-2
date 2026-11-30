"""API of the product description generator. The admin panel (../frontend) calls it through /api/*.

    cd backend && uvicorn app.main:app --reload --port 8000      # docs: http://127.0.0.1:8000/docs
"""
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException

ROOT = Path(__file__).resolve().parents[2]  # product-describer/
load_dotenv(ROOT / ".env")

from app import llm as llm_module  # noqa: E402
from app.deps import get_llm  # noqa: E402
from app.llm import LLMError  # noqa: E402
from app.schemas import BatchRequest, DescribeRequest, DescribeResponse, Product  # noqa: E402

DATA = Path(os.getenv("PRODUCTS_PATH", ROOT / "data" / "products.jsonl"))
PRODUCTS = {p["id"]: Product(**p) for p in map(json.loads, DATA.read_text(encoding="utf-8").splitlines()) if p}

app = FastAPI(title="Генератор описів товарів")


def not_implemented():
    raise HTTPException(status_code=501, detail="Ще не реалізовано")


@app.get("/api/health")
def health():
    return {"ok": True, "model": llm_module.MODEL}


@app.get("/api/products", response_model=list[Product])
def products():
    return list(PRODUCTS.values())


@app.post("/api/describe", response_model=DescribeResponse)
async def describe(req: DescribeRequest, llm=Depends(get_llm)):
    try:
        result = llm.describe(req.product)
    except LLMError as e:
        raise HTTPException(status_code=502, detail=f"Модель недоступна: {e}")
    return DescribeResponse(description=result.text, cached=False, model=llm_module.MODEL, usage=result.usage or None)


@app.post("/api/describe/stream")
async def describe_stream(req: DescribeRequest):
    not_implemented()


@app.post("/api/batch")
async def batch(req: BatchRequest):
    not_implemented()


@app.get("/api/jobs/{job_id}")
async def job_status(job_id: str):
    not_implemented()
