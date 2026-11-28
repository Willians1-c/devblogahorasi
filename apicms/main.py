import os

from apicms.controllers import analyticscontroller, authcontroller, blogcontroller
from apicms.database import init_db
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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