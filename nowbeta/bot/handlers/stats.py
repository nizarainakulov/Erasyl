import json
from pathlib import Path
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from ..database.crud import get_user, get_user_stats
from ..keyboards.inline import get_back_keyboard
from ..config import async_sessionmaker


router = Router()


# ==================== Localization Helper ====================

def load_locales() -> dict:
    """Загрузка локализаций"""
    locales = {}
    locales_path = Path(__file__).parent.parent / "locales"
    for lang_file in locales_path.glob("*.json"):
        with open(lang_file, "r", encoding="utf-8") as f:
            locales[lang_file.stem] = json.load(f)
    return locales


LOCALES = load_locales()


def t(key: str, lang: str = "ru", **kwargs) -> str:
    """Получить перевод по ключу"""
    keys = key.split(".")
    text = LOCALES.get(lang, LOCALES["ru"])
    for k in keys:
        text = text.get(k, {})
    if isinstance(text, str):
        return text.format(**kwargs) if kwargs else text
    return key


# ==================== Statistics ====================

@router.callback_query(F.data == "stats")
@router.message(F.text == "/stats")
async def show_stats(event: Message | CallbackQuery):
    """Показать статистику"""
    user_id = event.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        stats = await get_user_stats(session, user_id)
        
        # Формируем текст статистики
        text = f"📊 {t('stats.title', lang)}\n\n"
        
        # Сегодня
        text += f"📅 {t('stats.today', lang)}\n"
        text += f"   {t('stats.today_progress', lang, completed=stats['today_completed'], total=stats['today_total'])}\n\n"
        
        # Неделя
        text += f"📆 {t('stats.week', lang, count=stats['week_completed'])}\n"
        
        # Месяц
        text += f"🗓️ {t('stats.month', lang, count=stats['month_completed'])}\n\n"
        
        # Общая статистика
        text += f"📊 {t('stats.total', lang, total=stats['total_tasks'])}\n"
        text += f"✅ {t('stats.completed', lang, count=stats['completed_tasks'])}\n"
        text += f"📈 {t('stats.completion_rate', lang, rate=stats['completion_rate'])}"
        
        if isinstance(event, CallbackQuery):
            await event.message.edit_text(
                text,
                reply_markup=get_back_keyboard(lang=lang)
            )
            await event.answer()
        else:
            await event.answer(text)
