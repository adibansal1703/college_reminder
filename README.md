<div align="center">

# 🎓 College Telegram Deadline Reminder Agent

**Never miss a college notice again.** An AI agent that watches your college Telegram group, understands every message, and emails you the important details, with automatic reminders before each deadline.

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4?logo=googlegemini&logoColor=white)
![Telethon](https://img.shields.io/badge/Telegram-Telethon-26A5E4?logo=telegram&logoColor=white)
![SQLite](https://img.shields.io/badge/Storage-SQLite-003B57?logo=sqlite&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-POC-orange)

</div>

---

## 📌 Why this exists

College groups are full of noise ("ok sir", "thanks") mixed with critical messages ("Submit DBMS assignment by tomorrow 5 PM"). If you don't use Telegram on your phone, important notices get missed.

This agent solves that:

1. **Listens** to your college group using your own Telegram account (no admin approval needed).
2. **Understands** each message with Gemini 2.5 Flash: category, summary, deadline, links.
3. **Emails** you a rich HTML notification instantly.
4. **Reminds** you 24 hours and 2 hours before every deadline.

> **Design principle: recall over precision.** A false alarm costs you two seconds. A missed deadline costs you marks. Every message is forwarded, and when the AI is unavailable, a keyword heuristic takes over.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **AI classification** | Sorts messages into `assignment`, `exam`, `fee`, `holiday`, `event`, `general`, or `noise` |
| 🗓️ **Deadline resolution** | Converts "tomorrow 5 PM" or "by Friday 4 PM" into ISO 8601 timestamps in `Asia/Kolkata`, using the message's own timestamp as the reference |
| 🔗 **Link extraction** | Pulls portal and form URLs out of the message text |
| 🛟 **Fallback heuristic** | If Gemini is rate limited or offline, keyword rules still classify and forward the message |
| 📧 **Rich HTML emails** | Category badges (`[ASSIGNMENT]`, `[EXAM]`, `[NOTICE]`), highlighted deadline box, and the original message text |
| ⏰ **Smart reminders** | 24h and 2h pre-deadline emails via APScheduler, with past reminders skipped automatically |
| 💾 **Persistent state** | Messages, tasks, and reminder status stored in SQLite, and reminders are restored after a reboot |
| ✏️ **Edit tracking** | Handles `MessageEdited` events, so a changed deadline is re-analyzed |
| 🖼️ **Media handling** | Media-only messages are logged and forwarded as "media received, check Telegram" instead of crashing |
| ☁️ **Headless deployment** | `StringSession` support means no interactive login on servers |
| 📊 **Evaluation harness** | Measures recall, precision, and deadline accuracy on labeled messages |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    TG[("📱 Telegram<br/>College Group")] -->|NewMessage / MessageEdited| L["listener.py<br/>(Telethon)"]
    L -->|pre-filter noise| A["analyzer.py"]
    A -->|structured JSON| G{{"Gemini 2.5 Flash<br/>google-genai + Pydantic"}}
    G -.->|API error / rate limit| H["Keyword heuristic<br/>fallback"]
    G --> D[("db.py<br/>SQLite")]
    H --> D
    D --> N["notifier.py<br/>HTML email via Gmail SMTP"]
    D --> S["scheduler.py<br/>APScheduler"]
    S -->|24h and 2h before deadline| N
    N --> U(["📧 Your inbox"])
```

### Message lifecycle

1. **Receive:** `listener.py` gets a new or edited message from the configured group only.
2. **Pre-filter:** Empty text, emoji-only, and trivial replies are handled cheaply without spending an API call.
3. **Analyze:** `analyzer.py` sends the text, message timestamp, and current date to Gemini, and validates the reply against the `AnalysisResult` Pydantic model. On any failure it falls back to the heuristic and marks the message as important.
4. **Persist:** The raw message, analysis, and any task are saved to SQLite.
5. **Notify:** `notifier.py` sends an instant HTML email.
6. **Schedule:** If a future deadline exists, 24h and 2h reminder jobs are registered.

### Analysis schema

```json
{
  "important": true,
  "category": "assignment",
  "summary": "Submit DBMS assignment 3 on the college portal",
  "deadline": "2026-12-10T17:00:00+05:30",
  "links": ["https://portal.example.edu/submit"],
  "confidence": 0.85
}
```

---

## 📁 Project structure

```
college-reminder/
├── config.py              # Environment loader (python-dotenv)
├── db.py                  # SQLite schema + persistence helpers
├── analyzer.py            # Gemini structured output + heuristic fallback
├── notifier.py            # HTML email formatter + SMTP transport
├── scheduler.py           # AsyncIOScheduler, 24h/2h reminders, DB reload
├── listener.py            # Telethon event handlers
├── main.py                # Async entry point wiring everything together
├── generate_session.py    # One-time StringSession generator
├── eval/
│   ├── run_eval.py        # Recall / precision / deadline accuracy
│   └── test_messages.json # Labeled test messages
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick start (local)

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

Post a test message such as *"Submit lab record by tomorrow 5 PM"* in the group (or have a friend do it) and check your inbox.

---

## 🔐 Environment variables

| Variable | Required | Description |
|---|:---:|---|
| `TELEGRAM_API_ID` | ✅ | Numeric API ID from my.telegram.org |
| `TELEGRAM_API_HASH` | ✅ | API hash from my.telegram.org |
| `TELEGRAM_STRING_SESSION` | ✅ | Token generated by `generate_session.py` |
| `TELEGRAM_GROUP_ID` | ✅ | ID or username of the college group to monitor |
| `GEMINI_API_KEY` | ✅ | Google AI Studio API key |
| `GEMINI_MODEL` | ➖ | Defaults to `gemini-2.5-flash` |
| `SMTP_HOST` | ➖ | Defaults to `smtp.gmail.com` |
| `SMTP_PORT` | ➖ | Defaults to `587` (STARTTLS) |
| `SMTP_USER` | ✅ | Gmail address used to send |
| `SMTP_PASSWORD` | ✅ | Gmail **App Password** (not your normal password) |
| `EMAIL_TO` | ✅ | Address that receives the alerts |
| `TIMEZONE` | ➖ | Defaults to `Asia/Kolkata` |
| `DB_PATH` | ➖ | SQLite file path, defaults to `data/reminders.db` |

> ⚠️ Variable names must match what your `config.py` reads. Adjust this table if you renamed any.

Example `.env.example`:

```env
TELEGRAM_API_ID=1234567
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_STRING_SESSION=your_string_session
TELEGRAM_GROUP_ID=-1001234567890

GEMINI_API_KEY=your_gemini_key
GEMINI_MODEL=gemini-2.5-flash

SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASSWORD=your_16_char_app_password
EMAIL_TO=you@gmail.com

TIMEZONE=Asia/Kolkata
DB_PATH=data/reminders.db
```

---

## ☁️ 24/7 deployment

The agent keeps a persistent Telegram connection open, so it needs an **always-on process**. Serverless platforms (Vercel, Netlify) will not work.

### Option A: Docker (recommended)

Works on any VPS, a Raspberry Pi, or a cloud VM (for example an Oracle Cloud or Google Cloud free-tier VM).

```bash
# On the server
git clone https://github.com/<your-username>/college-reminder.git
cd college-reminder
cp .env.example .env && nano .env      # fill in credentials

docker compose up -d --build
docker compose logs -f                  # watch it run
```

Example `docker-compose.yml`:

```yaml
services:
  agent:
    build: .
    container_name: college-reminder
    restart: unless-stopped
    env_file: .env
    volumes:
      - ./data:/app/data      # keeps SQLite (tasks + reminders) across restarts
```

Useful commands:

```bash
docker compose restart          # restart the agent
docker compose down             # stop it
docker compose pull && docker compose up -d --build   # update
```

### Option B: Google Cloud Shell (for quick testing)

```bash
git clone https://github.com/<your-username>/college-reminder.git
cd college-reminder
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
nano .env                       # paste credentials
nohup python main.py > agent.log 2>&1 &
tail -f agent.log
```

> ⚠️ **Cloud Shell is not truly 24/7.** Sessions are ephemeral, time out when idle, and can be recycled, so it's good for trying the project out. For continuous operation use a VM with Docker (Option A) or `systemd`.

### Option C: `systemd` on a Linux VM

```ini
# /etc/systemd/system/college-reminder.service
[Unit]
Description=College Telegram Deadline Reminder Agent
After=network-online.target

[Service]
WorkingDirectory=/home/ubuntu/college-reminder
ExecStart=/home/ubuntu/college-reminder/.venv/bin/python main.py
Restart=always
RestartSec=10
User=ubuntu

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now college-reminder
journalctl -u college-reminder -f
```

### After a reboot

On startup `scheduler.py` reloads all pending tasks from SQLite and re-registers future reminders, so a restart never loses your deadlines. Make sure the database file lives on a persistent volume.

---

## 📊 Evaluation

Accuracy matters more than a good-looking demo. The `eval/` folder lets you measure how well the agent performs on **your own group's** messages.

### Run it

```bash
python eval/run_eval.py
```

### Test set format (`eval/test_messages.json`)

```json
[
  {
    "text": "Submit DBMS assignment 3 by 12 Dec, 5 PM",
    "received_at": "2026-12-04T10:15:00+05:30",
    "expected_important": true,
    "expected_deadline": "2026-12-12T17:00:00+05:30"
  },
  {
    "text": "ok sir",
    "received_at": "2026-12-04T10:16:00+05:30",
    "expected_important": false,
    "expected_deadline": null
  }
]
```

Aim for **40 to 50 real messages** covering absolute dates, relative dates, Hinglish, link-only messages, no-deadline notices, and plain noise.

### Metrics

| Metric | Meaning | POC target |
|---|---|:---:|
| **Recall** | Of truly important messages, how many were flagged? | ≥ 90% |
| **Precision** | Of messages flagged important, how many truly were? | informational |
| **Deadline accuracy** | Extracted deadline matches the expected one | ≥ 80% |
| **Alert latency** | Message posted → email received | < 2 min |

### Benchmark results

Fill this in after running the harness on your own labeled data.

| Run | Messages | Recall | Precision | Deadline accuracy | Notes |
|---|:---:|:---:|:---:|:---:|---|
| Baseline prompt | — | — | — | — | |
| After prompt tuning | — | — | — | — | |
| Fallback heuristic only | — | — | — | — | Gemini disabled |

### Tips for improving results

- Add 4 to 5 few-shot examples from your real group to the prompt.
- Keep the instruction **"if unsure, mark important"** to favor recall.
- Always pass the message timestamp so relative dates resolve correctly.
- Inspect every miss in the eval output and turn it into a new test case.

---

## 🧪 Test checklist

- [ ] Absolute date ("Submit by 12 Dec, 5 PM")
- [ ] Relative date ("tomorrow morning", "by Friday 4 PM")
- [ ] Important but no deadline ("Class cancelled today")
- [ ] Noise ("ok sir", "thank you")
- [ ] Link-only message
- [ ] Edited message that changes a deadline
- [ ] Reply to an older message
- [ ] Hinglish / mixed-language text
- [ ] Image or PDF only
- [ ] Gemini API down or rate limited (should still forward the raw message)
- [ ] Restart the process and confirm pending reminders still fire

---

## 🛡️ Security and privacy

- **Never commit** `.env` or your `TELEGRAM_STRING_SESSION`. The session string is equivalent to logging into your Telegram account. Add them to `.gitignore`.
- Use the agent as **read-only**. It never posts to the group.
- Use a Gmail **App Password**, not your real password.
- Group messages are sent to the Gemini API for analysis. Review Google's data-use terms for your API tier, and avoid using this on groups that share sensitive personal information.
- If you suspect the session leaked, revoke it from Telegram → *Settings → Devices*.

---

## 🧯 Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| No messages appear | Wrong `TELEGRAM_GROUP_ID`, or your account isn't in the group |
| `SessionPasswordNeededError` | Your account has 2FA enabled, so enter the cloud password in `generate_session.py` |
| Gmail login fails | Use an App Password and make sure 2-Step Verification is on |
| Deadlines are off by hours | Check `TIMEZONE` and that the message timestamp is passed to the prompt |
| Reminders missing after reboot | The SQLite file isn't on a persistent volume |
| Gemini `429` errors | Rate limit hit, and the fallback heuristic keeps forwarding messages in the meantime |

---

## 🗺️ Roadmap

- [ ] Read images and PDFs with Gemini multimodal input
- [ ] "Mark as done" reply command to stop reminders
- [ ] Daily morning digest of pending tasks
- [ ] Phone push notifications via ntfy.sh
- [ ] WhatsApp / SMS delivery
- [ ] Streamlit dashboard for tasks and stats
- [ ] Daily "still alive" heartbeat email

---

## 🤝 Contributing

Issues and pull requests are welcome. If you add test messages to `eval/test_messages.json`, please remove names and any personal information first.

## 📄 License

Released under the [MIT License](LICENSE).

---

<div align="center">

Built to make sure no deadline slips by. ⏰

</div>
