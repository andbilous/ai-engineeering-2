"""Pydantic schemas of the API. Ready, do not change.

FastAPI validates every request against these classes, so an empty product name or an unknown field type
gets 422 before your code runs.
"""
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
AttrValue = str | int | float | bool


class Product(BaseModel):
    id: str | None = None
    name: Name
    category: str | None = None
    attributes: dict[str, AttrValue] = Field(default_factory=dict, max_length=30)


class DescribeRequest(BaseModel):
    product: Product
    fresh: bool = Field(False, description="«Ще варіант»: згенерувати заново, не беручи відповідь з кешу")


class Usage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0


class DescribeResponse(BaseModel):
    description: str
    cached: bool = False
    model: str
    usage: Usage | None = None


class BatchRequest(BaseModel):
    product_ids: list[str] = Field(min_length=1, max_length=50)


class JobAccepted(BaseModel):
    job_id: str
