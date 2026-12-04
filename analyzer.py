import json
import logging
from datetime import datetime
from typing import Optional, List
import zoneinfo
from pydantic import BaseModel, Field

try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

from config import config

logger = logging.getLogger(__name__)

class AnalysisResult(BaseModel):
    important: bool = Field(
        description="True if message contains an assignment, exam, fee deadline, schedule change, holiday, or key announcement. Biased towards True if unsure."
    )
    category: str = Field(
        description="One of: assignment | exam | event | fee | holiday | general | noise"
    )
    summary: str = Field(
        description="Concise 1-2 sentence actionable summary of the announcement."
    )
    deadline: Optional[str] = Field(
        default=None,
        description="Extracted ISO 8601 deadline string with timezone offset (+05:30), e.g. 2026-12-10T17:00:00+05:30. Null if no deadline exists."
    )
    links: List[str] = Field(
        default_factory=list,
        description="List of HTTP/HTTPS URLs present in the text."
    )
    confidence: float = Field(
        default=0.85,
        description="Confidence score from 0.0 to 1.0."
    )

PROMPT_TEMPLATE = """You are an intelligent college notification analyzer for a college group in India.
Your job is to analyze incoming messages from college WhatsApp/Telegram groups and extract deadlines, assignments, exams, and notices.

Target Timezone: {timezone}
Today's Date and Time: {current_time}
Message Received Timestamp: {msg_timestamp}

Instructions:
1. Determine if the message is important (assignments, exam schedules, fee reminders, event notices, cancelled classes, deadline extensions).
2. Ignore noise (replies like 'ok sir', 'thank you', generic greeting, empty emojis).
3. IF UNSURE whether a message is important, set "important": true (Recall is more important than precision).
4. Resolve relative date terms (e.g., "tomorrow", "this Friday by 5pm", "next week Monday", "by 10th") into full ISO 8601 timestamps using today's date and time in timezone {timezone}.
5. Extract any URLs or links in the text into the links array.

Message Text:
\"\"\"
{text}
\"\"\"

Output strictly valid JSON matching this schema:
{{
  "important": boolean,
  "category": "assignment" | "exam" | "event" | "fee" | "holiday" | "general" | "noise",
  "summary": "string",
  "deadline": "ISO-8601-string-or-null",
  "links": ["string"],
  "confidence": number
}}
"""

def analyze_message(
    text: str,
    msg_timestamp: Optional[str] = None,
    api_key: Optional[str] = None
) -> AnalysisResult:
    """
    Analyzes Telegram message using Gemini API and extracts structured JSON.
    Falls back gracefully to a safety default if API fails.
    """
    cleaned_text = (text or "").strip()
    if not cleaned_text or len(cleaned_text) < 3:
        return AnalysisResult(
            important=False,
            category="noise",
            summary="Empty or trivial message",
            deadline=None,
            links=[],
            confidence=1.0
        )

    tz_name = config.TIMEZONE or "Asia/Kolkata"
    tz = zoneinfo.ZoneInfo(tz_name)
    now_str = datetime.now(tz).isoformat()
    msg_ts = msg_timestamp or now_str

    prompt = PROMPT_TEMPLATE.format(
        timezone=tz_name,
        current_time=now_str,
        msg_timestamp=msg_ts,
        text=cleaned_text
    )

    client_api_key = api_key or config.GEMINI_API_KEY

    if HAS_GENAI and client_api_key:
        try:
            client = genai.Client(api_key=client_api_key)
            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=AnalysisResult,
                    temperature=0.1
                )
            )
            if response.text:
                result_data = json.loads(response.text)
                return AnalysisResult(**result_data)
        except Exception as e:
            logger.warning(f"Gemini API analysis failed: {e}. Falling back to default.")

    # Fallback heuristic if API is unavailable or throws exception
    # Ensures no important message is lost even when API is down
    keywords = [
        "submit", "assignment", "deadline", "exam", "quiz", "test", "fee", "notice",
        "link", "due", "closed", "holiday", "event", "register", "kal", "manual",
        "class", "lab", "schedule", "meeting", "reminder", "form", "registration",
        "schedule", "cancelled", "room", "room", "tomorrow", "friday", "monday"
    ]
    is_likely_important = any(kw in cleaned_text.lower() for kw in keywords)
    return AnalysisResult(
        important=is_likely_important,
        category="general" if is_likely_important else "noise",
        summary=cleaned_text[:150] + ("..." if len(cleaned_text) > 150 else ""),
        deadline=None,
        links=[],
        confidence=0.5
    )

if __name__ == "__main__":
    sample = "Reminder: Submit DBMS assignment 3 on the portal by tomorrow 5 PM."
    res = analyze_message(sample)
    print("Sample Analysis Result:")
    print(res.model_dump_json(indent=2))
