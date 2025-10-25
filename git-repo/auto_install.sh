#!/bin/bash

# 🚀 Telegram Aggregator - Полностью автоматическая установка
# Версия: 2.0 (с PostgreSQL)
# Автор: Telegram Aggregator Team

set -e  # Остановка при ошибке

# Цвета для вывода
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Функции для цветного вывода
print_header() {
    echo -e "${BLUE}================================================${NC}"
    echo -e "${BLUE}$1${NC}"
    echo -e "${BLUE}================================================${NC}"
}

print_step() {
    echo -e "${CYAN}[STEP]${NC} $1"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${PURPLE}ℹ️  $1${NC}"
}

# Проверка прав root
if [ "$EUID" -ne 0 ]; then
    print_error "Запустите скрипт от имени root: sudo $0"
    exit 1
fi

print_header "🚀 Telegram Aggregator - Автоматическая установка v2.0"
echo ""
print_info "Этот скрипт установит:"
print_info "  • PostgreSQL базу данных"
print_info "  • Python зависимости"
print_info "  • Telegram Aggregator с Control Bot"
print_info "  • Systemd сервисы"
print_info "  • Автоматический мониторинг"
echo ""

# Переменные
REPO_URL="https://github.com/Xatl386/debag.git"
INSTALL_DIR="$(pwd)"
DB_NAME="tgagr"
DB_USER="tgagr_user"
DB_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)

print_step "1. Обновление системы и установка базовых пакетов"
apt update
apt upgrade -y
apt install -y python3 python3-pip python3-venv git curl wget postgresql postgresql-contrib

print_success "Система обновлена и базовые пакеты установлены"

print_step "2. Настройка PostgreSQL"
# Запуск PostgreSQL
systemctl start postgresql
systemctl enable postgresql

# Создание пользователя и базы данных
sudo -u postgres psql << EOF
CREATE USER ${DB_USER} WITH PASSWORD '${DB_PASSWORD}';
CREATE DATABASE ${DB_NAME} OWNER ${DB_USER};
GRANT ALL PRIVILEGES ON DATABASE ${DB_NAME} TO ${DB_USER};
\q
EOF

# Настройка pg_hba.conf
PG_VERSION=$(sudo -u postgres psql -t -c "SELECT version();" | grep -oP '\d+' | head -1)
PG_CONFIG_DIR="/etc/postgresql/${PG_VERSION}/main"

# Добавляем настройки подключения
echo "local   ${DB_NAME}            ${DB_USER}                    md5" >> ${PG_CONFIG_DIR}/pg_hba.conf
echo "host    ${DB_NAME}            ${DB_USER}    127.0.0.1/32   md5" >> ${PG_CONFIG_DIR}/pg_hba.conf

# Настройка postgresql.conf
sed -i "s/#listen_addresses = 'localhost'/listen_addresses = 'localhost'/" ${PG_CONFIG_DIR}/postgresql.conf

# Перезапуск PostgreSQL
systemctl restart postgresql

print_success "PostgreSQL настроен и запущен"

print_step "3. Проверка репозитория"
if [ -d ".git" ]; then
    print_warning "Репозиторий уже существует. Обновляем..."
    git pull origin main || print_warning "Не удалось обновить репозиторий (возможно, нет подключения к GitHub)"
else
    print_warning "Это не Git репозиторий. Продолжаем установку в текущей папке..."
fi

print_success "Репозиторий проверен"

print_step "4. Установка Python зависимостей"
pip3 install -r requirements.txt --break-system-packages

print_success "Python зависимости установлены"

print_step "5. Создание .env файла"
cat > .env << EOF
# Telegram User API (для чтения каналов)
API_ID=your_api_id_here
API_HASH=your_api_hash_here
PHONE_NUMBER=+your_phone_number

# Telegram Bot API (для управления)
BOT_TOKEN=your_bot_token_here
ADMIN_USER_ID=your_admin_user_id

# Настройки каналов
TARGET_CHANNEL_ID=your_target_channel_id

# PostgreSQL Database Settings
DB_HOST=localhost
DB_PORT=5432
DB_NAME=${DB_NAME}
DB_USER=${DB_USER}
DB_PASSWORD=${DB_PASSWORD}
EOF

print_success ".env файл создан с настройками PostgreSQL"

print_step "6. Обновление кода для PostgreSQL"
# Заменяем импорты database на database_postgres
sed -i 's/from database import Database/from database_postgres import Database/g' bot.py
sed -i 's/from database import Database/from database_postgres import Database/g' control_bot.py

print_success "Код обновлен для работы с PostgreSQL"

print_step "7. Установка systemd сервисов"
# Копируем сервисы
cp tgagr.service /etc/systemd/system/
cp tgagr-monitor.service /etc/systemd/system/

# Обновляем пути в сервисах
sed -i "s|WorkingDirectory=.*|WorkingDirectory=${INSTALL_DIR}|g" /etc/systemd/system/tgagr.service
sed -i "s|ExecStart=.*|ExecStart=/usr/bin/python3 ${INSTALL_DIR}/run_both.py|g" /etc/systemd/system/tgagr.service
sed -i "s|WorkingDirectory=.*|WorkingDirectory=${INSTALL_DIR}|g" /etc/systemd/system/tgagr-monitor.service
sed -i "s|ExecStart=.*|ExecStart=/usr/bin/python3 ${INSTALL_DIR}/control_bot_monitor.py|g" /etc/systemd/system/tgagr-monitor.service

# Перезагружаем systemd
systemctl daemon-reload

# Включаем сервисы
systemctl enable tgagr
systemctl enable tgagr-monitor

print_success "Systemd сервисы установлены и настроены"

print_step "8. Настройка прав доступа"
chmod +x *.py
chmod +x *.sh
chown -R root:root ${INSTALL_DIR}

print_success "Права доступа настроены"

print_step "9. Создание скрипта настройки"
cat > setup_config.sh << 'EOF'
#!/bin/bash
# Скрипт для настройки конфигурации

echo "🔧 Настройка Telegram Aggregator"
echo "================================"
echo ""

# Проверка .env файла
if [ ! -f ".env" ]; then
    echo "❌ Файл .env не найден!"
    exit 1
fi

echo "📝 Текущие настройки в .env:"
echo "----------------------------"
grep -E "^(API_ID|API_HASH|PHONE_NUMBER|BOT_TOKEN|ADMIN_USER_ID|TARGET_CHANNEL_ID)" .env | sed 's/=.*/=***/'
echo ""

echo "🔑 Необходимые данные:"
echo "1. API_ID и API_HASH - получите на https://my.telegram.org/apps"
echo "2. BOT_TOKEN - получите у @BotFather"
echo "3. ADMIN_USER_ID - ваш Telegram ID"
echo "4. TARGET_CHANNEL_ID - ID канала для пересылки"
echo "5. PHONE_NUMBER - ваш номер телефона с кодом страны"
echo ""

read -p "Хотите отредактировать .env файл сейчас? (y/n): " edit_now

if [ "$edit_now" = "y" ]; then
    nano .env
    echo "✅ .env файл обновлен"
fi

echo ""
echo "📋 Следующие шаги:"
echo "1. Заполните .env файл своими данными"
echo "2. Запустите: python3 login.py (для авторизации)"
echo "3. Запустите: systemctl start tgagr"
echo "4. Запустите: systemctl start tgagr-monitor"
echo "5. Проверьте: systemctl status tgagr"
EOF

chmod +x setup_config.sh

print_success "Скрипт настройки создан"

print_step "10. Создание скрипта управления"
cat > manage.sh << 'EOF'
#!/bin/bash
# Скрипт управления Telegram Aggregator

case "$1" in
    start)
        echo "🚀 Запуск сервисов..."
        systemctl start tgagr
        systemctl start tgagr-monitor
        echo "✅ Сервисы запущены"
        ;;
    stop)
        echo "⏹️ Остановка сервисов..."
        systemctl stop tgagr
        systemctl stop tgagr-monitor
        echo "✅ Сервисы остановлены"
        ;;
    restart)
        echo "🔄 Перезапуск сервисов..."
        systemctl restart tgagr
        systemctl restart tgagr-monitor
        echo "✅ Сервисы перезапущены"
        ;;
    status)
        echo "📊 Статус сервисов:"
        echo "=================="
        systemctl status tgagr --no-pager
        echo ""
        systemctl status tgagr-monitor --no-pager
        ;;
    logs)
        echo "📋 Логи (Ctrl+C для выхода):"
        echo "============================="
        journalctl -u tgagr -u tgagr-monitor -f
        ;;
    config)
        echo "⚙️ Открытие конфигурации..."
        nano .env
        ;;
    login)
        echo "🔐 Запуск авторизации..."
        python3 login.py
        ;;
    *)
        echo "🤖 Telegram Aggregator - Управление"
        echo "=================================="
        echo ""
        echo "Использование: $0 {start|stop|restart|status|logs|config|login}"
        echo ""
        echo "Команды:"
        echo "  start   - Запустить сервисы"
        echo "  stop    - Остановить сервисы"
        echo "  restart - Перезапустить сервисы"
        echo "  status  - Показать статус"
        echo "  logs    - Показать логи"
        echo "  config  - Редактировать конфигурацию"
        echo "  login   - Запустить авторизацию"
        echo ""
        ;;
esac
EOF

chmod +x manage.sh

print_success "Скрипт управления создан"

print_step "11. Создание скрипта миграции данных"
cat > migrate_data.sh << 'EOF'
#!/bin/bash
# Скрипт для миграции данных из SQLite в PostgreSQL

echo "🔄 Миграция данных из SQLite в PostgreSQL"
echo "========================================="

# Проверяем наличие SQLite файла
if [ -f "bot_database.db" ]; then
    echo "📂 Найден SQLite файл, запускаем миграцию..."
    python3 migrate_to_postgres.py
    echo "✅ Миграция завершена"
else
    echo "ℹ️ SQLite файл не найден, пропускаем миграцию"
fi

echo "🎉 Готово!"
EOF

chmod +x migrate_data.sh

print_success "Скрипт миграции создан"

print_header "🎉 Установка завершена!"
echo ""
print_success "Telegram Aggregator успешно установлен!"
echo ""
print_info "📁 Установочная папка: ${INSTALL_DIR}"
print_info "🐘 PostgreSQL база: ${DB_NAME}"
print_info "👤 Пользователь БД: ${DB_USER}"
print_info "🔑 Пароль БД: ${DB_PASSWORD}"
echo ""
print_warning "⚠️ ВАЖНО: Настройте .env файл перед запуском!"
echo ""
print_info "📋 Следующие шаги:"
echo "1. cd ${INSTALL_DIR}"
echo "2. ./setup_config.sh  # Настройка конфигурации"
echo "3. ./manage.sh login   # Авторизация в Telegram"
echo "4. ./manage.sh start   # Запуск сервисов"
echo "5. ./manage.sh status  # Проверка статуса"
echo ""
print_info "🔧 Управление:"
echo "• ./manage.sh start    - Запуск"
echo "• ./manage.sh stop     - Остановка"
echo "• ./manage.sh restart  - Перезапуск"
echo "• ./manage.sh status   - Статус"
echo "• ./manage.sh logs     - Логи"
echo "• ./manage.sh config   - Настройка"
echo ""
print_info "📚 Документация:"
echo "• INSTALLATION_GUIDE.md - Полная инструкция"
echo "• POSTGRES_SETUP.md    - Настройка PostgreSQL"
echo "• GET_API_CREDENTIALS.md - Получение API ключей"
echo ""
print_success "🚀 Готово к работе!"


