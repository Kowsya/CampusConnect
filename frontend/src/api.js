// One small API client. All backend calls go through here (deep module: pages never build URLs or headers).
const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const KEY = "cc_token";

export const tokenStore = {
  get: () => sessionStorage.getItem(KEY), // sessionStorage: cleared when the tab closes
  set: (t) => sessionStorage.setItem(KEY, t),
  clear: () => sessionStorage.removeItem(KEY),
};

export class ApiError extends Error {
  constructor(message, status) { super(message); this.status = status; }
}

function explain(body, status) {
  if (body?.errors?.length) return body.errors.map((e) => `${e.field}: ${e.message}`).join("; ");
  return body?.detail || `Request failed (${status})`;
}

export async function api(path, { method = "GET", json, form, params } = {}) {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  const headers = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;
  let body;
  if (json !== undefined) { headers["Content-Type"] = "application/json"; body = JSON.stringify(json); }
  if (form) body = form;
  let res;
  try {
    res = await fetch(`${BASE}${path}${qs}`, { method, headers, body });
  } catch {
    throw new ApiError("Cannot reach the server. It may be waking up - wait a few seconds and retry.", 0);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) throw new ApiError(explain(data, res.status), res.status);
  return data;
}

export const ping = () => fetch(`${BASE}/api/health`).then((r) => r.ok).catch(() => false);

// For binary responses (PDF downloads) - opens the file in a new tab rather than returning JSON.
export async function apiOpenFile(path) {
  const token = tokenStore.get();
  const res = await fetch(`${BASE}${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new ApiError(explain(data, res.status), res.status);
  }
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  window.open(url, "_blank");
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
