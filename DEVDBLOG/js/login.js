const API_BASE_URL = window.API_BASE_URL || "http://127.0.0.1:8000/api/v1";
const loginForm = document.getElementById("loginForm");
const loginStatus = document.getElementById("loginStatus");
const submitButton = loginForm.querySelector('button[type="submit"]');
const requiresLogin = new URLSearchParams(window.location.search).has("reauth");

if (requiresLogin) {
  localStorage.removeItem("devblog_token");
} else if (localStorage.getItem("devblog_token")) {
  window.location.replace("index.html");
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginStatus.textContent = "";
  submitButton.disabled = true;

  const credentials = {
    username: document.getElementById("loginUsername").value.trim(),
    password: document.getElementById("loginPassword").value
  };

  try {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(credentials)
    });
    const result = await response.json().catch(() => null);

    if (!response.ok) {
      throw new Error(
        (result && (result.detail || result.message)) ||
        `Error ${response.status}: ${response.statusText}`
      );
    }

    if (!result || !result.token) {
      throw new Error("La API respondió sin un token de acceso válido.");
    }

    localStorage.setItem("devblog_token", result.token);
    window.location.assign("index.html");
  } catch (error) {
    loginStatus.textContent = error instanceof TypeError
      ? "No se pudo conectar con la API. Inicia el servidor desde VS Code con “API + Frontend”."
      : error.message || "No fue posible iniciar sesión.";
    submitButton.disabled = false;
  }
});
