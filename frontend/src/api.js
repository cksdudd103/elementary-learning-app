const csrf = () => window.HARU_CSRF || document.querySelector('meta[name="csrf-token"]')?.content || "";

async function parse(res) {
  const data = await res.json().catch(() => ({ ok: false, error: "응답을 읽지 못했습니다." }));
  if (!res.ok || data.ok === false) {
    throw new Error(data.error || "요청에 실패했습니다.");
  }
  return data;
}

export async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  headers["X-CSRFToken"] = csrf();
  const res = await fetch(path, { credentials: "same-origin", ...options, headers });
  return parse(res);
}

export const get = (path) => api(path);
export const post = (path, body) => api(path, { method: "POST", body: JSON.stringify(body || {}) });
export const put = (path, body) => api(path, { method: "PUT", body: JSON.stringify(body || {}) });
export const postForm = (path, form) => api(path, { method: "POST", body: form });
