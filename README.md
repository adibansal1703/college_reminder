# 🤖 College Telegram Deadline Reminder Agent

An intelligent, 24/7 automated Python agent that monitors your college Telegram group, extracts deadlines and actionable task summaries using **Gemini 2.5 Flash AI**, stores state in **SQLite**, and delivers instant **HTML Email Notifications** and pre-deadline reminders directly to your inbox — even when your laptop is powered off!

---

## ✨ Features

- **📡 Real-Time Telegram Listener (`Telethon`)**: Listens to incoming group messages via user client API without requiring Telegram group admin privileges. Handles text, media attachments, and edited messages.
- **🧠 Gemini AI Extraction (`analyzer.py`)**: Uses `gemini-2.5-flash` with structured Pydantic schemas to classify messages (`assignment`, `exam`, `fee`, `holiday`, `event`, `general`, `noise`), extract action summaries, and resolve relative dates ("tomorrow 5 PM", "this Friday by 4 PM") into full ISO 8601 timestamps in target timezone (`Asia/Kolkata`).
- **🛡️ Fallback Heuristics**: Built-in keyword fallback system ensuring 100% recall so no important notice is lost even if Gemini API rate limits or goes offline temporarily.
- **📩 Rich HTML Email Alerts (`notifier.py`)**: Sends instant responsive HTML emails via Gmail SMTP for every incoming message, complete with visual category badges, AI summary, highlighted deadline boxes, and original text.
- **⏰ Resilient Pre-Deadline Reminders (`scheduler.py`)**: Background `APScheduler` manages 24-hour and 2-hour pre-deadline alert triggers. State is persisted in SQLite so reminders survive server restarts.
- **☁️ 24/7 Headless Cloud Deployment (`generate_session.py`)**: Supports Telethon `StringSession` for zero-interaction continuous background operation on Google Cloud Shell, VPS, or Docker.
- **📊 Built-In Evaluation Framework (`eval/`)**: Offline evaluation runner measuring Recall, Precision, and Deadline Extraction Accuracy on historical test cases.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.11+ |
| **Telegram API** | Telethon (User Client) |
| **AI LLM Engine** | Google GenAI SDK (`gemini-2.5-flash`) |
| **Data Validation** | Pydantic v2 |
| **Database** | SQLite3 |
| **Scheduler** | APScheduler (AsyncIO) |
| **Email Delivery** | Gmail SMTP (`smtplib` + MIME HTML) |
| **Environment** | `python-dotenv` |

---

## 📂 Project Structure

```
college-reminder/
├── .env.example            # Environment variables template
├── config.py               # Settings & environment loader
├── listener.py             # Telethon event handlers & noise pre-filter
├── analyzer.py             # Gemini API structured JSON parser & fallback engine
├── db.py                   # SQLite database initialization & helper queries
├── notifier.py             # HTML email notification & reminder dispatcher
├── scheduler.py            # APScheduler reminder manager & restoration
├── main.py                 # Async orchestrator entry point
├── generate_session.py     # 1-click StringSession generator for 24/7 cloud hosts
├── Dockerfile              # Docker container configuration
├── docker-compose.yml      # Docker Compose setup
├── koyeb.yaml              # Koyeb Cloud deployment spec
├── eval/
│   ├── test_messages.json  # Benchmark dataset (12+ college message types)
│   └── run_eval.py         # Offline accuracy & recall evaluation suite
└── requirements.txt
```

---

## ⚙️ Setup & Installation

### 1. Clone Repository & Install Dependencies
```bash
git clone https://github.com/YOUR_USERNAME/college-reminder.git
cd college-reminder
pip install -r requirements.txt
```

### 2. Configure Environment (`.env`)
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Fill in your credentials:
```env
TELEGRAM_API_ID=12345678
TELEGRAM_API_HASH=your_telegram_api_hash_here
TELEGRAM_STRING_SESSION=

COLLEGE_GROUP_ID=-1001234567890
GEMINI_API_KEY=your_gemini_api_key_here

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your_email@gmail.com
SMTP_PASS=your_16_char_gmail_app_password
NOTIFY_EMAIL=your_email@gmail.com
EMAIL_NOTIFY_ALL=true

TIMEZONE=Asia/Kolkata
DB_PATH=college_reminder.db
```

### 3. Generate 24/7 Telegram String Session (For Headless Server)
Run once on your machine:
```bash
python generate_session.py
```
Paste the generated token into `TELEGRAM_STRING_SESSION` in `.env`.

---

## 🚀 Running the Agent

### Local Execution
```bash
python main.py
```

### 24/7 Background Cloud Execution (Google Cloud Shell / Linux VPS)
```bash
nohup python3 main.py > agent.log 2>&1 &
```
View live logs:
```bash
tail -f agent.log
```

---

## 🧪 Evaluation Suite

Run offline benchmark evaluation:
```bash
python eval/run_eval.py
```

---

## 📄 License
MIT License
