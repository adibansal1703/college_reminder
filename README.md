# College deadline reminder

Watches my college's Telegram group, uses Google Gemini to pick out deadlines, and emails me every new message plus a reminder before each deadline. It runs for free on GitHub Actions.

## How it works

1. A GitHub Actions job signs in to Telegram with my own account, so the group's admins don't need to add a bot. It checks the group every minute. Each job runs for almost 6 hours, then the next one takes over.
2. Gemini 2.5 Flash reads each new message and returns a category, a one-line summary, any deadline and any links. If Gemini is unavailable, keyword rules decide whether the message matters.
3. The job emails each new message straight away, then sends reminders 24 hours and 2 hours before its deadline.
4. Messages and reminders are kept in a SQLite database. The job saves it to this repo so the next job can carry on.

## Keeping the messages private

GitHub Actions is free and unlimited only for public repos, and this job runs all day, so anyone can read what it saves here. With the `DB_ENCRYPTION_KEY` secret set, the job saves only an encrypted copy, `college_reminder.db.enc`, and decrypts it when the next job starts.

- Versions saved before the key was added are still readable in the repo's history.
- If the key is missing or wrong, the job stops instead of starting with an empty database, which would email old messages again. GitHub then emails you that the run failed.
- Keep a copy of the key in a password manager. Without it, nobody can read the saved database, including you.

`test_db_crypto.py` checks this. Run it with `python -m unittest test_db_crypto`.

## Set it up on GitHub

1. Fork this repo. It has to stay public for the free minutes.
2. Under **Settings > Secrets and variables > Actions**, add these secrets:

| Secret | What to put in it |
|---|---|
| `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` | From [my.telegram.org](https://my.telegram.org), under API development tools |
| `TELEGRAM_STRING_SESSION` | Run `python generate_session.py` once on your computer and copy what it prints. It gives full access to your Telegram account, so store it only as a secret. |
| `COLLEGE_GROUP_ID` | The group's ID, such as `-1001234567890`, or its username |
| `GEMINI_API_KEY` | From [Google AI Studio](https://aistudio.google.com/) |
| `SMTP_USER`, `SMTP_PASS` | A Gmail address and an [app password](https://myaccount.google.com/apppasswords) for it |
| `NOTIFY_EMAIL` | The address that gets the emails |
| `DB_ENCRYPTION_KEY` | A long random password that encrypts the saved database |

3. On the **Actions** tab, enable workflows and run "24/7 College Telegram Reminder Agent" once. After that it starts by itself.

`SMTP_HOST` and `SMTP_PORT` are optional and default to Gmail.

## Run it on your computer

```
python -m venv .venv
.venv\Scripts\activate          # on Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, fill it in, then run `python main.py`. This version listens for new messages as they arrive and keeps its database on your computer. The `Dockerfile`, `render.yaml` and `koyeb.yaml` files run the same version on a server.

## Check the AI's accuracy

`python eval/run_eval.py` runs 12 labelled example messages through the analyzer. It reports recall and precision for important messages, how many categories match, and how often a deadline was found. It doesn't yet check that each deadline's date and time are right. Without `GEMINI_API_KEY`, it tests the keyword rules instead.

## Files

| File | What it does |
|---|---|
| `cron_fetcher.py` | The GitHub Actions job |
| `analyzer.py` | Asks Gemini about each message, with keyword rules as a fallback |
| `notifier.py` | Sends the emails |
| `db.py`, `db_crypto.py` | The database and its encryption |
| `main.py`, `listener.py`, `scheduler.py` | The always-on version for your computer or a server |

MIT licence. See [LICENSE](LICENSE).
