import json
from pathlib import Path
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.crud import get_user, update_user
from ..keyboards.inline import (
    get_language_keyboard, get_settings_keyboard,
    get_back_keyboard, get_main_menu_keyboard
)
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


# ==================== FSM States ====================

class SettingsStates(StatesGroup):
    changing_name = State()


# ==================== Settings Menu ====================

@router.callback_query(F.data == "settings")
async def show_settings(callback: CallbackQuery):
    """Показать настройки"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        await callback.message.edit_text(
            t("settings.title", lang),
            reply_markup=get_settings_keyboard(lang)
        )
    await callback.answer()


# ==================== Change Language ====================

@router.callback_query(F.data == "settings_language")
async def change_language(callback: CallbackQuery):
    """Смена языка"""
    await callback.message.edit_text(
        "🌐 Choose language / Выберите язык:",
        reply_markup=get_language_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data.startswith("lang_"))
async def set_language(callback: CallbackQuery):
    """Установка языка"""
    user_id = callback.from_user.id
    lang = callback.data.split("_")[1]
    
    async with async_sessionmaker() as session:
        user = await update_user(session, user_id, language=lang)
        
        if user:
            if lang == "ru":
                text = "✅ Язык установлен: Русский"
            else:
                text = "✅ Language set: English"
            
            await callback.message.edit_text(
                text,
                reply_markup=get_main_menu_keyboard(lang)
            )
    await callback.answer()


# ==================== Change Name ====================

@router.callback_query(F.data == "settings_name")
async def change_name(callback: CallbackQuery, state: FSMContext):
    """Смена имени"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if user:
            lang = user.language
            await state.set_state(SettingsStates.changing_name)
            await state.update_data(lang=lang)
            await callback.message.edit_text(
                t("start.enter_name", lang),
                reply_markup=get_back_keyboard("settings", lang)
            )
    await callback.answer()


@router.message(SettingsStates.changing_name)
async def process_new_name(message: Message, state: FSMContext):
    """Обработка нового имени"""
    name = message.text.strip()
    if len(name) < 2 or len(name) > 100:
        data = await state.get_data()
        await message.answer(t("errors.invalid_name", data.get("lang", "ru")))
        return
    
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await update_user(session, user_id, name=name)
        
        if user:
            lang = user.language
            await state.clear()
            await message.answer(
                f"✅ {t('common.save', lang)}",
                reply_markup=get_main_menu_keyboard(lang)
            )


# ==================== Profile ====================

@router.callback_query(F.data == "settings_profile")
async def show_profile(callback: CallbackQuery):
    """Показать профиль"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        
        gender_text = {
            "male": t("common.male", lang),
            "female": t("common.female", lang)
        }.get(user.gender, t("common.no_data", lang))
        
        age_text = str(user.age) if user.age else t("common.no_data", lang)
        language_text = "🇷🇺 Русский" if user.language == "ru" else "🇬🇧 English"
        
        text = t("settings.profile_info", lang,
            id=user.id,
            name=user.name,
            gender=gender_text,
            age=age_text,
            language=language_text
        )
        
        await callback.message.edit_text(
            text,
            reply_markup=get_back_keyboard("settings", lang)
        )
    await callback.answer()
