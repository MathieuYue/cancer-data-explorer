"""App entry point. Run with:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

import psycopg2
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .db import close_pool

from .routers import cancer, indicators, server_health

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    close_pool()


app = FastAPI(title="Cancer Data Explorer API", version="0.1.0", lifespan=lifespan)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.exception_handler(psycopg2.Error)
async def db_error_handler(request: Request, exc: psycopg2.Error):
    return JSONResponse(status_code=500, content={"error": "database_error", "detail": str(exc).strip()})


app.include_router(server_health.router)
app.include_router(cancer.router)
app.include_router(indicators.router)



@app.get("/")
def root():
    return {"message": "API is running. See /docs for all routes."}
