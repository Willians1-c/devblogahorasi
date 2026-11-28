import html
import re
from typing import Any, Dict, List
from urllib.parse import urlsplit

from src.core.entities import CanvasBlock


def _safe_image_url(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    parsed = urlsplit(value.strip())
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return ""
    return html.escape(value.strip(), quote=True)


def render_blog_article(
    metadata: Dict[str, Any], blocks: List[CanvasBlock]
) -> str:
    title = html.escape(str(metadata.get("title") or "Sin título"))
    category = html.escape(str(metadata.get("category") or "Blog"))
    author = html.escape(str(metadata.get("author") or "WDB Developer Blog"))
    created_at = html.escape(str(metadata.get("created_at") or ""))
    image_url = _safe_image_url(metadata.get("image_url"))

    content = []
    list_open = False
    for block in sorted(blocks, key=lambda item: item.order_index):
        block_type = block.block_type.upper()
        payload = block.content_payload

        if block_type != "LIST_ITEM" and list_open:
            content.append("</ul>")
            list_open = False

        if block_type == "HEADING":
            level = payload.get("level", 2)
            if not isinstance(level, int):
                level = 2
            level = min(max(level, 2), 6)
            text = html.escape(str(payload.get("text") or ""))
            content.append(f"<h{level}>{text}</h{level}>")
        elif block_type == "PARAGRAPH":
            text = html.escape(str(payload.get("text") or ""))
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
                content.append(
                    f'<figure><img src="{url}" alt="{caption}">'
                    f"<figcaption>{caption}</figcaption></figure>"
                )
        elif block_type == "QUOTE":
            text = html.escape(str(payload.get("text") or ""))
            author_text = html.escape(str(payload.get("author") or ""))
            content.append(
                f"<blockquote><p>{text}</p>"
                f"<cite>{author_text}</cite></blockquote>"
            )
        elif block_type == "SECTION":
            text = html.escape(str(payload.get("title") or ""))
            content.append(f"<h2>{text}</h2>")
        elif block_type == "LIST_ITEM":
            if not list_open:
                content.append("<ul>")
                list_open = True
            text = html.escape(str(payload.get("text") or ""))
            content.append(f"<li>{text}</li>")

    if list_open:
        content.append("</ul>")

    banner = (
        f'<img class="article-banner" src="{image_url}" alt="{title}">'
        if image_url
        else ""
    )
    date = (
        f'<span>Publicado el {created_at}</span>'
        if created_at
        else ""
    )
    return f"""<article class="article-container">
  <header class="article-header">
    <span class="badge">{category}</span>
    <h1>{title}</h1>
    <div class="article-meta"><span>Por <strong>{author}</strong></span>{date}</div>
  </header>
  {banner}
  <div class="article-content">
    {"".join(content)}
  </div>
</article>"""


def render_static_document(article_html: str, engine: str) -> bytes:
    safe_engine = html.escape(engine)
    title_match = re.search(r"<h1>(.*?)</h1>", article_html, re.DOTALL)
    page_title = html.escape(
        html.unescape(title_match.group(1).strip())
        if title_match
        else "WDB Developer Blog"
    )
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{page_title} - WDB Developer Blog</title>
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
    .article-content p {{ margin: 0 0 16px; color: #cbd5e1; }}
    .article-content ul {{ margin: 0 0 20px; color: #cbd5e1; }}
    pre {{
      overflow-x: auto;
      margin: 15px 0 20px;
      padding: 15px;
      border: 1px solid var(--border-color);
      border-radius: 6px;
      background: #0b1120;
    }}
    code {{ color: #f472b6; font-family: Consolas, 'Courier New', monospace; }}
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
