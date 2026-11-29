import json
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class StaticPageGenerationError(Exception):
    pass


class StaticPageService:
    @staticmethod
    def _generator_base_url() -> str:
        return os.getenv(
            "STATIC_GENERATOR_URL", "http://127.0.0.1:8001"
        ).rstrip("/")

    @staticmethod
    def _generator_headers(include_json: bool = False) -> dict:
        headers = {}
        if include_json:
            headers["Content-Type"] = "application/json"
        api_key = os.getenv("STATIC_GENERATOR_API_KEY", "").strip()
        if api_key:
            headers["X-API-Key"] = api_key
        return headers

    @staticmethod
    def _canvas_blocks(blog: dict) -> list:
        document = blog.get("content_json") or {}
        blocks = document.get("blocks") if isinstance(document, dict) else None
        if not isinstance(blocks, list) or not blocks:
            return [
                {
                    "block_type": "PARAGRAPH",
                    "order_index": 1,
                    "content_payload": {"text": blog.get("description") or ""},
                }
            ]

        canvas_blocks = []
        order_index = 0
        for block in blocks:
            if not isinstance(block, dict):
                continue
            block_type = block.get("type")
            text = block.get("text") or ""

            if block_type in {"paragraph", "h2", "h3"}:
                order_index += 1
                canvas_type = "PARAGRAPH" if block_type == "paragraph" else "HEADING"
                payload = {"text": text}
                if canvas_type == "HEADING":
                    payload["level"] = 2 if block_type == "h2" else 3
                canvas_blocks.append({
                    "block_id": block.get("id"),
                    "block_type": canvas_type,
                    "order_index": order_index,
                    "content_payload": payload,
                })
            elif block_type == "code":
                order_index += 1
                canvas_blocks.append({
                    "block_id": block.get("id"),
                    "block_type": "CODE",
                    "order_index": order_index,
                    "content_payload": {
                        "language": block.get("language") or "text",
                        "code": block.get("code") or "",
                    },
                })
            elif block_type == "quote":
                order_index += 1
                canvas_blocks.append({
                    "block_id": block.get("id"),
                    "block_type": "QUOTE",
                    "order_index": order_index,
                    "content_payload": {
                        "text": text,
                        "author": block.get("cite") or "",
                    },
                })
            elif block_type == "callout":
                order_index += 1
                canvas_blocks.append({
                    "block_id": block.get("id"),
                    "block_type": "CALLOUT",
                    "order_index": order_index,
                    "content_payload": {
                        "variant": block.get("variant") or "info",
                        "title": block.get("title") or "",
                        "text": block.get("text") or "",
                    },
                })
            elif block_type == "list":
                ordered = bool(block.get("ordered"))
                for item in str(text).splitlines():
                    item = item.strip()
                    if not item:
                        continue
                    item = item.lstrip("-* ").strip()
                    if ordered:
                        item = re.sub(r"^\d+[.)]\s*", "", item)
                    order_index += 1
                    canvas_blocks.append({
                        "block_id": block.get("id"),
                        "block_type": "LIST_ITEM",
                        "order_index": order_index,
                        "content_payload": {
                            "text": item,
                            "ordered": ordered,
                        },
                    })
            elif block_type == "image":
                for image in block.get("images") or []:
                    if not isinstance(image, dict) or not image.get("url"):
                        continue
                    order_index += 1
                    canvas_blocks.append({
                        "block_id": image.get("id") or block.get("id"),
                        "block_type": "IMAGE",
                        "order_index": order_index,
                        "content_payload": {
                            "url": image.get("url"),
                            "alt": image.get("alt") or "",
                            "caption": image.get("caption") or "",
                            "width": image.get("width", 70),
                            "anchor": image.get("anchor") or "center",
                        },
                    })
            elif block_type == "divider":
                order_index += 1
                canvas_blocks.append({
                    "block_id": block.get("id"),
                    "block_type": "DIVIDER",
                    "order_index": order_index,
                    "content_payload": {},
                })
        return canvas_blocks

    @staticmethod
    def publish_blog(blog: dict) -> str:
        page_id = f"blog-{blog['id']}"
        document = blog.get("content_json") or {}
        cover_image = blog.get("image_url") or ""
        if (
            not cover_image
            and isinstance(document, dict)
            and document.get("coverEnabled")
        ):
            cover_image = document.get("coverImage") or ""
        generator_url = StaticPageService._generator_base_url()
        payload = {
            "page_id": page_id,
            "document_id": page_id,
            "slug": blog["slug"],
            "content_type": "DEV_BLOG",
            "frozen_template": {"engine": "astro"},
            "canvas_blocks": StaticPageService._canvas_blocks(blog),
            "metadata_values": {
                "title": blog["title"],
                "category": blog["category"],
                "image_url": cover_image,
                "created_at": blog["created_at"],
                "author": document.get("author", "Willians Emmanuel"),
                "excerpt": blog.get("description") or "",
                "tags": document.get("tags", []),
                "seo_title": document.get("seoTitle", ""),
                "seo_description": document.get("seoDesc", ""),
                "typography": document.get("typography", {}),
                "show_toc": document.get("showToc", True),
                "analytics_blog_id": blog["id"],
                "analytics_api_base_url": os.getenv(
                    "ANALYTICS_PUBLIC_API_BASE_URL",
                    "http://127.0.0.1:8000/api/v1",
                ).rstrip("/"),
            },
            "engine_hint": "astro",
            "async_mode": False,
        }
        request = Request(
            f"{generator_url}/api/v1/pages",
            data=json.dumps(payload).encode("utf-8"),
            headers=StaticPageService._generator_headers(include_json=True),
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
        public_base = os.getenv("STATIC_PUBLIC_BASE_URL", "").strip().rstrip("/")
        base_url = public_base or generator_url
        return f"{base_url}{result['output_url']}"

    @staticmethod
    def fetch_page_content(page_id: str) -> str:
        generator_url = StaticPageService._generator_base_url()
        request = Request(
            f"{generator_url}/api/v1/pages/{page_id}/content",
            headers=StaticPageService._generator_headers(include_json=False),
            method="GET",
        )
        try:
            with urlopen(request, timeout=15) as response:
                return response.read().decode("utf-8")
        except HTTPError as error:
            raise StaticPageGenerationError(
                f"Página no disponible ({error.code})"
            ) from error
        except (URLError, TimeoutError, OSError) as error:
            raise StaticPageGenerationError(
                f"No se pudo obtener la página estática: {error}"
            ) from error