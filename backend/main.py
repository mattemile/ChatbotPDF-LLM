import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .database import engine, Base
from .routers import chat, pdfs, cache, health, sessions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("chatbotmvp")

#Crea tabelle
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="API",
    description="Backend API Chatbot PDF",
    version="1.0.0",
    docs_url="/docs"
)

#CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

#init router
app.include_router(chat.router)
app.include_router(pdfs.router)
app.include_router(cache.router)
app.include_router(health.router)
app.include_router(sessions.router)
logger.info("API avviata - routers caricati")

@app.get("/")
async def root():
    return {"message": "API v1.0.0", "docs": "/docs"}
