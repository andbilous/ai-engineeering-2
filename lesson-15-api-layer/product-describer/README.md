# Заняття 15. Генератор описів товарів: API-шар

Менеджер інтернет-магазину відкриває в адмінці картку термоса, тисне «Згенерувати» і чекає чотири секунди на білий екран. Поруч його колега відкриває ту саму картку, і магазин платить за той самий опис удруге. А скрипт, який хтось лишив у циклі, за ніч витрачає весь баланс OpenRouter. Модель тут ні до чого: вона пише нормальні описи. Бракує шару між моделлю і клієнтами, і на занятті ви його напишете.

Магазин, товари й менеджери вигадані.

## Що вже є

Сервіс працює з першої хвилини, але наївно: без ключів, кешу й лімітів, а модель викликається синхронно всередині `async def`.

| Що | Де | Чіпати? |
| --- | --- | --- |
| Адмінка на React: вкладки «Завдання», «Товар», «Каталог», «Перевірки» | `frontend/` | ні |
| 50 товарів у 7 категоріях | `data/products.jsonl` | ні |
| Схеми запитів і відповідей | `backend/app/schemas.py` | ні |
| Промпт і виклик OpenRouter | `backend/app/llm.py` | так (TODO 2, 3) |
| Ендпоінти | `backend/app/main.py` | так |
| Ключі доступу, кеш, ліміт, фонові задачі | `backend/app/deps.py`, `cache.py`, `ratelimit.py`, `jobs.py` | так |
| Тести: фейкова модель і fakeredis, по файлу на кожен TODO | `backend/tests/` | ні |

Поки TODO не зроблено, ендпоінт відповідає 501 з його номером, а адмінка показує жовту підказку замість помилки.

## Запуск

Потрібні Python 3.12, Node 18+ і ключ OpenRouter. Docker не обов'язковий: без нього Redis працює в пам'яті через fakeredis, з тими самими командами.

```bash
cp .env.example .env                 # вставте OPENROUTER_API_KEY

# термінал 1: бекенд
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000      # документація: http://127.0.0.1:8000/docs

# термінал 2: адмінка
cd frontend
npm install
npm run dev                          # http://localhost:5173
```

Справжній Redis замість fakeredis: `docker compose up -d redis`, а в `.env` поставте `USE_FAKEREDIS=0`.

## Завдання

Робіть по черзі. Після кожного запустіть його тести і подивіться на результат в адмінці. Короткий варіант того самого — на вкладці «Завдання».

| TODO | Що зробити | Тести | Як побачити в адмінці |
| --- | --- | --- | --- |
| 1 | `X-API-Key` з `API_KEYS`, інакше 401 | `test_todo1_auth.py` | угорі «чужий ключ» → 401 |
| 2 | `AsyncOpenAI` один раз у `lifespan`, `await` замість синхронного виклику | `test_todo2_async.py` | «Перевірки» → 5 паралельно: час ≈ найдовшому запиту, а не сумі |
| 3 | `POST /api/describe/stream`: SSE з подіями `token`, `done`, `error` | `test_todo3_stream.py` | «Стрімом»: текст іде частинами, видно перший токен |
| 4 | Кеш у Redis: ключ з товару, моделі й версії промпту, TTL 1 год, `fresh=true` обходить кеш | `test_todo4_cache.py` | «Згенерувати» двічі: бейдж «з кешу» |
| 5 | 10 запитів/хв на ключ, `INCR` + `EXPIRE` в одній транзакції, 429 з `Retry-After` | `test_todo5_ratelimit.py` | «Перевірки» → 12 поспіль: №11 отримує 429 |
| 6 | `POST /api/batch` → 202 і `job_id`, статус у Redis, `GET /api/jobs/{id}` | `test_todo6_batch.py` | «Каталог»: прогрес, повторний запуск з кешу |
| 7 | Dockerfile, сервіс api у `compose.yaml`, GitHub Actions з pytest | `test_todo7_deploy.py` | `docker compose up` |

```bash
cd backend
pytest tests/test_todo1_auth.py -v   # один TODO
pytest                               # усе
```

Тести не ходять у мережу: модель підміняється через `app.dependency_overrides`, тому вони безкоштовні й однакові на вашому ноутбуці і в CI.

## На що звернути увагу

Стрім іде через `POST` і `fetch`, а не через `EventSource`, бо `EventSource` не вміє надсилати заголовок `X-API-Key`. З цієї ж причини ключ і ліміт перевіряються в залежностях (`Depends`), а не в тілі ендпоінту: коли тіло стрім-ендпоінту почало виконуватись, статус 200 уже відправлено, і 429 до клієнта не дійде.

Вкладка «Перевірки» витрачає справжні виклики моделі: 5 запитів у тесті на паралельність і до 12 у тесті ліміту (після TODO 4 більшість з кешу).

Для TODO 6 допишіть у цей README відповідь: що станеться із задачею, яка виконується, якщо перезапустити uvicorn? Чим тут допомогла б черга з окремим worker'ом (arq, RQ)?

Для TODO 7: workflow має лежати в `.github/workflows/` у корені вашого репозиторію, інакше GitHub його не побачить.

## Документація

- FastAPI: [async](https://fastapi.tiangolo.com/async/), [lifespan](https://fastapi.tiangolo.com/advanced/events/), [SSE](https://fastapi.tiangolo.com/tutorial/server-sent-events/), [BackgroundTasks](https://fastapi.tiangolo.com/tutorial/background-tasks/), [підміна залежностей у тестах](https://fastapi.tiangolo.com/advanced/testing-dependencies/), [Docker](https://fastapi.tiangolo.com/deployment/docker/)
- Redis: [SET](https://redis.io/docs/latest/commands/set/), [INCR](https://redis.io/docs/latest/commands/incr/), [EXPIRE](https://redis.io/docs/latest/commands/expire/), [redis-py](https://redis.io/docs/latest/develop/clients/redis-py/), [fakeredis](https://github.com/cunla/fakeredis-py)
- [429 і Retry-After (RFC 6585)](https://www.rfc-editor.org/rfc/rfc6585#section-4), [стрімінг OpenRouter](https://openrouter.ai/docs/api/reference/streaming), [Redis як service container у GitHub Actions](https://docs.github.com/en/actions/use-cases-and-examples/using-containerized-services/creating-redis-service-containers)
