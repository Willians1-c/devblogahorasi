import unittest

from src.core.entities import CanvasBlock
from src.shared.html_renderer import render_blog_article, render_static_document


class HtmlRendererTests(unittest.TestCase):
    def test_renders_editor_markdown_ordered_lists_and_callouts_safely(self):
        article = render_blog_article(
            {"title": "Prueba"},
            [
                CanvasBlock(
                    block_id="p1",
                    block_type="PARAGRAPH",
                    order_index=1,
                    content_payload={"text": "**Seguro** <script>alert(1)</script>"},
                ),
                CanvasBlock(
                    block_id="li1",
                    block_type="LIST_ITEM",
                    order_index=2,
                    content_payload={"text": "Primero", "ordered": True},
                ),
                CanvasBlock(
                    block_id="c1",
                    block_type="CALLOUT",
                    order_index=3,
                    content_payload={
                        "variant": "warning",
                        "title": "Atención",
                        "text": "Revisar el cambio",
                    },
                ),
                CanvasBlock(
                    block_id="d1",
                    block_type="DIVIDER",
                    order_index=4,
                    content_payload={},
                ),
            ],
        )

        self.assertIn("<strong>Seguro</strong>", article)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", article)
        self.assertIn("<ol><li>Primero</li></ol>", article)
        self.assertIn('class="callout callout-warning"', article)
        self.assertIn("<hr>", article)
        self.assertNotIn("<script>alert(1)</script>", article)

    def test_renders_article_metadata_toc_typography_and_local_images(self):
        article = render_blog_article(
            {
                "title": "Guía",
                "excerpt": "Resumen breve",
                "seo_title": "Título SEO",
                "seo_description": "Descripción SEO",
                "show_toc": True,
                "typography": {
                    "headingFont": "'Arial', sans-serif",
                    "fontSize": 20,
                    "lineHeight": 2,
                },
            },
            [
                CanvasBlock(
                    block_id="h2",
                    block_type="HEADING",
                    order_index=1,
                    content_payload={"level": 2, "text": "Sección"},
                ),
                CanvasBlock(
                    block_id="image",
                    block_type="IMAGE",
                    order_index=2,
                    content_payload={
                        "url": "data:image/png;base64,AAAA",
                        "alt": "Imagen local",
                        "caption": "Pie",
                        "width": 45,
                    },
                ),
            ],
        )
        document = render_static_document(article, "Astro").decode("utf-8")

        self.assertIn('<title>Título SEO - WDB Developer Blog</title>', document)
        self.assertIn('name="description" content="Descripción SEO"', document)
        self.assertIn('href="#article-heading-1"', document)
        self.assertIn('style="width:45%;display:block;margin:20px auto;"', document)
        self.assertIn("--article-font-size:20px", document)
        self.assertIn("Resumen breve", document)


if __name__ == "__main__":
    unittest.main()
