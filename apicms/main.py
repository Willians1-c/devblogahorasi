from apicms.controllers import authcontroller, blogcontroller
from apicms.database import init_db
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="WDB Developer Blog API (N-Layers)",
    version="1.0.0",
    description="API REST desacoplada en 4 capas (Controller, Service, Repository, Model)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

app.include_router(authcontroller.router)
app.include_router(blogcontroller.router)