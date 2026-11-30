import { useEffect, useState } from "react";
import { getProducts } from "./api.js";
import CatalogTab from "./components/CatalogTab.jsx";
import ChecksTab from "./components/ChecksTab.jsx";
import ErrorBanner from "./components/ErrorBanner.jsx";
import ProductTab from "./components/ProductTab.jsx";
import TasksTab from "./components/TasksTab.jsx";

const KEYS = [
  { value: "dev-key-1", label: "Олена (dev-key-1)" },
  { value: "dev-key-2", label: "Максим (dev-key-2)" },
  { value: "dev-key-3", label: "Ірина (dev-key-3)" },
  { value: "stolen-key", label: "чужий ключ" },
  { value: "", label: "без ключа" },
];

const TABS = [
  { id: "tasks", label: "Завдання" },
  { id: "product", label: "Товар" },
  { id: "catalog", label: "Каталог" },
  { id: "checks", label: "Перевірки" },
];

export default function App() {
  const [apiKey, setApiKey] = useState("dev-key-1");
  const [tab, setTab] = useState("tasks");
  const [products, setProducts] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    getProducts().then(setProducts).catch(setError);
  }, []);

  return (
    <div className="app">
      <header className="header">
        <div>
          <h1>Описи товарів</h1>
          <p className="muted">адмінка магазину · генерація через LLM</p>
        </div>
        <label className="key-picker">
          <span>Менеджер (X-API-Key)</span>
          <select value={apiKey} onChange={(e) => setApiKey(e.target.value)}>
            {KEYS.map((k) => (
              <option key={k.label} value={k.value}>
                {k.label}
              </option>
            ))}
          </select>
        </label>
      </header>

      <nav className="tabs">
        {TABS.map((t) => (
          <button key={t.id} className={`tab ${tab === t.id ? "tab-active" : ""}`} onClick={() => setTab(t.id)}>
            {t.label}
          </button>
        ))}
      </nav>

      <ErrorBanner error={error} />
      {tab === "tasks" && <TasksTab />}
      {tab === "product" && <ProductTab apiKey={apiKey} products={products} />}
      {tab === "catalog" && <CatalogTab apiKey={apiKey} products={products} />}
      {tab === "checks" && <ChecksTab apiKey={apiKey} products={products} />}
    </div>
  );
}
