import type { ApiConfig } from "./types";

export async function request<T>(path: string, config: ApiConfig, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (init.body && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  if (config.apiKey.trim()) headers.set("X-API-Key", config.apiKey.trim());
  if (config.accessToken.trim()) headers.set("Authorization", "Bearer " + config.accessToken.trim());

  const base = config.baseUrl.replace(/\/+$/, "");
  let response: Response;
  try {
    response = await fetch(base + path, { ...init, headers });
  } catch {
    throw new Error("Cannot reach the API. Check that FastAPI is running and the API URL is correct.");
  }

  if (!response.ok) {
    let detail = "The API request failed.";
    try {
      const payload = await response.json();
      detail = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail ?? payload);
    } catch { /* Use the generic message for non-JSON responses. */ }
    if (response.status === 401 && path !== "/api/v1/auth/login" && path !== "/api/v1/auth/bootstrap") {
      detail = "Your session is invalid or expired. Please sign in again.";
    }
    throw new Error(detail);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}
