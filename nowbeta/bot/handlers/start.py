import json
from pathlib import Path
from typing import Optional
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.crud import get_user, create_user, update_user
from ..keyboards.inline import (
    get_language_keyboard,
    get_gender_keyboard,
    get_main_menu_keyboard,
)
from ..config import async_sessionmaker


router = Router()


# ==================== FSM States ====================

class RegistrationStates(StatesGroup):
    choosing_language = State()
    entering_name = State()
    entering_gender = State()
    entering_age = State()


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


# ==================== Start Command ====================

@router.message(F.text == "/start")
async def cmd_start(message: Message, state: FSMContext):
    """Обработка команды /start"""
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        
        if user:
            # Пользователь уже зарегистрирован
            lang = user.language
            await message.answer(
                t("start.already_registered", lang, name=user.name),
                reply_markup=get_main_menu_keyboard(lang)
            )
        else:
            # Новый пользователь - начинаем регистрацию
            await state.set_state(RegistrationStates.choosing_language)
            await message.answer(
                "🌐 Choose language / Выберите язык:",
                reply_markup=get_language_keyboard()
            )


# ==================== Language Selection ====================

@router.callback_query(F.data.startswith("lang_"), RegistrationStates.choosing_language)
async def process_language_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора языка"""
    lang = callback.data.split("_")[1]
    await state.update_data(language=lang)
    
    await callback.message.edit_text(t("start.enter_name", lang))
    await state.set_state(RegistrationStates.entering_name)
    await callback.answer()


# ==================== Name Input ====================

@router.message(RegistrationStates.entering_name)
async def process_name_input(message: Message, state: FSMContext):
    """Обработка ввода имени"""
    name = message.text.strip()
    if len(name) < 2 or len(name) > 100:
        data = await state.get_data()
        lang = data.get("language", "ru")
        await message.answer(t("errors.invalid_name", lang))
        return
    
    await state.update_data(name=name)
    data = await state.get_data()
    lang = data.get("language", "ru")
    
    await message.answer(
        t("start.enter_gender", lang),
        reply_markup=get_gender_keyboard(lang)
    )
    await state.set_state(RegistrationStates.entering_gender)


# ==================== Gender Selection ====================

@router.callback_query(F.data.startswith("gender_"), RegistrationStates.entering_gender)
async def process_gender_selection(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора пола"""
    data = await state.get_data()
    lang = data.get("language", "ru")
    
    gender_data = callback.data.split("_")[1]
    if gender_data != "skip":
        gender = "male" if gender_data == "male" else "female"
        await state.update_data(gender=gender)
    
    await callback.message.edit_text(t("start.enter_age", lang))
    await state.set_state(RegistrationStates.entering_age)
    await callback.answer()


# ==================== Age Input ====================

@router.message(RegistrationStates.entering_age)
async def process_age_input(message: Message, state: FSMContext):
    """Обработка ввода возраста"""
    data = await state.get_data()
    lang = data.get("language", "ru")
    
    try:
        age = int(message.text.strip())
        if age < 1 or age > 120:
            raise ValueError()
        await state.update_data(age=age)
    except ValueError:
        await message.answer(t("errors.invalid_age", lang))
        return
    
    # Создаем пользователя
    user_data = await state.get_data()
    
    async with async_sessionmaker() as session:
        user = await create_user(
            session,
            user_id=message.from_user.id,
            name=user_data.get("name", message.from_user.first_name or "User"),
            language=user_data.get("language", "ru"),
            gender=user_data.get("gender"),
            age=user_data.get("age")
        )
    
    await state.clear()
    
    await message.answer(
        t("start.registration_complete", lang),
        reply_markup=get_main_menu_keyboard(lang)
    )


# ==================== Main Menu Handlers ====================

@router.callback_query(F.data == "back_to_menu")
async def back_to_menu(callback: CallbackQuery):
    """Возврат в главное меню"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if user:
            lang = user.language
            await callback.message.edit_text(
                t("menu.title", lang),
                reply_markup=get_main_menu_keyboard(lang)
            )
    await callback.answer()


@router.callback_query(F.data == "help")
async def show_help(callback: CallbackQuery):
    """Показать помощь"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        lang = user.language if user else "ru"
        
        from ..keyboards.inline import get_back_keyboard
        await callback.message.edit_text(
            t("help.content", lang),
            parse_mode="HTML",
            reply_markup=get_back_keyboard(lang=lang)
        )
    await callback.answer()