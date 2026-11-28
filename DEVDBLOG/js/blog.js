const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const status = document.getElementById("articleStatus");
const article = document.getElementById("article");
const DEFAULT_IMAGE =
  "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80";

function safeImageUrl(value) {
  if (!value) return DEFAULT_IMAGE;
  try {
    const url = new URL(value, window.location.href);
    return url.protocol === "https:" || url.protocol === "http:"
      ? url.href
      : DEFAULT_IMAGE;
  } catch {
    return DEFAULT_IMAGE;
  }
}

function addTextElement(parent, tag, text, className) {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

function appendInlineMarkdown(parent, rawText) {
  const text = String(rawText || "");
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\((?:https?:\/\/|\/|#)[^)\s]+\))/g;
  let cursor = 0;

  for (const match of text.matchAll(pattern)) {
    if (match.index > cursor) {
      parent.append(document.createTextNode(text.slice(cursor, match.index)));
    }

    const token = match[0];
    if (token.startsWith("`")) {
      const code = document.createElement("code");
      code.textContent = token.slice(1, -1);
      parent.append(code);
    } else if (token.startsWith("**")) {
      const strong = document.createElement("strong");
      strong.textContent = token.slice(2, -2);
      parent.append(strong);
    } else if (token.startsWith("*")) {
      const em = document.createElement("em");
      em.textContent = token.slice(1, -1);
      parent.append(em);
    } else {
      const linkMatch = token.match(/^\[([^\]]+)\]\(([^)]+)\)$/);
      if (linkMatch) {
        const anchor = document.createElement("a");
        anchor.text = linkMatch[1];
        anchor.textContent = linkMatch[1];
        anchor.href = linkMatch[2];
        anchor.target = "_blank";
        anchor.rel = "noopener noreferrer";
        parent.append(anchor);
      }
    }
    cursor = match.index + token.length;
  }

  if (cursor < text.length) {
    parent.append(document.createTextNode(text.slice(cursor)));
  }
}

function appendEditorBlocks(parent, documentData) {
  const blocks = Array.isArray(documentData?.blocks) ? documentData.blocks : [];

  for (const block of blocks) {
    if (!block || typeof block !== "object") continue;

    if (block.type === "h2" || block.type === "h3") {
      const heading = addTextElement(
        parent,
        block.type,
        "",
        "article-heading",
      );
      appendInlineMarkdown(heading, block.text);
    } else if (block.type === "paragraph") {
      const paragraph = addTextElement(parent, "p", "");
      appendInlineMarkdown(paragraph, block.text);
    } else if (block.type === "code") {
      const pre = document.createElement("pre");
      const code = document.createElement("code");
      code.className = `language-${block.language || "plaintext"}`;
      code.textContent = block.code || "";
      pre.append(code);
      if (block.caption) {
        addTextElement(pre, "p", block.caption, "code-caption");
      }
      parent.append(pre);
    } else if (block.type === "callout") {
      const callout = document.createElement("aside");
      callout.className = `callout callout-${block.variant || "info"}`;
      if (block.title) {
        const title = addTextElement(callout, "strong", "");
        appendInlineMarkdown(title, block.title);
      }
      const text = addTextElement(callout, "p", "");
      appendInlineMarkdown(text, block.text);
      parent.append(callout);
    } else if (block.type === "list") {
      const list = document.createElement(block.ordered ? "ol" : "ul");
      const items = String(block.text || "")
        .split(/\n/)
        .map((item) => item.replace(/^[-*]\s+/, "").trim())
        .filter(Boolean);

      for (const item of items) {
        const li = document.createElement("li");
        appendInlineMarkdown(li, item);
        list.append(li);
      }
      parent.append(list);
    } else if (block.type === "quote") {
      const quote = document.createElement("blockquote");
      const text = addTextElement(quote, "p", "");
      appendInlineMarkdown(text, block.text);
      if (block.cite) addTextElement(quote, "cite", block.cite);
      parent.append(quote);
    } else if (block.type === "image") {
      for (const imageData of block.images || []) {
        const imageUrl = safeImageUrl(imageData.url);
        if (!imageData.url) continue;
        const figure = document.createElement("figure");
        const image = document.createElement("img");
        image.src = imageUrl;
        image.alt = imageData.alt || "";
        if (imageData.caption) {
          const caption = addTextElement(
            figure,
            "figcaption",
            imageData.caption,
          );
          caption.className = "article-image-caption";
        }
        figure.prepend(image);
        parent.append(figure);
      }
    } else if (block.type === "divider") {
      parent.append(document.createElement("hr"));
    }
  }
}

async function loadBlog() {
  const id = new URLSearchParams(window.location.search).get("id");
  if (!id || !/^\d+$/.test(id)) {
    status.textContent = "El enlace del blog no es válido.";
    status.classList.add("is-error");
    return;
  }

  try {
    const response = await fetch(`${API_BASE_URL}/blogs/${id}`);
    const result = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(
        (result && result.detail) || `Error ${response.status}: ${response.statusText}`
      );
    }

    const documentData = result.content_json;
    document.title = `${result.title} - WDB Developer Blog`;
    const header = document.createElement("header");
    header.className = "article-header";
    addTextElement(header, "span", result.category, "badge");
    addTextElement(header, "h1", result.title);
    const meta = addTextElement(header, "div", "", "article-meta");
    addTextElement(
      meta,
      "span",
      `Por ${documentData?.author || "Willians Emmanuel"}`,
    );
    if (result.created_at) {
      addTextElement(meta, "span", `Publicado el ${result.created_at}`);
    }

    const image = document.createElement("img");
    image.className = "article-banner";
    image.src = safeImageUrl(
      documentData?.coverEnabled ? documentData.coverImage : result.image_url
    );
    image.alt = result.title;
    image.addEventListener("error", () => {
      image.src = DEFAULT_IMAGE;
    }, { once: true });

    const content = document.createElement("div");
    content.className = "article-content";
    if (documentData && Array.isArray(documentData.blocks) && documentData.blocks.length) {
      if (result.description) {
        addTextElement(
          content,
          "p",
          result.description,
          "public-article-description",
        );
      }
      appendEditorBlocks(content, documentData);
    } else {
      addTextElement(
        content,
        "p",
        result.description,
        "public-article-description",
      );
    }

    article.append(header, image, content);
    article.hidden = false;
    status.textContent = "";
    fetch(`${API_BASE_URL}/analytics/views`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ blog_id: result.id }),
      keepalive: true
    }).catch((error) => {
      console.warn("No se pudo registrar la vista del artículo:", error);
    });
  } catch (error) {
    status.textContent =
      error.message || "No fue posible cargar este artículo.";
    status.classList.add("is-error");
    console.error("Error al cargar el blog:", error);
  }
}

loadBlog();
