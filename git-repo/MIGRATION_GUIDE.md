# 🔄 Руководство по миграции из SQLite в PostgreSQL

Это руководство поможет вам перенести все данные из старой SQLite базы данных в новую PostgreSQL.

## 📋 Что будет перенесено

- ✅ **Каналы** - все добавленные каналы со статусом активности
- ✅ **Банворды** - все запрещенные слова и фразы
- ℹ️ **Статистика** - информация отобразится, но будет накапливаться заново

## 🚀 Быстрая миграция

### Шаг 1: Убедитесь, что PostgreSQL настроен

Прежде чем мигрировать, убедитесь что:

1. PostgreSQL установлен и запущен
2. База данных создана
3. Пароль в `.env` файле правильный
4. Сервисы **остановлены**

```bash
# Остановите сервисы перед миграцией
./manage.sh stop

# Проверьте подключение к PostgreSQL
python3 -c "from database_postgres import Database; db = Database(); print('✅ PostgreSQL работает!')"
```

### Шаг 2: Запустите миграцию

```bash
# Запустите скрипт миграции
python3 migrate_to_postgres.py
```

Скрипт автоматически:
- Создаст резервную копию SQLite базы
- Перенесёт все каналы
- Перенесёт все банворды
- Покажет статистику миграции

### Шаг 3: Проверьте результат

После миграции проверьте данные через Control Bot:

```bash
# Запустите сервисы
./manage.sh start

# Отправьте команды боту:
# /channels - проверить список каналов
# /banwords - проверить список банвордов
```

## 📝 Подробная инструкция

### Вариант 1: Автоматическая миграция (рекомендуется)

```bash
cd /root/tgagr/git-repo

# 1. Остановите все сервисы
./manage.sh stop

# 2. Убедитесь что у вас есть файл bot_database.db
ls -lh bot_database.db

# 3. Запустите миграцию
python3 migrate_to_postgres.py

# 4. Проверьте результат
./manage.sh start
./manage.sh logs
```

### Вариант 2: Ручная миграция

Если автоматическая миграция не работает, вы можете перенести данные вручную:

#### Экспорт данных из SQLite

```bash
# Экспорт каналов
sqlite3 bot_database.db "SELECT channel_id, channel_name FROM channels;" > channels_export.txt

# Экспорт банвордов
sqlite3 bot_database.db "SELECT word FROM banwords;" > banwords_export.txt
```

#### Импорт через Control Bot

1. Запустите бота
2. Используйте команды для добавления:
   - `/add_channel` - для каждого канала
   - `/add_banword` - для каждого банворда

## 🔍 Проверка миграции

После миграции выполните проверку:

```bash
# Проверка через psql
sudo -u postgres psql -d tgagr -c "SELECT * FROM channels;"
sudo -u postgres psql -d tgagr -c "SELECT * FROM banwords;"

# Или через Python
python3 << EOF
from database_postgres import Database
db = Database()
print("Каналы:", db.get_monitored_channels())
print("Банворды:", db.get_banwords())
EOF
```

## ⚠️ Важные замечания

1. **Резервная копия**: Скрипт автоматически создаёт резервную копию SQLite базы с отметкой времени
2. **Дубликаты**: Если данные уже существуют в PostgreSQL, они будут пропущены
3. **Статистика**: Счётчики сообщений начнут накапливаться заново в PostgreSQL
4. **Остановка сервисов**: Обязательно остановите сервисы перед миграцией

## 🐛 Решение проблем

### Ошибка подключения к PostgreSQL

```
❌ Ошибка подключения к PostgreSQL: password authentication failed
```

**Решение:**
```bash
# Проверьте пароль в .env
grep DB_PASSWORD .env

# Сбросьте пароль в PostgreSQL
sudo -u postgres psql -c "ALTER USER tgagr_user WITH PASSWORD 'ваш_пароль';"
```

### Файл SQLite не найден

```
❌ Ошибка подключения к SQLite: unable to open database file
```

**Решение:**
```bash
# Проверьте наличие файла
ls -lh bot_database.db

# Если файл в другой директории, скопируйте его
cp /path/to/bot_database.db ./
```

### Миграция прервана

Если миграция была прервана, вы можете запустить её снова - скрипт пропустит уже мигрированные данные.

## 📊 Что делать после миграции

1. **Проверьте данные** через Control Bot
2. **Протестируйте** работу на нескольких сообщениях
3. **Сохраните резервную копию** SQLite файла в безопасное место
4. **Удалите старый файл** (опционально):
   ```bash
   # После успешной проверки можете удалить
   rm bot_database.db
   ```

## 🔄 Откат к SQLite

Если нужно вернуться к SQLite:

1. Остановите сервисы:
   ```bash
   ./manage.sh stop
   ```

2. Измените импорты в коде:
   ```bash
   sed -i 's/from database_postgres import/from database import/g' bot.py
   sed -i 's/from database_postgres import/from database import/g' control_bot.py
   ```

3. Восстановите резервную копию (если нужно):
   ```bash
   cp bot_database_backup_YYYYMMDD_HHMMSS.db bot_database.db
   ```

4. Запустите сервисы:
   ```bash
   ./manage.sh start
   ```

## 📞 Поддержка

Если возникли проблемы:
1. Проверьте логи: `./manage.sh logs`
2. Проверьте статус PostgreSQL: `systemctl status postgresql`
3. Проверьте подключение к БД: `psql -U tgagr_user -d tgagr -h localhost`

---

**Удачной миграции! 🚀**

