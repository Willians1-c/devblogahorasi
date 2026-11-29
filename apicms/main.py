import os
import re

from apicms.controllers import analyticscontroller, authcontroller, blogcontroller
from apicms.database import init_db
from apicms.service.staticpageservice import (
    StaticPageGenerationError,
    StaticPageService,
)
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

app = FastAPI(
    title="WDB Developer Blog API (N-Layers)",
    version="1.0.0",
    description="API REST desacoplada en 4 capas (Controller, Service, Repository, Model)",
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://127.0.0.1:5500,http://localhost:5500,"
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:8001,http://localhost:8001",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(authcontroller.router)
app.include_router(blogcontroller.router)
app.include_router(analyticscontroller.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "apicms"}


@app.get("/api/v1/pages/{page_id}/content", response_class=HTMLResponse)
def get_static_page_content(page_id: str):
    if not re.fullmatch(r"^[A-Za-z0-9_-]{1,64}$", page_id):
        raise HTTPException(status_code=422, detail="page_id inválido")
    try:
        html = StaticPageService.fetch_page_content(page_id)
        return HTMLResponse(content=html)
    except StaticPageGenerationError as err:
        raise HTTPException(status_code=404, detail=str(err)) from err