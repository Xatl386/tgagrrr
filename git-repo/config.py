import os
from dotenv import load_dotenv

load_dotenv()

# Telegram User API configuration (для чтения каналов)
# Получите API_ID и API_HASH на https://my.telegram.org/apps
API_ID = int(os.getenv('API_ID', 0))
API_HASH = os.getenv('API_HASH')
PHONE_NUMBER = os.getenv('PHONE_NUMBER')

# Telegram Bot API configuration (для управления)
# Получите BOT_TOKEN у @BotFather
BOT_TOKEN = os.getenv('BOT_TOKEN')
ADMIN_USER_ID = int(os.getenv('ADMIN_USER_ID', 0))

# Target channel configuration
TARGET_CHANNEL_ID = os.getenv('TARGET_CHANNEL_ID')

# Database configuration
DATABASE_NAME = 'bot_database.db'
SESSION_NAME = 'user_session'

# Validate configuration
if not API_ID:
    raise ValueError("API_ID must be set in .env file. Get it from https://my.telegram.org/apps")
if not API_HASH:
    raise ValueError("API_HASH must be set in .env file. Get it from https://my.telegram.org/apps")
if not PHONE_NUMBER:
    raise ValueError("PHONE_NUMBER must be set in .env file (format: +1234567890)")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN must be set in .env file. Get it from @BotFather")
if not ADMIN_USER_ID:
    raise ValueError("ADMIN_USER_ID must be set in .env file")
if not TARGET_CHANNEL_ID:
    raise ValueError("TARGET_CHANNEL_ID must be set in .env file")


