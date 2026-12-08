import logging
import re
from datetime import datetime
import zoneinfo
from telethon import events, TelegramClient

from config import config
import db
import analyzer
import notifier
import scheduler

logger = logging.getLogger(__name__)

NOISE_REGEX = re.compile(r'^(ok|okay|thanks|thank you|thx|sir|mam|maam|👍|🙏|a|yes|no|done|got it)[\.\!\?]*$', re.IGNORECASE)

def is_noise_message(text: str) -> bool:
    """Fast local check to flag trivial responses."""
    cleaned = text.strip()
    if len(cleaned) < 3:
        return True
    if NOISE_REGEX.match(cleaned):
        return True
    return False

def register_telegram_handlers(client: TelegramClient):
    """Registers Telethon event handlers for incoming and edited messages."""

    target_group_str = config.COLLEGE_GROUP_ID.strip() if config.COLLEGE_GROUP_ID else ""

    @client.on(events.NewMessage)
    async def new_message_handler(event: events.NewMessage.Event):
        try:
            # Check group filter if specified
            if target_group_str and target_group_str != "-1001234567890":
                chat = await event.get_chat()
                chat_id = str(event.chat_id)
                chat_username = getattr(chat, 'username', '') or ''
                chat_title = getattr(chat, 'title', '') or ''

                clean_target = target_group_str.replace("-100", "").strip()
                clean_chat_id = chat_id.replace("-100", "").strip()

                matches_target = (
                    chat_id == target_group_str or
                    clean_chat_id == clean_target or
                    (chat_username and chat_username.lower() == target_group_str.lstrip('@').lower()) or
                    (chat_title and target_group_str.lower() in chat_title.lower())
                )

                if not matches_target:
                    logger.debug(f"Ignoring message from non-target group: {chat_id} ({chat_title})")
                    return

            sender = await event.get_sender()
            sender_name = getattr(sender, 'first_name', 'Unknown') or 'Unknown'
            if getattr(sender, 'last_name', None):
                sender_name += f" {sender.last_name}"

            raw_text = event.message.message or ""
            msg_id = event.message.id

            # Check if message already exists in DB to prevent duplicate emails on restarts
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM messages WHERE telegram_msg_id = ?", (msg_id,))
            exists = cursor.fetchone()
            conn.close()

            if exists:
                logger.info(f"Message [{msg_id}] already processed & stored in DB. Skipping duplicate.")
                return

            tz_name = config.TIMEZONE or "Asia/Kolkata"
            tz = zoneinfo.ZoneInfo(tz_name)
            msg_time = event.message.date.astimezone(tz).isoformat() if event.message.date else datetime.now(tz).isoformat()

            logger.info(f"New message received [{msg_id}] from '{sender_name}': {raw_text[:60]}")

            # Check for media without text
            if not raw_text.strip() and event.message.media:
                media_summary = f"[Media/Document received from {sender_name}]"
                db_msg_id = db.save_message(
                    telegram_msg_id=msg_id,
                    sender=sender_name,
                    text="[Media Attached]",
                    received_at=msg_time,
                    important=True,
                    category="general",
                    summary=media_summary,
                    raw_llm_json="{}"
                )
                notifier.notify_new_task(
                    title="Telegram Media/Document Received",
                    category="general",
                    deadline=None,
                    original_text=f"Attachment received from {sender_name} in college group.",
                    sender_name=sender_name,
                    is_important=True
                )
                return

            # Analyze message with Gemini LLM
            analysis = analyzer.analyze_message(raw_text, msg_timestamp=msg_time)

            # Persist message to SQLite
            db_msg_id = db.save_message(
                telegram_msg_id=msg_id,
                sender=sender_name,
                text=raw_text,
                received_at=msg_time,
                important=analysis.important,
                category=analysis.category,
                summary=analysis.summary,
                raw_llm_json=analysis.model_dump_json()
            )

            # Option A: Send email for EVERY message received in the group
            should_send_email = config.EMAIL_NOTIFY_ALL or analysis.important

            if should_send_email:
                notifier.notify_new_task(
                    title=analysis.summary,
                    category=analysis.category,
                    deadline=analysis.deadline,
                    original_text=raw_text,
                    links=analysis.links,
                    sender_name=sender_name,
                    is_important=analysis.important
                )

            # Save task and schedule reminders if important & deadline exists
            if analysis.important and analysis.category != "noise":
                task_id = db.save_task(
                    message_id=db_msg_id,
                    title=analysis.summary,
                    deadline=analysis.deadline,
                    links=analysis.links
                )

                if analysis.deadline:
                    scheduler.schedule_task_reminders(
                        task_id=task_id,
                        title=analysis.summary,
                        deadline_iso=analysis.deadline,
                        original_text=raw_text
                    )

        except Exception as e:
            logger.error(f"Error processing Telegram event message: {e}", exc_info=True)

    @client.on(events.MessageEdited)
    async def message_edited_handler(event: events.MessageEdited.Event):
        logger.info(f"Message [{event.message.id}] was edited. Re-processing message...")
        await new_message_handler(event)
