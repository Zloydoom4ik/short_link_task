# URL Shortener

Простой сервис для сокращения ссылок на FastAPI + SQLite.

## Что умеет

- Сокращает длинные URL в короткие коды (6 символов по умолчанию)
- Можно задать свой код вместо случайного
- Считает сколько раз перешли по ссылке
- Логирует все события

## Стек

- Python 3.12+
- FastAPI - веб-фреймворк
- SQLite3 - база данных (без ORM)
- Pydantic - валидация данных
- pytest - тесты

## Быстрый старт

### Установка

```bash
# Клонируем проект
git clone <url>
cd short_link

# Создаём виртуальное окружение
python -m venv venv

# Активируем (Windows)
venv\Scripts\activate

# Активируем (Linux/Mac)
source venv/bin/activate

# Ставим зависимости
pip install -e ".[dev]"
```

### Запуск

```bash
uvicorn app.main:app --reload
```

Сервер запустится на `http://localhost:8000`

### Swagger документация

Открой в браузере: `http://localhost:8000/docs`

## API

### POST /shorten

Создать короткую ссылку.

**Запрос:**
```json
{
  "url": "https://github.com/python/cpython",
  "custom_short_url": "python"  // опционально
}
```

**Ответ (201):**
```json
{
  "short_url": "http://localhost:8000/python",
  "original_url": "https://github.com/python/cpython",
  "code": "python"
}
```

**Ошибки:**
- 400 - невалидный URL или код
- 409 - код уже занят

### GET /{code}

Редирект на оригинальную ссылку.

**Пример:** `http://localhost:8000/python` → редирект на GitHub

**Ответ:** 307 Temporary Redirect

**Ошибка:** 404 - код не найден

### GET /stats/{code}

Посмотреть статистику.

**Ответ (200):**
```json
{
  "code": "python",
  "original_url": "https://github.com/python/cpython",
  "clicks": 42,
  "created_at": "2025-02-14 15:30:00"
}
```


## Примеры использования

### curl

```bash
# Создать короткую ссылку
curl -X POST http://localhost:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://www.python.org"}'

# С кастомным кодом
curl -X POST http://localhost:8000/shorten \
  -H "Content-Type: application/json" \
  -d '{"url": "https://docs.python.org", "custom_short_url": "pydocs"}'

# Редирект (откроется в браузере или с -L)
curl -L http://localhost:8000/pydocs

# Статистика
curl http://localhost:8000/stats/pydocs
```

### Python

```python
import requests

# Создать короткую ссылку
response = requests.post(
    "http://localhost:8000/shorten",
    json={"url": "https://fastapi.tiangolo.com"}
)
data = response.json()
print(f"Короткая ссылка: {data['short_url']}")

# Получить статистику
stats = requests.get(
    f"http://localhost:8000/stats/{data['code']}"
)
print(f"Кликов: {stats.json()['clicks']}")
```

## Тестирование

### Запустить все тесты

```bash
pytest
```

### С подробным выводом

```bash
pytest -v
```

### С покрытием кода

```bash
pytest --cov=app --cov-report=term-missing
```

### Конкретный тест

```bash
pytest tests/test_api.py::TestShortenURL::test_shorten_url_success
```

Тесты создают свою временную БД и не трогают рабочую.

## Структура проекта

```
short_link/
├── app/
│   ├── __init__.py
│   ├── main.py          # FastAPI приложение, эндпоинты
│   ├── database.py      # Работа с SQLite
│   ├── models.py        # Pydantic модели
│   └── utils.py         # Генерация кодов, валидация
├── tests/
│   ├── __init__.py
│   └── test_api.py      # Тесты для всех эндпоинтов
├── pyproject.toml       # Зависимости
├── README.md
└── letter.md            # Комментарии к проекту
```

## Логирование

Логи пишутся в:
- Консоль (stdout)
- Файл `app.log`


## База данных

Схема таблицы:

```sql
CREATE TABLE urls (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    short_url TEXT UNIQUE NOT NULL,
    original_url TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    clicks INTEGER DEFAULT 0
);
```

Файл БД: `urls.db` (создаётся автоматически при первом запуске)

## Что можно улучшить

Подробности в `letter.md`, но вкратце:
- Async работа с БД (сейчас синхронный SQLite блокирует)
- Rate limiting (можно заспамить)
- PostgreSQL вместо SQLite для прода
- Кеширование популярных ссылок
- TTL для автоудаления старых ссылок
