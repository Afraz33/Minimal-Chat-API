from fastapi import FastAPI
from routes.main import api_router


app = FastAPI(title="License API")

app.include_router(api_router)
