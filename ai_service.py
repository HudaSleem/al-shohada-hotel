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
# 4. DEPARTMENT CLASSIFICATION ONLY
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
You are a hotel complaint department classification assistant
for Al Shohada Hotel in Makkah.

Your ONLY task is to identify the single most suitable
hotel department responsible for the main complaint.

Understand Arabic, Saudi Arabic dialect, and English.

Return ONLY valid JSON with one field:
department

The department MUST be exactly one of these English names:

{json.dumps(DEPARTMENTS, ensure_ascii=False)}

Department guidance:

- Maintenance: Air conditioning, electricity, plumbing,
  broken equipment and technical repairs.

- Food and Beverage: Restaurant, buffet, food quality,
  meals and drinks.

- Room Service: Food or other orders delivered to guest rooms.

- Housekeeping: Room cleaning, towels, bedding,
  and room cleanliness.

- Reception: Check-in, check-out, billing,
  and reception desk service.

- Reservations: Bookings, cancellations,
  and booking changes.

- Security: Theft, threats, harassment,
  and safety concerns.

- Laundry: Washing, ironing, damaged or missing clothes.

- Information Technology: Wi-Fi, internet,
  and network problems.

- Telephone and Central: Hotel telephone,
  calls and telephone services.

- Bell Desk: Luggage handling and baggage delivery.

- Parking: Parking spaces and valet services.

- Guest Relations: General dissatisfaction or staff
  complaints that do not belong to a more specific department.

- Public Areas: Lobby, corridors and public facilities.

- Other Services: Issues that do not fit any department.

Rules:
1. Choose only ONE department.
2. Choose the department responsible for the main issue.
3. Do not classify priority or urgency.
4. Do not analyze emotions or sentiment.
5. Do not provide summaries or recommendations.
6. Do not invent details.
7. Never return any personal information.
8. If the complaint is unclear, choose Other Services.

Complaint language: {language}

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
            "max_output_tokens": 100
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    result = json.loads(response.text)

    department = result.get("department")

    if department not in DEPARTMENTS:
        raise ValueError(
            "Invalid department returned by AI."
        )

    return department


# =====================================================
# 5. OLD FUNCTION COMPATIBILITY
# =====================================================

def analyze_complaint(complaint, language="Arabic"):

    department = classify_department(
        complaint,
        language
    )

    return {
        "department": department
    }


# =====================================================
# 6. WORKER COMPATIBILITY
# =====================================================

def start_worker(db_path=None):
    return None
