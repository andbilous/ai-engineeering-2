import { useEffect, useRef, useState } from "react";
import { getJob, startBatch } from "../api.js";
import ErrorBanner from "./ErrorBanner.jsx";

export default function CatalogTab({ apiKey, products }) {
  const [checked, setChecked] = useState(() => new Set());
  const [job, setJob] = useState(null);
  const [jobId, setJobId] = useState(null);
  const [error, setError] = useState(null);
  const [startedAt, setStartedAt] = useState(null);
  const timer = useRef(null);

  useEffect(() => setChecked(new Set(products.slice(0, 10).map((p) => p.id))), [products]);
  useEffect(() => () => clearInterval(timer.current), []);

  const toggle = (id) => {
    const next = new Set(checked);
    next.has(id) ? next.delete(id) : next.add(id);
    setChecked(next);
  };

  async function run() {
    clearInterval(timer.current);
    setError(null);
    setJob(null);
    try {
      const { job_id } = await startBatch(apiKey, [...checked]);
      setJobId(job_id);
      setStartedAt(performance.now());
      const poll = async () => {
        try {
          const j = await getJob(apiKey, job_id);
          setJob(j);
          if (j.status === "done" || j.status === "failed") clearInterval(timer.current);
        } catch (e) {
          setError(e);
          clearInterval(timer.current);
        }
      };
      await poll();
      timer.current = setInterval(poll, 1000);
    } catch (e) {
      setError(e);
    }
  }

  const byId = Object.fromEntries(products.map((p) => [p.id, p]));
  const pct = job?.total ? Math.round((100 * (job.done ?? 0)) / job.total) : 0;
  const finished = job && (job.status === "done" || job.status === "failed");

  return (
    <div className="grid-2 grid-catalog">
      <section className="card">
        <h2>Каталог</h2>
        <div className="actions">
          <button onClick={() => setChecked(new Set(products.map((p) => p.id)))}>Усі {products.length}</button>
          <button onClick={() => setChecked(new Set())}>Жодного</button>
          <button className="primary" disabled={!checked.size} onClick={run}>
            Згенерувати каталог ({checked.size})
          </button>
        </div>
        <ul className="catalog-list">
          {products.map((p) => (
            <li key={p.id}>
              <label>
                <input type="checkbox" checked={checked.has(p.id)} onChange={() => toggle(p.id)} />
                <span className="muted">{p.id}</span> {p.name}
              </label>
            </li>
          ))}
        </ul>
      </section>

      <section className="card">
        <h2>Фонова задача</h2>
        <ErrorBanner error={error} />
        {jobId && (
          <p className="muted">
            job_id <code>{jobId}</code> · статус <strong>{job?.status ?? "…"}</strong>
            {finished && startedAt && <> · {((performance.now() - startedAt) / 1000).toFixed(1)} с</>}
          </p>
        )}
        {job && (
          <>
            <div className="progress" aria-label="прогрес">
              <div className="progress-bar" style={{ width: `${pct}%` }} />
            </div>
            <p className="muted">
              {job.done ?? 0} з {job.total} · з кешу {job.results?.filter((r) => r.cached).length ?? 0}
            </p>
            <table className="results">
              <tbody>
                {(job.results ?? []).map((r) => (
                  <tr key={r.id}>
                    <td className="muted">{r.id}</td>
                    <td>
                      <div className="result-name">
                        {byId[r.id]?.name}
                        {r.cached && <span className="badge badge-cache">з кешу</span>}
                      </div>
                      {r.error ? <div className="error-text">{r.error}</div> : <div className="result-text">{r.description}</div>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
        {!jobId && !error && <p className="muted">Позначте товари й запустіть генерацію: сервер відповість 202 одразу, а прогрес з'являтиметься тут.</p>}
      </section>
    </div>
  );
}
