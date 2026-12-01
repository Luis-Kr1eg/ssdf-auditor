async function req<T>(method: string, url: string, body?: any): Promise<T> {
  const init: RequestInit = { method };
  if (body instanceof FormData) init.body = body;
  else if (body !== undefined) { init.body = JSON.stringify(body); init.headers = { "Content-Type": "application/json" }; }
  const r = await fetch(url, init);
  if (!r.ok) {
    let msg = `${r.status}`;
    try { const j = await r.json(); msg = typeof j.detail === "string" ? j.detail : JSON.stringify(j.detail); } catch { /* sem corpo */ }
    throw new Error(msg);
  }
  return r.json();
}

export const api = {
  get: <T,>(u: string) => req<T>("GET", u),
  post: <T,>(u: string, b?: any) => req<T>("POST", u, b),
  put: <T,>(u: string, b?: any) => req<T>("PUT", u, b),
  patch: <T,>(u: string, b?: any) => req<T>("PATCH", u, b),
  del: <T,>(u: string) => req<T>("DELETE", u),
};
