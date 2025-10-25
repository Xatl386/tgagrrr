# 🐘 Настройка PostgreSQL для Telegram Aggregator

## 📋 Преимущества PostgreSQL над SQLite

- ✅ **Лучшая производительность** - оптимизирован для многопользовательских приложений
- ✅ **Нет блокировок БД** - несколько процессов могут работать одновременно
- ✅ **Надежность** - ACID транзакции, откат при ошибках
- ✅ **Масштабируемость** - легко добавить репликацию и кластеризацию
- ✅ **Мониторинг** - встроенные инструменты для анализа производительности

---

## 🔧 Установка PostgreSQL

### Ubuntu/Debian:
```bash
# Обновляем пакеты
sudo apt update

# Устанавливаем PostgreSQL
sudo apt install postgresql postgresql-contrib

# Запускаем сервис
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

### CentOS/RHEL:
```bash
# Устанавливаем PostgreSQL
sudo yum install postgresql-server postgresql-contrib

# Инициализируем БД
sudo postgresql-setup initdb

# Запускаем сервис
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

---

## 🗄️ Настройка базы данных

### 1. Создание пользователя и базы данных:

```bash
# Переключаемся на пользователя postgres
sudo -u postgres psql

# Создаем пользователя
CREATE USER tgagr_user WITH PASSWORD 'tgagr_password';

# Создаем базу данных
CREATE DATABASE tgagr OWNER tgagr_user;

# Даем права на базу данных
GRANT ALL PRIVILEGES ON DATABASE tgagr TO tgagr_user;

# Выходим
\q
```

### 2. Настройка подключения:

```bash
# Редактируем конфигурацию PostgreSQL
sudo nano /etc/postgresql/*/main/postgresql.conf

# Находим и раскомментируем:
listen_addresses = 'localhost'

# Редактируем файл аутентификации
sudo nano /etc/postgresql/*/main/pg_hba.conf

# Добавляем строку для локальных подключений:
local   tgagr            tgagr_user                    md5
host    tgagr            tgagr_user    127.0.0.1/32   md5
```

### 3. Перезапуск PostgreSQL:

```bash
sudo systemctl restart postgresql
```

---

## ⚙️ Настройка .env файла

Добавьте в ваш `.env` файл настройки PostgreSQL:

```env
# PostgreSQL Database Settings
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tgagr
DB_USER=tgagr_user
DB_PASSWORD=tgagr_password

# Остальные настройки остаются без изменений
API_ID=ваш_api_id
API_HASH=ваш_api_hash
PHONE_NUMBER=+ваш_номер_телефона
BOT_TOKEN=ваш_bot_token
ADMIN_USER_ID=ваш_admin_user_id
TARGET_CHANNEL_ID=ваш_target_channel_id
```

---

## 🔄 Миграция данных

### 1. Установите зависимости:

```bash
pip3 install psycopg2-binary --break-system-packages
```

### 2. Запустите миграцию:

```bash
python3 migrate_to_postgres.py
```

### 3. Обновите импорты в коде:

Замените в файлах:
- `bot.py`
- `control_bot.py`

```python
# Было:
from database import Database

# Стало:
from database_postgres import Database
```

---

## 🚀 Запуск с PostgreSQL

### 1. Остановите старые сервисы:

```bash
sudo systemctl stop tgagr
sudo systemctl stop tgagr-monitor
```

### 2. Обновите код:

```bash
# Создайте резервную копию
cp bot.py bot.py.backup
cp control_bot.py control_bot.py.backup

# Обновите импорты
sed -i 's/from database import Database/from database_postgres import Database/g' bot.py
sed -i 's/from database import Database/from database_postgres import Database/g' control_bot.py
```

### 3. Запустите сервисы:

```bash
sudo systemctl start tgagr
sudo systemctl start tgagr-monitor
```

---

## 📊 Мониторинг PostgreSQL

### Проверка статуса:

```bash
# Статус PostgreSQL
sudo systemctl status postgresql

# Подключение к базе
psql -h localhost -U tgagr_user -d tgagr

# Проверка таблиц
\dt

# Статистика
SELECT * FROM channels;
SELECT * FROM banwords;
```

### Логи PostgreSQL:

```bash
# Просмотр логов
sudo tail -f /var/log/postgresql/postgresql-*.log

# Логи в реальном времени
sudo journalctl -u postgresql -f
```

---

## 🔧 Оптимизация производительности

### Настройки в postgresql.conf:

```bash
sudo nano /etc/postgresql/*/main/postgresql.conf

# Добавьте/измените:
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
```

### Перезапуск после изменений:

```bash
sudo systemctl restart postgresql
```

---

## 🆘 Устранение проблем

### Проблема: "Connection refused"

```bash
# Проверьте статус PostgreSQL
sudo systemctl status postgresql

# Запустите если остановлен
sudo systemctl start postgresql
```

### Проблема: "Authentication failed"

```bash
# Проверьте настройки в pg_hba.conf
sudo nano /etc/postgresql/*/main/pg_hba.conf

# Убедитесь что есть строка:
host    tgagr            tgagr_user    127.0.0.1/32   md5
```

### Проблема: "Database does not exist"

```bash
# Создайте базу данных
sudo -u postgres psql
CREATE DATABASE tgagr OWNER tgagr_user;
\q
```

---

## 📈 Преимущества после миграции

- ✅ **Стабильность** - нет блокировок базы данных
- ✅ **Производительность** - быстрые запросы даже при большой нагрузке
- ✅ **Надежность** - автоматическое восстановление после сбоев
- ✅ **Мониторинг** - детальная статистика работы
- ✅ **Масштабируемость** - легко добавить репликацию

---

**Дата создания:** 17 октября 2025  
**Версия:** 1.0


