const API = (import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000").replace(/\/$/, "");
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
  if (typeof detail === "string" && detail.trim()) return detail;
  if (detail && typeof detail === "object") {
    const value = detail as { message?: unknown; detail?: unknown };
    if (typeof value.message === "string") return value.message;
    if (typeof value.detail === "string") return value.detail;
    if (typeof value.detail === "string") return value.detail;
    return JSON.stringify(detail);
  }
  return `Request failed (${status})`;
}

/** Central transport for JSON, multipart and binary API operations. */
async function response(path: string, init: RequestInit = {}, timeoutMs = REQUEST_TIMEOUT_MS): Promise<Response> {
  const token = localStorage.getItem("companion_api_token");
  const controller = new AbortController();
  const safeTimeout = Number.isFinite(timeoutMs) && timeoutMs > 0 ? timeoutMs : REQUEST_TIMEOUT_MS;
  const timeout = window.setTimeout(() => controller.abort(), safeTimeout);
  const externalSignal = init.signal;
  let timedOut = false;
  let timedOut = false;
  const abortFromCaller = () => controller.abort();
  if (externalSignal?.aborted) controller.abort();
  else externalSignal?.addEventListener("abort", abortFromCaller, { once: true });

  const headers = new Headers(init.headers);
  const requestId = headers.get("X-Request-ID") || (typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`);
  headers.set("X-Request-ID", requestId);
  if (token && !headers.has("Authorization")) headers.set("Authorization", `Bearer ${token}`);
  const isForm = typeof FormData !== "undefined" && init.body instanceof FormData;
  const isBinary = typeof Blob !== "undefined" && init.body instanceof Blob;
  if (init.body !== undefined && !isForm && !isBinary && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const headers = new Headers(init.headers);
  const requestId = headers.get("X-Request-ID") || (typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : `${Date.now()}-${Math.random().toString(16).slice(2)}`);
  headers.set("X-Request-ID", requestId);
  if (token && !headers.has("Authorization")) headers.set("Authorization", `Bearer ${token}`);
  const isForm = typeof FormData !== "undefined" && init.body instanceof FormData;
  const isBinary = typeof Blob !== "undefined" && init.body instanceof Blob;
  if (init.body !== undefined && !isForm && !isBinary && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  try {
    const result = await fetch(`${API}${path.startsWith("/") ? path : `/${path}`}`, {
      ...init, headers, signal: controller.signal,
    });
    if (!result.ok) {
      const raw = await result.text().catch(() => "");
      let detail: unknown = raw;
      try { const parsed = raw ? JSON.parse(raw) : undefined; detail = parsed?.detail ?? parsed; } catch { /* non-JSON error body */ }
      throw new ApiError(errorMessage(detail, result.status), result.status, result.headers.get("X-Request-ID") || requestId);
    }
    return result;
  } catch (error: any) {
    if (error instanceof ApiError) throw error;
    if (error?.name === "AbortError") {
      timedOut = !externalSignal?.aborted;
      throw new Error(timedOut ? "Request timed out. Check the connection and retry." : "Request cancelled.");
    }
    if (error instanceof TypeError) throw new Error("Unable to reach Companion OS backend. Verify that the API server is running.");
    throw error;
  } finally {
    window.clearTimeout(timeout);
    externalSignal?.removeEventListener("abort", abortFromCaller);
  }
}

async function request<T>(path: string, init?: RequestInit, timeoutMs?: number): Promise<T> {
  const result = await response(path, init, timeoutMs);
  if (result.status === 204 || result.status === 205) return undefined as T;
  const contentType = result.headers.get("content-type") || "";
  if (!contentType.includes("json")) {
    throw new Error(`Expected a JSON response from ${path}, received ${contentType || "an unknown content type"}.`);
  }
  return result.json() as Promise<T>;
}

export const api = {
  get: <T,>(path: string, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "GET", signal: options?.signal }, options?.timeoutMs),
  post: <T,>(path: string, body?: unknown, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body ?? {}), signal: options?.signal }, options?.timeoutMs),
  postWithBearer: <T,>(path: string, body: unknown, bearer: string, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body), headers: { Authorization: `Bearer ${bearer}` }, signal: options?.signal }, options?.timeoutMs),
  put: <T,>(path: string, body: unknown, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "PUT", body: JSON.stringify(body), signal: options?.signal }, options?.timeoutMs),
  patch: <T,>(path: string, body: unknown, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "PATCH", body: JSON.stringify(body), signal: options?.signal }, options?.timeoutMs),
  delete: <T,>(path: string, options?: { signal?: AbortSignal; timeoutMs?: number }) =>
    request<T>(path, { method: "DELETE", signal: options?.signal }, options?.timeoutMs),
  /** Use for multipart uploads, downloads and other non-JSON responses. */
  response: (path: string, init?: RequestInit, timeoutMs?: number) => response(path, init, timeoutMs),
};
