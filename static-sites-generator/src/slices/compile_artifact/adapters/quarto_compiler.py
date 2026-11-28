from src.core.entities import SourceBundle
from src.shared.html_renderer import render_static_document


class QuartoCompilerAdapter:
    def compile(self, bundle: SourceBundle) -> bytes:
        article_html = ""
        for file_path in bundle.files:
            if file_path.endswith("article.html"):
                with open(file_path, "r", encoding="utf-8") as source_file:
                    article_html = source_file.read()
                break
        if not article_html:
            raise ValueError("Generated article source is missing.")
        return render_static_document(article_html, "Quarto")
