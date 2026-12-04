<div align="center">

# 🎓 College Telegram Deadline Reminder Agent

**Never miss a college notice again.** An AI agent that watches your college Telegram group, understands every message, and emails you the important details, with automatic reminders before each deadline.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4?logo=googlegemini&logoColor=white)
![Telethon](https://img.shields.io/badge/Telegram-Telethon-26A5E4?logo=telegram&logoColor=white)
![SQLite](https://img.shields.io/badge/Storage-SQLite-003B57?logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

</div>

---

This agent solves that:

1. **Listens** to your college group using your own Telegram account (no admin approval needed).
2. **Understands** each message with Gemini 2.5 Flash: category, summary, deadline, links.
3. **Emails** you a rich HTML notification instantly.
4. **Reminds** you 24 hours and 2 hours before every deadline.

---

## ✨ Features

| Feature                   | Description |
|---------------------------|---|
| **AI classification**     | Sorts messages into `assignment`, `exam`, `fee`, `holiday`, `event`, `general`, or `noise` |
| **Deadline resolution**   | Converts "tomorrow 5 PM" or "by Friday 4 PM" into ISO 8601 timestamps in `Asia/Kolkata`, using the message's own timestamp as the reference |
| **Link extraction**       | Pulls portal and form URLs out of the message text |
| **Fallback heuristic**    | If Gemini is rate limited or offline, keyword rules still classify and forward the message |
| **Rich HTML emails**      | Category badges (`[ASSIGNMENT]`, `[EXAM]`, `[NOTICE]`), highlighted deadline box, and the original message text |
| **Smart reminders**       | 24h and 2h pre-deadline emails via APScheduler, with past reminders skipped automatically |
| **Persistent state**      | Messages, tasks, and reminder status stored in SQLite, and reminders are restored after a reboot |
| **Edit tracking**         | Handles `MessageEdited` events, so a changed deadline is re-analyzed |
| **Media handling**        | Media-only messages are logged and forwarded as "media received, check Telegram" instead of crashing |
| **Headless deployment**   | `StringSession` support means no interactive login on servers |
|  **Evaluation harness** | Measures recall, precision, and deadline accuracy on labeled messages |

---


### Prerequisites

- Python **3.11+**
- A Telegram account that is a member of your college group
- A Telegram **API ID and hash** from [my.telegram.org](https://my.telegram.org) → *API development tools*
- A **Gemini API key** from [Google AI Studio](https://aistudio.google.com/)
- A Gmail **App Password** (requires 2-Step Verification): [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords)

### 1. Clone and install

```bash
git clone https://github.com/<your-username>/college-reminder.git
cd college-reminder

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
```

Fill in `.env` (see [Environment variables](#-environment-variables)).

### 3. Generate a Telegram session string

```bash
python generate_session.py
```

Enter your phone number and the login code Telegram sends. Copy the printed token into `TELEGRAM_STRING_SESSION` in `.env`.

### 4. Find your group ID

Set `TELEGRAM_GROUP_ID` to your college group's numeric ID (or its username if public). If you're unsure, run a short Telethon snippet that lists your dialogs and prints their IDs.

### 5. Run

```bash
python main.py
```

---
</div>
