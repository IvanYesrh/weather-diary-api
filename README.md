# API погодного дневника

REST API для ведения погодных наблюдений на Python, FastAPI и SQLite.

## Возможности

- хранение локаций и наблюдений в SQLite;
- параметры погоды передаются словарём (`temperature`, `humidity`, `pressure`, `wind_speed`, `description`);
- осадки представлены множеством допустимых типов (`rain`, `snow`, `sleet`, `hail`, `none`);
- координаты представлены кортежем `(latitude, longitude)` в доменной логике;
- фильтрация наблюдений по локации и датам.

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Документация Swagger: http://127.0.0.1:8000/docs

По умолчанию база `weather_diary.db` создаётся в текущей директории. Путь можно изменить переменной `WEATHER_DIARY_DB`.

## Примеры

Создать локацию:

```bash
curl -X POST http://127.0.0.1:8000/locations \\
  -H 'Content-Type: application/json' \\
  -d '{"name":"Бухарест","latitude":44.4268,"longitude":26.1025}'
```

Добавить наблюдение:

```bash
curl -X POST http://127.0.0.1:8000/observations \\
  -H 'Content-Type: application/json' \\
  -d '{"location_id":1,"observed_at":"2026-12-14T09:00:00Z","weather":{"temperature":4.2,"humidity":72,"pressure":1015,"wind_speed":3.1,"description":"Облачно"},"precipitation":["rain"]}'
```

Запустить проверки: `pytest`.
