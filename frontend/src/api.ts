const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = 25_000;

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const token = localStorage.getItem("companion_api_token");
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);
  try {
    const response = await fetch(`${API}${path}`, {
      ...init,
      signal: init?.signal || controller.signal,
      headers: {
        "Content-Type": "application/json",
        "X-Request-ID": crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`,
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(init?.headers || {}),
      },
    });
    if (!response.ok) {
      const body = await response.json().catch(() => ({}));
      const detail = body.detail;
      const message = typeof detail === "string" ? detail : (detail?.message || (detail ? JSON.stringify(detail) : `Request failed (${response.status})`));
      const error = new Error(message);
      (error as any).status = response.status;
      (error as any).requestId = response.headers.get("X-Request-ID");
      throw error;
    }
    return response.json();
  } catch (error: any) {
    if (error?.name === "AbortError") throw new Error("Request timed out or was cancelled. Check the connection and retry.");
    if (error instanceof TypeError) throw new Error("Unable to reach Companion OS backend. Verify that the API server is running.");
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  post: <T,>(path: string, body?: unknown) => request<T>(path, { method: "POST", body: JSON.stringify(body ?? {}) }),
  postWithBearer: <T,>(path: string, body: unknown, bearer: string) => request<T>(path, {
    method: "POST",
    body: JSON.stringify(body),
    headers: { Authorization: `Bearer ${bearer}` },
  }),
  put: <T,>(path: string, body: unknown) => request<T>(path, { method: "PUT", body: JSON.stringify(body) }),
  patch: <T,>(path: string, body: unknown) => request<T>(path, { method: "PATCH", body: JSON.stringify(body) }),
  delete: <T,>(path: string) => request<T>(path, { method: "DELETE" }),
};
