import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class StaticPageGenerationError(Exception):
    pass


class StaticPageService:
    @staticmethod
    def publish_blog(blog: dict) -> str:
        page_id = f"blog-{blog['id']}"
        generator_url = os.getenv(
            "STATIC_GENERATOR_URL", "http://127.0.0.1:8001"
        ).rstrip("/")
        payload = {
            "page_id": page_id,
            "document_id": page_id,
            "slug": blog["slug"],
            "content_type": "DEV_BLOG",
            "frozen_template": {"engine": "astro"},
            "canvas_blocks": [
                {
                    "block_type": "PARAGRAPH",
                    "order_index": 1,
                    "content_payload": {"text": blog["description"]},
                }
            ],
            "metadata_values": {
                "title": blog["title"],
                "category": blog["category"],
                "image_url": blog["image_url"],
                "created_at": blog["created_at"],
                "author": "Willians Emmanuel",
            },
            "engine_hint": "astro",
            "async_mode": False,
        }
        request = Request(
            f"{generator_url}/api/v1/pages",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(request, timeout=15) as response:
                result = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            try:
                detail = json.loads(detail).get("detail", detail)
            except json.JSONDecodeError:
                pass
            raise StaticPageGenerationError(
                f"El generador respondió {error.code}: {detail}"
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise StaticPageGenerationError(
                f"No se pudo conectar con el generador de páginas "
                f"({generator_url}): {error}"
            ) from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise StaticPageGenerationError(
                "El generador respondió con un formato inválido."
            ) from error

        if result.get("status") != "COMPLETED" or not result.get("output_url"):
            raise StaticPageGenerationError(
                "El generador no terminó la página estática."
            )
        return f"{generator_url}{result['output_url']}"
