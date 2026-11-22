# Production-setup для survey-web-app

Готовые файлы для задач 2–4. Структура архива повторяет структуру репозитория —
файлы кладутся на свои места поверх существующих.

## Что входит

| Файл | Куда положить | Что делает |
|---|---|---|
| `pyproject.toml` | корень репо | Poetry: зависимости + конфиги Ruff/mypy/pytest (заменяет `requirements.txt`) |
| `.pre-commit-config.yaml` | корень репо | Хуки: базовые проверки, Ruff (lint+format), mypy |
| `.env.example` | корень репо | Шаблон переменных окружения для команды |
| `src/core/config.py` | `src/core/` | Единый конфиг через pydantic-settings (замена) |
| `src/core/logging_config.py` | `src/core/` | Новый файл: настройка логирования |
| `src/security/config.py` | `src/security/` | Shim обратной совместимости (замена) — читает из единого конфига |
| `src/db/async_session.py` | `src/db/` | Замена: конфиг из settings, `echo` только в DEBUG |
| `src/services/ai_service.py` | `src/services/` | Замена: logging, типизированные исключения, DI |
| `src/app.py` | `src/` | Замена: убраны хаки, добавлено логирование |
| `tests/` | корень репо | Стартовые тесты + conftest с тестовым окружением |

## Порядок применения (выполнять из корня репозитория)

### Шаг 0. Скопировать файлы

Разархивируйте в корень репозитория (структура совпадает).

### Шаг 1. Задача 4 — чистка Git и окружение

```bash
# убрать из индекса Git мусор (файлы останутся на диске)
git rm -r --cached .idea
git rm --cached .DS_Store
git rm -r --cached frontend/.vite

# добавить .vite/ в frontend/.gitignore
echo ".vite/" >> frontend/.gitignore

git add .gitignore frontend/.gitignore
git commit -m "chore: remove IDE configs and build caches from VCS"
```

### Шаг 2. Задача 3 — Poetry и pre-commit

```bash
pip install poetry
poetry config virtualenvs.in-project true   # .venv будет внутри проекта
poetry install                              # создаст .venv и poetry.lock
echo "3.10" > .python-version

# удалить старый requirements.txt ПОСЛЕ успешного poetry install
git rm requirements.txt

# pre-commit
poetry run pre-commit install
poetry run pre-commit run --all-files       # первый прогон: много автофиксов

git add pyproject.toml poetry.lock .python-version .pre-commit-config.yaml
git commit -m "build: migrate to poetry, add pre-commit with ruff and mypy"
```

### Шаг 3. Задача 2 — рефакторинг

```bash
cp .env.example .env   # заполните реальными значениями

git add src/ tests/ .env.example
git commit -m "refactor: unified settings, logging, typed errors in LLM service"
poetry run pytest        # проверка, что ничего не сломалось
```

### Шаг 4 (опционально). Линт в CI

Добавьте job в `.github/workflows/ci-cd.yml` перед `build-and-push`:

```yaml
  lint:
    runs-on: ubuntu-22.04
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.10"
      - run: pipx run pre-commit run --all-files
```

## Что изменилось в коде (кратко)

- **Конфиг один**: все `os.getenv`/`load_dotenv` убраны из модулей, всё — через
  `src.core.config.settings`. Приложение падает при старте с понятной ошибкой,
  если не задана обязательная переменная, а не посреди запроса.
- **logging вместо print** в `ai_service.py`.
- **Типизированные исключения** `APITimeoutError`/`AuthenticationError`/`APIError`
  вместо разбора текста ошибки.
- **`get_llm_service`** — теперь FastAPI-зависимость; в роутерах замените
  прямое создание сервиса на `llm: ApiLLMService = Depends(get_llm_service)`.
- **`echo=settings.DEBUG`** в engine — SQL-логи не сыплются в проде.
- **Убраны хаки** `app.openapi_schema = None` и неиспользуемый `HTTPBearer` из `app.py`.

## Что осталось сделать вручную (не вошло в архив)

1. В `src/api/polls_ai.py` заменить строку 24
   `DEFAULT_MODEL = os.getenv("DEFAULT_LLM_MODEL", "openrouter/owl-alpha")`
   на `DEFAULT_MODEL = settings.DEFAULT_LLM_MODEL`
   (импорт `from src.core.config import settings` добавить в начало файла) —
   после рефакторинга `load_dotenv()` нигде не вызывается, и `os.getenv`
   перестанет видеть `.env`. Остальные роутеры уже используют
   `Depends(get_llm_service)` — там ничего менять не нужно.
2. Разбить `polls_ai.py` (807 строк) и `poll_service.py` (816 строк) —
   роутеры оставить тонкими, логику уносить в `services/`.
3. Дописать тесты на эндпоинты (шаблон — `tests/test_security.py`).
4. Удалить закомментированный мёртвый код и упоминания зеркала Tencent
   из комментариев (`security.py`).
