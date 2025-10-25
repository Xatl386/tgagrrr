#!/usr/bin/env python3
"""
Монитор для Control Bot - автоматически перезапускает при зависании
"""

import time
import subprocess
import logging
import requests
import json
from datetime import datetime, timedelta
from config import BOT_TOKEN, ADMIN_USER_ID

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class ControlBotMonitor:
    def __init__(self):
        self.bot_token = BOT_TOKEN
        self.admin_id = ADMIN_USER_ID
        self.last_activity = datetime.now()
        self.check_interval = 300  # Проверяем каждые 5 минут
        self.max_idle_time = 600   # Максимум 10 минут без активности
        
    def get_bot_info(self):
        """Получает информацию о боте через API"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/getMe"
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
            return None
        except Exception as e:
            logger.error(f"Ошибка получения информации о боте: {e}")
            return None
    
    def send_admin_message(self, message):
        """Отправляет сообщение администратору"""
        try:
            url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
            data = {
                'chat_id': self.admin_id,
                'text': f"🤖 **Control Bot Monitor**\n\n{message}",
                'parse_mode': 'Markdown'
            }
            response = requests.post(url, json=data, timeout=10)
            return response.status_code == 200
        except Exception as e:
            logger.error(f"Ошибка отправки сообщения: {e}")
            return False
    
    def check_bot_activity(self):
        """Проверяет активность бота через systemd"""
        try:
            # Проверяем статус systemd сервиса
            result = subprocess.run([
                'systemctl', 'is-active', 'tgagr'
            ], capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0 and result.stdout.strip() == 'active':
                # Сервис активен - проверяем API
                url = f"https://api.telegram.org/bot{self.bot_token}/getMe"
                response = requests.get(url, timeout=5)
                
                if response.status_code == 200:
                    self.last_activity = datetime.now()
                    return True
                else:
                    logger.warning(f"API вернул код {response.status_code}")
                    return False
            else:
                logger.warning(f"tgagr сервис неактивен: {result.stdout.strip()}")
                return False
                
        except Exception as e:
            logger.error(f"Ошибка проверки активности: {e}")
            return False
    
    def restart_control_bot(self):
        """Перезапускает Control Bot через systemd"""
        try:
            logger.info("🔄 Перезапускаю tgagr сервис...")
            
            # Перезапускаем через systemd
            result = subprocess.run([
                'systemctl', 'restart', 'tgagr'
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                logger.info("✅ tgagr сервис перезапущен")
                return True
            else:
                logger.error(f"Ошибка перезапуска systemd: {result.stderr}")
                return False
            
        except Exception as e:
            logger.error(f"Ошибка перезапуска: {e}")
            return False
    
    def run(self):
        """Основной цикл мониторинга"""
        logger.info("🚀 Запуск монитора Control Bot")
        # Убрано уведомление о запуске монитора
        
        while True:
            try:
                # Проверяем активность
                is_active = self.check_bot_activity()
                
                if not is_active:
                    logger.warning("⚠️ Control Bot не отвечает")
                    # Убрано уведомление о неактивности
                    self.restart_control_bot()
                    time.sleep(30)  # Ждём после перезапуска
                    continue
                
                # Проверяем время последней активности
                time_since_activity = datetime.now() - self.last_activity
                if time_since_activity > timedelta(seconds=self.max_idle_time):
                    logger.warning(f"⚠️ Control Bot неактивен {time_since_activity}")
                    # Убрано уведомление о неактивности
                    self.restart_control_bot()
                    time.sleep(30)
                    continue
                
                # Всё хорошо
                logger.info("✅ Control Bot работает нормально")
                
                # Ждём до следующей проверки
                time.sleep(self.check_interval)
                
            except KeyboardInterrupt:
                logger.info("⏹️ Монитор остановлен пользователем")
                break
            except Exception as e:
                logger.error(f"❌ Ошибка в мониторе: {e}")
                time.sleep(60)  # Ждём минуту при ошибке

if __name__ == '__main__':
    monitor = ControlBotMonitor()
    monitor.run()

