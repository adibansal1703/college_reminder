import os
import subprocess
import sys
import time
import logging
import asyncio
from datetime import datetime, timedelta
import zoneinfo
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.types import PeerChannel, PeerChat

from config import config
import db
import db_crypto
import analyzer
import notifier
import scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("CronFetcher")

# 0 = check once and exit. The GitHub workflow sets this to keep the job polling.
RUN_MINUTES = float(os.getenv("RUN_MINUTES", "0"))
POLL_SECONDS = float(os.getenv("POLL_SECONDS", "60"))
# Set by the GitHub workflow so state survives if the job is stopped midway.
PERSIST_DB_TO_GIT = os.getenv("PERSIST_DB_TO_GIT", "false").lower() == "true"
MAX_CONSECUTIVE_FAILURES = 5

def is_target_chat(chat_id_str: str, chat_title: str, chat_username: str, target_str: str) -> bool:
    if not target_str or target_str == "-1001234567890":
        return True

    t_clean = target_str.replace("-100", "").replace("-", "").strip().lower()
    c_clean = chat_id_str.replace("-100", "").replace("-", "").strip().lower()

    if t_clean == c_clean or target_str.strip() == chat_id_str.strip():
        return True

    if chat_username and chat_username.lower().lstrip('@') == target_str.lower().lstrip('@'):
        return True

    if chat_title and (t_clean in chat_title.lower() or chat_title.lower() in t_clean):
        return True

    return False

def _git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], capture_output=True, text=True, timeout=60)

def persist_db():
    """Commits and pushes the SQLite DB if it changed. A failed push is retried next cycle."""
    if not PERSIST_DB_TO_GIT:
        return
    try:
        if db_crypto.enabled():
            # The repo is public, so commit only the encrypted copy.
            db_crypto.save_if_changed()
            _git("add", "-f", db_crypto.encrypted_path())
            # Stop committing the readable copy. Earlier versions stay in the history.
            _git("rm", "--cached", "--quiet", "--ignore-unmatch", config.DB_PATH)
        else:
            _git("add", "-f", config.DB_PATH)
        if _git("diff", "--cached", "--quiet").returncode != 0:
            _git("commit", "-m", "Chore: Update reminder DB state [skip ci]").check_returncode()

        if _git("rev-list", "--count", "@{u}..HEAD").stdout.strip() == "0":
            return

        if _git("pull", "--rebase").returncode != 0:
            _git("rebase", "--abort")
            logger.error("Could not rebase DB state onto the remote branch. Will retry.")
            return
        push = _git("push")
        if push.returncode != 0:
            logger.error(f"Could not push DB state, will retry: {push.stderr.strip()}")
    except (subprocess.SubprocessError, OSError) as e:
        logger.error(f"Could not persist DB state, will retry: {e}")

async def resolve_target_chats(client: TelegramClient) -> list:
    """Finds the chat(s) to monitor."""
    target_group_str = config.COLLEGE_GROUP_ID.strip() if config.COLLEGE_GROUP_ID else ""

    target_chats = []

    # 1. Try direct entity lookup if COLLEGE_GROUP_ID is set
    if target_group_str and target_group_str != "-1001234567890":
        try:
            if target_group_str.startswith("-100"):
                entity = await client.get_entity(PeerChannel(int(target_group_str[4:])))
            elif target_group_str.startswith("-"):
                entity = await client.get_entity(PeerChat(int(target_group_str[1:])))
            elif target_group_str.isdigit():
                entity = await client.get_entity(int(target_group_str))
            else:
                entity = await client.get_entity(target_group_str)
            target_chats.append(entity)
            logger.info(f"Successfully resolved target group: '{getattr(entity, 'title', target_group_str)}'")
        except Exception as e:
            logger.warning(f"Direct entity lookup for '{target_group_str}' failed: {e}. Searching dialogs...")

    # 2. Fallback to iter_dialogs if target_chats is empty
    if not target_chats:
        logger.info("Scanning user dialogs with iter_dialogs()...")
        async for dialog in client.iter_dialogs(limit=100):
            chat = dialog.entity
            chat_id = str(dialog.id)
            chat_username = getattr(chat, 'username', '') or ''
            chat_title = getattr(chat, 'title', '') or ''

            logger.info(f"Found Dialog -> ID: '{chat_id}', Title: '{chat_title}', Username: '{chat_username}'")

            if is_target_chat(chat_id, chat_title, chat_username, target_group_str):
                logger.info(f"MATCHED TARGET CHAT: '{chat_title}' (ID: {chat_id})")
                target_chats.append(chat)

    logger.info(f"Total target chats to scan: {len(target_chats)}")
    return target_chats

async def check_once(client: TelegramClient, target_chats: list):
    """Processes new messages and sends any deadline reminders that are due."""
    tz = zoneinfo.ZoneInfo(config.TIMEZONE or "Asia/Kolkata")
    now = datetime.now(tz)
    fetch_cutoff = now - timedelta(hours=48)  # Check all messages from the last 48 hours

    for chat in target_chats:
        chat_title = getattr(chat, 'title', '') or getattr(chat, 'username', '') or str(getattr(chat, 'id', ''))
        logger.debug(f"Checking messages in chat: '{chat_title}'")

        async for message in client.iter_messages(chat, limit=50):
            if not message.date:
                continue

            msg_time = message.date.astimezone(tz)
            if msg_time < fetch_cutoff:
                continue

            msg_id = message.id
            raw_text = message.message or ""

            sender = await message.get_sender()
            sender_name = getattr(sender, 'first_name', 'Unknown') or 'Unknown'
            if getattr(sender, 'last_name', None):
                sender_name += f" {sender.last_name}"

            # Check if message was already processed in DB
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id FROM messages WHERE telegram_msg_id = ?", (msg_id,))
            exists = cursor.fetchone()
            conn.close()

            if exists:
                logger.debug(f"Message [{msg_id}] already processed. Skipping.")
                continue

            logger.info(f"Processing new message [{msg_id}] from '{sender_name}': {raw_text[:60]}")

            # Check for media without text
            if not raw_text.strip() and message.media:
                db_msg_id = db.save_message(
                    telegram_msg_id=msg_id,
                    sender=sender_name,
                    text="[Media Attached]",
                    received_at=msg_time.isoformat(),
                    important=True,
                    category="general",
                    summary=f"[Media received from {sender_name}]",
                    raw_llm_json="{}"
                )
                notifier.notify_new_task(
                    title="Telegram Media Attachment Received",
                    category="general",
                    deadline=None,
                    original_text=f"Attachment received from {sender_name}.",
                    sender_name=sender_name,
                    is_important=True
                )
                continue

            # Analyze message
            analysis = analyzer.analyze_message(raw_text, msg_timestamp=msg_time.isoformat())

            # Save message
            db_msg_id = db.save_message(
                telegram_msg_id=msg_id,
                sender=sender_name,
                text=raw_text,
                received_at=msg_time.isoformat(),
                important=analysis.important,
                category=analysis.category,
                summary=analysis.summary,
                raw_llm_json=analysis.model_dump_json()
            )

            # Send Email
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

            # Save task if deadline exists
            if analysis.important and analysis.category != "noise":
                db.save_task(
                    message_id=db_msg_id,
                    title=analysis.summary,
                    deadline=analysis.deadline,
                    links=analysis.links
                )

    # 3. Check for Pending Deadline Reminders
    pending_tasks = db.get_pending_tasks()
    for task in pending_tasks:
        if not task.get("deadline"):
            continue
        dt_deadline = scheduler.parse_iso_datetime(task["deadline"])
        if not dt_deadline:
            continue

        hours_left = (dt_deadline - now).total_seconds() / 3600.0

        reminders_sent = task.get("reminders_sent", 0)

        # Trigger 24h reminder if between 23h and 25h and no reminder sent yet
        if 0 < hours_left <= 24 and reminders_sent == 0:
            notifier.notify_reminder(
                title=task["title"],
                deadline=task["deadline"],
                hours_remaining=hours_left,
                original_text=task.get("original_text", "")
            )
            db.increment_reminders_sent(task["id"])
            # Already inside the 2h window: don't send a second email on the next check
            if hours_left <= 2:
                db.increment_reminders_sent(task["id"])

        # Trigger 2h reminder if between 0h and 2h and less than 2 reminders sent
        elif 0 < hours_left <= 2 and reminders_sent < 2:
            notifier.notify_reminder(
                title=task["title"],
                deadline=task["deadline"],
                hours_remaining=hours_left,
                original_text=task.get("original_text", "")
            )
            db.increment_reminders_sent(task["id"])

        # Mark done if past deadline
        elif hours_left <= 0:
            db.mark_task_done(task["id"])

async def run_cron_check():
    logger.info("Starting periodic Telegram message & reminder check...")
    end_time = time.monotonic() + RUN_MINUTES * 60

    if not config.TELEGRAM_API_ID or not config.TELEGRAM_API_HASH:
        logger.error("Missing TELEGRAM_API_ID or TELEGRAM_API_HASH in environment!")
        sys.exit(1)

    # 1. Initialize DB
    if PERSIST_DB_TO_GIT:
        db_crypto.restore()
    db.init_db()

    # 2. Connect Telegram Client
    session = StringSession(config.TELEGRAM_STRING_SESSION.strip()) if config.TELEGRAM_STRING_SESSION else "session_college_reminder"
    client = TelegramClient(session, config.TELEGRAM_API_ID, config.TELEGRAM_API_HASH)

    await client.start()
    logger.info("Connected to Telegram successfully.")

    target_chats = []
    failures = 0
    try:
        while True:
            try:
                if not target_chats:
                    target_chats = await resolve_target_chats(client)
                await check_once(client, target_chats)
                failures = 0
            except Exception:
                failures += 1
                logger.exception(f"Check failed ({failures} in a row)")
                # A single-run check, or a persistent problem, should show up as a failed job
                if RUN_MINUTES <= 0 or failures >= MAX_CONSECUTIVE_FAILURES:
                    raise
            finally:
                persist_db()

            if time.monotonic() + POLL_SECONDS >= end_time:
                break
            await asyncio.sleep(POLL_SECONDS)
    finally:
        await client.disconnect()
    logger.info("Cron check complete. Disconnected Telegram client.")

if __name__ == "__main__":
    asyncio.run(run_cron_check())
