import html
import json
import re
from typing import Any, Dict, List
from urllib.parse import urlsplit

from src.core.entities import CanvasBlock


def _safe_image_url(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    value = value.strip()
    if re.fullmatch(
        r"data:image/(?:png|jpe?g|gif|webp);base64,[A-Za-z0-9+/=\r\n]+",
        value,
        re.IGNORECASE,
    ):
        return value
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return html.escape(value, quote=True)


def _inline_markdown(value: Any) -> str:
    text = html.escape(str(value or ""))
    code_tokens = []

    def preserve_code(match):
        code_tokens.append(f"<code>{match.group(1)}</code>")
        return f"@@CODE_{len(code_tokens) - 1}@@"

    text = re.sub(r"`([^`]+)`", preserve_code, text)
    text = re.sub(
        r"\[([^\]]+)\]\((https?://[^\s)]+|/[^\s)]+|#)\)",
        r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>',
        text,
    )
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(
        r"@@CODE_(\d+)@@",
        lambda match: code_tokens[int(match.group(1))],
        text,
    )
    return text.replace("\n", "<br>")


def _safe_font_family(value: Any, fallback: str) -> str:
    if not isinstance(value, str) or not value.strip():
        return fallback
    if re.search(r"[;{}<>\\\r\n]", value):
        return fallback
    return html.escape(value.strip(), quote=True)


def _bounded_number(value: Any, fallback: float, lower: float, upper: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return fallback
    return min(max(float(value), lower), upper)


def render_blog_article(
    metadata: Dict[str, Any], blocks: List[CanvasBlock]
) -> str:
    title = html.escape(str(metadata.get("title") or "Sin título"))
    category = html.escape(str(metadata.get("category") or "Blog"))
    author = html.escape(str(metadata.get("author") or "WDB Developer Blog"))
    created_at = html.escape(str(metadata.get("created_at") or ""))
    image_url = _safe_image_url(metadata.get("image_url"))
    excerpt = _inline_markdown(metadata.get("excerpt"))
    seo_title = html.escape(str(metadata.get("seo_title") or ""), quote=True)
    seo_description = html.escape(
        str(metadata.get("seo_description") or ""),
        quote=True,
    )
    typography = metadata.get("typography")
    if not isinstance(typography, dict):
        typography = {}
    heading_font = _safe_font_family(
        typography.get("headingFont"),
        "'Segoe UI', sans-serif",
    )
    body_font = _safe_font_family(
        typography.get("bodyFont"),
        "'Segoe UI', sans-serif",
    )
    code_font = _safe_font_family(
        typography.get("codeFont"),
        "Consolas, monospace",
    )
    font_size = _bounded_number(typography.get("fontSize"), 16, 10, 32)
    line_height = _bounded_number(typography.get("lineHeight"), 1.6, 1, 3)
    article_style = (
        f"--article-heading-font:{heading_font};"
        f"--article-body-font:{body_font};"
        f"--article-code-font:{code_font};"
        f"--article-font-size:{font_size:g}px;"
        f"--article-line-height:{line_height:g}"
    )

    content = []
    headings = []
    list_tag = None
    for block in sorted(blocks, key=lambda item: item.order_index):
        block_type = block.block_type.upper()
        payload = block.content_payload

        if block_type != "LIST_ITEM" and list_tag:
            content.append(f"</{list_tag}>")
            list_tag = None

        if block_type == "HEADING":
            level = payload.get("level", 2)
            if not isinstance(level, int):
                level = 2
            level = min(max(level, 2), 6)
            text = _inline_markdown(payload.get("text"))
            if level in {2, 3} and text:
                anchor_id = f"article-heading-{block.order_index}"
                content.append(
                    f'<h{level} id="{anchor_id}">{text}</h{level}>'
                )
                headings.append(
                    f'<li><a href="#{anchor_id}">{text}</a></li>'
                )
            else:
                content.append(f"<h{level}>{text}</h{level}>")
        elif block_type == "PARAGRAPH":
            text = _inline_markdown(payload.get("text"))
            content.append(f"<p>{text}</p>")
        elif block_type == "CODE":
            language = html.escape(str(payload.get("language") or "text"))
            code = html.escape(str(payload.get("code") or ""))
            content.append(
                f'<pre><code class="language-{language}">{code}</code></pre>'
            )
        elif block_type == "IMAGE":
            url = _safe_image_url(payload.get("url"))
            if url:
                caption = html.escape(str(payload.get("caption") or ""))
                alt = html.escape(str(payload.get("alt") or ""))
                width = _bounded_number(payload.get("width"), 70, 10, 100)
                anchor = payload.get("anchor")
                if anchor in {"inline-left", "float-left"}:
                    placement = "float:left;margin:0 20px 16px 0;"
                elif anchor in {"inline-right", "float-right"}:
                    placement = "float:right;margin:0 0 16px 20px;"
                elif anchor == "full":
                    width = 100
                    placement = "display:block;margin:20px auto;"
                else:
                    placement = "display:block;margin:20px auto;"
                content.append(
                    f'<figure style="width:{width:g}%;{placement}">'
                    f'<img src="{url}" alt="{alt}">'
                    f"<figcaption>{caption}</figcaption></figure>"
                )
        elif block_type == "QUOTE":
            text = _inline_markdown(payload.get("text"))
            author_text = html.escape(str(payload.get("author") or ""))
            content.append(
                f"<blockquote><p>{text}</p>"
                f"<cite>{author_text}</cite></blockquote>"
            )
        elif block_type == "CALLOUT":
            variant = payload.get("variant")
            if variant not in {"info", "tip", "warning", "danger"}:
                variant = "info"
            title_text = _inline_markdown(payload.get("title"))
            body_text = _inline_markdown(payload.get("text"))
            content.append(
                f'<aside class="callout callout-{variant}">'
                f"<strong>{title_text}</strong><p>{body_text}</p></aside>"
            )
        elif block_type == "SECTION":
            text = _inline_markdown(payload.get("title"))
            content.append(f"<h2>{text}</h2>")
        elif block_type == "LIST_ITEM":
            next_list_tag = "ol" if payload.get("ordered") else "ul"
            if list_tag != next_list_tag:
                if list_tag:
                    content.append(f"</{list_tag}>")
                content.append(f"<{next_list_tag}>")
                list_tag = next_list_tag
            text = _inline_markdown(payload.get("text"))
            content.append(f"<li>{text}</li>")
        elif block_type == "DIVIDER":
            content.append("<hr>")

    if list_tag:
        content.append(f"</{list_tag}>")

    banner = (
        f'<img class="article-banner" src="{image_url}" alt="{title}">'
        if image_url
        else ""
    )
    toc = ""
    if metadata.get("show_toc") and headings:
        toc = (
            '<nav class="article-toc" aria-label="Tabla de contenido">'
            "<strong>Contenido</strong><ol>"
            f'{"".join(headings)}</ol></nav>'
        )
    analytics_script = ""
    blog_id = metadata.get("analytics_blog_id")
    api_base_url = metadata.get("analytics_api_base_url")
    if type(blog_id) is int and blog_id > 0 and isinstance(api_base_url, str):
        parsed_api_url = urlsplit(api_base_url)
        if parsed_api_url.scheme in {"http", "https"} and parsed_api_url.netloc:
            endpoint = json.dumps(
                f"{api_base_url.rstrip('/')}/analytics/views"
            ).replace("<", "\\u003c")
            analytics_script = f"""<script>
(() => {{
  const endpoint = {endpoint};
  const payload = JSON.stringify({{ blog_id: {blog_id} }});
  fetch(endpoint, {{
    method: 'POST',
    headers: {{ 'Content-Type': 'application/json' }},
    body: payload,
    keepalive: true
  }}).catch(() => console.warn('No se pudo registrar la visita.'));
}})();
</script>"""
    date = (
        f'<span>Publicado el {created_at}</span>'
        if created_at
        else ""
    )
    return f"""<article class="article-container" style="{article_style}"
  data-seo-title="{seo_title}" data-seo-description="{seo_description}">
  <header class="article-header">
    <span class="badge">{category}</span>
    <h1>{title}</h1>
    <div class="article-meta"><span>Por <strong>{author}</strong></span>{date}</div>
  </header>
  {banner}
  {f'<p class="article-excerpt">{excerpt}</p>' if excerpt else ""}
  {toc}
  <div class="article-content">
    {"".join(content)}
  </div>
  {analytics_script}
</article>"""


def render_static_document(article_html: str, engine: str) -> bytes:
    safe_engine = html.escape(engine)
    title_match = re.search(r"<h1>(.*?)</h1>", article_html, re.DOTALL)
    page_title = html.escape(
        html.unescape(title_match.group(1).strip())
        if title_match
        else "WDB Developer Blog"
    )
    seo_title_match = re.search(
        r'data-seo-title="([^"]*)"',
        article_html,
    )
    seo_description_match = re.search(
        r'data-seo-description="([^"]*)"',
        article_html,
    )
    seo_title = (
        html.escape(html.unescape(seo_title_match.group(1)), quote=True)
        if seo_title_match and seo_title_match.group(1)
        else page_title
    )
    seo_description = (
        html.escape(
            html.unescape(seo_description_match.group(1)),
            quote=True,
        )
        if seo_description_match
        else ""
    )
    description_meta = (
        f'<meta name="description" content="{seo_description}">'
        if seo_description
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  {description_meta}
  <title>{seo_title} - WDB Developer Blog</title>
  <style>
    :root {{
      color-scheme: dark;
      --bg-color: #0b1120;
      --card-bg: #131c31;
      --border-color: #1e293b;
      --accent-color: #2563eb;
      --text-main: #f8fafc;
      --text-muted: #94a3b8;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      padding: 0 20px 50px;
      background: var(--bg-color);
      color: var(--text-main);
      font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
      line-height: 1.6;
    }}
    .navbar {{
      margin: 0 -20px;
      padding: 15px max(20px, calc((100% - 1200px) / 2));
      border-bottom: 1px solid var(--border-color);
      background: rgba(11, 17, 32, 0.96);
    }}
    .logo {{ font-size: 1.2rem; font-weight: 700; }}
    .logo-badge {{
      display: inline-block;
      margin-right: 8px;
      padding: 2px 8px;
      border-radius: 4px;
      background: var(--accent-color);
    }}
    .article-container {{
      max-width: 800px;
      margin: 40px auto;
      padding: 35px;
      border: 1px solid var(--border-color);
      border-radius: 12px;
      background: var(--card-bg);
    }}
    .article-header {{ margin-bottom: 25px; }}
    .badge {{
      display: inline-block;
      padding: 4px 8px;
      border-radius: 4px;
      background: #1e3a8a;
      color: #bfdbfe;
      font-size: 0.85rem;
      font-weight: 600;
    }}
    h1 {{ margin: 10px 0 0; font-size: clamp(1.8rem, 5vw, 2.4rem); line-height: 1.2; }}
    .article-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 15px;
      margin-top: 10px;
      color: var(--text-muted);
      font-size: 0.85rem;
    }}
    .article-banner {{
      width: 100%;
      max-height: 360px;
      object-fit: cover;
      border-radius: 8px;
      margin-bottom: 25px;
    }}
    .article-content h2 {{ margin: 25px 0 12px; font-size: 1.4rem; }}
    .article-header h1, .article-content h2, .article-content h3 {{ font-family: var(--article-heading-font); }}
    .article-content {{ font-family: var(--article-body-font); font-size: var(--article-font-size); line-height: var(--article-line-height); }}
    .article-content p {{ margin: 0 0 16px; color: #cbd5e1; }}
    .article-excerpt {{ margin: 20px 0; color: var(--text-muted); font-size: 1.1rem; }}
    .article-toc {{ margin: 20px 0; padding: 16px 20px; border: 1px solid var(--border-color); border-radius: 8px; }}
    .article-toc ol {{ margin: 8px 0 0; padding-left: 20px; }}
    .article-toc a {{ color: #93c5fd; }}
    .article-content ul {{ margin: 0 0 20px; color: #cbd5e1; }}
    .article-content ol {{ margin: 0 0 20px; color: #cbd5e1; }}
    .article-content hr {{ margin: 24px 0; border: 0; border-top: 1px solid var(--border-color); }}
    .callout {{ margin: 20px 0; padding: 16px; border-left: 4px solid var(--accent-color); border-radius: 6px; background: #172554; }}
    .callout p {{ margin: 8px 0 0; }}
    pre {{
      overflow-x: auto;
      margin: 15px 0 20px;
      padding: 15px;
      border: 1px solid var(--border-color);
      border-radius: 6px;
      background: #0b1120;
    }}
    code {{ color: #f472b6; font-family: var(--article-code-font); }}
    blockquote {{ margin: 20px 0; padding-left: 16px; border-left: 4px solid var(--accent-color); }}
    blockquote p {{ font-style: italic; }}
    cite {{ color: var(--text-muted); }}
    figure {{ margin: 20px 0; }}
    figure img {{ max-width: 100%; border-radius: 8px; }}
    figcaption {{ color: var(--text-muted); font-size: 0.85rem; }}
    @media (max-width: 600px) {{
      .article-container {{ margin: 24px auto; padding: 22px; }}
    }}
  </style>
</head>
<body>
  <header class="navbar"><div class="logo"><span class="logo-badge">WDB</span>Developer Blog</div></header>
  <main>{article_html}</main>
  <footer style="max-width:800px;margin:0 auto;color:#94a3b8;font-size:.8rem">
    Generado estáticamente con {safe_engine}.
  </footer>
</body>
</html>""".encode("utf-8")
