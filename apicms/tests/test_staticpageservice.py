import json
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import URLError

from apicms.models.blog_model import BlogCreate
from apicms.repository.blogrepository import BlogRepository
from apicms.service.blogservice import BlogService
from apicms.service.staticpageservice import (
    StaticPageGenerationError,
    StaticPageService,
)


class StaticPageServiceTests(unittest.TestCase):
    def setUp(self):
        self.blog = {
            "id": 17,
            "title": "Kotlin Coroutines",
            "slug": "kotlin-coroutines",
            "category": "Kotlin",
            "image_url": "https://example.com/kotlin.png",
            "description": "Introducción a corrutinas.",
            "created_at": "2026-10-05 12:00:00",
        }

    @patch("apicms.service.staticpageservice.urlopen")
    def test_publishes_blog_and_returns_static_url(self, urlopen):
        urlopen.return_value = BytesIO(
            json.dumps(
                {
                    "status": "COMPLETED",
                    "output_url": "/api/v1/pages/blog-17/content",
                }
            ).encode()
        )

        static_url = StaticPageService.publish_blog(self.blog)

        self.assertEqual(
            static_url,
            "http://127.0.0.1:8001/api/v1/pages/blog-17/content",
        )
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(request.method, "POST")
        self.assertEqual(payload["page_id"], "blog-17")
        self.assertEqual(payload["slug"], "kotlin-coroutines")
        self.assertEqual(payload["metadata_values"]["category"], "Kotlin")
        self.assertEqual(
            payload["canvas_blocks"][0]["content_payload"]["text"],
            "Introducción a corrutinas.",
        )

    def test_converts_editor_blocks_for_static_generation(self):
        blog = {
            **self.blog,
            "content_json": {
                "blocks": [
                    {"id": "p1", "type": "paragraph", "text": "Texto"},
                    {"id": "h1", "type": "h2", "text": "Sección"},
                    {
                        "id": "list",
                        "type": "list",
                        "ordered": True,
                        "text": "1. Primero\n2. Segundo",
                    },
                    {
                        "id": "callout",
                        "type": "callout",
                        "variant": "warning",
                        "title": "Atención",
                        "text": "Importante",
                    },
                    {"id": "divider", "type": "divider"},
                ]
            },
        }

        canvas_blocks = StaticPageService._canvas_blocks(blog)

        self.assertEqual(
            [block["block_type"] for block in canvas_blocks],
            [
                "PARAGRAPH",
                "HEADING",
                "LIST_ITEM",
                "LIST_ITEM",
                "CALLOUT",
                "DIVIDER",
            ],
        )
        self.assertEqual(
            canvas_blocks[2]["content_payload"],
            {"text": "Primero", "ordered": True},
        )

    @patch.object(BlogRepository, "get_category_by_name", return_value={"id": 2})
    @patch.object(BlogRepository, "create_blog", return_value=18)
    @patch.object(StaticPageService, "publish_blog")
    def test_draft_is_saved_without_generating_a_public_page(
        self, publish_blog, create_blog, _get_category
    ):
        result = BlogService.create_blog(
            BlogCreate(
                title="Borrador nuevo",
                category="Backend",
                description="",
                slug="borrador-nuevo",
                content_json={"blocks": []},
                status="draft",
            ),
            user_id=9,
        )

        self.assertEqual(result["status"], "draft")
        self.assertEqual(create_blog.call_args.args[1], "borrador-nuevo")
        self.assertEqual(create_blog.call_args.args[6], "draft")
        self.assertEqual(create_blog.call_args.args[7], 9)
        publish_blog.assert_not_called()

    @patch(
        "apicms.service.staticpageservice.urlopen",
        side_effect=URLError("connection refused"),
    )
    def test_reports_generator_connection_errors(self, _urlopen):
        with self.assertRaisesRegex(
            StaticPageGenerationError, "No se pudo conectar"
        ):
            StaticPageService.publish_blog(self.blog)

    @patch.object(BlogRepository, "get_category_by_name", return_value={"id": 2})
    @patch.object(BlogRepository, "create_blog", return_value=17)
    @patch.object(
        StaticPageService,
        "publish_blog",
        side_effect=StaticPageGenerationError("generador no disponible"),
    )
    def test_blog_creation_surfaces_static_generation_failure(
        self, _publish, _create_blog, _get_category
    ):
        result = BlogService.create_blog(
            BlogCreate(
                title="Kotlin Coroutines",
                category="Kotlin",
                description="Introducción a corrutinas.",
            ),
            user_id=4,
        )

        self.assertEqual(result["id"], 17)
        self.assertEqual(
            result["static_generation_error"], "generador no disponible"
        )


if __name__ == "__main__":
    unittest.main()
