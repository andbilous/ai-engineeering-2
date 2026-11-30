import { useState } from "react";
import { describe, explain } from "../api.js";

// Two experiments for TODO 2 (async) and TODO 5 (rate limit). Each one spends real model calls.
export default function ChecksTab({ apiKey, products }) {
  const [parallel, setParallel] = useState(null);
  const [burst, setBurst] = useState(null);
  const [busy, setBusy] = useState(false);

  async function runParallel() {
    setBusy(true);
    setParallel({ running: true });
    const items = products.slice(0, 5);
    const t0 = performance.now();
    const rows = await Promise.all(
      items.map(async (p) => {
        const s = performance.now();
        try {
          await describe(apiKey, p, true); // fresh: the cache must not hide the model call
          return { id: p.id, ok: true, start: s - t0, end: performance.now() - t0 };
        } catch (e) {
          return { id: p.id, ok: false, start: s - t0, end: performance.now() - t0, err: explain(e).title };
        }
      }),
    );
    const total = performance.now() - t0;
    const sum = rows.reduce((a, r) => a + (r.end - r.start), 0);
    setParallel({ rows, total, sum });
    setBusy(false);
  }

  async function runBurst() {
    setBusy(true);
    const p = products[0];
    const codes = [];
    setBurst({ codes: [] });
    for (let i = 0; i < 12; i++) {
      try {
        const r = await describe(apiKey, p);
        codes.push({ status: 200, cached: r.cached });
      } catch (e) {
        codes.push({ status: e.status, retryAfter: e.retryAfter });
      }
      setBurst({ codes: [...codes] });
    }
    setBusy(false);
  }

  const maxEnd = parallel?.rows ? Math.max(...parallel.rows.map((r) => r.end)) : 1;

  return (
    <div className="grid-2">
      <section className="card">
        <h2>5 запитів паралельно</h2>
        <p className="muted">
          Браузер шле 5 запитів одночасно (fresh=true, щоб кеш не сховав виклик моделі). Якщо сервер обслуговує їх по
          одному, кожен наступний чекає попереднього: смужки різної довжини, а загальний час ≈ сумі. Після TODO 2 вони мають стати паралельними.
        </p>
        <button className="primary" disabled={busy || !products.length} onClick={runParallel}>
          Запустити
        </button>
        {parallel?.rows && (
          <>
            <div className="timeline">
              {parallel.rows.map((r) => (
                <div className="timeline-row" key={r.id}>
                  <span className="muted">{r.id}</span>
                  <div className="timeline-track">
                    <div
                      className={`timeline-bar ${r.ok ? "" : "timeline-bar-err"}`}
                      style={{ left: `${(100 * r.start) / maxEnd}%`, width: `${(100 * (r.end - r.start)) / maxEnd}%` }}
                      title={r.err ?? `${Math.round(r.end - r.start)} мс`}
                    />
                  </div>
                </div>
              ))}
            </div>
            <p>
              Загалом <strong>{(parallel.total / 1000).toFixed(1)} с</strong>, сума окремих запитів{" "}
              {(parallel.sum / 1000).toFixed(1)} с
            </p>
          </>
        )}
        {parallel?.running && <p className="muted">Чекаємо на модель…</p>}
      </section>

      <section className="card">
        <h2>12 запитів поспіль</h2>
        <p className="muted">
          Один ключ, один товар, 12 запитів підряд. Після TODO 5 запит №11 має отримати 429 з Retry-After, а після
          TODO 4 більшість відповідей прийде з кешу.
        </p>
        <button className="primary" disabled={busy || !products.length} onClick={runBurst}>
          Запустити
        </button>
        {burst && (
          <div className="chips">
            {burst.codes.map((c, i) => (
              <span key={i} className={`chip chip-${c.status === 200 ? "ok" : c.status === 429 ? "limit" : "err"}`}>
                №{i + 1}: {c.status}
                {c.cached ? " · кеш" : ""}
                {c.retryAfter ? ` · ${c.retryAfter} с` : ""}
              </span>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
