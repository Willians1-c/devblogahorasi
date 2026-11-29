import os
import secrets
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, Header, HTTPException, status

from src.config import SQLITE_DB_PATH
from src.shared.database import init_db
from src.adapters.driven.sqlite_page_repository import SqlitePageRepository
from src.adapters.driven.sqlite_artifact_repository import SqliteArtifactRepository
from src.adapters.driven.local_storage_adapter import LocalStorageAdapter
from src.slices.generate_sources.service import GenerateSourcesService
from src.slices.compile_artifact.service import CompileArtifactService
from src.slices.manage_artifacts.service import ManageArtifactsService
from src.adapters.driving.router import router, set_dependencies


def _get_expected_api_key() -> str:
    return os.getenv("GENERATOR_API_KEY", "").strip()


def verify_api_key(x_api_key: str = Header(default="", alias="X-API-Key")) -> None:
    expected = _get_expected_api_key()
    if not expected:
        if os.getenv("ENVIRONMENT", "").lower() == "production":
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="GENERATOR_API_KEY no configurada",
            )
        return

    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key inválida o faltante",
        )


# Ensure database schema is initialized on load
init_db(SQLITE_DB_PATH)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("ENVIRONMENT", "").lower() == "production":
        api_key = _get_expected_api_key()
        if len(api_key) < 16:
            raise RuntimeError(
                "GENERATOR_API_KEY es obligatoria en producción (mínimo 16 caracteres)."
            )
    init_db(SQLITE_DB_PATH)
    yield


app = FastAPI(
    title="static_pages_generator",
    description="Hexagonal & Vertical Slice Static Page Generator Pipeline",
    version="2.0.0",
    lifespan=lifespan,
)

# Composition Root - Wire Dependencies
page_repo = SqlitePageRepository()
artifact_repo = SqliteArtifactRepository()
storage = LocalStorageAdapter()

generate_service = GenerateSourcesService(storage_port=storage)
compile_service = CompileArtifactService(
    storage_port=storage,
    artifact_repo=artifact_repo,
    build_repo=page_repo,
)
manage_service = ManageArtifactsService(
    artifact_repo=artifact_repo,
    page_repo=page_repo,
    storage=storage,
    generate_service=generate_service,
    compile_service=compile_service,
)

set_dependencies(
    page_repo=page_repo,
    artifact_repo=artifact_repo,
    generate_service=generate_service,
    compile_service=compile_service,
    manage_service=manage_service,
)

app.include_router(router, dependencies=[Depends(verify_api_key)])


@app.get("/health")
def health():
    return {"status": "ok", "service": "static_pages_generator"}


if __name__ == "__main__":
    import uvicorn
    from src.config import HOST, PORT
    uvicorn.run("src.main:app", host=HOST, port=PORT, reload=True)