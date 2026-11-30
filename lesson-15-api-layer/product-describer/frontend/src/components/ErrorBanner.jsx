import { useEffect, useState } from "react";
import { explain } from "../api.js";

export default function ErrorBanner({ error }) {
  const info = error ? explain(error) : null;
  const [left, setLeft] = useState(null);

  useEffect(() => {
    if (!info?.retryAfter) return setLeft(null);
    setLeft(info.retryAfter);
    const t = setInterval(() => setLeft((s) => (s > 1 ? s - 1 : 0)), 1000);
    return () => clearInterval(t);
  }, [error]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!info) return null;
  return (
    <div className={`banner ${info.todo ? "banner-todo" : "banner-error"}`} role="alert">
      <strong>{info.title}</strong>
      {info.hint && <span className="banner-hint">{info.hint}</span>}
      {left !== null && <span className="banner-hint">Спробуйте через {left} с (Retry-After)</span>}
    </div>
  );
}
