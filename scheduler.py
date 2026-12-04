import logging
from datetime import datetime, timedelta
import zoneinfo
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.date import DateTrigger

from config import config
import db
import notifier

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

def parse_iso_datetime(dt_str: str) -> Optional[datetime]:
    """Parses ISO 8601 string into datetime object with timezone."""
    try:
        return datetime.fromisoformat(dt_str)
    except (ValueError, TypeError) as e:
        logger.warning(f"Could not parse ISO datetime string '{dt_str}': {e}")
        return None

async def send_scheduled_reminder(
    task_id: int,
    title: str,
    deadline_str: str,
    hours_left: float,
    original_text: str
):
    """Callback function executed by APScheduler when a reminder trigger fires."""
    logger.info(f"Firing {hours_left}h reminder for task ID {task_id}: '{title}'")

    # Send urgency notification
    notifier.notify_reminder(
        title=title,
        deadline=deadline_str,
        hours_remaining=hours_left,
        original_text=original_text
    )

    # Increment reminder counter in database
    db.increment_reminders_sent(task_id)

def schedule_task_reminders(
    task_id: int,
    title: str,
    deadline_iso: str,
    original_text: str
):
    """
    Schedules 24h and 2h pre-deadline reminders for a given task.
    """
    dt_deadline = parse_iso_datetime(deadline_iso)
    if not dt_deadline:
        return

    tz_name = config.TIMEZONE or "Asia/Kolkata"
    tz = zoneinfo.ZoneInfo(tz_name)
    now = datetime.now(tz)

    # 24 Hours Before Reminder
    dt_24h = dt_deadline - timedelta(hours=24)
    if dt_24h > now:
        job_id_24 = f"task_{task_id}_24h"
        if not scheduler.get_job(job_id_24):
            scheduler.add_job(
                send_scheduled_reminder,
                trigger=DateTrigger(run_date=dt_24h, timezone=tz),
                args=[task_id, title, deadline_iso, 24.0, original_text],
                id=job_id_24,
                replace_existing=True
            )
            logger.info(f"Scheduled 24h reminder for task {task_id} at {dt_24h.isoformat()}")

    # 2 Hours Before Reminder
    dt_2h = dt_deadline - timedelta(hours=2)
    if dt_2h > now:
        job_id_2 = f"task_{task_id}_2h"
        if not scheduler.get_job(job_id_2):
            scheduler.add_job(
                send_scheduled_reminder,
                trigger=DateTrigger(run_date=dt_2h, timezone=tz),
                args=[task_id, title, deadline_iso, 2.0, original_text],
                id=job_id_2,
                replace_existing=True
            )
            logger.info(f"Scheduled 2h reminder for task {task_id} at {dt_2h.isoformat()}")

def reload_pending_tasks():
    """Reads all pending tasks from DB on startup and restores scheduled reminders."""
    pending = db.get_pending_tasks()
    logger.info(f"Reloading {len(pending)} pending tasks into scheduler...")
    for task in pending:
        if task.get("deadline"):
            schedule_task_reminders(
                task_id=task["id"],
                title=task["title"],
                deadline_iso=task["deadline"],
                original_text=task.get("original_text", "")
            )

def start_scheduler():
    """Starts the APScheduler background thread."""
    if not scheduler.running:
        scheduler.start()
        logger.info("APScheduler started successfully.")
    reload_pending_tasks()

if __name__ == "__main__":
    db.init_db()
    start_scheduler()
    print("Scheduler module test completed.")
