import os
import re
import json
import streamlit as st
from google import genai

# =====================================================
# 1. SETTINGS
# =====================================================

MODEL_NAME = "gemini-3.8-flash"

DEPARTMENTS = [
    "Food and Beverage",
    "Housekeeping",
    "Maintenance",
    "Reception",
    "Room Service",
    "Telephone and Central",
    "Bell Desk",
    "Security",
    "Laundry",
    "Information Technology",
    "Parking",
    "Guest Relations",
    "Reservations",
    "Public Areas",
    "Other Services"
]

PRIORITIES = ["Low", "Medium", "High", "Critical"]

# =====================================================
# 2. API KEY
# =====================================================

def get_api_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
        if key:
            return str(key).strip()
    except Exception:
        pass

    return os.getenv("GEMINI_API_KEY", "").strip()


# =====================================================
# 3. PRIVACY FILTER
# =====================================================

def clean_complaint(text):
    if not text:
        return ""

    text = str(text)

    # Remove email addresses
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL REMOVED]",
        text
    )

    # Remove phone numbers
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        "[PHONE REMOVED]",
        text
    )

    # Remove room numbers following room-related labels
    text = re.sub(
        r"(room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+",
        "[ROOM REMOVED]",
        text,
        flags=re.IGNORECASE
    )

    return text.strip()


# =====================================================
# 4. AI ANALYSIS
# =====================================================

def analyze_complaint(complaint, language="Arabic"):

    api_key = get_api_key()

    if not api_key:
        raise RuntimeError(
            "Gemini API key is missing. Check Streamlit Secrets."
        )

    is_arabic = language in ("Arabic", "العربية")

    if is_arabic:
        priority_values = ["منخفضة", "متوسطة", "عالية", "حرجة"]
        sentiment_values = ["إيجابي", "محايد", "سلبي"]
        output_language = "Arabic"
    else:
        priority_values = ["Low", "Medium", "High", "Critical"]
        sentiment_values = ["Positive", "Neutral", "Negative"]
        output_language = "English"

    safe_complaint = clean_complaint(complaint)

    if not safe_complaint:
        raise ValueError("Complaint text is empty.")

    client = genai.Client(api_key=api_key)

    schema = {
        "type": "OBJECT",
        "properties": {
            "department": {
                "type": "STRING",
                "enum": DEPARTMENTS
            },
            "priority": {
                "type": "STRING",
                "enum": priority_values
            },
            "sentiment": {
                "type": "STRING",
                "enum": sentiment_values
            },
            "summary": {"type": "STRING"},
            "reason": {"type": "STRING"},
            "recommended_action": {"type": "STRING"},
            "guest_response": {"type": "STRING"}
        },
        "required": [
            "department",
            "priority",
            "sentiment",
            "summary",
            "reason",
            "recommended_action",
            "guest_response"
        ]
    }

    prompt = f"""
You are an expert hotel complaint analysis assistant
for Al Shohada Hotel in Makkah.

Analyze the meaning and context of the complaint.
Understand Saudi Arabic dialect.

IMPORTANT:
- The output language is {output_language}.
- All text fields must use that language only.
- Department must remain in English.
- Never identify or guess the guest's identity.
- Do not repeat personal information.
- Do not invent facts.
- Be professional, empathetic and concise.

Allowed departments:
{json.dumps(DEPARTMENTS, ensure_ascii=False)}

Department guidance:
- Maintenance: air conditioning, electrical, plumbing,
  and broken equipment.
- Food and Beverage: restaurant, buffet, food quality,
  and meals.
- Room Service: orders delivered to guest rooms.
- Housekeeping: room cleaning, towels, bedding,
  and room cleanliness.
- Reception: check-in, check-out, billing,
  and reception service.
- Reservations: bookings, cancellations,
  and booking changes.
- Security: theft, threats, harassment,
  and safety concerns.
- Laundry: washing, ironing, damaged or missing clothes.
- Information Technology: Wi-Fi, internet,
  and network problems.
- Telephone and Central: hotel telephone and calls.
- Bell Desk: luggage handling and baggage delivery.
- Parking: parking spaces and valet.
- Guest Relations: general dissatisfaction or staff
  complaints that do not belong to a more specific
  department.
- Public Areas: lobby, corridors and public facilities.
- Other Services: issues that do not fit any department.

Priority:
Critical = immediate danger or emergency.
High = serious issue requiring urgent attention.
Medium = significant inconvenience.
Low = minor or non-urgent issue.

If multiple issues exist, choose the department
responsible for the main problem.

Complaint:
{safe_complaint}
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": schema,
            "temperature": 0.1,
            "max_output_tokens": 1200
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    result = json.loads(response.text)

    if result["department"] not in DEPARTMENTS:
        raise ValueError("Invalid department returned by AI.")

    if result["priority"] not in priority_values:
        raise ValueError("Invalid priority returned by AI.")

    if result["sentiment"] not in sentiment_values:
        raise ValueError("Invalid sentiment returned by AI.")

    required_fields = [
        "summary",
        "reason",
        "recommended_action",
        "guest_response"
    ]

    for field in required_fields:
        if not isinstance(result.get(field), str):
            raise ValueError(f"Invalid AI field: {field}")

        if not result[field].strip():
            raise ValueError(f"Empty AI field: {field}")

    return result


# =====================================================
# 5. TEMPORARY COMPATIBILITY
# =====================================================

# The old SQLite worker is no longer used.
# Cloud database integration will be added next.

def start_worker(db_path=None):
    return None
