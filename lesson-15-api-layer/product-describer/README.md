# Заняття 15. Генератор описів товарів

Інтернет-магазин продає навушники, кавоварки, рюкзаки та ще кілька десятків товарів. Менеджери обирають товар в адмінці, а сервіс складає опис з його характеристик через LLM. Описи модель пише нормальні, але менеджери вже надіслали сім скарг: вони зібрані в адмінці, у блоці «Баги від магазину». Ваше завдання — відтворити кожен баг, знайти причину і виправити його. Як саме виправляти, вирішуєте ви разом зі своїм coding-агентом.

Магазин, товари й менеджери вигадані.

## Що є

| Що | Де |
| --- | --- |
| Адмінка на React, її не змінюємо | `frontend/` |
| Сервіс на FastAPI | `backend/app/` |
| 50 товарів у 7 категоріях | `data/products.jsonl` |
| Тести з фейковою моделлю, без звернень до OpenRouter | `backend/tests/` |

## Запуск

Потрібні Python 3.12, Node 18+ і ключ OpenRouter.

```bash
cp .env.example .env                 # вставте OPENROUTER_API_KEY

# термінал 1: сервіс
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000      # документація: http://127.0.0.1:8000/docs

# термінал 2: адмінка
cd frontend
npm install
npm run dev                          # http://localhost:5173

# тести
cd backend && pytest
```

## Що очікує адмінка

Адмінку ми не змінюємо, тому сервіс має відповідати так, як вона вміє читати.

| Запит | Відповідь |
| --- | --- |
| `GET /api/products` | список товарів |
| `POST /api/describe` `{product, fresh}` | `{description, cached, model, usage}`; `fresh: true` — кнопка «Ще варіант» |
| `POST /api/describe/stream` `{product}` | `text/event-stream`, події `token` з `{"text": "..."}`, наприкінці `done` з `{"cached": false}`, при збої `error` з `{"message": "..."}` |
| `POST /api/batch` `{product_ids}` | `202` і `{job_id}` |
| `GET /api/jobs/{job_id}` | `{status, total, done, results}`; `status` — `queued`, `running`, `done` або `failed`; `results` — `[{id, description, cached}]` або `[{id, error}]` |

Адмінка шле менеджера в заголовку `X-API-Key`: `dev-key-1`, `dev-key-2`, `dev-key-3`. Вона розуміє коди `401`, `422`, `429` (і показує відлік із заголовка `Retry-After`), `501` і `502`.
