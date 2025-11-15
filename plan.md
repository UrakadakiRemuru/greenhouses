## **Основные сервисы**:

1. control-service
   Забирает данные из «Теплицы», сохраняет в Postgres, выполняет очистку/сглаживание, вызывает сервис «Оценка» для
   расчёта статуса (по таймингу/вручную), предоставляет REST API + swagger для просмотра статистики, истории статусов и
   ручных правок.
2. greenhouse-emulator
   Эмулятор внешнего сервиса «Теплицы»: отвечает на endpoints /greenhouse_info/{id} (GET) и /temperature/, /humidity/,
   /pH/ (POST), выдаёт за последние 24 часа «похожие на реальность» данные. Поддерживает Basic-auth.
3. evaluation-emulator
   Эмулятор сервиса «Оценка»: принимает массив по месяцу и отвечает 0/1/2 с искусственной задержкой 10–15 минут (для
   демонстрации поддерживает параметр задержки и режим «быстро для тестов»).

## **Модель данных**:

```sql
CREATE TABLE regions (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL
);

CREATE TABLE greenhouses (
  id UUID PRIMARY KEY,
  name TEXT NOT NULL,
  region_id UUID NOT NULL REFERENCES regions(id),
  last_sync TIMESTAMP WITH TIME ZONE
  evaluation_status BOOLEAN DEFAULT FALSE -- проставляем сюда значение, если в текущий момент происходит расчет в сервисе evaluate.
  last_evaluation TIMESTAMP WITH TIME ZONE
);

CREATE TABLE raw_measurements (
  id BIGSERIAL PRIMARY KEY,
  greenhouse_id UUID NOT NULL REFERENCES greenhouses(id),
  metric_type SMALLINT NOT NULL, -- 0:'temperature' | 1:'humidity' | 2:'pH'
  ts TIMESTAMP WITH TIME ZONE NOT NULL,
  value TEXT,
  received_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

CREATE TABLE measurements (
  id BIGSERIAL PRIMARY KEY,
  greenhouse_id UUID NOT NULL REFERENCES greenhouses(id),
  metric_type SMALLINT NOT NULL, -- 0:'temperature' | 1:'humidity' | 2:'pH'
  ts TIMESTAMP WITH TIME ZONE NOT NULL,
  value DOUBLE PRECISION,
  corrected BOOLEAN DEFAULT FALSE,
  correction_reason TEXT,
  updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

CREATE TABLE greenhouse_status_history (
  id BIGSERIAL PRIMARY KEY,
  greenhouse_id UUID NOT NULL REFERENCES greenhouses(id),
  status SMALLINT NOT NULL, -- 0:'норма' | 1:'предупреждение' | 2:'угроза'
  computed_at TIMESTAMP WITH TIME ZONE DEFAULT NULL,
  source SMALLINT, -- 0: 'auto' | 1: 'manual'
  note TEXT
);

CREATE TABLE users (
  id SERIAL PRIMARY KEY,
  username TEXT UNIQUE NOT NULL,
  password TEXT NOT NULL,
  role TEXT
);

```

## **Work-flow**:

### **control-service**

1. Каждые сутки планировщик задач внутри control-service запускает задачу по получению списка всех теплиц.
   Далее идут POST запросы к greenhouse для сбора метрик по каждой теплице (/temperature, /humidity, /pH)
   Ответы сохраняются в табличку raw_measurements.
2. Далее происходит обработка результатов (находим выбросы и сглаживаем данные) + лог
3. Помещение обработанных данных в measurements.
4. Если данные накоплены за месяц, то происходит обращение к сервису evaluation. Обращение имеет смысл делать через
   celery или что-то подобное для вынесения ожидания ответа от сервиса в отдельный поток.

- Endpoint `GET` '/regions' - возвращает текущие статистики, статус; предоставляет фильтрацию по полям.
- Endpoint `GET` '/greenhouses' - возвращает текущие статистики, статус, регион; предоставляет фильтрацию по полям.
  Оба этих эндпоинта будут принимать поля dt_from и dt_to. По умолчанию будем возвращать данные за последний месяц.

- Endpoint `POST` '/greenhouses/{greenhouse_id}/refresh/' запускает процесс обновления данных.
- Endpoint `GET` '/greenhouses/{greenhouse_id}/measurements' по умолчанию будем отображать только
  битые и сглаженные данные
- Endpoint `PUT` '/greenhouses/{greenhouse_id}/measurements' для ручного изменения данных - триггерит пересчет статистик
  по метрикам
- Endpoint `GET` '/greenhouses/{greenhouse_id}/status_history' позволяет просматривать историю изменения статуса теплицы

### **greenhouse-emulator**

1. При старте эмулятор собирает id регионов из regions в бд.
2. В качестве переменной среды укажем `GREENHOUSES_PER_REGION` - количество теплиц в регионе.
3. Использование basic authentication
4. Хранение данных:

```python
regions: list[UUID]  # загрузить из БД: 
greenhouses: dict[UUID, GreenhouseMeta]  # создать на первом GET /greenhouses
```

5. API

- `GET` /greenhouses
    - возвращает список всех id теплиц. Если greenhouses пуст — создаёт по GREENHOUSES_PER_REGION теплиц
      на каждый region (в памяти)
    - Ответ:

```json5
[
    "<uuid1>",
    "<uuid2>",
    ...
]
```

- `GET` /greenhouses/{id}
    - Возвращает информацию о теплице
    - 404 на неверный id
    - Ответ:

```json5
{
    "id": "<uuid>",
    "name": "<string>",
    "region": "<uuid>"
}
```

- `POST` /temperature; /humidity; /pH
    - Возвращает информацию о метрике
    - raw-data:

```json5
{
    "greenhouses": [
        "<id1>",
        "<idN>"
    ],
    "dt_from": "<datetime> | <null>",
    "dt_to": "<datetime> | <null>"
}
```

- dt_from и dt_to оба присутствуют → ручной (от времени последней синхронизации до текущего момента)
- оба null -> автоматический (за последние 24 часа)
- Ответ:

```json5
[
    {
        "id": "<uuid>",
        "data": [
            [
                "<datetime1>",
                "<value1>"
            ],
            [
                "<datetime24>",
                "<value24>"
            ]
        ]
    }
]
```

6. Обработка автоматических и ручных запросов

    1. Проверить наличие greenhouses (список uuid).
    2. Сгенерировать последовательность по часам между dt_from и dt_to
        1. Для каждого (greenhouse_id, metric, timestamp) генерация должна быть детерминированной, чтобы одинаковые
           запросы возвращали одинаковые значения
        2. вычисляем seed = hash(f"{greenhouse_id}|{metric}|{timestamp.isoformat()}")
        3. random.seed(seed) перед генерацией значение для этого часа
        4. В функциях для вычисления значений используем gauss из random для создания шума
        5. Для пропусков значений или аномальных значений ввести коэфы в .env `MISSING_PROBABILY` и
           `OUTLIER_PROBABILITY`.

7. Добавить коэфы выбрасывания ошибок эмулятором `ERROR_PROBABILITY`
