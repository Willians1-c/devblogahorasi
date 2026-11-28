const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const CMS_URL = window.CMS_URL || "http://127.0.0.1:5173/";
const loginForm = document.getElementById("loginForm");
const loginStatus = document.getElementById("loginStatus");
const submitButton = loginForm.querySelector('button[type="submit"]');
const requiresLogin = new URLSearchParams(window.location.search).has("reauth");

localStorage.removeItem("devblog_token");

async function checkExistingSession() {
  if (requiresLogin) {
    try {
      await fetch(`${API_BASE_URL}/auth/logout`, {
        method: "POST",
        credentials: "include"
      });
    } catch {
      loginStatus.textContent = "No se pudo comprobar la sesión con la API.";
    }
    return;
  }

  try {
    const response = await fetch(`${API_BASE_URL}/auth/me`, {
      credentials: "include"
    });
    if (response.ok) {
      window.location.replace(CMS_URL);
    }
  } catch {
    // Keep the login form available when the API is offline.
  }
}

const sessionReady = checkExistingSession();

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginStatus.textContent = "";
  submitButton.disabled = true;

  await sessionReady;

  const credentials = {
    username: document.getElementById("loginUsername").value.trim(),
    password: document.getElementById("loginPassword").value
  };

  try {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(credentials)
    });
    const result = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        (result && (result.detail || result.message)) ||
        `Error ${response.status}: ${response.statusText}`
      );
    }

    if (!result || result.role !== "admin") {
      throw new Error("La cuenta no tiene acceso al panel de administración.");
    }

    window.location.assign(CMS_URL);
  } catch (error) {
    loginStatus.textContent = error instanceof TypeError
      ? "No se pudo conectar con la API. Inicia el servidor desde VS Code con “API + Frontend”."
      : error.message || "No fue posible iniciar sesión.";
    submitButton.disabled = false;
  }
});
