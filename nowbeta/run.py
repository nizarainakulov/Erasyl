#!/usr/bin/env python3
"""
Точка входа для Telegram бота тайм-менеджмента Aishas

Для запуска бота:
1. Скопируйте .env.example в .env и заполните переменные
2. Установите зависимости: pip install -r requirements.txt
3. Запустите: python run.py
"""

from bot.main import run

if __name__ == "__main__":
    run()
