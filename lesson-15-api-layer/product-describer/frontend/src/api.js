// Calls to the FastAPI backend. Ready, you do not need to change the frontend.

export class ApiError extends Error {
  constructor(status, detail, retryAfter = null) {
    super(typeof detail === "string" ? detail : JSON.stringify(detail));
    this.status = status;
    this.detail = detail;
    this.retryAfter = retryAfter;
  }
}

function headers(key) {
  const h = { "Content-Type": "application/json" };
  if (key) h["X-API-Key"] = key;
  return h;
}

async function fail(res) {
  let detail = res.statusText;
  try {
    detail = (await res.json()).detail ?? detail;
  } catch {
    /* not JSON */
  }
  const retry = res.headers.get("Retry-After");
  throw new ApiError(res.status, detail, retry ? Number(retry) : null);
}

async function request(path, { key, method = "GET", body } = {}) {
  let res;
  try {
    res = await fetch(path, { method, headers: headers(key), body: body && JSON.stringify(body) });
  } catch {
    throw new ApiError(0, "Бекенд не відповідає");
  }
  if (!res.ok) await fail(res);
  return res.json();
}

export const getProducts = () => request("/api/products");
export const describe = (key, product, fresh = false) =>
  request("/api/describe", { key, method: "POST", body: { product, fresh } });
export const startBatch = (key, productIds) =>
  request("/api/batch", { key, method: "POST", body: { product_ids: productIds } });
export const getJob = (key, jobId) => request(`/api/jobs/${jobId}`, { key });

// POST + fetch instead of EventSource: EventSource cannot send the X-API-Key header.
export async function describeStream(key, product, { onToken, onDone, signal }) {
  let res;
  try {
    res = await fetch("/api/describe/stream", {
      method: "POST",
      headers: headers(key),
      body: JSON.stringify({ product, fresh: false }),
      signal,
    });
  } catch (e) {
    if (e.name === "AbortError") throw e;
    throw new ApiError(0, "Бекенд не відповідає");
  }
  if (!res.ok) await fail(res);

  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, "\n");
    let cut;
    while ((cut = buffer.indexOf("\n\n")) !== -1) {
      const block = buffer.slice(0, cut);
      buffer = buffer.slice(cut + 2);
      let event = "message";
      let data = "";
      for (const line of block.split("\n")) {
        if (line.startsWith("event:")) event = line.slice(6).trim();
        else if (line.startsWith("data:")) data += line.slice(5).trim();
      }
      if (!data) continue; // comments and keep-alive pings
      const payload = JSON.parse(data);
      if (event === "token") onToken(payload.text ?? "");
      else if (event === "done") onDone?.(payload);
      else if (event === "error") throw new ApiError(502, payload.message ?? "помилка моделі");
    }
  }
}

// One place that turns an error into a message for the manager (and a hint for the student).
export function explain(err) {
  if (!(err instanceof ApiError)) return { title: "Помилка", hint: String(err) };
  const d = err.detail;
  switch (err.status) {
    case 0:
      return { title: "Бекенд не відповідає", hint: "Запустіть: cd backend && uvicorn app.main:app --reload --port 8000" };
    case 501:
      return { title: `Ще не реалізовано: TODO ${d?.todo ?? "?"}`, hint: d?.where ?? "", todo: true };
    case 401:
      return { title: "401: доступ заборонено", hint: "Оберіть інший API-ключ угорі" };
    case 422:
      return {
        title: "422: некоректний запит",
        hint: Array.isArray(d) ? d.map((e) => `${e.loc?.slice(1).join(".")}: ${e.msg}`).join("; ") : String(d),
      };
    case 429:
      return { title: "429: забагато запитів", hint: "Ліміт на ключ вичерпано", retryAfter: err.retryAfter };
    case 502:
      return { title: "502: модель недоступна", hint: typeof d === "string" ? d : JSON.stringify(d) };
    default:
      return { title: `Помилка ${err.status}`, hint: typeof d === "string" ? d : JSON.stringify(d) };
  }
}
