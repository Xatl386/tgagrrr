import logging
import asyncio
import time
from collections import defaultdict
from typing import Dict, List
from telethon import TelegramClient, events
from telethon.tl.types import Message, DocumentAttributeVideo, MessageMediaPoll, DocumentAttributeAudio
from config import API_ID, API_HASH, PHONE_NUMBER, TARGET_CHANNEL_ID, SESSION_NAME
from database_postgres import Database

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация базы данных
db = Database()

# Хранилище для группировки медиа-сообщений
media_groups: Dict[int, List[Message]] = defaultdict(list)
media_group_locks: Dict[int, asyncio.Lock] = defaultdict(asyncio.Lock)
media_group_first_time: Dict[int, float] = defaultdict(float)
media_group_last_time: Dict[int, float] = defaultdict(float)
media_group_timers: Dict[int, asyncio.Task] = {}

# Настройки ожидания для медиа-альбомов
MEDIA_GROUP_IDLE_SECONDS = 0.7  # обработка после простоя
MEDIA_GROUP_MAX_WAIT_SECONDS = 3.0  # но не ждать бесконечно

# Создаем клиент
client = TelegramClient(SESSION_NAME, API_ID, API_HASH)


async def process_media_group(group_id: int, source_channel_id: str):
    """Обработка собранной медиа-группы"""
    async with media_group_locks[group_id]:
        if group_id not in media_groups:
            return
        
        messages = media_groups[group_id]
        if not messages:
            return
        
        # Проверяем банворды во всех сообщениях группы
        for msg in messages:
            message_text = msg.text or msg.message or ""
            if db.contains_banword(message_text):
                logger.info(f"Media group from {source_channel_id} contains banword, skipping")
                # Отмечаем все сообщения как обработанные
                for m in messages:
                    db.add_forwarded_message(source_channel_id, m.id)
                del media_groups[group_id]
                return
        
        # Пересылаем все сообщения из группы ОДНИМ постом (как медиа-группу)
        try:
            # Преобразуем TARGET_CHANNEL_ID в int если это число, иначе оставляем как есть
            target_id = int(TARGET_CHANNEL_ID) if TARGET_CHANNEL_ID.lstrip('-').isdigit() else TARGET_CHANNEL_ID

            # Пересылаем все сообщения одним вызовом - так они останутся в одной группе
            await client.forward_messages(target_id, messages)

            # Отмечаем все сообщения как пересланные
            for msg in messages:
                db.add_forwarded_message(str(source_channel_id), msg.id)

            logger.info(f"✅ Media group ({len(messages)} messages) from {source_channel_id} forwarded successfully as single post")

        except Exception as e:
            logger.error(f"Error forwarding media group: {e}")
            # Фолбэк: отправка по одному сообщению, чтобы не терять контент
            try:
                target_id = int(TARGET_CHANNEL_ID) if TARGET_CHANNEL_ID.lstrip('-').isdigit() else TARGET_CHANNEL_ID
                for idx, msg in enumerate(messages):
                    await _send_message_fallback(target_id, msg)
                    db.add_forwarded_message(str(source_channel_id), msg.id)
                logger.info(f"📦 Media group re-uploaded as individual messages ({len(messages)})")
            except Exception as e2:
                logger.error(f"Fallback failed for media group: {e2}")
        
        # Очищаем группу
        del media_groups[group_id]
        media_group_first_time.pop(group_id, None)
        media_group_last_time.pop(group_id, None)
        t = media_group_timers.pop(group_id, None)
        if t and not t.done():
            t.cancel()


@client.on(events.NewMessage)
async def message_handler(event):
    """Обработчик новых сообщений из каналов"""
    # Игнорируем личные сообщения
    if event.is_private:
        return
    
    # Игнорируем сообщения от самого себя
    if event.out:
        return
    
    message = event.message
    
    # Telethon для каналов/супергрупп возвращает chat_id уже в формате -100XXXXXXXXXX
    # Это совпадает с форматом Bot API
    source_channel_id = str(event.chat_id)
    
    # Получаем информацию о канале (username)
    try:
        chat = await event.get_chat()
        channel_username = f"@{chat.username}" if chat.username else None
    except:
        channel_username = None
    
    # ОТЛАДКА: Логируем все входящие сообщения
    msg_kind = (
        "album-part" if message.grouped_id else
        "text" if (message.text or message.message) else
        "media"
    )
    logger.info(f"📨 New message received: kind={msg_kind}, chat_id={source_channel_id}, username={channel_username}, id={message.id}")
    
    # Проверяем, отслеживается ли этот канал (по ID или username)
    channel_tracked = db.channel_exists(source_channel_id)
    if not channel_tracked and channel_username:
        channel_tracked = db.channel_exists(channel_username)
        if channel_tracked:
            # Обновляем ID в базе с username на числовой ID
            logger.info(f"🔄 Updating channel from {channel_username} to {source_channel_id}")
            db.remove_channel(channel_username)
            db.add_channel(source_channel_id, channel_username)
    
    if not channel_tracked:
        logger.warning(f"⚠️  Skip: channel_not_tracked chat_id={source_channel_id}, username={channel_username}")
        logger.info(f"   Available channels in DB: {db.get_all_channels()}")
        return
    
    # Проверяем, не было ли это сообщение уже переслано
    if db.is_message_forwarded(source_channel_id, message.id):
        logger.debug(f"Message {message.id} from {source_channel_id} already forwarded")
        return
    
    # Проверяем, является ли сообщение частью медиа-группы
    if message.grouped_id:
        group_id = message.grouped_id

        async with media_group_locks[group_id]:
            # Добавляем сообщение в группу
            media_groups[group_id].append(message)

            now = time.monotonic()
            if not media_group_first_time[group_id]:
                media_group_first_time[group_id] = now
            media_group_last_time[group_id] = now

            # Отменяем предыдущий таймер, если был
            timer = media_group_timers.get(group_id)
            if timer and not timer.done():
                timer.cancel()

            elapsed = now - media_group_first_time[group_id]
            if elapsed >= MEDIA_GROUP_MAX_WAIT_SECONDS:
                # Слишком долго собираем — отправляем сразу
                media_group_timers.pop(group_id, None)
                asyncio.create_task(process_media_group(group_id, source_channel_id))
            else:
                expected_ts = media_group_last_time[group_id]

                async def _debounce_and_process():
                    try:
                        await asyncio.sleep(MEDIA_GROUP_IDLE_SECONDS)
                        # Если с момента планирования не пришли новые части или превысили максимум — отправляем
                        if (media_group_last_time.get(group_id) == expected_ts) or (
                            time.monotonic() - media_group_first_time.get(group_id, 0.0) >= MEDIA_GROUP_MAX_WAIT_SECONDS
                        ):
                            await process_media_group(group_id, source_channel_id)
                    except asyncio.CancelledError:
                        return

                media_group_timers[group_id] = asyncio.create_task(_debounce_and_process())

        return
    
    # Обработка одиночного сообщения (не из медиа-группы)
    message_text = message.text or message.message or ""
    
    # Проверяем на наличие банвордов
    matched_word = db.find_matched_banword(message_text)
    if matched_word:
        logger.info(f"⛔ Skip by banword: '{matched_word}' msg_id={message.id} chat_id={source_channel_id}")
        # Отмечаем как обработанное, чтобы не проверять повторно
        db.add_forwarded_message(source_channel_id, message.id)
        return
    
    # Пересылаем сообщение в целевой канал
    try:
        # Преобразуем TARGET_CHANNEL_ID в int если это число, иначе оставляем как есть
        target_id = int(TARGET_CHANNEL_ID) if TARGET_CHANNEL_ID.lstrip('-').isdigit() else TARGET_CHANNEL_ID

        await client.forward_messages(target_id, message)

        # Отмечаем сообщение как пересланное
        db.add_forwarded_message(source_channel_id, message.id)
        logger.info(f"Message {message.id} from {source_channel_id} forwarded successfully")

    except Exception as e:
        logger.error(f"Error forwarding message: {e}")
        # Фолбэк: повторная отправка содержимого (поддержка video note и др.)
        try:
            target_id = int(TARGET_CHANNEL_ID) if TARGET_CHANNEL_ID.lstrip('-').isdigit() else TARGET_CHANNEL_ID
            await _send_message_fallback(target_id, message)
            db.add_forwarded_message(source_channel_id, message.id)
            logger.info(f"Message {message.id} re-uploaded successfully")
        except Exception as e2:
            logger.error(f"Fallback failed for message {message.id}: {e2}")


def _is_video_note(msg: Message) -> bool:
    """Определяет, является ли сообщение кружком (video note)."""
    try:
        if getattr(msg, 'document', None):
            for attr in msg.document.attributes:
                if isinstance(attr, DocumentAttributeVideo) and getattr(attr, 'round_message', False):
                    return True
    except Exception:
        return False
    return False


async def _send_message_fallback(target_id, msg: Message) -> None:
    """Фолбэк-отправка, если пересылка не удалась: текст, медиа, кружочки."""
    # Текстовые сообщения
    caption = msg.text or msg.message or None
    if msg.media:
        # Медийные сообщения
        try:
            # Опросы не могут быть “перезалиты” — пробуем переслать текст, если есть
            if isinstance(getattr(msg, 'media', None), MessageMediaPoll):
                if caption:
                    await client.send_message(target_id, caption)
                return

            if _is_video_note(msg):
                # Для кружков используем video_note
                data = await client.download_media(msg, file=bytes)
                await client.send_file(target_id, data, video_note=True)
            else:
                data = await client.download_media(msg, file=bytes)
                await client.send_file(target_id, data, caption=caption)
        except Exception:
            # Последняя попытка — отправить только текст, если он есть
            if caption:
                await client.send_message(target_id, caption)
    else:
        if caption:
            await client.send_message(target_id, caption)


async def update_channel_names():
    """Обновляет названия каналов в базе данных"""
    channels = db.get_all_channels()
    channels_without_names = [ch for ch in channels if not ch[1] or ch[1].startswith('❌')]
    
    if not channels_without_names:
        return
    
    logger.info(f"🔄 Updating names for {len(channels_without_names)} channels...")
    
    updated = 0
    for channel_id, _ in channels_without_names[:10]:  # Обновляем первые 10 для быстроты
        try:
            # Telethon принимает ID как есть
            entity = await client.get_entity(int(channel_id))
            title = entity.title
            username = f"@{entity.username}" if hasattr(entity, 'username') and entity.username else None
            
            full_name = f"{title} ({username})" if username else title
            
            # Обновляем в базе
            db.remove_channel(channel_id)
            db.add_channel(channel_id, full_name)
            updated += 1
            
            await asyncio.sleep(0.5)  # Небольшая задержка
        except Exception as e:
            logger.debug(f"Could not update channel {channel_id}: {e}")
    
    if updated > 0:
        logger.info(f"✅ Updated {updated} channel names")
        logger.info("")


async def main():
    """Главная функция для запуска клиента"""
    logger.info("=" * 60)
    logger.info("Starting Telegram Aggregator (User Account Mode)")
    logger.info("=" * 60)
    
    # Подключаемся и авторизуемся
    await client.start(phone=PHONE_NUMBER)
    
    me = await client.get_me()
    logger.info(f"✅ Logged in as: {me.first_name} {me.last_name or ''} (@{me.username or 'no username'})")
    logger.info(f"   User ID: {me.id}")
    logger.info(f"   Phone: {me.phone}")
    logger.info("")
    
    # Обновляем названия каналов
    await update_channel_names()
    
    # Получаем список отслеживаемых каналов
    channels = db.get_all_channels()
    if channels:
        logger.info(f"📋 Monitoring {len(channels)} channel(s):")
        for channel_id, channel_name in channels:
            logger.info(f"   ✓ {channel_name or 'Unknown'} ({channel_id})")
    else:
        logger.warning("⚠️  No channels to monitor!")
        logger.warning("   Use the control bot to add channels.")
    
    logger.info("")
    logger.info(f"🎯 Target channel: {TARGET_CHANNEL_ID}")
    
    # Проверяем банворды
    banwords = db.get_all_banwords()
    if banwords:
        logger.info(f"🚫 Active banwords: {len(banwords)}")
    
    logger.info("")
    logger.info("=" * 60)
    logger.info("🚀 Aggregator is running...")
    logger.info("   Press Ctrl+C to stop")
    logger.info("=" * 60)
    logger.info("")
    
    # Запускаем клиента
    await client.run_until_disconnected()


if __name__ == '__main__':
    try:
        client.loop.run_until_complete(main())
    except KeyboardInterrupt:
        logger.info("")
        logger.info("=" * 60)
        logger.info("⏹  Aggregator stopped by user")
        logger.info("=" * 60)
    except Exception as e:
        logger.error(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
