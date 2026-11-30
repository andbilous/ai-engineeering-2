// The practice in one screen: what to do, where, and how to see that it works.
const TASKS = [
  {
    n: 1,
    title: "Ключ доступу",
    what: "Без X-API-Key або з чужим ключем — 401.",
    where: "app/deps.py",
    check: "Угорі оберіть «чужий ключ» і натисніть «Згенерувати».",
  },
  {
    n: 2,
    title: "Async",
    what: "AsyncOpenAI один раз у lifespan, await замість синхронного виклику.",
    where: "app/llm.py, app/main.py, app/deps.py",
    check: "«Перевірки» → 5 паралельно: загальний час ≈ найдовшому запиту, а не сумі.",
  },
  {
    n: 3,
    title: "Стрім",
    what: "POST /api/describe/stream через SSE: події token, done, error.",
    where: "app/main.py, app/llm.py",
    check: "«Товар» → «Стрімом»: текст з'являється частинами, видно «перший токен».",
  },
  {
    n: 4,
    title: "Кеш у Redis",
    what: "Ключ з товару, моделі й версії промпту, TTL 1 год; fresh=true обходить кеш.",
    where: "app/cache.py, app/main.py",
    check: "«Згенерувати» двічі: другий раз бейдж «з кешу» і кілька мілісекунд.",
  },
  {
    n: 5,
    title: "Rate limit",
    what: "10 запитів/хв на ключ, INCR + EXPIRE в одній транзакції, 429 з Retry-After.",
    where: "app/ratelimit.py",
    check: "«Перевірки» → 12 поспіль: №11 і №12 отримують 429.",
  },
  {
    n: 6,
    title: "Фонова задача",
    what: "POST /api/batch → 202 і job_id, статус у Redis, GET /api/jobs/{id}.",
    where: "app/jobs.py, app/main.py",
    check: "«Каталог» → «Згенерувати каталог»: прогрес росте, повторний запуск майже миттєвий.",
  },
  {
    n: 7,
    title: "Docker і CI",
    what: "Dockerfile, сервіс api у compose.yaml, GitHub Actions з pytest.",
    where: "backend/Dockerfile, compose.yaml, .github/workflows/",
    check: "docker compose up піднімає все; CI зелений.",
  },
];

export default function TasksTab() {
  return (
    <section className="card">
      <h2>Що зробити</h2>
      <p className="muted">
        Зараз сервіс працює наївно: без ключів, кешу й лімітів, а модель викликається синхронно. Закрийте TODO по черзі.
        Після кожного запустіть <code>pytest tests/test_todoN_*.py</code> і перевірте в інтерфейсі.
      </p>
      <ol className="tasks">
        {TASKS.map((t) => (
          <li key={t.n}>
            <div className="task-head">
              <span className="task-n">TODO {t.n}</span>
              <strong>{t.title}</strong>
              <code className="task-where">{t.where}</code>
            </div>
            <div>{t.what}</div>
            <div className="muted">Перевірка: {t.check}</div>
          </li>
        ))}
      </ol>
    </section>
  );
}
