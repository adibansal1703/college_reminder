import sys
import logging
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession

from config import config
import db
import scheduler
import listener

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("CollegeReminderMain")

async def main():
    logger.info("Initializing 24/7 College Telegram Reminder Agent...")

    # Validate Telegram credentials
    if (
        not config.TELEGRAM_API_ID
        or not config.TELEGRAM_API_HASH
        or config.TELEGRAM_API_ID == 12345678
        or "your_" in config.TELEGRAM_API_HASH
    ):
        logger.error(
            "\n❌ INVALID TELEGRAM CREDENTIALS IN .env!\n"
            "Please update your .env file with real API credentials from https://my.telegram.org\n"
        )
        sys.exit(1)

    # 1. Initialize SQLite Database
    db.init_db()

    # 2. Start Reminder Scheduler
    scheduler.start_scheduler()

    # 3. Create Telethon Client (StringSession for Cloud 24/7 or File Session for Local)
    if config.TELEGRAM_STRING_SESSION and config.TELEGRAM_STRING_SESSION.strip():
        logger.info("Using StringSession for headless 24/7 cloud server...")
        client = TelegramClient(
            StringSession(config.TELEGRAM_STRING_SESSION.strip()),
            config.TELEGRAM_API_ID,
            config.TELEGRAM_API_HASH
        )
    else:
        logger.info("Using local session file (session_college_reminder)...")
        client = TelegramClient(
            "session_college_reminder",
            config.TELEGRAM_API_ID,
            config.TELEGRAM_API_HASH
        )

    # 4. Register message handlers
    listener.register_telegram_handlers(client)

    # 5. Start and block until disconnected
    try:
        await client.start()
    except Exception as e:
        if "ApiIdInvalidError" in type(e).__name__ or "ApiIdInvalid" in str(e):
            logger.error(
                "\n❌ TELEGRAM REJECTED YOUR API_ID / API_HASH!\n"
                "Please verify that TELEGRAM_API_ID and TELEGRAM_API_HASH in your .env match https://my.telegram.org"
            )
            sys.exit(1)
        raise e

    me = await client.get_me()
    logger.info(f"Successfully connected to Telegram as @{me.username or me.first_name} (ID: {me.id})")
    if config.COLLEGE_GROUP_ID:
        logger.info(f"Filtering messages for target group ID: {config.COLLEGE_GROUP_ID}")
    else:
        logger.info("No COLLEGE_GROUP_ID specified - listening to ALL incoming group messages.")

    if config.NOTIFY_EMAIL:
        logger.info(f"Email alerts configured to send to: {config.NOTIFY_EMAIL}")

    logger.info("Agent is 24/7 LIVE and listening for college messages. Press Ctrl+C to stop.")
    await client.run_until_disconnected()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Agent shut down gracefully.")
