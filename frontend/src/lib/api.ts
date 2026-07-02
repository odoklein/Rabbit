// Central API client. Attaches the JWT and normalizes errors.

const TOKEN_KEY = "rabbit_token";

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}
export function setToken(t: string) {
  localStorage.setItem(TOKEN_KEY, t);
}
export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function handle(res: Response) {
  if (res.status === 401) {
    clearToken();
    if (!location.pathname.startsWith("/login")) location.href = "/login";
    throw new ApiError(401, "Unauthorized");
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      /* ignore */
    }
    throw new ApiError(res.status, typeof detail === "string" ? detail : "Request failed");
  }
  return res;
}

function authHeaders(): Record<string, string> {
  const t = getToken();
  return t ? { Authorization: `Bearer ${t}` } : {};
}

export const api = {
  async get<T>(path: string): Promise<T> {
    const res = await handle(await fetch(path, { headers: { ...authHeaders() } }));
    return res.json();
  },
  async post<T>(path: string, body?: unknown): Promise<T> {
    const res = await handle(
      await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: body === undefined ? undefined : JSON.stringify(body),
      }),
    );
    return res.status === 204 ? (undefined as T) : res.json();
  },
  async put<T>(path: string, body?: unknown): Promise<T> {
    const res = await handle(
      await fetch(path, {
        method: "PUT",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify(body),
      }),
    );
    return res.json();
  },
  async del(path: string): Promise<void> {
    await handle(await fetch(path, { method: "DELETE", headers: { ...authHeaders() } }));
  },
  // form-encoded login (OAuth2PasswordRequestForm)
  async login(email: string, password: string): Promise<{ access_token: string; role: string }> {
    const form = new URLSearchParams({ username: email, password });
    const res = await handle(
      await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: form.toString(),
      }),
    );
    return res.json();
  },
  // download a blob (exports)
  async download(path: string, body: unknown): Promise<Blob> {
    const res = await handle(
      await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...authHeaders() },
        body: JSON.stringify(body),
      }),
    );
    return res.blob();
  },
};
