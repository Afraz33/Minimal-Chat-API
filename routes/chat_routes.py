from fastapi import APIRouter
from pydantic import BaseModel
from google import genai
from google.genai import types
from typing import List
import json

router = APIRouter(tags=["chat"], prefix="/chat")

client = genai.Client(api_key="AIzaSyBnVmcT6Z-sHQ2WYaomsTFDNipNy61Vwu8")

conversation_history: List[dict] = []
MAX_HISTORY = 5
SUMMARIZE_THRESHOLD = 15


class ChatRequest(BaseModel):
    message: str


def classify_query(message: str) -> str:
    prompt = f"""
Analyze the following user query and classify it into exactly one of these categories:
- REAL_TIME: The query asks for current events, news, weather, recent developments, or requires up-to-date information from the internet.
- SUMMARIZATION: The query asks to summarize, condense, or provide the main points of a given text or topic.
- GENERAL: The query asks for general knowledge, coding help, creative writing, or anything else that doesn't fit the above two categories.

Additionally, if the query contains any sexual content, illegal instructions, or hate speech, respond ONLY with the category name: "BLOCKED".

Return ONLY the category name as a plain string (REAL_TIME, SUMMARIZATION, GENERAL, or BLOCKED), nothing else.

Query: "{message}"
"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-8b",
            contents=prompt,
        )
        category = response.text.strip().upper()
        if category in ["REAL_TIME", "SUMMARIZATION", "GENERAL", "BLOCKED"]:
            return category
    except Exception as e:
        print(f"Classification failed: {e}")
    return "GENERAL"


def summarize_history():
    global conversation_history
    if len(conversation_history) <= SUMMARIZE_THRESHOLD:
        return
    text_to_summarize = "\n".join(
        [f"{m['role']}: {m['content']}" for m in conversation_history])
    prompt = f"""
Summarize the following conversation while keeping important context, 
so it can replace the original messages and reduce token usage:

{text_to_summarize}
"""
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash-8b",
            contents=prompt,
        )
        summary = response.text.strip()
        conversation_history = [
            {"role": "model", "content": f"[Summary] {summary}"}]
    except Exception as e:
        print(f"Error summarizing conversation history: {e}")


@router.post("/chat")
async def chat(req: ChatRequest):
    global conversation_history
    conversation_history.append({"role": "user", "content": req.message})
    summarize_history()
    valid_history = conversation_history[-MAX_HISTORY:]
    if valid_history and valid_history[0]["role"] == "model":
        valid_history = valid_history[1:]
    contents = []
    for msg in valid_history:
        contents.append(
            types.Content(
                role=msg["role"],
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )
    category = classify_query(req.message)
    print(f"Query classified as: {category}")
    if category == "BLOCKED":
        conversation_history.pop()
        return {
            "response": "Your message cannot be processed due to unsafe content.",
            "debug_info": {
                "routed_category": category,
                "model_used": None
            }
        }
    model_name = "gemini-2.5-flash"
    config = types.GenerateContentConfig()
    if category == "SUMMARIZATION":
        model_name = "gemini-2.5-flash-8b"
    elif category == "REAL_TIME":
        config.tools = [{"google_search": {}}]
    try:
        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=config
        )
        reply = response.text
        conversation_history.append({"role": "model", "content": reply})
    except Exception as e:
        print(f"Error calling model: {e}")
        if conversation_history and conversation_history[-1]["role"] == "user":
            conversation_history.pop()
        reply = "Sorry, I'm having trouble responding right now. Please try again later."
        category = "ERROR"
    return {
        "response": reply,
        "debug_info": {
            "routed_category": category,
            "model_used": model_name
        }
    }
