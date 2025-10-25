#!/usr/bin/env python3
"""
Скрипт для миграции данных из SQLite в PostgreSQL
Переносит: каналы, банворды и статистику
"""

import sqlite3
import sys
from database_postgres import Database as PostgresDB
from database import Database as SQLiteDB

def migrate_data():
    """Миграция всех данных из SQLite в PostgreSQL"""
    
    print("=" * 60)
    print("🔄 Миграция данных из SQLite в PostgreSQL")
    print("=" * 60)
    print()
    
    # Проверяем наличие SQLite файла
    try:
        sqlite_conn = sqlite3.connect('bot_database.db')
        sqlite_cursor = sqlite_conn.cursor()
        print("✅ SQLite база данных найдена")
    except Exception as e:
        print(f"❌ Ошибка подключения к SQLite: {e}")
        return False
    
    # Подключаемся к PostgreSQL
    try:
        postgres_db = PostgresDB()
        print("✅ PostgreSQL база данных подключена")
    except Exception as e:
        print(f"❌ Ошибка подключения к PostgreSQL: {e}")
        print("   Убедитесь, что PostgreSQL настроен и пароль в .env правильный")
        return False
    
    print()
    print("-" * 60)
    print("Начинаем миграцию...")
    print("-" * 60)
    print()
    
    # 1. Миграция каналов
    print("📂 Миграция каналов...")
    try:
        # Проверяем какие колонки есть в таблице channels
        sqlite_cursor.execute("PRAGMA table_info(channels)")
        columns = [col[1] for col in sqlite_cursor.fetchall()]
        has_is_active = 'is_active' in columns
        
        print(f"  ℹ️  Структура таблицы: {', '.join(columns)}")
        
        if has_is_active:
            sqlite_cursor.execute("SELECT channel_id, channel_name, is_active FROM channels")
        else:
            sqlite_cursor.execute("SELECT channel_id, channel_name FROM channels")
        
        channels = sqlite_cursor.fetchall()
        print(f"  ℹ️  Найдено каналов в SQLite: {len(channels)}")
        
        migrated_channels = 0
        skipped_channels = 0
        failed_channels = 0
        
        for row in channels:
            if has_is_active:
                channel_id, channel_name, is_active = row
            else:
                channel_id, channel_name = row
                is_active = True  # По умолчанию активен
            
            try:
                print(f"  🔍 Проверяем канал: {channel_name} (ID: {channel_id})")
                
                # Проверяем, есть ли уже такой канал
                if not postgres_db.channel_exists(str(channel_id)):
                    print(f"     ➡️  Добавляем в PostgreSQL...")
                    success = postgres_db.add_channel(str(channel_id), channel_name)
                    
                    if success:
                        # Если канал был неактивен, деактивируем его
                        if has_is_active and not is_active:
                            postgres_db.toggle_channel(str(channel_id))
                        
                        migrated_channels += 1
                        print(f"     ✅ Канал успешно добавлен: {channel_name}")
                    else:
                        failed_channels += 1
                        print(f"     ❌ Не удалось добавить канал: {channel_name}")
                else:
                    skipped_channels += 1
                    print(f"     ⚠️  Канал уже существует, пропускаем")
            except Exception as e:
                failed_channels += 1
                print(f"     ❌ Ошибка при миграции канала {channel_name}: {e}")
                import traceback
                traceback.print_exc()
        
        print(f"\n📊 Результаты миграции каналов:")
        print(f"   • Всего в SQLite: {len(channels)}")
        print(f"   • Успешно мигрировано: {migrated_channels}")
        print(f"   • Пропущено (уже существуют): {skipped_channels}")
        print(f"   • Ошибки: {failed_channels}")
    except Exception as e:
        print(f"❌ Ошибка при миграции каналов: {e}")
        import traceback
        traceback.print_exc()
    
    print()
    
    # 2. Миграция банвордов
    print("🚫 Миграция банвордов...")
    try:
        sqlite_cursor.execute("SELECT word FROM banwords")
        banwords = sqlite_cursor.fetchall()
        
        migrated_banwords = 0
        for (word,) in banwords:
            try:
                # Проверяем, есть ли уже такое слово
                existing_banwords = postgres_db.get_all_banwords()
                if word.lower() not in [bw.lower() for bw in existing_banwords]:
                    postgres_db.add_banword(word)
                    migrated_banwords += 1
                    print(f"  ✅ Банворд: {word}")
                else:
                    print(f"  ⚠️  Банворд '{word}' уже существует, пропускаем")
            except Exception as e:
                print(f"  ❌ Ошибка при миграции банворда '{word}': {e}")
        
        print(f"\n📊 Мигрировано банвордов: {migrated_banwords} из {len(banwords)}")
    except Exception as e:
        print(f"❌ Ошибка при миграции банвордов: {e}")
    
    print()
    
    # 3. Миграция статистики (если таблица существует)
    print("📈 Миграция статистики...")
    try:
        # Проверяем существование таблицы статистики
        sqlite_cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='statistics'
        """)
        
        if sqlite_cursor.fetchone():
            sqlite_cursor.execute("""
                SELECT channel_id, messages_received, messages_forwarded, 
                       messages_skipped, last_message_time 
                FROM statistics
            """)
            stats = sqlite_cursor.fetchall()
            
            migrated_stats = 0
            for channel_id, received, forwarded, skipped, last_time in stats:
                try:
                    # В PostgreSQL статистика обновляется автоматически при работе бота
                    # Здесь мы можем только вывести информацию
                    print(f"  ℹ️  Статистика канала {channel_id}: получено={received}, "
                          f"переслано={forwarded}, пропущено={skipped}")
                    migrated_stats += 1
                except Exception as e:
                    print(f"  ❌ Ошибка при обработке статистики канала {channel_id}: {e}")
            
            print(f"\n📊 Обработано статистики: {migrated_stats} записей")
            print("⚠️  Примечание: Статистика будет накапливаться заново в PostgreSQL")
        else:
            print("  ℹ️  Таблица статистики не найдена в SQLite, пропускаем")
    except Exception as e:
        print(f"⚠️  Предупреждение при миграции статистики: {e}")
    
    print()
    
    # Закрываем соединения
    sqlite_conn.close()
    
    print("=" * 60)
    print("🎉 Миграция завершена!")
    print("=" * 60)
    print()
    print("Следующие шаги:")
    print("1. Проверьте мигрированные данные через Control Bot (/channels, /banwords)")
    print("2. Убедитесь, что все каналы корректно перенесены")
    print("3. Можете удалить старый файл bot_database.db (сделайте резервную копию!)")
    print()
    
    return True

def backup_sqlite():
    """Создание резервной копии SQLite базы"""
    import shutil
    from datetime import datetime
    
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"bot_database_backup_{timestamp}.db"
        shutil.copy2('bot_database.db', backup_name)
        print(f"✅ Резервная копия создана: {backup_name}")
        return True
    except Exception as e:
        print(f"❌ Ошибка создания резервной копии: {e}")
        return False

def main():
    print()
    print("=" * 60)
    print("🔄 Миграция данных SQLite → PostgreSQL")
    print("=" * 60)
    print()
    
    # Создаем резервную копию
    print("📦 Создание резервной копии SQLite базы...")
    if not backup_sqlite():
        print()
        response = input("Продолжить без резервной копии? (yes/no): ")
        if response.lower() not in ['yes', 'y']:
            print("Миграция отменена")
            return 1
    
    print()
    
    # Запускаем миграцию
    if migrate_data():
        print("✅ Миграция успешно завершена!")
        return 0
    else:
        print("❌ Миграция завершена с ошибками")
        return 1

if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n⏹  Миграция прервана пользователем")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

