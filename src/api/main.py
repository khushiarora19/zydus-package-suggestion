"""Start the app: load the data once, add the endpoints, serve the web page."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.api.routes import router
from src.engine.index import build_index
from src.engine.loader import load_catalog

STATIC = Path(__file__).resolve().parents[2] / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    catalog = load_catalog()
    app.state.catalog = catalog
    app.state.index = build_index(catalog.packages + catalog.profiles)
    yield


app = FastAPI(title="Smart Package Recommendation", lifespan=lifespan)
app.include_router(router)
app.mount("/", StaticFiles(directory=STATIC, html=True))  # keep last
