const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const DEFAULT_IMAGE =
  "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=400&q=80";

let blogs = [];
let currentCategory = "";
let editingBlogId = null;
let token = localStorage.getItem("devblog_token");

if (!token) {
  window.location.replace("login.html");
}

const blogsContainer = document.getElementById("blogsContainer");
const totalBlogsSpan = document.getElementById("totalBlogs");
const pendingCommentsSpan = document.getElementById("pendingComments");
const apiStatus = document.getElementById("apiStatus");
const blogModal = document.getElementById("blogModal");
const blogForm = document.getElementById("blogForm");
const blogFormTitle = blogModal.querySelector(".modal-header h3");
const blogSubmitButton = blogForm.querySelector('button[type="submit"]');

function setStatus(message, isError = false) {
  apiStatus.textContent = message;
  apiStatus.classList.toggle("is-error", isError);
}

function showRequestError(error) {
  setStatus(error.message || "No fue posible completar la solicitud.", true);
}

async function request(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers
  });
  const result = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401) {
      token = null;
      localStorage.removeItem("devblog_token");
      window.location.replace("login.html");
    }
    const detail = result && (result.detail || result.message);
    throw new Error(detail || `Error ${response.status}: ${response.statusText}`);
  }

  return result;
}

function makeActionButton(label, className, onClick) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = className;
  button.textContent = label;
  button.addEventListener("click", onClick);
  return button;
}

function renderBlogs(items) {
  blogsContainer.replaceChildren();

  if (items.length === 0) {
    const emptyMessage = document.createElement("p");
    emptyMessage.className = "api-status";
    emptyMessage.textContent = currentCategory
      ? "No hay blogs para esta categoría."
      : "Todavía no hay blogs publicados.";
    blogsContainer.appendChild(emptyMessage);
    return;
  }

  items.forEach((blog) => {
    const card = document.createElement("article");
    card.className = "card";

    const image = document.createElement("img");
    image.className = "blog-card-img";
    image.src = blog.image_url || DEFAULT_IMAGE;
    image.alt = blog.title;

    const body = document.createElement("div");
    body.className = "card-body";

    const title = document.createElement("h3");
    title.className = "card-title";
    title.textContent = blog.title;

    const description = document.createElement("p");
    description.className = "card-desc";
    description.textContent = blog.description;

    const footer = document.createElement("div");
    footer.className = "card-footer";

    const category = document.createElement("span");
    category.className = "status-tag";
    category.textContent = blog.category;
    footer.appendChild(category);

    if (token) {
      const actions = document.createElement("div");
      actions.className = "blog-actions";
      actions.append(
        makeActionButton("Generar y ver", "btn btn-primary btn-small", () =>
          openStaticBlog(blog.id)
        ),
        makeActionButton("Editar", "btn btn-secondary btn-small", () =>
          openBlogModal(blog)
        ),
        makeActionButton("Eliminar", "btn btn-danger btn-small", () =>
          deleteBlog(blog.id)
        )
      );
      footer.appendChild(actions);
    }

    body.append(title, description, footer);
    card.append(image, body);
    blogsContainer.appendChild(card);
  });
}

async function openStaticBlog(blogId) {
  const page = window.open("about:blank", "_blank");
  if (page) {
    page.opener = null;
  }
  try {
    const result = await request(`/blogs/${blogId}/publish`, {
      method: "POST"
    });
    if (!result.static_url) {
      throw new Error("La API no devolvió la dirección de la página estática.");
    }
    if (page) {
      page.location = result.static_url;
    } else {
      setStatus(`Página generada: ${result.static_url}`);
    }
  } catch (error) {
    if (page) {
      page.close();
    }
    showRequestError(error);
  }
}

async function loadDashboard() {
  setStatus("Conectando con la API...");
  const categoryQuery = currentCategory
    ? `?category=${encodeURIComponent(currentCategory)}`
    : "";

  try {
    const [blogResults, stats] = await Promise.all([
      request(`/blogs${categoryQuery}`),
      request("/stats")
    ]);
    blogs = blogResults;
    renderBlogs(blogs);
    totalBlogsSpan.textContent = `${stats.total_blogs} blogs publicados`;
    pendingCommentsSpan.textContent = `${stats.pending_comments} comentarios pendientes de revisión`;
    setStatus("");
  } catch (error) {
    showRequestError(error);
    blogsContainer.replaceChildren();
  }
}

function openBlogModal(blog = null) {
  editingBlogId = blog ? blog.id : null;
  blogForm.reset();
  if (blog) {
    document.getElementById("blogTitle").value = blog.title;
    document.getElementById("blogDesc").value = blog.description;
    document.getElementById("blogCategory").value = blog.category;
    document.getElementById("blogImg").value = blog.image_url || "";
  }
  blogFormTitle.textContent = blog ? "Editar blog" : "Agregar nuevo blog";
  blogSubmitButton.textContent = blog ? "Guardar cambios" : "Guardar blog";
  blogModal.classList.add("active");
  blogModal.setAttribute("aria-hidden", "false");
}

function closeBlogModal() {
  blogModal.classList.remove("active");
  blogModal.setAttribute("aria-hidden", "true");
  editingBlogId = null;
}

async function saveBlog(event) {
  const payload = {
    title: document.getElementById("blogTitle").value.trim(),
    category: document.getElementById("blogCategory").value.trim(),
    image_url: document.getElementById("blogImg").value.trim() || null,
    description: document.getElementById("blogDesc").value.trim()
  };
  const path = editingBlogId ? `/blogs/${editingBlogId}` : "/blogs";
  const isEditing = editingBlogId !== null;

  try {
    const result = await request(path, {
      method: editingBlogId ? "PUT" : "POST",
      body: JSON.stringify(payload)
    });
    closeBlogModal();
    await loadDashboard();
    if (result.static_generation_error) {
      setStatus(
        `Blog ${isEditing ? "actualizado" : "creado"}, pero no se pudo generar su página estática: ${result.static_generation_error}`,
        true
      );
    } else {
      setStatus(
        isEditing
          ? "Blog actualizado y página estática regenerada."
          : "Blog creado y página estática generada."
      );
    }
  } catch (error) {
    showRequestError(error);
  }
}

async function deleteBlog(blogId) {
  if (!window.confirm("¿Estás seguro de que deseas eliminar este blog?")) {
    return;
  }
  try {
    await request(`/blogs/${blogId}`, { method: "DELETE" });
    setStatus("Blog eliminado.");
    await loadDashboard();
  } catch (error) {
    showRequestError(error);
  }
}

document.getElementById("btnAddBlog").addEventListener("click", () => {
  openBlogModal();
});
document.getElementById("btnLogout").addEventListener("click", () => {
  localStorage.removeItem("devblog_token");
  window.location.replace("login.html");
});
document.getElementById("btnFilter").addEventListener("click", async () => {
  const category = window.prompt(
    "Ingresa una categoría (por ejemplo: Java, Python, Kotlin) o deja en blanco para ver todos:"
  );
  if (category === null) {
    return;
  }
  currentCategory = category.trim();
  await loadDashboard();
});
document.getElementById("closeModal").addEventListener("click", closeBlogModal);
document.getElementById("cancelBlog").addEventListener("click", closeBlogModal);
blogForm.addEventListener("submit", (event) => {
  event.preventDefault();
  saveBlog(event);
});

if (token) {
  loadDashboard();
}
