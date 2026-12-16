# Умная парковка

Делаем сайт на Django для бронирования парковочных мест.

Водитель сможет выбрать место на схеме и указать, на какое время оно ему нужно. Сотрудник парковки будет вручную отмечать, когда машина приехала и уехала.

Пока подключили приложение `parking` и настроили базу SQLite. Дальше добавим таблицы для мест и бронирований.

## Как запустить на Windows

```powershell
py -3.14 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py runserver
```

Открой http://127.0.0.1:8000/ в браузере. Пока там стандартная страница Django.
