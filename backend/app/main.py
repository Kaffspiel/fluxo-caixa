from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import init_db
from app.routes import categories, transactions, goals, reports, whatsapp


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Fluxo de Caixa", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(goals.router)
app.include_router(reports.router)
app.include_router(whatsapp.router)

try:
    app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
except Exception:
    pass


@app.get("/api/health")
async def health():
    return {"status": "ok"}
