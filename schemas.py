from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from typing import Generic, TypeVar, Optional

T = TypeVar("T")


class TextRequest(BaseModel):
    text: str


class APIResponse(BaseModel, Generic[T]):
    statusCode: int
    message: str
    data: Optional[T] = None


class SummaryRequest(BaseModel):
    text: str = None
    session_id: str = None
    instructions: str = None


class SummaryResponse(BaseModel):
    summary: str
    session_id: str
    chunk_summaries: List[str] = None
    refinements: List[Dict] = None


class ImageResult(BaseModel):
    task_id: str
    objects_detected: List[str]
    description: str
    purchase_links: List[str]

    class Config:
        from_attributes = True
