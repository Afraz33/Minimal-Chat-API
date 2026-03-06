from fastapi import APIRouter
from pydantic import BaseModel
from google import genai
from google.genai import types
from typing import List

router = APIRouter(tags=["summarization"], prefix="/summarize")

client = genai.Client(api_key="YOUR_GEMINI_API_KEY")

MAX_CHUNK_SIZE = 2000  # characters per chunk


class SummaryRequest(BaseModel):
    text: str


class SummaryResponse(BaseModel):
    summary: str
    chunk_summaries: List[str]
    refinements: List[str] = []


def chunk_text(text: str, max_chunk_size: int = MAX_CHUNK_SIZE) -> List[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chunk_size
        chunks.append(text[start:end])
        start = end
    return chunks


def gemini_summarize(text: str) -> str:
    """
    Call Gemini 2.5 Flash API using a simple user role prompt.
    """
    contents = [
        types.Content(
            role="user",
            parts=[text]  # just pass the text as a list element
        )
    ]
    prompt = f"Please summarize the following text:\n{text}"
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-8b",
            contents=contents,
        )
        return response.text.strip()
    except Exception as e:
        print(f"Error summarizing chunk: {e}")
        return "[Error summarizing chunk]"


@router.post("/", response_model=SummaryResponse)
async def summarize(req: SummaryRequest):
    text = req.text
    if not text:
        return SummaryResponse(summary="", chunk_summaries=[], refinements=[])

    chunks = chunk_text(text)
    chunk_summaries = [gemini_summarize(c) for c in chunks]

    # Combine summaries into a final summary
    combined_summary = gemini_summarize(" ".join(chunk_summaries))

    return SummaryResponse(
        summary=combined_summary,
        chunk_summaries=chunk_summaries,
        refinements=[]
    )
