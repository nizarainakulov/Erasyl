from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Optional


# ==================== Language Selection ====================

def get_language_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура выбора языка"""
    builder = InlineKeyboardBuilder()
    builder.button(text="🇷🇺 Русский", callback_data="lang_ru")
    builder.button(text="🇬🇧 English", callback_data="lang_en")
    builder.adjust(2)
    return builder.as_markup()


# ==================== Gender Selection ====================

def get_gender_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора пола"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="👨 Мужской", callback_data="gender_male")
        builder.button(text="👩 Женский", callback_data="gender_female")
        builder.button(text="⏭️ Пропустить", callback_data="gender_skip")
    else:
        builder.button(text="👨 Male", callback_data="gender_male")
        builder.button(text="👩 Female", callback_data="gender_female")
        builder.button(text="⏭️ Skip", callback_data="gender_skip")
    builder.adjust(2, 1)
    return builder.as_markup()


# ==================== Main Menu ====================

def get_main_menu_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Главное меню"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="➕ Добавить задачу", callback_data="add_task")
        builder.button(text="📋 Мои задачи", callback_data="my_tasks")
        builder.button(text="📅 Добавить событие", callback_data="add_event")
        builder.button(text="🗓️ Мои события", callback_data="my_events")
        builder.button(text="📊 Статистика", callback_data="stats")
        builder.button(text="⚙️ Настройки", callback_data="settings")
        builder.button(text="❓ Помощь", callback_data="help")
    else:
        builder.button(text="➕ Add Task", callback_data="add_task")
        builder.button(text="📋 My Tasks", callback_data="my_tasks")
        builder.button(text="📅 Add Event", callback_data="add_event")
        builder.button(text="🗓️ My Events", callback_data="my_events")
        builder.button(text="📊 Statistics", callback_data="stats")
        builder.button(text="⚙️ Settings", callback_data="settings")
        builder.button(text="❓ Help", callback_data="help")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


# ==================== Categories ====================

def get_categories_keyboard(categories: List[dict], lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора категории"""
    builder = InlineKeyboardBuilder()
    for cat in categories:
        builder.button(text=cat["name"], callback_data=f"cat_{cat['id']}")
    builder.button(text="⏭️ Пропустить" if lang == "ru" else "⏭️ Skip", callback_data="cat_skip")
    builder.adjust(2)
    return builder.as_markup()


# ==================== Priority ====================

def get_priority_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора приоритета"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="🔴 Высокий", callback_data="priority_high")
        builder.button(text="🟡 Средний", callback_data="priority_medium")
        builder.button(text="🟢 Низкий", callback_data="priority_low")
    else:
        builder.button(text="🔴 High", callback_data="priority_high")
        builder.button(text="🟡 Medium", callback_data="priority_medium")
        builder.button(text="🟢 Low", callback_data="priority_low")
    builder.adjust(3)
    return builder.as_markup()


# ==================== Task Actions ====================

def get_task_actions_keyboard(task_id: int, is_completed: bool = False, lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура действий с задачей"""
    builder = InlineKeyboardBuilder()
    
    if is_completed:
        builder.button(
            text="↩️ Вернуть" if lang == "ru" else "↩️ Return",
            callback_data=f"task_uncomplete_{task_id}"
        )
    else:
        builder.button(
            text="✅ Выполнить" if lang == "ru" else "✅ Complete",
            callback_data=f"task_complete_{task_id}"
        )
    
    builder.button(
        text="🗑️ Удалить" if lang == "ru" else "🗑️ Delete",
        callback_data=f"task_delete_{task_id}"
    )
    builder.button(
        text="🔙 Назад" if lang == "ru" else "🔙 Back",
        callback_data="back_to_tasks"
    )
    builder.adjust(2, 1)
    return builder.as_markup()


def get_tasks_list_keyboard(tasks: List[dict], lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура списка задач"""
    builder = InlineKeyboardBuilder()
    for task in tasks:
        status = "✅ " if task["is_completed"] else ""
        priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(task["priority"], "⚪")
        text = f"{status}{priority_emoji} {task['title'][:30]}"
        builder.button(text=text, callback_data=f"task_view_{task['id']}")
    
    builder.button(
        text="🔙 В меню" if lang == "ru" else "🔙 To Menu",
        callback_data="back_to_menu"
    )
    builder.adjust(1)
    return builder.as_markup()


# ==================== Event Actions ====================

def get_event_actions_keyboard(event_id: int, lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура действий с событием"""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🗑️ Удалить" if lang == "ru" else "🗑️ Delete",
        callback_data=f"event_delete_{event_id}"
    )
    builder.button(
        text="🔙 Назад" if lang == "ru" else "🔙 Back",
        callback_data="back_to_events"
    )
    builder.adjust(2)
    return builder.as_markup()


def get_events_list_keyboard(events: List[dict], lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура списка событий"""
    builder = InlineKeyboardBuilder()
    for event in events:
        text = f"📅 {event['title'][:30]}"
        builder.button(text=text, callback_data=f"event_view_{event['id']}")
    
    builder.button(
        text="🔙 В меню" if lang == "ru" else "🔙 To Menu",
        callback_data="back_to_menu"
    )
    builder.adjust(1)
    return builder.as_markup()


# ==================== Reminder Days ====================

def get_reminder_days_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора дней напоминания"""
    builder = InlineKeyboardBuilder()
    days = [1, 3, 7, 14, 30]
    for day in days:
        builder.button(text=f"📅 {day}", callback_data=f"reminder_{day}")
    builder.adjust(5)
    return builder.as_markup()


# ==================== Recurring ====================

def get_recurring_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора повторения"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="✅ Да, ежегодно", callback_data="recurring_yes")
        builder.button(text="❌ Нет, один раз", callback_data="recurring_no")
    else:
        builder.button(text="✅ Yes, yearly", callback_data="recurring_yes")
        builder.button(text="❌ No, once", callback_data="recurring_no")
    builder.adjust(2)
    return builder.as_markup()


# ==================== Settings ====================

def get_settings_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура настроек"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="🌐 Сменить язык", callback_data="settings_language")
        builder.button(text="📝 Изменить имя", callback_data="settings_name")
        builder.button(text="👤 Профиль", callback_data="settings_profile")
        builder.button(text="🔙 В меню", callback_data="back_to_menu")
    else:
        builder.button(text="🌐 Change Language", callback_data="settings_language")
        builder.button(text="📝 Change Name", callback_data="settings_name")
        builder.button(text="👤 Profile", callback_data="settings_profile")
        builder.button(text="🔙 To Menu", callback_data="back_to_menu")
    builder.adjust(2, 1, 1)
    return builder.as_markup()


# ==================== Confirm ====================

def get_confirm_keyboard(action: str, lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура подтверждения"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="✅ Да", callback_data=f"confirm_{action}")
        builder.button(text="❌ Нет", callback_data=f"cancel_{action}")
    else:
        builder.button(text="✅ Yes", callback_data=f"confirm_{action}")
        builder.button(text="❌ No", callback_data=f"cancel_{action}")
    builder.adjust(2)
    return builder.as_markup()


# ==================== Back Button ====================

def get_back_keyboard(callback_data: str = "back_to_menu", lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой назад"""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="🔙 Назад" if lang == "ru" else "🔙 Back",
        callback_data=callback_data
    )
    return builder.as_markup()


# ==================== Skip Button ====================

def get_skip_keyboard(callback_data: str = "skip", lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура с кнопкой пропустить"""
    builder = InlineKeyboardBuilder()
    builder.button(
        text="⏭️ Пропустить" if lang == "ru" else "⏭️ Skip",
        callback_data=callback_data
    )
    return builder.as_markup()


# ==================== Reminder Minutes ====================

def get_reminder_minutes_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Клавиатура выбора времени напоминания"""
    builder = InlineKeyboardBuilder()
    if lang == "ru":
        builder.button(text="⏰ 5 мин", callback_data="reminder_min_5")
        builder.button(text="⏰ 15 мин", callback_data="reminder_min_15")
        builder.button(text="⏰ 30 мин", callback_data="reminder_min_30")
        builder.button(text="⏰ 1 час", callback_data="reminder_min_60")
        builder.button(text="⏰ 2 часа", callback_data="reminder_min_120")
        builder.button(text="⏰ 1 день", callback_data="reminder_min_1440")
        builder.button(text="❌ Без напоминания", callback_data="reminder_min_0")
    else:
        builder.button(text="⏰ 5 min", callback_data="reminder_min_5")
        builder.button(text="⏰ 15 min", callback_data="reminder_min_15")
        builder.button(text="⏰ 30 min", callback_data="reminder_min_30")
        builder.button(text="⏰ 1 hour", callback_data="reminder_min_60")
        builder.button(text="⏰ 2 hours", callback_data="reminder_min_120")
        builder.button(text="⏰ 1 day", callback_data="reminder_min_1440")
        builder.button(text="❌ No reminder", callback_data="reminder_min_0")
    builder.adjust(3, 3, 1)
    return builder.as_markup()
