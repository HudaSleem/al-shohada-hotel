import os
import re
import json
import time
import streamlit as st
from google import genai


# =====================================================
# SETTINGS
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


# =====================================================
# API KEY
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
# PRIVACY FILTER
# =====================================================

def clean_complaint(text):

    if not text:
        return ""

    text = str(text)

    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL REMOVED]",
        text
    )

    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        "[PHONE REMOVED]",
        text
    )

    text = re.sub(
        r"(room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+",
        "[ROOM REMOVED]",
        text,
        flags=re.IGNORECASE
    )

    return text.strip()


# =====================================================
# JSON RESPONSE PARSER
# =====================================================

def parse_department_response(response):

    # Try structured response first
    parsed = getattr(response, "parsed", None)

    if isinstance(parsed, dict):
        department = parsed.get("department")
        if department in DEPARTMENTS:
            return department

    # Read normal text response
    raw_text = getattr(response, "text", None)

    if not raw_text or not str(raw_text).strip():
        raise ValueError("Gemini returned an empty response.")

    raw_text = str(raw_text).strip()

    # Remove Markdown code fences if present
    raw_text = re.sub(
        r"^```(?:json)?\s*",
        "",
        raw_text,
        flags=re.IGNORECASE
    )

    raw_text = re.sub(
        r"\s*```$",
        "",
        raw_text
    ).strip()

    # Extract JSON object if extra text exists
    start = raw_text.find("{")
    end = raw_text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError(
            "Gemini response does not contain a complete JSON object."
        )

    json_text = raw_text[start:end + 1]

    result = json.loads(json_text)

    department = result.get("department")

    if department not in DEPARTMENTS:
        raise ValueError(
            f"Invalid department returned: {department}"
        )

    return department


# =====================================================
# DEPARTMENT CLASSIFICATION
# =====================================================

def classify_department(complaint, language="Arabic"):

    api_key = get_api_key()

    if not api_key:
        raise RuntimeError(
            "Gemini API key is missing. Check Streamlit Secrets."
        )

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
            }
        },
        "required": ["department"]
    }

    prompt = f"""
You classify hotel complaints for Al Shohada Hotel in Makkah.

Your ONLY task is to select the single most suitable department.

Understand Arabic, Saudi Arabic dialect, and English.

Return exactly one JSON object:
{{"department": "Department Name"}}

Choose exactly one department from this list:

{json.dumps(DEPARTMENTS, ensure_ascii=False)}

Guidance:

- Maintenance: Air conditioning, electricity, plumbing,
  broken equipment and repairs.
- Food and Beverage: Restaurant, buffet, food quality,
  meals and drinks.
- Room Service: Food or other orders delivered to guest rooms.
- Housekeeping: Room cleaning, towels, bedding and cleanliness.
- Reception: Check-in, check-out, billing and reception desk.
- Reservations: Bookings, cancellations and booking changes.
- Security: Theft, threats, harassment and safety concerns.
- Laundry: Washing, ironing, damaged or missing clothes.
- Information Technology: Wi-Fi, internet and network problems.
- Telephone and Central: Hotel telephone and calls.
- Bell Desk: Luggage handling and baggage delivery.
- Parking: Parking spaces and valet services.
- Guest Relations: General dissatisfaction not belonging
  to a more specific department.
- Public Areas: Lobby, corridors and public facilities.
- Other Services: Issues that do not fit another department.

Rules:
1. Select only ONE department.
2. Do not classify priority or urgency.
3. Do not analyze sentiment.
4. Do not provide summaries or recommendations.
5. Do not invent details.
6. If unclear, choose Other Services.
7. Return valid JSON only.

Complaint language: {language}

Complaint:
{safe_complaint}
"""

    last_error = None

    # Four attempts, including malformed or empty responses
    for attempt in range(4):

        try:

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": schema,
                    "temperature": 0.1,
                    "max_output_tokens": 150
                }
            )

            department = parse_department_response(response)

            return department

        except Exception as error:

            last_error = error
            error_text = str(error).lower()

            retryable = isinstance(
                error,
                (ValueError, json.JSONDecodeError)
            ) or any(
                marker in error_text
                for marker in (
                    "503",
                    "unavailable",
                    "high demand",
                    "429",
                    "resource_exhausted",
                    "500",
                    "502",
                    "504",
                    "timeout",
                    "internal"
                )
            )

            if not retryable:
                raise

            if attempt < 3:
                time.sleep(2 ** (attempt + 1))

    raise RuntimeError(
        f"Department classification failed after 4 attempts: {last_error}"
    )


# =====================================================
# COMPATIBILITY
# =====================================================

def analyze_complaint(complaint, language="Arabic"):

    return {
        "department": classify_department(
            complaint,
            language
        )
    }


def start_worker(db_path=None):
    return None
