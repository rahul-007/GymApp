import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from . import logging_setup
from .config import settings
from .db import init_db
from .routers import account, ai, auth, exercises, library, nutrition, profile, reports


logging_setup.setup_logging()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    logging.getLogger("app").info("startup complete", extra={"extra_fields": {"ai_enabled": settings.ai_enabled}})
    yield


app = FastAPI(title="AI Fitness Companion API", lifespan=lifespan)
logging_setup.install(app)
app.include_router(auth.router)
app.include_router(account.router)
app.include_router(profile.router)
app.include_router(library.router)
app.include_router(exercises.router)
app.include_router(nutrition.router)
app.include_router(ai.router)
app.include_router(reports.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/status")
def status():
    return {"ai_enabled": settings.ai_enabled and bool(settings.groq_api_key)}
