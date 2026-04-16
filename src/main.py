import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.webhook.router import router as webhook_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)

app = FastAPI(
    title="AI Code Review + Auto Social Post",
    description="Tự động review code và đăng bài lên MXH sau mỗi commit",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router)


@app.get("/health")
async def health():
    return {"status": "ok"}
