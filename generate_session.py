import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import config

async def main():
    print("==========================================================")
    print("  TELEGRAM CLOUD STRING SESSION GENERATOR                 ")
    print("==========================================================")
    print("This script generates a string session for 24/7 cloud hosts.")
    print("You only need to run this ONCE on your laptop.\n")

    api_id = config.TELEGRAM_API_ID
    api_hash = config.TELEGRAM_API_HASH

    if not api_id or not api_hash or api_id == 1234567 or "your_" in api_hash:
        api_id_input = input("Enter your Telegram API_ID: ").strip()
        api_hash_input = input("Enter your Telegram API_HASH: ").strip()
        api_id = int(api_id_input)
        api_hash = api_hash_input

    client = TelegramClient(StringSession(), api_id, api_hash)
    await client.start()

    session_string = client.session.save()

    print("\n==========================================================")
    print("✅ SUCCESS! YOUR TELEGRAM STRING SESSION HAS BEEN GENERATED!")
    print("==========================================================")
    print("\nCopy the session token below into your .env file or Cloud Environment Variables:\n")
    print(f"TELEGRAM_STRING_SESSION={session_string}\n")
    print("==========================================================")

    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
