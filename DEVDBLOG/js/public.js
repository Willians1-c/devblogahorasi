const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const DEFAULT_IMAGE =
  "https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=800&q=80";

const blogsContainer = document.getElementById("publicBlogs");
const blogStatus = document.getElementById("blogStatus");
const searchInput = document.getElementById("blogSearch");
const categoryFilter = document.getElementById("categoryFilter");
let blogs = [];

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

function renderBlogs() {
  const search = searchInput.value.trim().toLocaleLowerCase();
  const category = categoryFilter.value;
  const filteredBlogs = blogs.filter((blog) => {
    const matchesSearch = `${blog.title} ${blog.description}`
      .toLocaleLowerCase()
      .includes(search);
    return matchesSearch && (!category || blog.category === category);
  });

  blogsContainer.replaceChildren();
  if (filteredBlogs.length === 0) {
    blogStatus.textContent = blogs.length
      ? "No hay blogs que coincidan con tu búsqueda."
      : "Todavía no hay blogs publicados.";
    return;
  }

  blogStatus.textContent = `${filteredBlogs.length} ${
    filteredBlogs.length === 1 ? "blog publicado" : "blogs publicados"
  }`;

  for (const blog of filteredBlogs) {
    const card = document.createElement("article");
    card.className = "card";

    const image = document.createElement("img");
    image.className = "blog-card-img";
    image.src = safeImageUrl(blog.image_url);
    image.alt = blog.title;
    image.loading = "lazy";
    image.addEventListener("error", () => {
      image.src = DEFAULT_IMAGE;
    }, { once: true });

    const body = document.createElement("div");
    body.className = "card-body";

    const title = document.createElement("h3");
    title.className = "card-title";
    title.textContent = blog.title;

    const description = document.createElement("p");
    description.className = "card-desc public-blog-description";
    description.textContent = blog.description;

    const footer = document.createElement("div");
    footer.className = "card-footer";

    const category = document.createElement("span");
    category.className = "status-tag";
    category.textContent = blog.category;

    const link = document.createElement("a");
    link.className = "btn btn-primary btn-small";
    link.href = blog.static_url
      ? blog.static_url
      : `blog.html?id=${encodeURIComponent(blog.id)}`;
    link.textContent = "Leer blog";
    link.setAttribute("aria-label", `Leer ${blog.title}`);

    footer.append(category, link);
    body.append(title, description, footer);
    card.append(image, body);
    blogsContainer.append(card);
  }
}

async function loadBlogs() {
  try {
    const response = await fetch(`${API_BASE_URL}/blogs`);
    if (!response.ok) {
      throw new Error(`Error ${response.status}: ${response.statusText}`);
    }
    blogs = await response.json();

    const categories = [...new Set(blogs.map((blog) => blog.category))]
      .filter(Boolean)
      .sort((a, b) => a.localeCompare(b, "es"));
    for (const name of categories) {
      const option = document.createElement("option");
      option.value = name;
      option.textContent = name;
      categoryFilter.append(option);
    }
    renderBlogs();
  } catch (error) {
    blogStatus.textContent =
      "No se pudieron cargar los blogs. Intenta de nuevo más tarde.";
    blogStatus.classList.add("is-error");
    console.error("Error al cargar los blogs públicos:", error);
  }
}

searchInput.addEventListener("input", renderBlogs);
categoryFilter.addEventListener("change", renderBlogs);
loadBlogs();
