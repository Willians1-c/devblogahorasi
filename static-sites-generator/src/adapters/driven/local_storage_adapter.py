import re
from pathlib import Path
from typing import Tuple, Optional
from src.config import STORAGE_DIR, SOURCES_DIR
from src.shared.file_storage import save_bytes, read_bytes, verify_file_integrity, calculate_sha256

_PAGE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def _validate_page_id(page_id: str) -> None:
    if not page_id or not _PAGE_ID_RE.fullmatch(page_id):
        raise ValueError(f"page_id inválido: {page_id!r}")


def _resolve_within(base_dir: Path, *parts: str) -> Path:
    base_resolved = base_dir.resolve()
    target = base_resolved.joinpath(*parts).resolve()
    if target == base_resolved or not target.is_relative_to(base_resolved):
        raise ValueError("Intento de path traversal bloqueado")
    return target


class LocalStorageAdapter:
    def __init__(self, storage_dir: Path = STORAGE_DIR, sources_dir: Path = SOURCES_DIR):
        self.storage_dir = storage_dir.resolve()
        self.sources_dir = sources_dir.resolve()

    def save_source_file(self, page_id: str, relative_path: str, content: str) -> str:
        _validate_page_id(page_id)
        target_path = _resolve_within(self.sources_dir, page_id, relative_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(content)
        return str(target_path)

    def save_artifact(self, page_id: str, filename: str, content: bytes) -> Tuple[str, str, int]:
        """
        Saves the artifact bytes to storage_dir / page_id / filename.
        Returns: (file_path, checksum_sha256, size_bytes)
        """
        _validate_page_id(page_id)
        target_path = _resolve_within(self.storage_dir, page_id, filename)
        size, sha = save_bytes(target_path, content)
        return str(target_path), sha, size

    def read_artifact(self, file_path: str) -> bytes:
        target_path = Path(file_path).resolve()
        if not target_path.is_relative_to(self.storage_dir):
            raise ValueError("Ruta de artefacto fuera del directorio permitido")
        return read_bytes(target_path)

    def artifact_exists(self, file_path: str) -> bool:
        target_path = Path(file_path).resolve()
        if not target_path.is_relative_to(self.storage_dir):
            return False
        return target_path.is_file()

    def verify_artifact(self, file_path: str, expected_sha: str) -> bool:
        target_path = Path(file_path).resolve()
        if not target_path.is_relative_to(self.storage_dir):
            return False
        return verify_file_integrity(target_path, expected_sha)

    def delete_artifact_file(self, file_path: str) -> bool:
        p = Path(file_path).resolve()
        if not p.is_relative_to(self.storage_dir):
            raise ValueError("Ruta de artefacto fuera del directorio permitido")
        if p.is_file():
            p.unlink()
            return True
        return False