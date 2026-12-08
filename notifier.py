import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, List
from config import config

logger = logging.getLogger(__name__)

def send_email_notification(
    subject: str,
    body_text: str,
    body_html: Optional[str] = None,
    to_email: Optional[str] = None
) -> bool:
    """
    Sends a rich MIME HTML/Text email via SMTP (e.g. Gmail App Password).
    """
    recipient = to_email or config.NOTIFY_EMAIL or config.SMTP_USER
    if not config.SMTP_USER or not config.SMTP_PASS or not recipient:
        logger.warning(
            f"SMTP configuration incomplete! SMTP_USER={config.SMTP_USER}, "
            f"SMTP_PASS={'[SET]' if config.SMTP_PASS else '[MISSING]'}, "
            f"NOTIFY_EMAIL={recipient}. Email skipped."
        )
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"College Reminder Agent <{config.SMTP_USER}>"
        msg["To"] = recipient
        msg["Subject"] = subject

        # Attach Plain Text part
        msg.attach(MIMEText(body_text, "plain", "utf-8"))

        # Attach HTML part if provided
        if body_html:
            msg.attach(MIMEText(body_html, "html", "utf-8"))

        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASS)
            server.send_message(msg)

        logger.info(f"Email notification successfully sent to {recipient}: '{subject}'")
        return True
    except Exception as e:
        logger.error(f"Failed to send email notification to {recipient}: {e}")
        return False

def format_message_html(
    sender_name: str,
    title: str,
    category: str,
    deadline: Optional[str],
    original_text: str,
    links: List[str],
    is_important: bool
) -> str:
    """Builds a responsive, clean HTML email template."""
    badge_color = "#e53e3e" if is_important else "#3182ce"
    category_upper = category.upper() if category else "GENERAL"
    deadline_display = deadline if deadline else "No explicit deadline"
    links_html = "".join([f'<li><a href="{link}" target="_blank">{link}</a></li>' for link in links]) if links else "<i>None</i>"

    return f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8">
      <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background-color: #f7fafc; color: #2d3748; margin: 0; padding: 20px; }}
        .card {{ background-color: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0; max-width: 600px; margin: 0 auto; overflow: hidden; box-shadow: 0 4px 6px rgba(0,0,0,0.05); }}
        .header {{ background-color: #2b6cb0; color: #ffffff; padding: 16px 20px; font-size: 18px; font-weight: bold; }}
        .content {{ padding: 20px; }}
        .badge {{ display: inline-block; background-color: {badge_color}; color: #ffffff; padding: 4px 10px; border-radius: 4px; font-size: 12px; font-weight: bold; text-transform: uppercase; margin-bottom: 12px; }}
        .summary {{ font-size: 16px; font-weight: bold; color: #1a202c; margin-bottom: 16px; line-height: 1.4; }}
        .deadline-box {{ background-color: #fffaf0; border-left: 4px solid #dd6b20; padding: 12px; margin-bottom: 16px; font-weight: bold; color: #9c4221; }}
        .message-box {{ background-color: #edf2f7; border-radius: 6px; padding: 14px; font-size: 14px; white-space: pre-wrap; word-break: break-word; color: #4a5568; margin-bottom: 16px; }}
        .meta {{ font-size: 12px; color: #a0aec0; margin-top: 20px; border-top: 1px solid #e2e8f0; padding-top: 12px; }}
      </style>
    </head>
    <body>
      <div class="card">
        <div class="header">📚 College Telegram Notification</div>
        <div class="content">
          <span class="badge">{category_upper}</span>
          <div class="summary">{title}</div>

          {"<div class='deadline-box'>⏰ DEADLINE: " + deadline_display + "</div>" if deadline else ""}

          <p><strong>Original Message from {sender_name}:</strong></p>
          <div class="message-box">{original_text}</div>

          <p><strong>Links Extracted:</strong></p>
          <ul>{links_html}</ul>

          <div class="meta">Received from College Group • Automated Agent</div>
        </div>
      </div>
    </body>
    </html>
    """

def notify_new_task(
    title: str,
    category: str,
    deadline: Optional[str],
    original_text: str,
    links: list = None,
    sender_name: str = "College Group",
    is_important: bool = True
) -> bool:
    """Dispatches email notification for processed college group message."""
    category_prefix = f"[{category.upper()}]" if category else "[COLLEGE]"
    subject = f"{'🚨 ' if is_important else '📩 '}{category_prefix} {title[:60]}"

    text_body = (
        f"Category: {category}\n"
        f"Summary: {title}\n"
        f"Deadline: {deadline or 'None'}\n"
        f"Sender: {sender_name}\n\n"
        f"Original Message:\n{original_text}\n\n"
        f"Links: {', '.join(links) if links else 'None'}"
    )

    html_body = format_message_html(
        sender_name=sender_name,
        title=title,
        category=category,
        deadline=deadline,
        original_text=original_text,
        links=links or [],
        is_important=is_important
    )

    return send_email_notification(subject, text_body, html_body)

def notify_reminder(
    title: str,
    deadline: str,
    hours_remaining: float,
    original_text: str
) -> bool:
    """Sends an urgent reminder email for an upcoming deadline."""
    subject = f"⏰ URGENT DEADLINE: {title[:50]} ({int(hours_remaining)}h left)"
    text_body = (
        f"TIME REMAINING: ~{hours_remaining:.1f} hours\n"
        f"Deadline: {deadline}\n"
        f"Summary: {title}\n\n"
        f"Original Message:\n{original_text}"
    )

    html_body = f"""
    <div style="font-family: sans-serif; padding: 20px; background-color: #fff5f5; border-radius: 8px; border: 1px solid #feb2b2;">
      <h2 style="color: #c53030;">⏰ URGENT DEADLINE REMINDER</h2>
      <p style="font-size: 18px; font-weight: bold; color: #9b2c2c;">{title}</p>
      <div style="background: #e53e3e; color: white; padding: 10px; font-size: 16px; font-weight: bold; border-radius: 4px;">
        Deadline: {deadline} (~{hours_remaining:.1f} hours remaining)
      </div>
      <p style="margin-top: 15px;"><strong>Details:</strong></p>
      <div style="background: white; padding: 12px; border-radius: 4px; white-space: pre-wrap;">{original_text}</div>
    </div>
    """

    return send_email_notification(subject, text_body, html_body)

if __name__ == "__main__":
    print("Testing HTML Email Notification Module...")
    notify_new_task(
        title="Submit DBMS Lab Assignment 3",
        category="assignment",
        deadline="2026-12-10T17:00:00+05:30",
        original_text="Please submit assignment 3 on moodle before 10th Dec 5 PM.",
        sender_name="DBMS Faculty",
        is_important=True
    )
