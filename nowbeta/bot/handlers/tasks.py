import json
from pathlib import Path
from datetime import datetime, date
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from ..database.crud import (
    get_user, get_user_categories, create_task, get_today_tasks,
    get_week_tasks, get_task_by_id, complete_task, uncomplete_task,
    delete_task, get_user_stats
)
from ..keyboards.inline import (
    get_categories_keyboard, get_priority_keyboard,
    get_task_actions_keyboard, get_tasks_list_keyboard,
    get_back_keyboard, get_skip_keyboard, get_confirm_keyboard,
    get_reminder_minutes_keyboard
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

class TaskStates(StatesGroup):
    entering_title = State()
    entering_description = State()
    choosing_category = State()
    choosing_priority = State()
    entering_date = State()
    entering_time = State()
    choosing_reminder = State()
    entering_tags = State()


# ==================== Add Task ====================

@router.callback_query(F.data == "add_task")
async def start_add_task(callback: CallbackQuery, state: FSMContext):
    """Начало создания задачи"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        await state.set_state(TaskStates.entering_title)
        await state.update_data(lang=lang)
        
        await callback.message.edit_text(
            t("task.enter_title", lang),
            reply_markup=get_back_keyboard(lang=lang)
        )
    await callback.answer()


@router.message(TaskStates.entering_title)
async def process_task_title(message: Message, state: FSMContext):
    """Обработка названия задачи"""
    title = message.text.strip()
    if len(title) < 2 or len(title) > 255:
        data = await state.get_data()
        lang = data.get("lang", "ru")
        await message.answer(t("errors.invalid_title", lang))
        return
    
    await state.update_data(title=title)
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await message.answer(
        t("task.enter_description", lang),
        reply_markup=get_skip_keyboard("task_skip_desc", lang)
    )
    await state.set_state(TaskStates.entering_description)


@router.callback_query(F.data == "task_skip_desc", TaskStates.entering_description)
@router.message(TaskStates.entering_description)
async def process_task_description(event: Message | CallbackQuery, state: FSMContext):
    """Обработка описания задачи"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    user_id = event.from_user.id
    
    description = None
    if isinstance(event, Message):
        description = event.text.strip()
        await state.update_data(description=description)
    
    # Получаем категории пользователя
    async with async_sessionmaker() as session:
        categories = await get_user_categories(session, user_id)
        categories_list = [{"id": c.id, "name": c.name} for c in categories]
    
    if isinstance(event, Message):
        await event.answer(
            t("task.choose_category", lang),
            reply_markup=get_categories_keyboard(categories_list, lang)
        )
    else:
        await event.message.edit_text(
            t("task.choose_category", lang),
            reply_markup=get_categories_keyboard(categories_list, lang)
        )
    
    await state.set_state(TaskStates.choosing_category)


@router.callback_query(F.data.startswith("cat_"), TaskStates.choosing_category)
async def process_task_category(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора категории"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    category_data = callback.data.split("_")[1]
    if category_data != "skip":
        await state.update_data(category_id=int(category_data))
    
    await callback.message.edit_text(
        t("task.choose_priority", lang),
        reply_markup=get_priority_keyboard(lang)
    )
    await state.set_state(TaskStates.choosing_priority)
    await callback.answer()


@router.callback_query(F.data.startswith("priority_"), TaskStates.choosing_priority)
async def process_task_priority(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора приоритета"""
    priority = callback.data.split("_")[1]
    await state.update_data(priority=priority)
    
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await callback.message.edit_text(
        t("task.enter_date", lang),
        reply_markup=get_skip_keyboard("task_skip_date", lang)
    )
    await state.set_state(TaskStates.entering_date)
    await callback.answer()


@router.callback_query(F.data == "task_skip_date", TaskStates.entering_date)
@router.message(TaskStates.entering_date)
async def process_task_date(event: Message | CallbackQuery, state: FSMContext):
    """Обработка даты задачи"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    due_date = None
    if isinstance(event, Message):
        try:
            due_date = datetime.strptime(event.text.strip(), "%d.%m.%Y").date()
            await state.update_data(due_date=due_date)
        except ValueError:
            await event.answer(t("errors.invalid_date", lang))
            return
    
    if isinstance(event, Message):
        await event.answer(
            t("task.enter_time", lang),
            reply_markup=get_skip_keyboard("task_skip_time", lang)
        )
    else:
        await event.message.edit_text(
            t("task.enter_time", lang),
            reply_markup=get_skip_keyboard("task_skip_time", lang)
        )
    
    await state.set_state(TaskStates.entering_time)


@router.callback_query(F.data == "task_skip_time", TaskStates.entering_time)
@router.message(TaskStates.entering_time)
async def process_task_time(event: Message | CallbackQuery, state: FSMContext):
    """Обработка времени задачи"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    due_time = None
    if isinstance(event, Message):
        try:
            due_time = datetime.strptime(event.text.strip(), "%H:%M").time()
            await state.update_data(due_time=due_time)
        except ValueError:
            await event.answer(t("errors.invalid_time", lang))
            return
    
    # Показываем выбор времени напоминания
    if isinstance(event, Message):
        await event.answer(
            t("task.choose_reminder", lang),
            reply_markup=get_reminder_minutes_keyboard(lang)
        )
    else:
        await event.message.edit_text(
            t("task.choose_reminder", lang),
            reply_markup=get_reminder_minutes_keyboard(lang)
        )
    
    await state.set_state(TaskStates.choosing_reminder)


@router.callback_query(F.data.startswith("reminder_min_"), TaskStates.choosing_reminder)
async def process_task_reminder(callback: CallbackQuery, state: FSMContext):
    """Обработка выбора времени напоминания"""
    reminder_minutes = int(callback.data.split("_")[-1])
    await state.update_data(reminder_minutes=reminder_minutes)
    
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await callback.message.edit_text(
        t("task.enter_tags", lang),
        reply_markup=get_skip_keyboard("task_skip_tags", lang)
    )
    await state.set_state(TaskStates.entering_tags)
    await callback.answer()


@router.callback_query(F.data == "task_skip_tags", TaskStates.entering_tags)
@router.message(TaskStates.entering_tags)
async def process_task_tags(event: Message | CallbackQuery, state: FSMContext):
    """Обработка тегов и создание задачи"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    user_id = event.from_user.id
    
    tags = None
    if isinstance(event, Message):
        tags = event.text.strip()
        await state.update_data(tags=tags)
    
    # Создаем задачу
    async with async_sessionmaker() as session:
        task_data = await state.get_data()
        task = await create_task(
            session,
            user_id=user_id,
            title=task_data.get("title"),
            category_id=task_data.get("category_id"),
            description=task_data.get("description"),
            priority=task_data.get("priority", "medium"),
            tags=task_data.get("tags"),
            due_date=task_data.get("due_date"),
            due_time=task_data.get("due_time"),
            reminder_minutes=task_data.get("reminder_minutes", 15)
        )
    
    await state.clear()
    
    if isinstance(event, Message):
        await event.answer(
            t("task.created", lang),
            reply_markup=get_back_keyboard(lang=lang)
        )
    else:
        await event.message.edit_text(
            t("task.created", lang),
            reply_markup=get_back_keyboard(lang=lang)
        )


# ==================== View Tasks ====================

@router.callback_query(F.data == "my_tasks")
async def show_today_tasks(callback: CallbackQuery):
    """Показать задачи на сегодня"""
    user_id = callback.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        tasks = await get_today_tasks(session, user_id)
        
        if not tasks:
            await callback.message.edit_text(
                t("task.no_tasks", lang),
                reply_markup=get_back_keyboard(lang=lang)
            )
        else:
            tasks_list = [
                {
                    "id": t.id,
                    "title": t.title,
                    "priority": t.priority,
                    "is_completed": t.is_completed
                }
                for t in tasks
            ]
            await callback.message.edit_text(
                t("task.today_tasks", lang),
                reply_markup=get_tasks_list_keyboard(tasks_list, lang)
            )
    await callback.answer()


@router.callback_query(F.data == "back_to_tasks")
async def back_to_tasks(callback: CallbackQuery):
    """Возврат к списку задач"""
    await show_today_tasks(callback)


# ==================== Task Details ====================

@router.callback_query(F.data.startswith("task_view_"))
async def view_task(callback: CallbackQuery):
    """Просмотр задачи"""
    user_id = callback.from_user.id
    task_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        task = await get_task_by_id(session, task_id, user_id)
        
        if not user or not task:
            return
        
        lang = user.language
        
        # Формируем информацию о задаче
        priority_text = {
            "high": t("task.priority_high", lang),
            "medium": t("task.priority_medium", lang),
            "low": t("task.priority_low", lang)
        }.get(task.priority, task.priority)
        
        text = f"{t('task.task_info', lang, id=task.id)}\n\n"
        text += f"📝 {task.title}\n"
        
        if task.description:
            text += f"📄 {task.description}\n"
        
        text += f"🎯 {priority_text}\n"
        
        if task.due_date:
            text += f"📅 {task.due_date.strftime('%d.%m.%Y')}\n"
        
        if task.due_time:
            text += f"⏰ {task.due_time.strftime('%H:%M')}\n"
        
        if task.tags:
            text += f"🏷️ {task.tags}\n"
        
        if task.is_completed:
            text += f"\n✅ {t('task.completed', lang)}"
        
        await callback.message.edit_text(
            text,
            reply_markup=get_task_actions_keyboard(task_id, task.is_completed, lang)
        )
    await callback.answer()


# ==================== Complete/Uncomplete Task ====================

@router.callback_query(F.data.startswith("task_complete_"))
async def complete_task_handler(callback: CallbackQuery):
    """Отметить задачу выполненной"""
    user_id = callback.from_user.id
    task_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        task = await complete_task(session, task_id, user_id)
        
        if user and task:
            lang = user.language
            await view_task(callback)


@router.callback_query(F.data.startswith("task_uncomplete_"))
async def uncomplete_task_handler(callback: CallbackQuery):
    """Вернуть задачу в работу"""
    user_id = callback.from_user.id
    task_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        task = await uncomplete_task(session, task_id, user_id)
        
        if user and task:
            lang = user.language
            await view_task(callback)


# ==================== Delete Task ====================

@router.callback_query(F.data.startswith("task_delete_"))
async def confirm_delete_task(callback: CallbackQuery, state: FSMContext):
    """Подтверждение удаления задачи"""
    user_id = callback.from_user.id
    task_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if user:
            lang = user.language
            await state.update_data(task_to_delete=task_id)
            await callback.message.edit_text(
                t("task.confirm_delete", lang),
                reply_markup=get_confirm_keyboard(f"task_{task_id}", lang)
            )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_task_"))
async def delete_task_handler(callback: CallbackQuery, state: FSMContext):
    """Удаление задачи"""
    user_id = callback.from_user.id
    task_id = int(callback.data.split("_")[-1])
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        deleted = await delete_task(session, task_id, user_id)
        
        if user and deleted:
            lang = user.language
            await state.clear()
            await callback.message.edit_text(
                t("task.deleted", lang),
                reply_markup=get_back_keyboard(lang=lang)
            )
    await callback.answer()


@router.callback_query(F.data.startswith("cancel_task_"))
async def cancel_delete_task(callback: CallbackQuery, state: FSMContext):
    """Отмена удаления задачи"""
    data = await state.get_data()
    lang = data.get("lang", "ru")
    
    await state.clear()
    await show_today_tasks(callback)


# ==================== Week Tasks ====================

@router.message(F.text == "/week")
async def cmd_week_tasks(message: Message):
    """Команда /week - задачи на неделю"""
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        tasks = await get_week_tasks(session, user_id)
        
        if not tasks:
            await message.answer(t("task.no_tasks_week", lang))
        else:
            text = f"{t('task.week_tasks', lang)}\n\n"
            for task in tasks:
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(task.priority, "⚪")
                date_str = task.due_date.strftime("%d.%m") if task.due_date else ""
                text += f"{priority_emoji} {task.title} {date_str}\n"
            
            await message.answer(text)


@router.message(F.text == "/tasks")
async def cmd_today_tasks(message: Message):
    """Команда /tasks - задачи на сегодня"""
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        tasks = await get_today_tasks(session, user_id)
        
        if not tasks:
            await message.answer(t("task.no_tasks", lang))
        else:
            text = f"{t('task.today_tasks', lang)}\n\n"
            for task in tasks:
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(task.priority, "⚪")
                status = "✅ " if task.is_completed else ""
                text += f"{status}{priority_emoji} {task.title}\n"
            
            await message.answer(text)


@router.message(F.text == "/add")
async def cmd_add_task(message: Message, state: FSMContext):
    """Команда /add - добавить задачу"""
    user_id = message.from_user.id
    
    async with async_sessionmaker() as session:
        user = await get_user(session, user_id)
        if not user:
            return
        
        lang = user.language
        await state.set_state(TaskStates.entering_title)
        await state.update_data(lang=lang)
        await message.answer(t("task.enter_title", lang))
