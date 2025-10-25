"""
Скрипт для одновременного запуска агрегатора и управляющего бота
"""

import subprocess
import sys
import time
import signal
import os

# Процессы
processes = []

def signal_handler(sig, frame):
    """Обработчик сигнала для корректного завершения"""
    print("\n" + "=" * 60)
    print("⏹  Stopping all processes...")
    print("=" * 60)
    
    for process in processes:
        if process.poll() is None:  # Если процесс еще работает
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
    
    print("✅ All processes stopped")
    sys.exit(0)

# Регистрируем обработчик сигналов
signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

def main():
    print("=" * 60)
    print("🚀 Starting Telegram Aggregator (Hybrid Mode)")
    print("=" * 60)
    print()
    print("This will start two processes:")
    print("  1. Aggregator (User Account) - reads and forwards messages")
    print("  2. Control Bot - management interface")
    print()
    print("Press Ctrl+C to stop both processes")
    print("=" * 60)
    print()
    
    # Проверка зависимостей
    try:
        import telethon
        import telegram
        from dotenv import load_dotenv
        print("✅ All dependencies are installed")
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        print("   Run: pip install -r requirements.txt")
        return 1
    
    # Проверка .env файла
    if not os.path.exists('.env'):
        print("❌ .env file not found!")
        print("   Create .env file with required configuration")
        return 1
    
    print("✅ Configuration file found")
    print()
    
    # Проверка session файла
    if not os.path.exists('user_session.session'):
        print("⚠️  Session file not found!")
        print("   Run: python login.py")
        print()
        response = input("Continue anyway? (y/n): ")
        if response.lower() != 'y':
            return 1
    
    print("=" * 60)
    print("Starting processes...")
    print("=" * 60)
    print()
    
    # Запуск агрегатора (User Account)
    print("🔹 Starting Aggregator (User Account)...")
    aggregator = subprocess.Popen(
        [sys.executable, "bot.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    processes.append(aggregator)
    time.sleep(2)
    
    if aggregator.poll() is not None:
        print("❌ Aggregator failed to start!")
        print("\n" + "=" * 60)
        print("Error output:")
        print("=" * 60)
        if aggregator.stdout:
            output = aggregator.stdout.read()
            print(output)
        print("=" * 60)
        return 1
    
    print("✅ Aggregator started (PID: {})".format(aggregator.pid))
    print()
    
    # Запуск управляющего бота
    print("🔹 Starting Control Bot...")
    control_bot = subprocess.Popen(
        [sys.executable, "control_bot.py"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1
    )
    processes.append(control_bot)
    time.sleep(2)
    
    if control_bot.poll() is not None:
        print("❌ Control Bot failed to start!")
        print("\n" + "=" * 60)
        print("Error output:")
        print("=" * 60)
        if control_bot.stdout:
            output = control_bot.stdout.read()
            print(output)
        print("=" * 60)
        aggregator.terminate()
        return 1
    
    print("✅ Control Bot started (PID: {})".format(control_bot.pid))
    print()
    
    print("=" * 60)
    print("✅ All processes started successfully!")
    print("=" * 60)
    print()
    print("📱 Send /start to your control bot to manage the aggregator")
    print()
    print("Logs:")
    print("-" * 60)
    
    # Мониторинг процессов и вывод логов
    try:
        while True:
            # Проверяем статус процессов
            if aggregator.poll() is not None:
                print()
                print("❌ Aggregator stopped unexpectedly!")
                break
            
            if control_bot.poll() is not None:
                print()
                print("❌ Control Bot stopped unexpectedly!")
                break
            
            # Читаем и выводим логи
            if aggregator.stdout:
                line = aggregator.stdout.readline()
                if line:
                    print(f"[AGGREGATOR] {line.rstrip()}")
            
            if control_bot.stdout:
                line = control_bot.stdout.readline()
                if line:
                    print(f"[CONTROL BOT] {line.rstrip()}")
            
            time.sleep(0.1)
    
    except KeyboardInterrupt:
        signal_handler(signal.SIGINT, None)
    
    return 0

if __name__ == '__main__':
    sys.exit(main())

