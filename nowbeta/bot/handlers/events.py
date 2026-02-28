import json
from pathlib import Path
from datetime import datetime, date
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.crud import (
    get_user, create_event, get_user_events,
    get_event_by_id, delete_event
)
from ..keyboards.inline import (
    get_events_list_keyboard, get_event_actions_keyboard,
    get_reminder_days_keyboard, get_recurring_keyboard,
    get_back_keyboard, get_skip_keyboard, get_confirm_keyboard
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

class EventStates(StatesGroup):
    entering_title = State()
    entering_date = State()
    entering_description = State()
    choosing_reminder = State()
    choosing_recurring = State()


# ==================== Add Event ====================

@router.callback_query(F.data == "add_event")
async def start_add_event(callback: CallbackQuery, state: FSMContext):
    """Начало создания события"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        await state.set_state(EventStates.entering_title)
        await state.update_data(lang=lang)
        
        await callback.message.edit_text(
            t("event.enter_title", lang),
            reply_markup=get_back_keyboard(lang=lang)
        )
    await callback.answer()


@router.message(EventStates.entering_title)
async def process_event_title(message: Message, state: FSMContext):
    """Обработка названия события"""
    title = message.text.strip()
    if len(title) < 2 or len(title) > 255:
        data = await state.get_data()
        lang = data.get("lang", "ru")
        await message.answer(t("errors.invalid_title", lang))
        return
    
    await state.update_data(title=title)
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await message.answer(t("event.enter_date", lang))
    await state.set_state(EventStates.entering_date)


@router.message(EventStates.entering_date)
async def process_event_date(message: Message, state: FSMContext):
    """Обработка даты события"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    try:
        event_date = datetime.strptime(message.text.strip(), "%d.%m.%Y").date()
        await state.update_data(event_date=event_date)
    except ValueError:
        await message.answer(t("errors.invalid_date", lang))
        return
    
    await message.answer(
        t("event.enter_description", lang),
        reply_markup=get_skip_keyboard("event_skip_desc", lang)
    )
    await state.set_state(EventStates.entering_description)


@router.callback_query(F.data == "event_skip_desc", EventStates.entering_description)
@router.message(EventStates.entering_description)
async def process_event_description(event: Message | CallbackQuery, state: FSMContext):
    """Обработка описания события"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    description = None
    if isinstance(event, Message):
        description = event.text.strip()
        await state.update_data(description=description)
    
    if isinstance(event, Message):
        await event.answer(
            t("event.choose_reminder", lang),
            reply_markup=get_reminder_days_keyboard(lang)
        )
    else:
        await event.message.edit_text(
            t("event.choose_reminder", lang),
            reply_markup=get_reminder_days_keyboard(lang)
        )
    
    await state.set_state(EventStates.choosing_reminder)


@router.callback_query(F.data.startswith("reminder_"), EventStates.choosing_reminder)
async def process_event_reminder(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора дней напоминания"""
    reminder_days = int(callback.data.split("_")[1])
    await state.update_data(reminder_days=reminder_days)
    
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await callback.message.edit_text(
        t("event.recurring", lang),
        reply_markup=get_recurring_keyboard(lang)
    )
    await state.set_state(EventStates.choosing_recurring)
    await callback.answer()


@router.callback_query(F.data.startswith("recurring_"), EventStates.choosing_recurring)
async def process_event_recurring(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора повторения и создание события"""
    is_recurring = callback.data.split("_")[1] == "yes"
    await state.update_data(is_recurring=is_recurring)
    
    data = await state.get_data()
    lang = data.get("lang", "ru")
    user_id = callback.from_user.id
    
    # Создаем событие
    async with async_sessionmaker() as session:
        event = await create_event(
            session,
            user_id=user_id,
            title=data.get("title"),
            event_date=data.get("event_date"),
            description=data.get("description"),
            reminder_days=data.get("reminder_days", 1),
            is_recurring=data.get("is_recurring", False)
        )
    
    await state.clear()
    
    await callback.message.edit_text(
        t("event.created", lang),
        reply_markup=get_back_keyboard(lang=lang)
    )
    await callback.answer()


# ==================== View Events ====================

@router.callback_query(F.data == "my_events")
async def show_events(callback: CallbackQuery):
    """Показать события пользователя"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        events = await get_user_events(session, user_id)
        
        if not events:
            await callback.message.edit_text(
                t("event.no_events", lang),
                reply_markup=get_back_keyboard(lang=lang)
            )
        else:
            events_list = [
                {
                    "id": e.id,
                    "title": e.title,
                    "event_date": e.event_date
                }
                for e in events
            ]
            await callback.message.edit_text(
                t("event.my_events", lang),
                reply_markup=get_events_list_keyboard(events_list, lang)
            )
    await callback.answer()


@router.callback_query(F.data == "back_to_events")
async def back_to_events(callback: CallbackQuery):
    """Возврат к списку событий"""
    await show_events(callback)


# ==================== Event Details ====================

@router.callback_query(F.data.startswith("event_view_"))
async def view_event(callback: CallbackQuery):
    """Просмотр события"""
    user_id = callback.from_user.id
    event_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        event = await get_event_by_id(session, event_id, user_id)
        
        if not user or not event:
            return
        
        lang = user.language
        today = date.today()
        days_left = (event.event_date - today).days
        
        text = f"{t('event.event_info', lang, id=event.id)}\n\n"
        text += f"📝 {event.title}\n"
        
        if event.description:
            text += f"📄 {event.description}\n"
        
        text += f"📅 {event.event_date.strftime('%d.%m.%Y')}\n"
        
        if days_left > 1:
            text += f"\n{t('event.days_left', lang, days=days_left)}"
        elif days_left == 1:
            text += f"\n{t('event.tomorrow', lang)}"
        elif days_left == 0:
            text += f"\n{t('event.today', lang)}"
        
        if event.is_recurring:
            text += "\n🔄 🔄"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_event_actions_keyboard(event_id, lang)
        )
    await callback.answer()


# ==================== Delete Event ====================

@router.callback_query(F.data.startswith("event_delete_"))
async def confirm_delete_event(callback: CallbackQuery, state: FSMContext):
    """Подтверждение удаления события"""
    user_id = callback.from_user.id
    event_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if user:
            lang = user.language
            await state.update_data(event_to_delete=event_id)
            await callback.message.edit_text(
                t("event.confirm_delete", lang) if "confirm_delete" in LOCALES[lang]["event"] else "🗑️ Подтвердите удаление события",
                reply_markup=get_confirm_keyboard(f"event_{event_id}", lang)
            )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_event_"))
async def delete_event_handler(callback: CallbackQuery, state: FSMContext):
    """Удаление события"""
    user_id = callback.from_user.id
    event_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        deleted = await delete_event(session, event_id, user_id)
        
        if user and deleted:
            lang = user.language
            await state.clear()
            await callback.message.edit_text(
                t("event.deleted", lang),
                reply_markup=get_back_keyboard(lang=lang)
            )
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_event_"))
async def cancel_delete_event(callback: CallbackQuery, state: FSMContext):
    """Отмена удаления события"""
    await state.clear()
    await show_events(callback)


# ==================== Command ====================

@router.message(F.text == "/event")
async def cmd_add_event(message: Message, state: FSMContext):
    """Команда /event - добавить событие"""
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        await state.set_state(EventStates.entering_title)
        await state.update_data(lang=lang)
        await message.answer(t("event.enter_title", lang))