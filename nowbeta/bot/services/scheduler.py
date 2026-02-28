import asyncio
from datetime import datetime, date, timedelta
from typing import Optional

from aiogram import Bot
from sqlalchemy import select, and_

from ..config import async_sessionmaker
from ..database.models import User, Task, Event


class ReminderScheduler:
    """Сервис напоминаний"""
    
    def __init__(self, bot: Bot):
        self.bot = bot
        self.running = False
    
    async def start(self):
        """Запуск планировщика"""
        self.running = True
        while self.running:
            try:
                await self._check_reminders()
                await asyncio.sleep(60)  # Проверяем каждую минуту
            except Exception as e:
                print(f"Scheduler error: {e}")
                await asyncio.sleep(60)
    
    def stop(self):
        """Остановка планировщика"""
        self.running = False
    
    async def _check_reminders(self):
        """Проверка напоминаний"""
        now = datetime.now()
        today = date.today()
        
        async with async_sessionmaker() as session:
            # Проверяем задачи с напоминаниями
            await self._check_task_reminders(session, now, today)
            
            # Проверяем события
            await self._check_event_reminders(session, today)
    
    async def _check_task_reminders(self, session, now: datetime, today: date):
        """Проверка напоминаний для задач"""
        # Задачи на сегодня с временем и напоминанием
        stmt = select(Task).where(
            and_(
                Task.due_date == today,
                Task.due_time.isnot(None),
                Task.is_completed == False,
                Task.reminder_sent == False,
                Task.reminder_minutes > 0  # Только если напоминание включено
            )
        )
        result = await session.execute(stmt)
        tasks = result.scalars().all()
        
        for task in tasks:
            # Проверяем, наступило ли время напоминания
            task_datetime = datetime.combine(today, task.due_time)
            reminder_time = task_datetime - timedelta(minutes=task.reminder_minutes)
            
            if now >= reminder_time and now < task_datetime:
                await self._send_task_reminder(task, task.reminder_minutes)
                task.reminder_sent = True
        
        await session.commit()
    
    async def _check_event_reminders(self, session, today: date):
        """Проверка напоминаний для событий"""
        # События на ближайшие дни
        stmt = select(Event).where(
            Event.is_notified == False
        )
        result = await session.execute(stmt)
        events = result.scalars().all()
        
        for event in events:
            days_until = (event.event_date - today).days
            
            # Отправляем напоминание за указанное количество дней
            if days_until == event.reminder_days:
                await self._send_event_reminder(event, days_until)
                event.is_notified = True
            
            # Обновляем повторяющиеся события
            if event.is_recurring and days_until < 0:
                # Переносим на следующий год
                event.event_date = event.event_date.replace(
                    year=event.event_date.year + 1
                )
                event.is_notified = False
        
        await session.commit()
    
    async def _send_task_reminder(self, task: Task, reminder_minutes: int):
        """Отправка напоминания о задаче"""
        try:
            user_stmt = select(User).where(User.id == task.user_id)
            async with async_sessionmaker() as session:
                result = await session.execute(user_stmt)
                user = result.scalar_one_or_none()
            
            if user:
                time_str = task.due_time.strftime("%H:%M")
                
                # Формируем текст о времени
                if reminder_minutes >= 1440:
                    time_text = f"До выполнения остался {reminder_minutes // 1440} день!"
                elif reminder_minutes >= 60:
                    time_text = f"До выполнения осталось {reminder_minutes // 60} час(а/ов)!"
                else:
                    time_text = f"До выполнения осталось {reminder_minutes} минут!"
                
                text = (
                    f"⏰ Напоминание о задаче!\n\n"
                    f"📝 {task.title}\n"
                    f"⏰ {time_str}\n\n"
                    f"{time_text}"
                )
                
                if task.description:
                    text += f"\n\n📄 {task.description}"
                
                await self.bot.send_message(
                    chat_id=user.telegram_id,
                    text=text
                )
        except Exception as e:
            print(f"Error sending task reminder: {e}")
    
    async def _send_event_reminder(self, event: Event, days_until: int):
        """Отправка напоминания о событии"""
        try:
            user_stmt = select(User).where(User.id == event.user_id)
            async with async_sessionmaker() as session:
                result = await session.execute(user_stmt)
                user = result.scalar_one_or_none()
            
            if user:
                if days_until == 0:
                    text = (
                        f"🎉 Сегодня важная дата!\n\n"
                        f"📝 {event.title}"
                    )
                elif days_until == 1:
                    text = (
                        f"🔔 Завтра важная дата!\n\n"
                        f"📝 {event.title}\n"
                        f"📅 {event.event_date.strftime('%d.%m.%Y')}"
                    )
                else:
                    text = (
                        f"🔔 Напоминание о важной дате!\n\n"
                        f"📝 {event.title}\n"
                        f"📅 {event.event_date.strftime('%d.%m.%Y')}\n"
                        f"⏳ Осталось {days_until} дней"
                    )
                
                if event.description:
                    text += f"\n\n📄 {event.description}"
                
                await self.bot.send_message(
                    chat_id=user.telegram_id,
                    text=text
                )
        except Exception as e:
            print(f"Error sending event reminder: {e}")


# ==================== Daily Summary ====================

async def send_daily_summary(bot: Bot):
    """Отправка ежедневной сводки"""
    today = date.today()
    
    async with async_sessionmaker() as session:
        # Получаем всех пользователей с включенными уведомлениями
        stmt = select(User).where(User.notifications_enabled == True)
        result = await session.execute(stmt)
        users = result.scalars().all()
        
        for user in users:
            try:
                # Получаем задачи на сегодня
                task_stmt = select(Task).where(
                    and_(
                        Task.user_id == user.id,
                        Task.due_date == today
                    )
                )
                task_result = await session.execute(task_stmt)
                tasks = task_result.scalars().all()
                
                # Получаем события на сегодня
                event_stmt = select(Event).where(
                    and_(
                        Event.user_id == user.id,
                        Event.event_date == today
                    )
                )
                event_result = await session.execute(event_stmt)
                events = event_result.scalars().all()
                
                if tasks or events:
                    text = f"☀️ Доброе утро, {user.name}!\n\n"
                    
                    if tasks:
                        text += f"📋 Задачи на сегодня ({len(tasks)}):\n"
                        for task in tasks:
                            status = "✅" if task.is_completed else "⬜"
                            text += f"  {status} {task.title}\n"
                        text += "\n"
                    
                    if events:
                        text += f"🎉 Важные даты сегодня:\n"
                        for event in events:
                            text += f"  📅 {event.title}\n"
                    
                    await bot.send_message(
                        chat_id=user.telegram_id,
                        text=text
                    )
            except Exception as e:
                print(f"Error sending daily summary to user {user.id}: {e}")
