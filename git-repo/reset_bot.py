#!/usr/bin/env python3
"""
Скрипт для сброса состояния бота и очистки очереди обновлений
"""

import requests
import sys
from config import BOT_TOKEN

def clear_updates():
    """Очищает все старые обновления из очереди Telegram"""
    print("🔄 Очистка очереди обновлений бота...")
    
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
        
        # Получаем все обновления
        response = requests.get(url, timeout=10)
        data = response.json()
        
        if not data.get('ok'):
            print(f"❌ Ошибка API Telegram: {data.get('description', 'Unknown error')}")
            return False
        
        updates = data.get('result', [])
        
        if not updates:
            print("✅ Очередь обновлений пуста")
            return True
        
        # Получаем ID последнего обновления
        last_update_id = updates[-1]['update_id']
        
        print(f"ℹ️  Найдено обновлений: {len(updates)}")
        print(f"ℹ️  Последний update_id: {last_update_id}")
        
        # Подтверждаем все обновления, указав offset = last_update_id + 1
        clear_url = f"{url}?offset={last_update_id + 1}"
        response = requests.get(clear_url, timeout=10)
        
        if response.json().get('ok'):
            print(f"✅ Очищено {len(updates)} обновлений")
            print("✅ Бот готов к работе с новыми сообщениями")
            return True
        else:
            print("❌ Ошибка при очистке обновлений")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ Таймаут при подключении к Telegram API")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ Ошибка сети: {e}")
        return False
    except Exception as e:
        print(f"❌ Неожиданная ошибка: {e}")
        return False

def main():
    print("=" * 60)
    print("🔄 Сброс состояния Control Bot")
    print("=" * 60)
    print()
    
    if clear_updates():
        print()
        print("=" * 60)
        print("✅ Готово!")
        print("=" * 60)
        print()
        print("Теперь перезапустите бота:")
        print("  ./manage.sh restart")
        print()
        print("После перезапуска отправьте /start боту")
        return 0
    else:
        print()
        print("❌ Не удалось очистить обновления")
        return 1

if __name__ == '__main__':
    sys.exit(main())

