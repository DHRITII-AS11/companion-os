const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const REQUEST_TIMEOUT_MS = 25_000;

export class ApiError extends Error {
  status: number;
  requestId: string | null;
  constructor(message: string, status: number, requestId: string | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.requestId = requestId;
  }
}

function errorMessage(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (detail && typeof detail === "object") {
    const value = detail as { message?: unknown };
    if (typeof value.message === "string") return value.message;
    return JSON.stringify(detail);
  }
  return `Request failed (${status})`;
}

/** Central transport for JSON and binary/multipart API operations. */
async function response(path: string, init: RequestInit = {}, timeoutMs = REQUEST_TIMEOUT_MS): Promise<Response> {
  const token = localStorage.getItem("companion_api_token");
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), timeoutMs);
  const externalSignal = init.signal;
  const abortFromCaller = () => controller.abort();
  if (externalSignal?.aborted) controller.abort();
  else externalSignal?.addEventListener("abort", abortFromCaller, { once: true });

  try {
    const headers = new Headers(init.headers);
    if (!headers.has("X-Request-ID")) {
      headers.set("X-Request-ID", crypto.randomUUID?.() || `${Date.now()}-${Math.random().toString(16).slice(2)}`);
    }
    if (token && !headers.has("Authorization")) headers.set("Authorization", `Bearer ${token}`);
    const isForm = typeof FormData !== "undefined" && init.body instanceof FormData;
    const isBinary = typeof Blob !== "undefined" && init.body instanceof Blob;
    if (init.body !== undefined && !isForm && !isBinary && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }

    const result = await fetch(`${API}${path}`, {
      ...init,
      headers,
      signal: controller.signal,
    });
    if (!result.ok) {
      const body = await result.json().catch(() => ({}));
      throw new ApiError(errorMessage(body?.detail, result.status), result.status, result.headers.get("X-Request-ID"));
    }
    return result;
  } catch (error: any) {
    if (error instanceof ApiError) throw error;
    if (error?.name === "AbortError") {
      throw new Error(externalSignal?.aborted ? "Request cancelled." : "Request timed out. Check the connection and retry.");
    }
    if (error instanceof TypeError) throw new Error("Unable to reach Companion OS backend. Verify that the API server is running.");
    throw error;
  } finally {
    window.clearTimeout(timeout);
    externalSignal?.removeEventListener("abort", abortFromCaller);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const result = await response(path, init);
  if (result.status === 204) return undefined as T;
  return result.json() as Promise<T>;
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
  /** Use for multipart uploads, downloads and other non-JSON responses. */
  response: (path: string, init?: RequestInit, timeoutMs?: number) => response(path, init, timeoutMs),
};
