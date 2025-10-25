import sqlite3
import re
from typing import List, Optional, Tuple
from config import DATABASE_NAME


class Database:
    def __init__(self, db_name: str = DATABASE_NAME):
        self.db_name = db_name
        self._cache = {
            'channels': None,
            'banwords': None
        }
        self.init_database()
    
    def get_connection(self):
        """Создает соединение с базой данных"""
        conn = sqlite3.connect(self.db_name)
        return conn
    
    def init_database(self):
        """Инициализирует таблицы базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Таблица для хранения каналов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id TEXT UNIQUE NOT NULL,
                channel_name TEXT,
                added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица для хранения банвордов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS banwords (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT UNIQUE NOT NULL,
                added_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица для хранения пересланных сообщений (для избежания дублирования)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS forwarded_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_channel_id TEXT NOT NULL,
                message_id INTEGER NOT NULL,
                forwarded_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(source_channel_id, message_id)
            )
        ''')
        
        # Создаем индексы для быстрого поиска
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_channel_id ON channels(channel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_forwarded_lookup ON forwarded_messages(source_channel_id, message_id)')
        
        conn.commit()
        conn.close()
    
    # === Управление каналами ===
    
    def add_channel(self, channel_id: str, channel_name: str = None) -> bool:
        """Добавляет канал в базу данных"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO channels (channel_id, channel_name) VALUES (?, ?)',
                (channel_id, channel_name)
            )
            conn.commit()
            conn.close()
            self._cache['channels'] = None  # Сбрасываем кэш
            return True
        except sqlite3.IntegrityError:
            return False
    
    def remove_channel(self, channel_id: str) -> bool:
        """Удаляет канал из базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM channels WHERE channel_id = ?', (channel_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        self._cache['channels'] = None  # Сбрасываем кэш
        return deleted
    
    def get_all_channels(self) -> List[Tuple[str, str]]:
        """Возвращает список всех каналов (с кэшированием)"""
        if self._cache['channels'] is not None:
            return self._cache['channels']
        
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT channel_id, channel_name FROM channels')
        channels = cursor.fetchall()
        conn.close()
        
        self._cache['channels'] = channels
        return channels
    
    def channel_exists(self, channel_id: str) -> bool:
        """Проверяет существование канала в базе"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1 FROM channels WHERE channel_id = ?', (channel_id,))
        exists = cursor.fetchone() is not None
        conn.close()
        return exists
    
    # === Управление банвордами ===
    
    def add_banword(self, word: str) -> bool:
        """Добавляет банворд в базу данных"""
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('INSERT INTO banwords (word) VALUES (?)', (word.lower(),))
            conn.commit()
            conn.close()
            self._cache['banwords'] = None  # Сбрасываем кэш
            return True
        except sqlite3.IntegrityError:
            return False
    
    def remove_banword(self, word: str) -> bool:
        """Удаляет банворд из базы данных"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM banwords WHERE word = ?', (word.lower(),))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        self._cache['banwords'] = None  # Сбрасываем кэш
        return deleted
    
    def get_all_banwords(self) -> List[str]:
        """Возвращает список всех банвордов (с кэшированием)"""
        if self._cache['banwords'] is not None:
            return self._cache['banwords']
        
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT word FROM banwords')
        banwords = [row[0] for row in cursor.fetchall()]
        conn.close()
        
        self._cache['banwords'] = banwords
        return banwords
    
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
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO forwarded_messages (source_channel_id, message_id) VALUES (?, ?)',
                (source_channel_id, message_id)
            )
            conn.commit()
            conn.close()
            return True
        except sqlite3.IntegrityError:
            return False
    
    def is_message_forwarded(self, source_channel_id: str, message_id: int) -> bool:
        """Проверяет было ли сообщение уже переслано"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT 1 FROM forwarded_messages WHERE source_channel_id = ? AND message_id = ?',
            (source_channel_id, message_id)
        )
        exists = cursor.fetchone() is not None
        conn.close()
        return exists

