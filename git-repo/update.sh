#!/bin/bash

echo "🔄 Обновление Telegram Aggregator"
echo "================================="

# Цвета
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Проверяем, что мы root
if [ "$EUID" -ne 0 ]; then
    print_error "Запустите скрипт от имени root: sudo $0"
    exit 1
fi

# Переходим в директорию проекта
cd /root/tgagr

print_status "Останавливаем сервисы..."
systemctl stop tgagr
systemctl stop tgagr-monitor

print_status "Создаём резервную копию базы данных..."
cp bot_database.db bot_database.db.backup.$(date +%Y%m%d_%H%M%S)

print_status "Обновляем код из Git..."
git pull origin main

print_status "Устанавливаем новые зависимости..."
pip3 install -r requirements.txt

print_status "Настраиваем права доступа..."
chmod +x *.py
chmod +x *.sh

print_status "Обновляем systemd сервисы..."
if [ -f "tgagr.service" ]; then
    cp tgagr.service /etc/systemd/system/
fi
if [ -f "tgagr-monitor.service" ]; then
    cp tgagr-monitor.service /etc/systemd/system/
fi
systemctl daemon-reload

print_status "Запускаем сервисы..."
systemctl start tgagr
systemctl start tgagr-monitor

print_status "Проверяем статус..."
sleep 3
systemctl status tgagr --no-pager -l
systemctl status tgagr-monitor --no-pager -l

echo ""
print_status "✅ Обновление завершено!"
echo ""
echo "📱 Проверьте работу бота, отправив /start"

