import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

from .config import settings, async_sessionmaker, init_db
from .handlers import start, tasks, events, settings as settings_handler, stats
from .services.scheduler import ReminderScheduler


# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def main():
    """Главная функция запуска бота"""
    
    # Инициализация базы данных
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully")
    
    # Создание бота и диспетчера
    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Регистрация роутеров
    dp.include_router(start.router)
    dp.include_router(tasks.router)
    dp.include_router(events.router)
    dp.include_router(settings_handler.router)
    dp.include_router(stats.router)
    
    # Инициализация планировщика напоминаний
    scheduler = ReminderScheduler(bot)
    scheduler_task = asyncio.create_task(scheduler.start())
    
    logger.info("Starting bot...")
    
    try:
        # Запуск бота
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"Bot error: {e}")
    finally:
        scheduler.stop()
        await bot.session.close()


def run():
    """Точка входа"""
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")


if __name__ == "__main__":
    run()