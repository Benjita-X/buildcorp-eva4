export const API_URL = (import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api").replace(/\/+$/, "");

const ACCESS_KEY = "buildcorp_access_token";
const REFRESH_KEY = "buildcorp_refresh_token";

let traceListener = null;

export function setApiTraceListener(fn) {
  traceListener = fn;
}

export function getAccessToken() {
  return sessionStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return sessionStorage.getItem(REFRESH_KEY);
}

export function saveTokens(access, refresh) {
  if (access) sessionStorage.setItem(ACCESS_KEY, access);
  if (refresh) sessionStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  sessionStorage.removeItem(ACCESS_KEY);
  sessionStorage.removeItem(REFRESH_KEY);
}

function formatErrorMessage(status, data) {
  if (status === 401) {
    return "Sesión no válida o expirada (HTTP 401). Inicia sesión nuevamente.";
  }
  if (status === 403) {
    return data?.detail || "Tu rol no tiene permisos para realizar esta operación (HTTP 403).";
  }
  if (status === 429) {
    return "Límite de solicitudes superado en API Gateway (HTTP 429 Too Many Requests).";
  }
  if (data && typeof data === "object") {
    if (data.detail) return String(data.detail);
    const messages = Object.entries(data).map(([campo, err]) => {
      const texto = Array.isArray(err) ? err.join(" ") : String(err);
      return `${campo}: ${texto}`;
    });
    if (messages.length > 0) return messages.join(" | ");
  }
  return `Error en la solicitud (HTTP ${status}).`;
}

async function parseJsonSafe(response) {
  if (response.status === 204) return null;
  const text = await response.text();
  if (!text) return null;
  try {
    return JSON.parse(text);
  } catch {
    return { raw: text };
  }
}

async function tryRefreshToken() {
  const refresh = getRefreshToken();
  if (!refresh) return null;
  const resp = await fetch(`${API_URL}/auth/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!resp.ok) {
    clearTokens();
    return null;
  }
  const data = await parseJsonSafe(resp);
  if (data?.access) {
    saveTokens(data.access, refresh);
    return data.access;
  }
  return null;
}

export async function apiRequest(endpoint, { method = "GET", body = null, auth = true, isFormData = false } = {}) {
  const url = `${API_URL}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;

  const doFetch = async (tokenOverride = null) => {
    const headers = {};
    if (!isFormData) {
      headers["Content-Type"] = "application/json";
    }
    const token = tokenOverride || (auth ? getAccessToken() : null);
    if (auth && token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const options = { method, headers };
    if (body !== null && body !== undefined) {
      options.body = isFormData ? body : JSON.stringify(body);
    }

    return fetch(url, options);
  };

  let response = await doFetch();

  if (response.status === 401 && auth && !endpoint.includes("/auth/token")) {
    const newAccess = await tryRefreshToken();
    if (newAccess) {
      response = await doFetch(newAccess);
    }
  }

  const data = await parseJsonSafe(response);

  if (traceListener) {
    traceListener({
      method,
      url,
      status: response.status,
      ok: response.ok,
      data,
      timestamp: new Date().toLocaleTimeString("es-CL"),
    });
  }

  if (!response.ok) {
    const err = new Error(formatErrorMessage(response.status, data));
    err.status = response.status;
    err.data = data;
    throw err;
  }

  return data;
}

export async function loginJwt(username, password) {
  const tokens = await apiRequest("/auth/token/", {
    method: "POST",
    body: { username, password },
    auth: false,
  });
  saveTokens(tokens.access, tokens.refresh);
  const perfil = await apiRequest("/auth/me/");
  return perfil;
}
