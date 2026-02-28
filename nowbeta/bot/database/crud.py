from datetime import datetime, date, timedelta
from typing import Optional, List
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from .models import User, Category, Task, Event
from ..config import DEFAULT_CATEGORIES


# ==================== USER CRUD ====================

async def get_user(session: AsyncSession, telegram_id: int) -> Optional[User]:
    """Получить пользователя по Telegram ID"""
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
    """Получить пользователя по внутреннему ID"""
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def create_user(
    session: AsyncSession,
    user_id: int,
    name: str,
    language: str = "ru",
    gender: Optional[str] = None,
    age: Optional[int] = None
) -> User:
    """Создать нового пользователя"""
    user = User(
        telegram_id=user_id,
        name=name,
        language=language,
        gender=gender,
        age=age
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    
    # Создаем дефолтные категории для пользователя
    await create_default_categories(session, user.id, language)
    
    return user


async def update_user(
    session: AsyncSession,
    telegram_id: int,
    **kwargs
) -> Optional[User]:
    """Обновить данные пользователя"""
    user = await get_user(session, telegram_id)
    if user:
        for key, value in kwargs.items():
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)
        await session.commit()
        await session.refresh(user)
    return user


async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    name: str,
    language: str = "ru"
) -> User:
    """Получить или создать пользователя"""
    user = await get_user(session, telegram_id)
    if not user:
        user = await create_user(session, telegram_id, name, language)
    return user


# ==================== CATEGORY CRUD ====================

async def create_default_categories(session: AsyncSession, user_id: int, language: str = "ru"):
    """Создать категории по умолчанию для пользователя"""
    for cat_data in DEFAULT_CATEGORIES:
        category = Category(
            user_id=user_id,
            name=cat_data["name"].get(language, cat_data["name"]["en"]),
            key=cat_data["key"],
            is_default=True
        )
        session.add(category)
    await session.commit()


async def get_user_categories(session: AsyncSession, user_id: int) -> List[Category]:
    """Получить все категории пользователя"""
    result = await session.execute(
        select(Category).where(Category.user_id == user_id).order_by(Category.id)
    )
    return list(result.scalars().all())


async def get_category_by_key(session: AsyncSession, user_id: int, key: str) -> Optional[Category]:
    """Получить категорию по ключу"""
    result = await session.execute(
        select(Category).where(
            and_(Category.user_id == user_id, Category.key == key)
        )
    )
    return result.scalar_one_or_none()


async def create_category(
    session: AsyncSession,
    user_id: int,
    name: str,
    key: str,
    emoji: Optional[str] = None
) -> Category:
    """Создать новую категорию"""
    category = Category(
        user_id=user_id,
        name=name,
        key=key,
        emoji=emoji
    )
    session.add(category)
    await session.commit()
    await session.refresh(category)
    return category


async def delete_category(session: AsyncSession, category_id: int, user_id: int) -> bool:
    """Удалить категорию"""
    result = await session.execute(
        select(Category).where(
            and_(Category.id == category_id, Category.user_id == user_id)
        )
    )
    category = result.scalar_one_or_none()
    if category and not category.is_default:
        await session.delete(category)
        await session.commit()
        return True
    return False


# ==================== TASK CRUD ====================

async def create_task(
    session: AsyncSession,
    user_id: int,
    title: str,
    category_id: Optional[int] = None,
    description: Optional[str] = None,
    priority: str = "medium",
    tags: Optional[str] = None,
    due_date: Optional[date] = None,
    due_time: Optional[datetime.time] = None,
    reminder_minutes: int = 15
) -> Task:
    """Создать новую задачу"""
    task = Task(
        user_id=user_id,
        category_id=category_id,
        title=title,
        description=description,
        priority=priority,
        tags=tags,
        due_date=due_date,
        due_time=due_time,
        reminder_minutes=reminder_minutes
    )
    session.add(task)
    await session.commit()
    await session.refresh(task)
    return task


async def get_user_tasks(
    session: AsyncSession,
    user_id: int,
    completed: bool = False,
    due_date: Optional[date] = None,
    category_id: Optional[int] = None
) -> List[Task]:
    """Получить задачи пользователя с фильтрами"""
    query = select(Task).where(
        and_(Task.user_id == user_id, Task.is_completed == completed)
    )
    
    if due_date:
        query = query.where(Task.due_date == due_date)
    
    if category_id:
        query = query.where(Task.category_id == category_id)
    
    query = query.order_by(Task.due_date, Task.due_time, Task.created_at)
    
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_today_tasks(session: AsyncSession, user_id: int) -> List[Task]:
    """Получить задачи на сегодня"""
    today = date.today()
    result = await session.execute(
        select(Task).where(
            and_(
                Task.user_id == user_id,
                Task.is_completed == False,
                or_(Task.due_date == today, Task.due_date == None)
            )
        ).order_by(Task.priority.desc(), Task.due_time)
    )
    return list(result.scalars().all())


async def get_week_tasks(session: AsyncSession, user_id: int) -> List[Task]:
    """Получить задачи на неделю"""
    today = date.today()
    week_end = today + timedelta(days=7)
    result = await session.execute(
        select(Task).where(
            and_(
                Task.user_id == user_id,
                Task.is_completed == False,
                Task.due_date >= today,
                Task.due_date <= week_end
            )
        ).order_by(Task.due_date, Task.due_time)
    )
    return list(result.scalars().all())


async def get_task_by_id(session: AsyncSession, task_id: int, user_id: int) -> Optional[Task]:
    """Получить задачу по ID"""
    result = await session.execute(
        select(Task).where(and_(Task.id == task_id, Task.user_id == user_id))
    )
    return result.scalar_one_or_none()


async def complete_task(session: AsyncSession, task_id: int, user_id: int) -> Optional[Task]:
    """Отметить задачу как выполненную"""
    task = await get_task_by_id(session, task_id, user_id)
    if task:
        task.is_completed = True
        task.completed_at = datetime.utcnow()
        await session.commit()
        await session.refresh(task)
    return task


async def uncomplete_task(session: AsyncSession, task_id: int, user_id: int) -> Optional[Task]:
    """Отметить задачу как невыполненную"""
    task = await get_task_by_id(session, task_id, user_id)
    if task:
        task.is_completed = False
        task.completed_at = None
        await session.commit()
        await session.refresh(task)
    return task


async def delete_task(session: AsyncSession, task_id: int, user_id: int) -> bool:
    """Удалить задачу"""
    task = await get_task_by_id(session, task_id, user_id)
    if task:
        await session.delete(task)
        await session.commit()
        return True
    return False


async def update_task(
    session: AsyncSession,
    task_id: int,
    user_id: int,
    **kwargs
) -> Optional[Task]:
    """Обновить задачу"""
    task = await get_task_by_id(session, task_id, user_id)
    if task:
        for key, value in kwargs.items():
            if hasattr(task, key) and value is not None:
                setattr(task, key, value)
        await session.commit()
        await session.refresh(task)
    return task


# ==================== EVENT CRUD ====================

async def create_event(
    session: AsyncSession,
    user_id: int,
    title: str,
    event_date: date,
    description: Optional[str] = None,
    reminder_days: int = 1,
    is_recurring: bool = False,
    category: Optional[str] = None
) -> Event:
    """Создать новое событие"""
    event = Event(
        user_id=user_id,
        title=title,
        description=description,
        event_date=event_date,
        reminder_days=reminder_days,
        is_recurring=is_recurring,
        category=category
    )
    session.add(event)
    await session.commit()
    await session.refresh(event)
    return event


async def get_user_events(
    session: AsyncSession,
    user_id: int,
    upcoming: bool = True,
    limit: int = 10
) -> List[Event]:
    """Получить события пользователя"""
    today = date.today()
    query = select(Event).where(Event.user_id == user_id)
    
    if upcoming:
        query = query.where(Event.event_date >= today)
    
    query = query.order_by(Event.event_date).limit(limit)
    
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_event_by_id(session: AsyncSession, event_id: int, user_id: int) -> Optional[Event]:
    """Получить событие по ID"""
    result = await session.execute(
        select(Event).where(and_(Event.id == event_id, Event.user_id == user_id))
    )
    return result.scalar_one_or_none()


async def delete_event(session: AsyncSession, event_id: int, user_id: int) -> bool:
    """Удалить событие"""
    event = await get_event_by_id(session, event_id, user_id)
    if event:
        await session.delete(event)
        await session.commit()
        return True
    return False


async def get_upcoming_reminders(session: AsyncSession) -> List[Event]:
    """Получить события для напоминаний"""
    today = date.today()
    result = await session.execute(
        select(Event).where(
            and_(
                Event.is_notified == False,
                Event.event_date > today
            )
        )
    )
    events = list(result.scalars().all())
    
    # Фильтруем по reminder_days
    reminders = []
    for event in events:
        days_until = (event.event_date - today).days
        if days_until <= event.reminder_days:
            reminders.append(event)
    
    return reminders


async def mark_event_notified(session: AsyncSession, event_id: int):
    """Отметить событие как уведомленное"""
    result = await session.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event:
        event.is_notified = True
        await session.commit()


# ==================== STATISTICS ====================

async def get_user_stats(session: AsyncSession, user_id: int) -> dict:
    """Получить статистику пользователя"""
    today = date.today()
    week_start = today - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=6)
    month_start = today.replace(day=1)
    
    # Задачи на сегодня
    result = await session.execute(
        select(Task).where(
            and_(
                Task.user_id == user_id,
                or_(Task.due_date == today, Task.due_date == None)
            )
        )
    )
    today_tasks = list(result.scalars().all())
    
    # Выполненные задачи за неделю
    result = await session.execute(
        select(Task).where(
            and_(
                Task.user_id == user_id,
                Task.is_completed == True,
                Task.completed_at >= datetime.combine(week_start, datetime.min.time())
            )
        )
    )
    week_completed = len(list(result.scalars().all()))
    
    # Выполненные задачи за месяц
    result = await session.execute(
        select(Task).where(
            and_(
                Task.user_id == user_id,
                Task.is_completed == True,
                Task.completed_at >= datetime.combine(month_start, datetime.min.time())
            )
        )
    )
    month_completed = len(list(result.scalars().all()))
    
    # Всего задач
    result = await session.execute(
        select(Task).where(Task.user_id == user_id)
    )
    total_tasks = len(list(result.scalars().all()))
    
    # Выполненных задач
    result = await session.execute(
        select(Task).where(
            and_(Task.user_id == user_id, Task.is_completed == True)
        )
    )
    completed_tasks = len(list(result.scalars().all()))
    
    return {
        "today_total": len(today_tasks),
        "today_completed": len([t for t in today_tasks if t.is_completed]),
        "week_completed": week_completed,
        "month_completed": month_completed,
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "completion_rate": round(completed_tasks / total_tasks * 100, 1) if total_tasks > 0 else 0
    }
