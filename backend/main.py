"""ForgePulse API · çalıştırma: uv run fastapi dev"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.adapters.sim import MockSAP, SimMES
from backend.config import get_settings
from backend.db import init_db
from backend.routes.api import router
from backend.services.risk import RiskEngine
from backend.state import AppState

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    s = get_settings()
    init_db()
    engine = RiskEngine(SimMES(s.sim_dir), MockSAP(s.sim_dir), s.model_dir, feature_cache=s.sim_dir / "features.parquet")
    start = s.demo_start_h if s.demo_start_h is not None else engine.pick_demo_hour()
    app.state.fp = AppState(engine=engine, demo_start_h=start, h=start)
    logging.getLogger("forgepulse").info("Demo saati: %s (h=%s)", engine.ts(start), start)
    yield


app = FastAPI(title="ForgePulse · XAI Destekli Duruş Tahmini", version="3.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=list(get_settings().cors_origins),
                   allow_methods=["GET", "POST"], allow_headers=["*"])
app.include_router(router)
