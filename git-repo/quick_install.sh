#!/bin/bash

# 🚀 Telegram Aggregator - Быстрая установка
# Для опытных пользователей

set -e

echo "🚀 Telegram Aggregator - Быстрая установка"
echo "=========================================="

# Проверка root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Запустите: sudo $0"
    exit 1
fi

# Установка зависимостей
echo "📦 Установка зависимостей..."
apt update
apt install -y python3 python3-pip git postgresql postgresql-contrib

# Настройка PostgreSQL
echo "🐘 Настройка PostgreSQL..."
systemctl start postgresql
systemctl enable postgresql

# Создание БД
DB_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)
sudo -u postgres psql << EOF
CREATE USER tgagr_user WITH PASSWORD '${DB_PASSWORD}';
CREATE DATABASE tgagr OWNER tgagr_user;
GRANT ALL PRIVILEGES ON DATABASE tgagr TO tgagr_user;
\q
EOF

# Настройка pg_hba.conf
PG_VERSION=$(sudo -u postgres psql -t -c "SELECT version();" | grep -oP '\d+\.\d+' | head -1)
echo "local   tgagr            tgagr_user                    md5" >> /etc/postgresql/${PG_VERSION}/main/pg_hba.conf
echo "host    tgagr            tgagr_user    127.0.0.1/32   md5" >> /etc/postgresql/${PG_VERSION}/main/pg_hba.conf

systemctl restart postgresql

# Клонирование репозитория
echo "📂 Клонирование репозитория..."
if [ -d "/root/tgagr" ]; then
    cd /root/tgagr && git pull
else
    git clone https://github.com/Xatl386/debag.git /root/tgagr
    cd /root/tgagr
fi

# Установка Python пакетов
echo "🐍 Установка Python пакетов..."
pip3 install -r requirements.txt --break-system-packages

# Создание .env
echo "⚙️ Создание конфигурации..."
cat > .env << EOF
# Telegram API
API_ID=your_api_id_here
API_HASH=your_api_hash_here
PHONE_NUMBER=+your_phone_number
BOT_TOKEN=your_bot_token_here
ADMIN_USER_ID=your_admin_user_id
TARGET_CHANNEL_ID=your_target_channel_id

# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tgagr
DB_USER=tgagr_user
DB_PASSWORD=${DB_PASSWORD}
EOF

# Обновление кода для PostgreSQL
sed -i 's/from database import Database/from database_postgres import Database/g' bot.py
sed -i 's/from database import Database/from database_postgres import Database/g' control_bot.py

# Установка сервисов
echo "🔧 Установка сервисов..."
cp tgagr.service /etc/systemd/system/
cp tgagr-monitor.service /etc/systemd/system/
systemctl daemon-reload
systemctl enable tgagr tgagr-monitor

echo ""
echo "✅ Установка завершена!"
echo ""
echo "📋 Следующие шаги:"
echo "1. cd /root/tgagr"
echo "2. nano .env  # Заполните своими данными"
echo "3. python3 login.py  # Авторизация"
echo "4. systemctl start tgagr"
echo "5. systemctl start tgagr-monitor"
echo ""
echo "🔑 Пароль PostgreSQL: ${DB_PASSWORD}"
echo "📁 Папка: /root/tgagr"


