import { useRef, useState } from "react";
import { describe, describeStream } from "../api.js";
import ErrorBanner from "./ErrorBanner.jsx";

const toRows = (attrs) => Object.entries(attrs ?? {}).map(([k, v]) => ({ k, v: String(v) }));
const fromRows = (rows) =>
  Object.fromEntries(
    rows
      .filter((r) => r.k.trim())
      .map((r) => [r.k.trim(), r.v !== "" && !isNaN(Number(r.v)) ? Number(r.v) : r.v]),
  );

export default function ProductTab({ apiKey, products }) {
  const [selected, setSelected] = useState("");
  const [name, setName] = useState("");
  const [category, setCategory] = useState("");
  const [rows, setRows] = useState([{ k: "", v: "" }]);
  const [result, setResult] = useState(null); // {text, cached, model, usage, ms, ttft, mode}
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const abortRef = useRef(null);

  function pick(id) {
    setSelected(id);
    const p = products.find((x) => x.id === id);
    if (!p) return;
    setName(p.name);
    setCategory(p.category ?? "");
    setRows(toRows(p.attributes).concat({ k: "", v: "" }));
    setResult(null);
    setError(null);
  }

  const product = () => ({ id: selected || null, name, category: category || null, attributes: fromRows(rows) });

  async function runPlain(fresh) {
    setBusy(true);
    setError(null);
    const t0 = performance.now();
    try {
      const r = await describe(apiKey, product(), fresh);
      setResult({ text: r.description, cached: r.cached, model: r.model, usage: r.usage, ms: performance.now() - t0, mode: fresh ? "ще варіант" : "звичайний" });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  async function runStream() {
    setBusy(true);
    setError(null);
    const t0 = performance.now();
    let ttft = null;
    let text = "";
    abortRef.current = new AbortController();
    setResult({ text: "", mode: "стрім", streaming: true });
    try {
      await describeStream(apiKey, product(), {
        signal: abortRef.current.signal,
        onToken: (piece) => {
          if (ttft === null) ttft = performance.now() - t0;
          text += piece;
          setResult({ text, mode: "стрім", streaming: true, ttft });
        },
        onDone: (d) => setResult({ text, mode: "стрім", cached: d.cached, ttft, ms: performance.now() - t0 }),
      });
    } catch (e) {
      if (e.name === "AbortError") setResult({ text: text + " …", mode: "стрім (зупинено)", ttft, ms: performance.now() - t0 });
      else {
        setError(e);
        setResult(text ? { text, mode: "стрім (обірвано)", ttft } : null);
      }
    } finally {
      setBusy(false);
      abortRef.current = null;
    }
  }

  const setRow = (i, field, value) => {
    const next = rows.map((r, j) => (j === i ? { ...r, [field]: value } : r));
    if (i === rows.length - 1 && value) next.push({ k: "", v: "" });
    setRows(next);
  };

  return (
    <div className="grid-2">
      <section className="card">
        <h2>Товар</h2>
        <label className="field">
          <span>З каталогу</span>
          <select value={selected} onChange={(e) => pick(e.target.value)}>
            <option value="">— оберіть або заповніть вручну —</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>
                {p.id} · {p.name}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          <span>Назва</span>
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Термос Тиса Pro 4" />
        </label>
        <label className="field">
          <span>Категорія</span>
          <input value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Термоси" />
        </label>
        <div className="field">
          <span>Характеристики</span>
          {rows.map((r, i) => (
            <div className="attr-row" key={i}>
              <input value={r.k} onChange={(e) => setRow(i, "k", e.target.value)} placeholder="характеристика" />
              <input value={r.v} onChange={(e) => setRow(i, "v", e.target.value)} placeholder="значення" />
            </div>
          ))}
        </div>
        <div className="actions">
          <button className="primary" disabled={busy} onClick={() => runPlain(false)}>Згенерувати</button>
          <button disabled={busy} onClick={runStream}>Стрімом</button>
          <button disabled={busy || !result} onClick={() => runPlain(true)} title="fresh=true: обійти кеш">Ще варіант</button>
          {abortRef.current && <button className="ghost" onClick={() => abortRef.current.abort()}>Зупинити</button>}
        </div>
      </section>

      <section className="card">
        <h2>Опис</h2>
        <ErrorBanner error={error} />
        {result ? (
          <>
            <p className={`description ${result.streaming ? "streaming" : ""}`}>{result.text || "…"}</p>
            <div className="badges">
              <span className="badge">{result.mode}</span>
              {result.cached && <span className="badge badge-cache">з кешу</span>}
              {result.ttft != null && <span className="badge">перший токен {Math.round(result.ttft)} мс</span>}
              {result.ms != null && <span className="badge">усього {Math.round(result.ms)} мс</span>}
              {result.usage && (
                <span className="badge">
                  токени {result.usage.prompt_tokens} → {result.usage.completion_tokens}
                </span>
              )}
              {result.model && <span className="badge badge-muted">{result.model}</span>}
            </div>
          </>
        ) : (
          !error && <p className="muted">Оберіть товар і натисніть «Згенерувати».</p>
        )}
      </section>
    </div>
  );
}
