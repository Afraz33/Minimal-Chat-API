# file: routes/image_pipeline_queue.py

from fastapi import APIRouter, UploadFile, File
from pydantic import BaseModel
from typing import List
from uuid import uuid4
from PIL import Image
import shutil
import redis
import json
import os
from schemas import ImageResult
import asyncio

router = APIRouter(tags=["image"], prefix="/image")

r = redis.Redis(host="localhost", port=6379, db=0, decode_responses=True)
UPLOAD_FOLDER = "uploaded_images"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
MAX_WORKERS = 3


@router.post("/upload")
async def upload_images(files: List[UploadFile] = File(...)):
    task_ids = []
    for file in files:
        task_id = str(uuid4())
        file_path = os.path.join(UPLOAD_FOLDER, f"{task_id}_{file.filename}")
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        task_data = {"task_id": task_id, "path": file_path}
        r.rpush("image_tasks", json.dumps(task_data))
        task_ids.append(task_id)
    return {"task_ids": task_ids, "status": "queued"}


@router.get("/result/{task_id}")
async def get_result(task_id: str):
    res = r.get(f"image_result:{task_id}")
    if res:
        return json.loads(res)
    return {"status": "processing"}


def detect_objects(image: Image.Image) -> List[str]:
    return ["laptop", "mouse"]


def generate_description(objects: List[str]) -> str:
    return f"A modern workspace setup with {', '.join(objects)}."


def search_purchase_links(description: str) -> List[str]:
    keywords = description.replace(" ", "+")
    return [
        f"https://www.amazon.com/s?k={keywords}",
        f"https://www.ebay.com/sch/i.html?_nkw={keywords}"
    ]


def process_task(task: dict):
    image = Image.open(task["path"])
    objects = detect_objects(image)
    description = generate_description(objects)
    links = search_purchase_links(description)
    result = {
        "task_id": task["task_id"],
        "objects_detected": objects,
        "description": description,
        "purchase_links": links
    }
    r.set(f"image_result:{task['task_id']}", json.dumps(result))


async def worker_loop():
    loop = asyncio.get_event_loop()
    while True:
        task_json = r.blpop("image_tasks", timeout=1)
        if task_json:
            _, task_data = task_json
            task = json.loads(task_data)
            await loop.run_in_executor(None, process_task, task)
        else:
            await asyncio.sleep(0.1)


def start_workers():
    for _ in range(MAX_WORKERS):
        asyncio.create_task(worker_loop())
