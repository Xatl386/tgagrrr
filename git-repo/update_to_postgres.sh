#!/bin/bash

# 🔄 Обновление существующей установки на PostgreSQL
# Для уже установленных ботов

set -e

echo "🔄 Обновление Telegram Aggregator на PostgreSQL"
echo "=============================================="

# Проверка root
if [ "$EUID" -ne 0 ]; then
    echo "❌ Запустите: sudo $0"
    exit 1
fi

# Проверка существования установки
if [ ! -d "/root/tgagr" ]; then
    echo "❌ Telegram Aggregator не найден в /root/tgagr"
    echo "Используйте auto_install.sh для новой установки"
    exit 1
fi

cd /root/tgagr

echo "📦 Установка PostgreSQL..."
apt update
apt install -y postgresql postgresql-contrib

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

echo "📥 Установка Python зависимостей..."
pip3 install psycopg2-binary --break-system-packages

echo "🔄 Обновление кода..."
# Создаем резервные копии
cp bot.py bot.py.backup
cp control_bot.py control_bot.py.backup

# Обновляем импорты
sed -i 's/from database import Database/from database_postgres import Database/g' bot.py
sed -i 's/from database import Database/from database_postgres import Database/g' control_bot.py

echo "📊 Миграция данных..."
if [ -f "bot_database.db" ]; then
    python3 migrate_to_postgres.py
    echo "✅ Данные мигрированы"
else
    echo "ℹ️ SQLite файл не найден, пропускаем миграцию"
fi

echo "⚙️ Обновление .env файла..."
# Добавляем настройки PostgreSQL в .env
cat >> .env << EOF

# PostgreSQL Database Settings
DB_HOST=localhost
DB_PORT=5432
DB_NAME=tgagr
DB_USER=tgagr_user
DB_PASSWORD=${DB_PASSWORD}
EOF

echo "🔄 Перезапуск сервисов..."
systemctl stop tgagr tgagr-monitor 2>/dev/null || true
systemctl start tgagr
systemctl start tgagr-monitor

echo ""
echo "✅ Обновление завершено!"
echo ""
echo "📊 Статус сервисов:"
systemctl status tgagr --no-pager
echo ""
systemctl status tgagr-monitor --no-pager
echo ""
echo "🔑 Пароль PostgreSQL: ${DB_PASSWORD}"
echo "💾 Резервные копии: bot.py.backup, control_bot.py.backup"
echo ""
echo "📋 Проверьте работу:"
echo "• systemctl status tgagr"
echo "• journalctl -u tgagr -f"
echo "• Отправьте /start боту"


