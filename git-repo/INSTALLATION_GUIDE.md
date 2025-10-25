# 🚀 Полная инструкция по установке Telegram Aggregator на новый сервер

## 📋 Предварительные требования

### Системные требования:
- **ОС:** Ubuntu 20.04+ / Debian 10+ / CentOS 8+
- **RAM:** минимум 512MB, рекомендуется 1GB+
- **Диск:** минимум 1GB свободного места
- **Права:** root доступ к серверу

### Необходимые данные:
- ✅ API_ID и API_HASH (получить на https://my.telegram.org/apps)
- ✅ BOT_TOKEN (получить у @BotFather)
- ✅ ADMIN_USER_ID (ваш Telegram ID)
- ✅ TARGET_CHANNEL_ID (ID канала для пересылки)
- ✅ PHONE_NUMBER (ваш номер телефона с кодом страны)

---

## 🔧 Пошаговая установка

### Шаг 1: Подготовка сервера

```bash
# Подключитесь к серверу как root
ssh root@your-server-ip

# Обновите систему
apt update && apt upgrade -y

# Установите необходимые пакеты
apt install -y python3 python3-pip git curl nano
```

### Шаг 2: Клонирование репозитория

```bash
# Клонируйте репозиторий
git clone https://github.com/YOUR_USERNAME/tgagr.git /root/tgagr
cd /root/tgagr/git-repo
```

### Шаг 3: Установка Python зависимостей

```bash
# Установите зависимости (важно использовать --break-system-packages)
pip3 install -r requirements.txt --break-system-packages

# Проверьте установку
pip3 list | grep -E "(telethon|python-dotenv|python-telegram-bot)"
```

### Шаг 4: Создание конфигурации

```bash
# Создайте .env файл
nano .env
```

Добавьте в `.env` файл ваши данные:

```env
# Telegram User API (для чтения каналов)
API_ID=ваш_api_id_число
API_HASH=ваш_api_hash_строка
PHONE_NUMBER=+ваш_номер_телефона

# Telegram Bot API (для управления)
BOT_TOKEN=ваш_bot_token
ADMIN_USER_ID=ваш_admin_user_id

# Настройки каналов
TARGET_CHANNEL_ID=ваш_target_channel_id
```

**Пример заполнения:**
```env
API_ID=12345678
API_HASH=0123456789abcdef0123456789abcdef
PHONE_NUMBER=+1234567890
BOT_TOKEN=1234567890:ABCdefGHIjklMNOpqrsTUVwxyz
ADMIN_USER_ID=123456789
TARGET_CHANNEL_ID=-1001234567890
```

### Шаг 5: Установка systemd сервисов

```bash
# Установите основной сервис
cp tgagr.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable tgagr

# Установите сервис монитора
cp tgagr-monitor.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable tgagr-monitor
```

### Шаг 6: Первоначальная авторизация

```bash
# Запустите авторизацию (только один раз)
python3 login.py
```

Следуйте инструкциям:
1. Введите код подтверждения из Telegram
2. Если включена 2FA - введите пароль
3. После успешной авторизации нажмите Ctrl+C

### Шаг 7: Запуск сервисов

```bash
# Запустите основной сервис
systemctl start tgagr

# Запустите монитор
systemctl start tgagr-monitor

# Проверьте статус
systemctl status tgagr
systemctl status tgagr-monitor
```

### Шаг 8: Проверка работы

```bash
# Проверьте логи
journalctl -u tgagr -f
journalctl -u tgagr-monitor -f

# Отправьте /start боту в Telegram
# Бот должен ответить и показать меню управления
```

---

## 🔄 Автоматическая установка (альтернатива)

Если хотите использовать автоматический скрипт:

```bash
# Сделайте скрипт исполняемым
chmod +x deploy.sh

# Запустите установку
sudo ./deploy.sh
```

**⚠️ Важно:** После автоматической установки все равно нужно:
1. Создать `.env` файл с вашими данными
2. Выполнить `python3 login.py` для авторизации
3. Перезапустить сервисы

---

## 🛠️ Управление сервисами

### Основные команды:

```bash
# Статус сервисов
systemctl status tgagr
systemctl status tgagr-monitor

# Перезапуск
systemctl restart tgagr
systemctl restart tgagr-monitor

# Остановка
systemctl stop tgagr
systemctl stop tgagr-monitor

# Логи в реальном времени
journalctl -u tgagr -f
journalctl -u tgagr-monitor -f

# Логи за последний час
journalctl -u tgagr --since "1 hour ago"
```

### Автозапуск:

```bash
# Включить автозапуск
systemctl enable tgagr
systemctl enable tgagr-monitor

# Отключить автозапуск
systemctl disable tgagr
systemctl disable tgagr-monitor
```

---

## 🔍 Диагностика проблем

### Проблема: "No module named 'dotenv'"

```bash
# Решение
pip3 install python-dotenv --break-system-packages
systemctl restart tgagr
```

### Проблема: "API_ID invalid"

```bash
# Проверьте .env файл
cat .env

# Убедитесь, что API_ID - это число без кавычек
# Пример: API_ID=12345678 (не API_ID="12345678")
```

### Проблема: "Unit not found"

```bash
# Переустановите сервисы
cp tgagr.service /etc/systemd/system/
cp tgagr-monitor.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable tgagr tgagr-monitor
```

### Проблема: Бот не отвечает

```bash
# Проверьте логи
journalctl -u tgagr --since "10 minutes ago"

# Проверьте статус
systemctl status tgagr

# Перезапустите
systemctl restart tgagr
```

---

## 📱 Настройка бота

### После успешного запуска:

1. **Отправьте `/start` боту** - должен ответить меню
2. **Добавьте каналы** через команду `/add_channel`
3. **Настройте банворды** через `/banwords`
4. **Проверьте пересылку** - отправьте тестовое сообщение в канал

### Команды бота:

- `/start` - главное меню
- `/add_channel` - добавить канал для мониторинга
- `/remove_channel` - удалить канал
- `/list_channels` - список каналов
- `/banwords` - управление банвордами
- `/stats` - статистика работы
- `/help` - справка

---

## 🔐 Безопасность

### Важные моменты:

1. **Никогда не публикуйте `.env` файл**
2. **Добавьте `.env` в `.gitignore`**
3. **Используйте сильные пароли для сервера**
4. **Регулярно обновляйте систему**
5. **Настройте firewall (ufw/iptables)**

### Резервное копирование:

```bash
# Создайте резервную копию базы данных
cp bot_database.db bot_database.db.backup.$(date +%Y%m%d_%H%M%S)

# Создайте резервную копию конфигурации
cp .env .env.backup.$(date +%Y%m%d_%H%M%S)
```

---

## 📊 Мониторинг

### Автоматический мониторинг:

- ✅ **tgagr-monitor** автоматически перезапускает основной бот при зависании
- ✅ **Уведомления в Telegram** о статусе работы
- ✅ **Логирование** всех действий
- ✅ **Резервные копии БД** каждые 24 часа

### Ручная проверка:

```bash
# Проверка работы каждые 5 минут
watch -n 300 'systemctl status tgagr --no-pager'

# Мониторинг логов
journalctl -u tgagr -f | grep -E "(ERROR|WARNING|Exception)"
```

---

## 🆘 Получение помощи

### Если что-то не работает:

1. **Проверьте логи:** `journalctl -u tgagr -f`
2. **Проверьте статус:** `systemctl status tgagr`
3. **Проверьте конфигурацию:** `cat .env`
4. **Перезапустите сервисы:** `systemctl restart tgagr tgagr-monitor`

### Полезные файлы для диагностики:

- `journalctl -u tgagr` - логи основного бота
- `journalctl -u tgagr-monitor` - логи монитора
- `bot_database.db` - база данных
- `.env` - конфигурация
- `user_session.session` - сессия Telegram

---

## ✅ Чек-лист установки

- [ ] Сервер подготовлен (Ubuntu/Debian/CentOS)
- [ ] Python 3 и pip установлены
- [ ] Репозиторий склонирован
- [ ] Python зависимости установлены
- [ ] `.env` файл создан с правильными данными
- [ ] systemd сервисы установлены
- [ ] Авторизация выполнена (`python3 login.py`)
- [ ] Сервисы запущены и работают
- [ ] Бот отвечает на `/start`
- [ ] Каналы добавлены и работают
- [ ] Мониторинг настроен

---

**Дата создания:** 17 октября 2025  
**Версия:** 1.0  
**Автор:** Telegram Aggregator Team

