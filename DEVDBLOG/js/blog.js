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

    document.title = `${result.title} - WDB Developer Blog`;
    const header = document.createElement("header");
    header.className = "article-header";
    addTextElement(header, "span", result.category, "badge");
    addTextElement(header, "h1", result.title);
    const meta = addTextElement(header, "div", "", "article-meta");
    addTextElement(meta, "span", `Por Willians Emmanuel`);
    if (result.created_at) {
      addTextElement(meta, "span", `Publicado el ${result.created_at}`);
    }

    const image = document.createElement("img");
    image.className = "article-banner";
    image.src = safeImageUrl(result.image_url);
    image.alt = result.title;
    image.addEventListener("error", () => {
      image.src = DEFAULT_IMAGE;
    }, { once: true });

    const content = document.createElement("div");
    content.className = "article-content";
    addTextElement(content, "p", result.description, "public-article-description");

    article.append(header, image, content);
    article.hidden = false;
    status.textContent = "";
  } catch (error) {
    status.textContent =
      error.message || "No fue posible cargar este artículo.";
    status.classList.add("is-error");
    console.error("Error al cargar el blog:", error);
  }
}

loadBlog();
