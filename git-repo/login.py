"""
Скрипт для первичной авторизации в Telegram через User API.
Запустите этот скрипт один раз для создания сессии.
"""

import asyncio
import sys
from telethon import TelegramClient
from telethon.errors import SessionPasswordNeededError, PhoneNumberInvalidError, ApiIdInvalidError
from config import API_ID, API_HASH, PHONE_NUMBER, SESSION_NAME

async def main():
    print("=" * 60)
    print("🔐 Авторизация в Telegram через User API")
    print("=" * 60)
    print()
    
    # Проверка конфигурации
    print("🔍 Проверка конфигурации...")
    print(f"   API_ID: {API_ID}")
    print(f"   API_HASH: {'*' * len(API_HASH) if API_HASH else 'НЕ УКАЗАН'}")
    print(f"   PHONE_NUMBER: {PHONE_NUMBER}")
    print()
    
    if not API_ID or API_ID == 0:
        print("❌ Ошибка: API_ID не указан или равен 0")
        print("   Получите API_ID на https://my.telegram.org/apps")
        return
    
    if not API_HASH or API_HASH == 'your_api_hash_here':
        print("❌ Ошибка: API_HASH не указан или содержит значение по умолчанию")
        print("   Получите API_HASH на https://my.telegram.org/apps")
        return
    
    if not PHONE_NUMBER or PHONE_NUMBER == '+1234567890':
        print("❌ Ошибка: PHONE_NUMBER не указан или содержит значение по умолчанию")
        print("   Укажите ваш номер телефона в формате: +1234567890")
        return
    
    if not PHONE_NUMBER.startswith('+'):
        print("⚠️  Предупреждение: номер телефона должен начинаться с '+'")
        print(f"   Текущий формат: {PHONE_NUMBER}")
        print(f"   Правильный формат: +{PHONE_NUMBER}")
        print()
        response = input("Продолжить? (y/n): ")
        if response.lower() != 'y':
            return
    
    print("✅ Конфигурация выглядит правильно")
    print()
    
    # Создаем клиента
    print("🔗 Подключение к Telegram...")
    try:
        client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
        await client.connect()
        print("✅ Подключено к серверам Telegram")
        print()
    except ApiIdInvalidError:
        print("❌ Ошибка: Неверный API_ID или API_HASH")
        print("   Проверьте правильность данных на https://my.telegram.org/apps")
        return
    except Exception as e:
        print(f"❌ Ошибка подключения: {e}")
        return
    
    if not await client.is_user_authorized():
        print(f"📱 Отправка кода авторизации на номер: {PHONE_NUMBER}")
        print()
        
        try:
            # Отправляем запрос на код
            sent_code = await client.send_code_request(PHONE_NUMBER)
            print("✅ Запрос отправлен!")
            print()
            print("📬 Проверьте Telegram на этом или другом устройстве")
            print("   Код должен прийти в виде сообщения от Telegram")
            print()
            
            # Показываем тип кода
            if hasattr(sent_code, 'type'):
                code_type = type(sent_code.type).__name__
                if 'App' in code_type:
                    print("   💬 Код будет отправлен в приложение Telegram")
                elif 'Sms' in code_type:
                    print("   📱 Код будет отправлен по SMS")
                elif 'Call' in code_type:
                    print("   📞 Вам позвонят и продиктуют код")
                elif 'FlashCall' in code_type:
                    print("   📞 Код - это последние цифры входящего звонка")
                print()
            
            # Запрашиваем код
            code = input("Введите код из Telegram (или 'exit' для выхода): ")
            
            if code.lower() == 'exit':
                print("❌ Авторизация отменена")
                await client.disconnect()
                return
            
            # Убираем пробелы и дефисы из кода
            code = code.replace(' ', '').replace('-', '')
            
            print()
            print("🔐 Авторизация...")
            
            try:
                await client.sign_in(PHONE_NUMBER, code)
                
            except SessionPasswordNeededError:
                # Если включена двухфакторная аутентификация
                print()
                print("🔒 У вас включена двухфакторная аутентификация")
                password = input("Введите пароль облачного хранилища: ")
                await client.sign_in(password=password)
            
            except Exception as e:
                print(f"❌ Ошибка при вводе кода: {e}")
                print()
                print("Возможные причины:")
                print("  - Неверный код")
                print("  - Код истек (коды действительны ~5 минут)")
                print("  - Слишком много попыток")
                print()
                print("Попробуйте запустить скрипт заново")
                await client.disconnect()
                return
        
        except PhoneNumberInvalidError:
            print(f"❌ Ошибка: Неверный формат номера телефона")
            print(f"   Текущий номер: {PHONE_NUMBER}")
            print()
            print("Правильный формат:")
            print("  +1234567890 (с кодом страны)")
            print("  +79991234567 (Россия)")
            print("  +380991234567 (Украина)")
            await client.disconnect()
            return
        
        except Exception as e:
            print(f"❌ Ошибка авторизации: {e}")
            print()
            print("Для диагностики проблемы:")
            print("  1. Проверьте правильность API_ID и API_HASH")
            print("  2. Проверьте формат номера телефона (должен начинаться с +)")
            print("  3. Убедитесь, что номер зарегистрирован в Telegram")
            print("  4. Попробуйте через несколько минут")
            await client.disconnect()
            return
    
    # Проверяем успешность авторизации
    if await client.is_user_authorized():
        me = await client.get_me()
        print()
        print("=" * 60)
        print("✅ Авторизация успешна!")
        print("=" * 60)
        print()
        print(f"👤 Имя: {me.first_name} {me.last_name or ''}")
        print(f"🆔 ID: {me.id}")
        print(f"📞 Телефон: {me.phone}")
        print(f"👤 Username: @{me.username}" if me.username else "👤 Username: не установлен")
        print()
        print("=" * 60)
        print(f"💾 Сессия сохранена в файл: {SESSION_NAME}.session")
        print("=" * 60)
        print()
        print("Теперь вы можете запустить бота командой:")
        print("  python bot.py")
        print()
    else:
        print("❌ Не удалось авторизоваться")
    
    await client.disconnect()


if __name__ == '__main__':
    asyncio.run(main())

