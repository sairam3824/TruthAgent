from __future__ import annotations

import logging
import orjson
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import StreamingResponse
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from src.core.config import get_settings
from src.models import BenchmarkRunRequest, VerifyRequest
from src.services.data_store import (
    load_benchmark_artifact,
    load_benchmark_history,
    load_cases,
    load_cases_by_id,
    load_leaderboard,
)
from src.services.benchmark import BenchmarkService
from src.services.verification import VerificationService


logging.basicConfig(level=getattr(logging, get_settings().log_level.upper(), logging.INFO))
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    load_cases()
    load_cases_by_id()
    load_leaderboard()
    load_benchmark_history()
    yield


settings = get_settings()
app = FastAPI(
    title="TruthAgent API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
)
service = VerificationService()
benchmark_service = BenchmarkService(service)

app.add_middleware(ProxyHeadersMiddleware, trusted_hosts="*")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.get("/api/health")
async def health() -> dict:
    return {
        "status": "ok",
        "environment": settings.app_env,
        "docs_enabled": settings.docs_enabled,
    }


@app.get("/api/ready")
async def readiness() -> dict:
    cases = load_cases()
    history = load_benchmark_history()
    return {
        "status": "ready",
        "cases_loaded": len(cases),
        "benchmark_history_entries": len(history),
    }


@app.get("/api/cases")
async def list_cases():
    return load_cases()


@app.get("/api/cases/{case_id}")
async def get_case(case_id: str):
    case = load_cases_by_id().get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@app.get("/api/leaderboard")
async def leaderboard():
    return load_leaderboard()


@app.post("/api/benchmark/run")
async def run_benchmark(request: BenchmarkRunRequest):
    return await benchmark_service.run(request)


@app.post("/api/benchmark/run/stream")
async def run_benchmark_stream(request: BenchmarkRunRequest):
    async def iterator():
        async for event in benchmark_service.stream(request):
            yield orjson.dumps(event.model_dump(mode="json")) + b"\n"

    return StreamingResponse(iterator(), media_type="application/x-ndjson")


@app.get("/api/benchmark/history")
async def benchmark_history():
    return load_benchmark_history()


@app.get("/api/benchmark/history/{run_id}")
async def benchmark_history_detail(run_id: str):
    artifact = load_benchmark_artifact(run_id)
    if artifact is None:
        raise HTTPException(status_code=404, detail="Benchmark run not found")
    return artifact


@app.post("/api/verify")
async def verify(request: VerifyRequest):
    if not request.question and not request.case_id:
        raise HTTPException(status_code=422, detail="Provide either question or case_id")
    return await service.run(question=request.question or "", case_id=request.case_id, deep_verify=request.deep_verify)


@app.post("/api/verify/stream")
async def verify_stream(request: VerifyRequest):
    if not request.question and not request.case_id:
        raise HTTPException(status_code=422, detail="Provide either question or case_id")
    return StreamingResponse(
        service.stream(question=request.question or "", case_id=request.case_id, deep_verify=request.deep_verify),
        media_type="application/x-ndjson",
    )
