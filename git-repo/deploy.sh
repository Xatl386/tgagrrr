#!/bin/bash

echo "🚀 Telegram Aggregator - Автоматическая установка"
echo "=================================================="

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Функция для вывода цветного текста
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

# Проверяем, что мы root
if [ "$EUID" -ne 0 ]; then
    print_error "Запустите скрипт от имени root: sudo $0"
    exit 1
fi

print_header "1. Обновление системы и установка зависимостей"
apt update
apt install -y python3 python3-pip git curl

print_header "2. Клонирование репозитория"
if [ -d "/root/tgagr" ]; then
    print_warning "Папка /root/tgagr уже существует. Обновляем..."
    cd /root/tgagr
    git pull origin main
else
    print_status "Клонируем репозиторий..."
    git clone https://github.com/YOUR_USERNAME/tgagr.git /root/tgagr
    cd /root/tgagr
fi

print_header "3. Установка Python зависимостей"
pip3 install -r requirements.txt
pip3 install requests  # Для монитора

print_header "4. Настройка прав доступа"
chmod +x *.py
chmod +x *.sh

print_header "5. Установка systemd сервисов"
# Основной сервис
if [ -f "tgagr.service" ]; then
    cp tgagr.service /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable tgagr
    print_status "Основной сервис tgagr установлен"
fi

# Сервис монитора
if [ -f "tgagr-monitor.service" ]; then
    cp tgagr-monitor.service /etc/systemd/system/
    systemctl daemon-reload
    systemctl enable tgagr-monitor
    print_status "Сервис монитора tgagr-monitor установлен"
fi

print_header "6. Создание конфигурации (если не существует)"
if [ ! -f "config.py" ]; then
    print_warning "Файл config.py не найден!"
    print_status "Создайте config.py с вашими настройками:"
    echo ""
    echo "API_ID = 'your_api_id'"
    echo "API_HASH = 'your_api_hash'"
    echo "PHONE_NUMBER = 'your_phone'"
    echo "BOT_TOKEN = 'your_bot_token'"
    echo "ADMIN_USER_ID = your_admin_id"
    echo "TARGET_CHANNEL_ID = 'your_target_channel'"
    echo "SESSION_NAME = 'session'"
    echo "DATABASE_NAME = 'bot_database.db'"
    echo ""
    read -p "Нажмите Enter после создания config.py..."
fi

print_header "7. Запуск сервисов"
# Останавливаем старые процессы
systemctl stop tgagr 2>/dev/null
systemctl stop tgagr-monitor 2>/dev/null

# Запускаем новые
systemctl start tgagr
systemctl start tgagr-monitor

print_header "8. Проверка статуса"
echo ""
print_status "Статус основного сервиса:"
systemctl status tgagr --no-pager -l

echo ""
print_status "Статус монитора:"
systemctl status tgagr-monitor --no-pager -l

echo ""
print_status "Логи основного сервиса (последние 10 строк):"
journalctl -u tgagr --no-pager -l -n 10

echo ""
print_status "Логи монитора (последние 10 строк):"
journalctl -u tgagr-monitor --no-pager -l -n 10

echo ""
print_header "✅ Установка завершена!"
echo ""
echo "🔧 Полезные команды:"
echo "   systemctl status tgagr              # Статус основного бота"
echo "   systemctl status tgagr-monitor      # Статус монитора"
echo "   journalctl -u tgagr -f              # Логи основного бота"
echo "   journalctl -u tgagr-monitor -f      # Логи монитора"
echo "   systemctl restart tgagr             # Перезапуск основного бота"
echo "   systemctl restart tgagr-monitor     # Перезапуск монитора"
echo ""
echo "📱 Отправьте /start боту для проверки работы!"
echo ""

