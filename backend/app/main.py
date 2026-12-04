import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.campaigns import router as campaigns_router
from app.api.insights import router as insights_router
from app.api.plans import router as plans_router
from app.config import settings
from app.database import build_database, connect

# Show our INFO messages (e.g. the mock request bodies) in the terminal; Python hides them by default
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """On startup, rebuild the database from the two data files."""
    conn = connect(settings.database_file)
    build_database(conn, settings.data_path, settings.eur_usd_rate)
    conn.close()
    yield


app = FastAPI(title="adlens", lifespan=lifespan)

# Let the React dev server (Vite, port 5173) call this API from the browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(campaigns_router)
app.include_router(plans_router)
app.include_router(insights_router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
