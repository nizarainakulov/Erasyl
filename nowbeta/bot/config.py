import os
from dataclasses import dataclass
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

load_dotenv()


@dataclass
class Settings:
    """Настройки приложения"""
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/database.db")
    DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "Asia/Qyzylorda")
    SUPPORTED_LANGUAGES: list = None
    DEFAULT_LANGUAGE: str = "ru"
    
    def __post_init__(self):
        if self.SUPPORTED_LANGUAGES is None:
            self.SUPPORTED_LANGUAGES = ["ru", "en"]


settings = Settings()


# Database setup
class Base(DeclarativeBase):
    """Базовый класс для моделей"""
    pass


# Создаем engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,
    future=True
)

# Создаем фабрику сессий
async_sessionmaker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def init_db():
    """Инициализация базы данных"""
    # Создаем директорию для базы данных если нужно
    if "sqlite" in settings.DATABASE_URL:
        db_path = settings.DATABASE_URL.split("///")[-1]
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# Bot settings
BOT_TOKEN = settings.BOT_TOKEN
DATABASE_URL = settings.DATABASE_URL
DEFAULT_TIMEZONE = settings.DEFAULT_TIMEZONE

# Languages
SUPPORTED_LANGUAGES = ["ru", "en"]
DEFAULT_LANGUAGE = "ru"

# Priorities
PRIORITIES = {
    "high": {"ru": "🔴 Высокий", "en": "🔴 High"},
    "medium": {"ru": "🟡 Средний", "en": "🟡 Medium"},
    "low": {"ru": "🟢 Низкий", "en": "🟢 Low"},
}

# Default categories
DEFAULT_CATEGORIES = [
    {"name": {"ru": "💼 Работа", "en": "💼 Work"}, "key": "work"},
    {"name": {"ru": "📚 Учёба", "en": "📚 Study"}, "key": "study"},
    {"name": {"ru": "🏠 Личное", "en": "🏠 Personal"}, "key": "personal"},
    {"name": {"ru": "💪 Здоровье", "en": "💪 Health"}, "key": "health"},
    {"name": {"ru": "🛒 Покупки", "en": "🛒 Shopping"}, "key": "shopping"},
    {"name": {"ru": "📅 Встречи", "en": "📅 Meetings"}, "key": "meetings"},
]