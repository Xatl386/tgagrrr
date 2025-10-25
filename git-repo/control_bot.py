import logging
import asyncio
import signal
import sys
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)
from config import BOT_TOKEN, ADMIN_USER_ID
from database_postgres import Database

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Глобальная переменная для отслеживания последней активности
last_activity = datetime.now()

# Состояния для ConversationHandler
ADD_CHANNEL, ADD_BANWORD, REMOVE_CHANNEL = range(3)

# Инициализация базы данных
db = Database()

# Обработчик сигналов для graceful shutdown
def signal_handler(signum, frame):
    logger.info("🛑 Получен сигнал завершения, останавливаю бота...")
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def update_activity():
    """Обновляет время последней активности"""
    global last_activity
    last_activity = datetime.now()

def is_admin(user_id: int) -> bool:
    """Проверяет является ли пользователь администратором"""
    return user_id == ADMIN_USER_ID


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start - показывает главное меню"""
    update_activity()  # Обновляем активность
    user_id = update.effective_user.id
    
    if not is_admin(user_id):
        await update.message.reply_text(
            "❌ У вас нет доступа к этому боту.\n"
            "Только администратор может использовать этого бота."
        )
        return
    
    # Сбрасываем все состояния разговора при старте
    context.user_data.clear()
    
    keyboard = [
        [InlineKeyboardButton("➕ Добавить канал", callback_data='add_channel')],
        [InlineKeyboardButton("➖ Удалить канал", callback_data='remove_channel')],
        [InlineKeyboardButton("🚫 Добавить банворд", callback_data='add_banword')],
        [InlineKeyboardButton("✅ Удалить банворд", callback_data='remove_banword')],
        [InlineKeyboardButton("📋 Список каналов", callback_data='list_channels')],
        [InlineKeyboardButton("📝 Список банвордов", callback_data='list_banwords')],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    welcome_text = (
        "🤖 <b>Telegram Aggregator - Control Bot</b>\n\n"
        "🔹 <b>Режим работы:</b> Hybrid\n"
        "   • User Account (Telethon) - читает каналы\n"
        "   • Control Bot (этот бот) - управление\n\n"
        "⚠️ <b>Важно:</b> Вы должны быть подписаны на каналы!\n\n"
        "Выберите действие из меню ниже:"
    )
    
    if update.callback_query:
        await update.callback_query.message.edit_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            welcome_text,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def show_channel_removal_menu(update: Update, context: ContextTypes.DEFAULT_TYPE, page: int = 0):
    """Показывает меню удаления каналов с пагинацией"""
    channels = db.get_all_channels()
    if not channels:
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.callback_query.message.edit_text(
            "📭 Список каналов пуст. Добавьте каналы для мониторинга.",
            reply_markup=reply_markup
        )
        return
    
    # Настройки пагинации
    CHANNELS_PER_PAGE = 10
    total_pages = (len(channels) + CHANNELS_PER_PAGE - 1) // CHANNELS_PER_PAGE
    page = max(0, min(page, total_pages - 1))
    
    # Получаем каналы для текущей страницы
    start_idx = page * CHANNELS_PER_PAGE
    end_idx = start_idx + CHANNELS_PER_PAGE
    page_channels = channels[start_idx:end_idx]
    
    # Создаем клавиатуру
    keyboard = []
    for channel_id, channel_name in page_channels:
        display_name = channel_name if channel_name else channel_id
        # Обрезаем длинные названия
        if len(display_name) > 30:
            display_name = display_name[:27] + "..."
        keyboard.append([InlineKeyboardButton(
            f"🗑 {display_name}",
            callback_data=f'del_ch_{channel_id}'
        )])
    
    # Добавляем навигацию
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("⬅️", callback_data=f'remove_page_{page-1}'))
    
    nav_buttons.append(InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data='noop'))
    
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("➡️", callback_data=f'remove_page_{page+1}'))
    
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    # Кнопка возврата
    keyboard.append([InlineKeyboardButton("🔙 Назад в меню", callback_data='main_menu')])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    text = f"🗑 <b>Удаление канала</b>\n\n"
    text += f"📄 Страница {page+1} из {total_pages}\n"
    text += f"📊 Всего каналов: {len(channels)}\n\n"
    text += "Выберите канал для удаления:\n\n"
    text += "💡 <b>Подсказка:</b> Используйте /cancel для отмены"
    
    await update.callback_query.message.edit_text(
        text,
        reply_markup=reply_markup,
        parse_mode='HTML'
    )


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий на кнопки меню"""
    update_activity()  # Обновляем активность
    query = update.callback_query
    await query.answer()
    
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await query.message.reply_text("❌ У вас нет доступа к этому боту.")
        return
    
    if query.data == 'main_menu':
        await start(update, context)
    
    elif query.data == 'add_channel':
        await query.message.edit_text(
            "📝 <b>Добавление канала</b>\n\n"
            "Отправьте ID канала (например: -1001234567890) или username канала (например: @channelname)\n\n"
            "💡 <b>Важно:</b> Ваш аккаунт должен быть подписан на этот канал!\n\n"
            "Чтобы узнать ID канала:\n"
            "1. Перешлите сообщение из канала боту @getidsbot\n"
            "2. Или используйте username канала (@channelname)\n\n"
            "Для отмены отправьте /cancel",
            parse_mode='HTML'
        )
        return ADD_CHANNEL
    
    elif query.data == 'remove_channel':
        await show_channel_removal_menu(update, context, page=0)
        return REMOVE_CHANNEL
    
    elif query.data.startswith('remove_page_'):
        page = int(query.data.replace('remove_page_', ''))
        await show_channel_removal_menu(update, context, page)
    
    elif query.data == 'noop':
        # Игнорируем нажатие на кнопку с номером страницы
        pass
    
    elif query.data == 'main_menu' and context.user_data.get('conversation_state') == REMOVE_CHANNEL:
        await start(update, context)
        return ConversationHandler.END
    
    elif query.data.startswith('del_ch_'):
        channel_id = query.data.replace('del_ch_', '')
        if db.remove_channel(channel_id):
            await query.message.edit_text(
                f"✅ Канал {channel_id} успешно удален из списка мониторинга.\n\n"
                "Возвращаюсь в главное меню..."
            )
            await start(update, context)
            return ConversationHandler.END
        else:
            await query.message.edit_text(
                f"❌ Ошибка при удалении канала {channel_id}.\n\n"
                "Возвращаюсь в главное меню..."
            )
            await start(update, context)
            return ConversationHandler.END
    
    elif query.data == 'add_banword':
        await query.message.edit_text(
            "🚫 <b>Добавление банворда</b>\n\n"
            "Отправьте слово, которое нужно добавить в список банвордов.\n"
            "Сообщения, содержащие это слово, не будут пересылаться.\n\n"
            "Для отмены отправьте /cancel",
            parse_mode='HTML'
        )
        return ADD_BANWORD
    
    elif query.data == 'remove_banword':
        banwords = db.get_all_banwords()
        if not banwords:
            keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='main_menu')]]
            reply_markup = InlineKeyboardMarkup(keyboard)
            await query.message.edit_text(
                "📭 Список банвордов пуст.",
                reply_markup=reply_markup
            )
            return
        
        keyboard = []
        for word in banwords:
            keyboard.append([InlineKeyboardButton(
                f"🗑 {word}",
                callback_data=f'del_bw_{word}'
            )])
        keyboard.append([InlineKeyboardButton("🔙 Назад", callback_data='main_menu')])
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await query.message.edit_text(
            "🗑 <b>Удаление банворда</b>\n\nВыберите банворд для удаления:",
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    
    elif query.data.startswith('del_bw_'):
        word = query.data.replace('del_bw_', '')
        if db.remove_banword(word):
            await query.message.edit_text(
                f"✅ Банворд '{word}' успешно удален.\n\n"
                "Возвращаюсь в главное меню..."
            )
        else:
            await query.message.edit_text(
                f"❌ Ошибка при удалении банворда '{word}'.\n\n"
                "Возвращаюсь в главное меню..."
            )
        await start(update, context)
    
    elif query.data == 'list_channels':
        channels = db.get_all_channels()
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if not channels:
            text = "📭 <b>Список каналов пуст</b>\n\nДобавьте каналы для мониторинга."
        else:
            text = "📋 <b>Список отслеживаемых каналов:</b>\n\n"
            for i, (channel_id, channel_name) in enumerate(channels, 1):
                display_name = channel_name if channel_name else "Без названия"
                text += f"{i}. <code>{channel_id}</code> - {display_name}\n"
        
        await query.message.edit_text(
            text,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )
    
    elif query.data == 'list_banwords':
        banwords = db.get_all_banwords()
        keyboard = [[InlineKeyboardButton("🔙 Назад", callback_data='main_menu')]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        if not banwords:
            text = "📭 <b>Список банвордов пуст</b>"
        else:
            text = "📝 <b>Список банвордов:</b>\n\n"
            for i, word in enumerate(banwords, 1):
                text += f"{i}. {word}\n"
        
        await query.message.edit_text(
            text,
            reply_markup=reply_markup,
            parse_mode='HTML'
        )


async def add_channel_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик добавления канала"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return ConversationHandler.END
    
    channel_input = update.message.text.strip()
    
    # Проверяем формат ввода
    if channel_input.startswith('@'):
        channel_id = channel_input
        channel_name = channel_input
    elif channel_input.lstrip('-').isdigit():
        channel_id = channel_input
        channel_name = None
    else:
        await update.message.reply_text(
            "❌ Неверный формат. Используйте ID канала (например: -1001234567890) "
            "или username (например: @channelname)"
        )
        return ADD_CHANNEL
    
    # Добавляем канал в базу данных
    if db.add_channel(channel_id, channel_name or channel_id):
        await update.message.reply_text(
            f"✅ Канал успешно добавлен!\n\n"
            f"<b>ID:</b> <code>{channel_id}</code>\n\n"
            f"⚠️ <b>Важно:</b> Убедитесь, что ваш аккаунт подписан на этот канал!\n\n"
            f"Теперь сообщения из этого канала будут пересылаться в целевой канал.",
            parse_mode='HTML'
        )
    else:
        await update.message.reply_text(
            f"⚠️ Канал {channel_id} уже находится в списке мониторинга."
        )
    
    # Возвращаемся в главное меню
    keyboard = [[InlineKeyboardButton("🔙 Главное меню", callback_data='main_menu')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Что дальше?",
        reply_markup=reply_markup
    )
    
    return ConversationHandler.END


async def add_banword_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик добавления банворда"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return ConversationHandler.END
    
    word = update.message.text.strip()
    
    if not word:
        await update.message.reply_text("❌ Банворд не может быть пустым.")
        return ADD_BANWORD
    
    if db.add_banword(word):
        await update.message.reply_text(
            f"✅ Банворд '{word}' успешно добавлен!\n\n"
            "Сообщения, содержащие это слово, не будут пересылаться."
        )
    else:
        await update.message.reply_text(
            f"⚠️ Банворд '{word}' уже существует в списке."
        )
    
    # Возвращаемся в главное меню
    keyboard = [[InlineKeyboardButton("🔙 Главное меню", callback_data='main_menu')]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        "Что дальше?",
        reply_markup=reply_markup
    )
    
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена текущей операции"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return ConversationHandler.END
    
    await update.message.reply_text("❌ Операция отменена. Возвращаюсь в главное меню.")
    await start(update, context)
    return ConversationHandler.END




async def status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает статус бота и сбрасывает состояния"""
    user_id = update.effective_user.id
    if not is_admin(user_id):
        return
    
    # Сбрасываем все состояния
    context.user_data.clear()
    
    # Получаем статистику
    channels = db.get_all_channels()
    banwords = db.get_all_banwords()
    
    status_text = (
        "📊 <b>Статус Control Bot</b>\n\n"
        f"🟢 <b>Статус:</b> Работает\n"
        f"📅 <b>Время запуска:</b> {datetime.now().strftime('%H:%M:%S')}\n"
        f"📋 <b>Каналов в мониторинге:</b> {len(channels)}\n"
        f"🚫 <b>Банвордов:</b> {len(banwords)}\n\n"
        "✅ Все состояния сброшены. Бот готов к работе!"
    )
    
    await update.message.reply_text(
        status_text,
        parse_mode='HTML',
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("🏠 Главное меню", callback_data='main_menu')
        ]])
    )


def main():
    """Запуск управляющего бота"""
    logger.info("=" * 60)
    logger.info("Starting Control Bot...")
    logger.info("=" * 60)
    
    # Создаем приложение с улучшенными настройками
    application = Application.builder().token(BOT_TOKEN).build()
    
    # Настройки для предотвращения зависаний
    application.bot_data['last_activity'] = datetime.now()
    
    # Обработчик команды /start
    application.add_handler(CommandHandler("start", start))
    
    # Обработчик команды /cancel
    application.add_handler(CommandHandler("cancel", cancel))
    
    # Обработчик команды /status
    application.add_handler(CommandHandler("status", status))
    
    # ConversationHandler для добавления канала
    add_channel_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(button_callback, pattern='^add_channel$')],
        states={
            ADD_CHANNEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_channel_handler)],
        },
        fallbacks=[
            CommandHandler('cancel', cancel),
            CommandHandler('start', start),
        ],
        conversation_timeout=1800,  # 30 минут таймаут
    )
    
    # ConversationHandler для добавления банворда
    add_banword_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(button_callback, pattern='^add_banword$')],
        states={
            ADD_BANWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_banword_handler)],
        },
        fallbacks=[
            CommandHandler('cancel', cancel),
            CommandHandler('start', start),
        ],
        conversation_timeout=1800,  # 30 минут таймаут
    )
    
    # ConversationHandler для удаления каналов (с пагинацией)
    remove_channel_conv = ConversationHandler(
        entry_points=[CallbackQueryHandler(button_callback, pattern='^remove_channel$')],
        states={
            REMOVE_CHANNEL: [CallbackQueryHandler(button_callback, pattern='^(del_ch_|remove_page_|noop)')],
        },
        fallbacks=[
            CommandHandler('cancel', cancel),
            CommandHandler('start', start),
        ],
        conversation_timeout=1800,  # 30 минут таймаут
    )
    
    application.add_handler(add_channel_conv)
    application.add_handler(add_banword_conv)
    application.add_handler(remove_channel_conv)
    
    # Обработчик кнопок меню
    application.add_handler(CallbackQueryHandler(button_callback))
    
    # Запуск бота
    logger.info("✅ Control Bot started successfully!")
    logger.info(f"   Admin User ID: {ADMIN_USER_ID}")
    logger.info("")
    logger.info("📱 Send /start to the bot to manage the aggregator")
    logger.info("=" * 60)
    logger.info("")
    
    # Отправляем уведомление администратору о перезапуске
    try:
        import requests
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        data = {
            'chat_id': ADMIN_USER_ID,
            'text': "🔄 Control Bot перезапущен и готов к работе!\n\nИспользуйте /start для управления агрегатором.",
            'parse_mode': 'HTML'
        }
        requests.post(url, json=data, timeout=10)
    except Exception as e:
        logger.warning(f"Не удалось отправить уведомление о перезапуске: {e}")
    
    try:
        # Запуск с улучшенными настройками
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True,  # Сбрасываем накопившиеся обновления
            close_loop=False
        )
    except Exception as e:
        logger.error(f"❌ Критическая ошибка Control Bot: {e}")
        raise


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        logger.info("")
        logger.info("=" * 60)
        logger.info("⏹  Control Bot stopped by user")
        logger.info("=" * 60)
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

