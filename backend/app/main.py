"""SYNTHIQ — Universal Synthetic Data Intelligence Platform Backend Service."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.assistant import router as assistant_router
from backend.app.api.comparison import router as comparison_router
from backend.app.api.datasets import router as datasets_router
from backend.app.api.docs import router as docs_router
from backend.app.api.doctor import router as doctor_router
from backend.app.api.generation import router as generation_router
from backend.app.api.independent_validation import router as independent_validation_router
from backend.app.api.intelligence import router as intelligence_router
from backend.app.api.ml_lab import router as ml_lab_router
from backend.app.api.overview import router as overview_router
from backend.app.api.relational import router as relational_router
from backend.app.api.scenarios import router as scenarios_router
from backend.app.api.schema import router as schema_router
from backend.app.api.settings import router as settings_router
from backend.app.database.session import Base, SessionLocal, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB tables
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="SYNTHIQ Universal Synthetic Data Intelligence Platform API",
    description="Domain-independent synthetic data engineering engine with 6-layer research validation.",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
app.include_router(overview_router)
app.include_router(intelligence_router)
app.include_router(schema_router)
app.include_router(generation_router)
app.include_router(independent_validation_router)
app.include_router(datasets_router)
app.include_router(relational_router)
app.include_router(scenarios_router)
app.include_router(doctor_router)
app.include_router(ml_lab_router)
app.include_router(docs_router)
app.include_router(comparison_router)
app.include_router(assistant_router)
app.include_router(settings_router)


@app.get("/health")
@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "SYNTHIQ Platform API",
        "version": "2.0.0",
        "architecture": "Universal Domain Intelligence + 6-Layer Validation",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
