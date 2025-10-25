import psycopg2
import psycopg2.extras
import re
import os
from typing import List, Optional, Tuple
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        # Настройки подключения к PostgreSQL
        self.db_config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'port': os.getenv('DB_PORT', '5432'),
            'database': os.getenv('DB_NAME', 'tgagr'),
            'user': os.getenv('DB_USER', 'tgagr_user'),
            'password': os.getenv('DB_PASSWORD', 'tgagr_password')
        }
        
        self._cache = {
            'channels': None,
            'banwords': None
        }
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """Контекстный менеджер для подключения к базе данных"""
        conn = None
        try:
            conn = psycopg2.connect(**self.db_config)
            yield conn
        except Exception as e:
            if conn:
                conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def init_database(self):
        """Инициализирует таблицы базы данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Таблица для хранения каналов
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS channels (
                        id SERIAL PRIMARY KEY,
                        channel_id TEXT UNIQUE NOT NULL,
                        channel_name TEXT,
                        added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Таблица для хранения банвордов
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS banwords (
                        id SERIAL PRIMARY KEY,
                        word TEXT UNIQUE NOT NULL,
                        added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Таблица для хранения пересланных сообщений
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS forwarded_messages (
                        id SERIAL PRIMARY KEY,
                        source_channel_id TEXT NOT NULL,
                        message_id BIGINT NOT NULL,
                        forwarded_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(source_channel_id, message_id)
                    )
                ''')
                
                # Создаем индексы для быстрого поиска
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_channel_id ON channels(channel_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_forwarded_lookup ON forwarded_messages(source_channel_id, message_id)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_banwords_word ON banwords(word)')
                
                conn.commit()
                logger.info("✅ Database tables initialized successfully")
                
        except Exception as e:
            logger.error(f"❌ Failed to initialize database: {e}")
            raise
    
    # === Управление каналами ===
    
    def add_channel(self, channel_id: str, channel_name: str = None) -> bool:
        """Добавляет канал в базу данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO channels (channel_id, channel_name) VALUES (%s, %s)',
                    (channel_id, channel_name)
                )
                conn.commit()
                self._cache['channels'] = None  # Сбрасываем кэш
                return True
        except psycopg2.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"Error adding channel: {e}")
            return False
    
    def remove_channel(self, channel_id: str) -> bool:
        """Удаляет канал из базы данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM channels WHERE channel_id = %s', (channel_id,))
                deleted = cursor.rowcount > 0
                conn.commit()
                self._cache['channels'] = None  # Сбрасываем кэш
                return deleted
        except Exception as e:
            logger.error(f"Error removing channel: {e}")
            return False
    
    def get_all_channels(self) -> List[Tuple[str, str]]:
        """Возвращает список всех каналов (с кэшированием)"""
        if self._cache['channels'] is not None:
            return self._cache['channels']
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT channel_id, channel_name FROM channels ORDER BY added_date DESC')
                channels = cursor.fetchall()
                
                self._cache['channels'] = channels
                return channels
        except Exception as e:
            logger.error(f"Error getting channels: {e}")
            return []
    
    def channel_exists(self, channel_id: str) -> bool:
        """Проверяет существование канала в базе"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT 1 FROM channels WHERE channel_id = %s', (channel_id,))
                exists = cursor.fetchone() is not None
                return exists
        except Exception as e:
            logger.error(f"Error checking channel existence: {e}")
            return False
    
    # === Управление банвордами ===
    
    def add_banword(self, word: str) -> bool:
        """Добавляет банворд в базу данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('INSERT INTO banwords (word) VALUES (%s)', (word.lower(),))
                conn.commit()
                self._cache['banwords'] = None  # Сбрасываем кэш
                return True
        except psycopg2.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"Error adding banword: {e}")
            return False
    
    def remove_banword(self, word: str) -> bool:
        """Удаляет банворд из базы данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('DELETE FROM banwords WHERE word = %s', (word.lower(),))
                deleted = cursor.rowcount > 0
                conn.commit()
                self._cache['banwords'] = None  # Сбрасываем кэш
                return deleted
        except Exception as e:
            logger.error(f"Error removing banword: {e}")
            return False
    
    def get_all_banwords(self) -> List[str]:
        """Возвращает список всех банвордов (с кэшированием)"""
        if self._cache['banwords'] is not None:
            return self._cache['banwords']
        
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT word FROM banwords ORDER BY added_date DESC')
                banwords = [row[0] for row in cursor.fetchall()]
                
                self._cache['banwords'] = banwords
                return banwords
        except Exception as e:
            logger.error(f"Error getting banwords: {e}")
            return []
    
    def contains_banword(self, text: str) -> bool:
        """Проверяет содержит ли текст банворды (по словам, без ложных срабатываний)."""
        return self.find_matched_banword(text) is not None

    def find_matched_banword(self, text: str) -> Optional[str]:
        """Возвращает банворд, который совпал, либо None."""
        if not text:
            return None

        banwords = self.get_all_banwords()
        if not banwords:
            return None

        escaped_words = [re.escape(word) for word in banwords if word]
        if not escaped_words:
            return None

        pattern = r"(?i)(?<!\w)({})(?!\w)".format("|".join(escaped_words))
        m = re.search(pattern, text, flags=re.UNICODE)
        return m.group(0) if m else None
    
    # === Управление пересланными сообщениями ===
    
    def add_forwarded_message(self, source_channel_id: str, message_id: int) -> bool:
        """Добавляет запись о пересланном сообщении"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO forwarded_messages (source_channel_id, message_id) VALUES (%s, %s)',
                    (source_channel_id, message_id)
                )
                conn.commit()
                return True
        except psycopg2.IntegrityError:
            return False
        except Exception as e:
            logger.error(f"Error adding forwarded message: {e}")
            return False
    
    def is_message_forwarded(self, source_channel_id: str, message_id: int) -> bool:
        """Проверяет было ли сообщение уже переслано"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    'SELECT 1 FROM forwarded_messages WHERE source_channel_id = %s AND message_id = %s',
                    (source_channel_id, message_id)
                )
                exists = cursor.fetchone() is not None
                return exists
        except Exception as e:
            logger.error(f"Error checking forwarded message: {e}")
            return False
    
    def clear_cache(self):
        """Очищает кэш"""
        self._cache['channels'] = None
        self._cache['banwords'] = None
    
    def get_stats(self) -> dict:
        """Возвращает статистику базы данных"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Количество каналов
                cursor.execute('SELECT COUNT(*) FROM channels')
                channels_count = cursor.fetchone()[0]
                
                # Количество банвордов
                cursor.execute('SELECT COUNT(*) FROM banwords')
                banwords_count = cursor.fetchone()[0]
                
                # Количество пересланных сообщений
                cursor.execute('SELECT COUNT(*) FROM forwarded_messages')
                forwarded_count = cursor.fetchone()[0]
                
                return {
                    'channels': channels_count,
                    'banwords': banwords_count,
                    'forwarded_messages': forwarded_count
                }
        except Exception as e:
            logger.error(f"Error getting stats: {e}")
            return {'channels': 0, 'banwords': 0, 'forwarded_messages': 0}

