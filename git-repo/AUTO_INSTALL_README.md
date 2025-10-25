# 🚀 Автоматическая установка Telegram Aggregator

## 📋 Варианты установки

### 🆕 **Новая установка (рекомендуется)**

```bash
# Скачайте и запустите автоматическую установку
curl -sSL https://raw.githubusercontent.com/Xatl386/debag/main/auto_install.sh | sudo bash
```

### ⚡ **Быстрая установка (для опытных)**

```bash
# Минимальная установка
curl -sSL https://raw.githubusercontent.com/Xatl386/debag/main/quick_install.sh | sudo bash
```

### 🔄 **Обновление существующей установки**

```bash
# Обновление на PostgreSQL
curl -sSL https://raw.githubusercontent.com/Xatl386/debag/main/update_to_postgres.sh | sudo bash
```

---

## 🎯 Что делает автоматическая установка

### ✅ **Полная установка включает:**

1. **Обновление системы** - последние пакеты и исправления
2. **Установка PostgreSQL** - надежная база данных
3. **Настройка БД** - создание пользователя и базы данных
4. **Клонирование репозитория** - получение последней версии
5. **Установка зависимостей** - Python пакеты и библиотеки
6. **Создание конфигурации** - .env файл с настройками
7. **Обновление кода** - переход на PostgreSQL
8. **Установка сервисов** - systemd для автозапуска
9. **Настройка прав** - безопасность и доступы
10. **Создание скриптов** - управление и мониторинг

### 🛠️ **Дополнительные возможности:**

- **Автоматическая миграция** данных из SQLite (если есть)
- **Скрипты управления** - start, stop, restart, status, logs
- **Мониторинг** - автоматический перезапуск при сбоях
- **Резервные копии** - сохранение старых файлов
- **Документация** - подробные инструкции

---

## 📱 После установки

### 🔧 **Настройка:**

```bash
cd /root/tgagr

# 1. Настройте конфигурацию
./setup_config.sh

# 2. Авторизуйтесь в Telegram
./manage.sh login

# 3. Запустите сервисы
./manage.sh start

# 4. Проверьте статус
./manage.sh status
```

### 📋 **Необходимые данные:**

1. **API_ID и API_HASH** - получите на https://my.telegram.org/apps
2. **BOT_TOKEN** - получите у @BotFather
3. **ADMIN_USER_ID** - ваш Telegram ID
4. **TARGET_CHANNEL_ID** - ID канала для пересылки
5. **PHONE_NUMBER** - ваш номер телефона с кодом страны

---

## 🎛️ Управление ботом

### 📱 **Основные команды:**

```bash
# Управление сервисами
./manage.sh start     # Запуск
./manage.sh stop      # Остановка
./manage.sh restart   # Перезапуск
./manage.sh status    # Статус
./manage.sh logs      # Логи

# Настройка
./manage.sh config    # Редактировать .env
./manage.sh login     # Авторизация
```

### 🔍 **Проверка работы:**

```bash
# Статус сервисов
systemctl status tgagr
systemctl status tgagr-monitor

# Логи в реальном времени
journalctl -u tgagr -f
journalctl -u tgagr-monitor -f

# Проверка базы данных
psql -h localhost -U tgagr_user -d tgagr
```

---

## 🆘 Устранение проблем

### ❌ **Проблема: "Permission denied"**

```bash
# Проверьте права
ls -la /root/tgagr
chmod +x *.sh
```

### ❌ **Проблема: "Database connection failed"**

```bash
# Проверьте PostgreSQL
systemctl status postgresql
sudo -u postgres psql -c "SELECT 1;"
```

### ❌ **Проблема: "Bot not responding"**

```bash
# Проверьте .env файл
cat .env

# Перезапустите сервисы
./manage.sh restart
```

### ❌ **Проблема: "Module not found"**

```bash
# Переустановите зависимости
pip3 install -r requirements.txt --break-system-packages
```

---

## 📊 Мониторинг и логи

### 📈 **Автоматический мониторинг:**

- ✅ **tgagr-monitor** автоматически перезапускает бота при зависании
- ✅ **Systemd** обеспечивает автозапуск при перезагрузке
- ✅ **PostgreSQL** надежно хранит данные
- ✅ **Логирование** всех событий в systemd journal

### 📋 **Полезные команды:**

```bash
# Мониторинг в реальном времени
watch -n 5 'systemctl status tgagr --no-pager'

# Поиск ошибок в логах
journalctl -u tgagr | grep -i error

# Статистика базы данных
psql -h localhost -U tgagr_user -d tgagr -c "SELECT COUNT(*) FROM channels;"
```

---

## 🔐 Безопасность

### 🛡️ **Автоматические меры безопасности:**

- ✅ **Изолированная БД** - отдельный пользователь PostgreSQL
- ✅ **Ограниченные права** - минимальные привилегии
- ✅ **Локальные подключения** - только с localhost
- ✅ **Шифрование паролей** - безопасное хранение
- ✅ **Резервные копии** - автоматическое сохранение

### 🔒 **Рекомендации:**

```bash
# Регулярные резервные копии
pg_dump -h localhost -U tgagr_user tgagr > backup_$(date +%Y%m%d).sql

# Мониторинг подключений
psql -h localhost -U tgagr_user -d tgagr -c "SELECT * FROM pg_stat_activity;"
```

---

## 📚 Дополнительная документация

- **INSTALLATION_GUIDE.md** - подробная инструкция установки
- **POSTGRES_SETUP.md** - настройка PostgreSQL
- **GET_API_CREDENTIALS.md** - получение API ключей
- **PERFORMANCE_OPTIMIZATION.md** - оптимизация производительности

---

## 🎉 Готово!

После установки у вас будет:

- ✅ **Стабильный бот** с PostgreSQL
- ✅ **Автоматический мониторинг** и перезапуск
- ✅ **Удобное управление** через скрипты
- ✅ **Подробная документация** и поддержка
- ✅ **Готовность к продакшену** с минимальной настройкой

**Время установки:** ~5-10 минут  
**Требования:** Ubuntu/Debian, root доступ, интернет

---

**Дата создания:** 17 октября 2025  
**Версия:** 2.0  
**Автор:** Telegram Aggregator Team


