import sqlite3
import requests
import json
import threading
import time
from pathlib import Path

OLLAMA_URL = "http://127.0.0.1:11434/api/chat"
OLLAMA_MODEL = "qwen2.5:3b"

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

_threads = {}
_lock = threading.Lock()


def ensure_ai_columns(db_path):
    conn = sqlite3.connect(str(db_path), timeout=30)
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT,
                guest_name TEXT,
                mobile TEXT,
                room TEXT,
                room_number TEXT,
                language TEXT,
                complaint TEXT,
                department TEXT,
                priority TEXT,
                sentiment TEXT,
                summary TEXT,
                reason TEXT,
                recommended_action TEXT,
                guest_response TEXT,
                status TEXT DEFAULT 'New',
                assigned_to TEXT,
                manager_notes TEXT,
                updated_at TEXT,
                complaint_ref TEXT,
                image_path TEXT,
                ai_status TEXT DEFAULT 'Pending',
                analysis_error TEXT
            )
        """)

        columns = {
            row[1] for row in conn.execute(
                "PRAGMA table_info(complaints)"
            ).fetchall()
        }

        additions = {
            "complaint_ref": "TEXT",
            "image_path": "TEXT",
            "reason": "TEXT",
            "ai_status": "TEXT DEFAULT 'Pending'",
            "analysis_error": "TEXT"
        }

        for name, definition in additions.items():
            if name not in columns:
                conn.execute(
                    f"ALTER TABLE complaints ADD COLUMN {name} {definition}"
                )

        conn.commit()
    finally:
        conn.close()

def analyze_complaint(complaint, language):
    is_arabic = language in ("Arabic", "العربية")

    if is_arabic:
        output_language = "Arabic"
        priority_values = ["منخفضة", "متوسطة", "عالية", "حرجة"]
        sentiment_values = ["إيجابي", "محايد", "سلبي"]
    else:
        output_language = "English"
        priority_values = ["Low", "Medium", "High", "Critical"]
        sentiment_values = ["Positive", "Neutral", "Negative"]

    schema = {
        "type": "object",
        "properties": {
            "department": {
                "type": "string",
                "enum": DEPARTMENTS
            },
            "priority": {
                "type": "string",
                "enum": priority_values
            },
            "sentiment": {
                "type": "string",
                "enum": sentiment_values
            },
            "summary": {"type": "string"},
            "reason": {"type": "string"},
            "recommended_action": {"type": "string"},
            "guest_response": {"type": "string"}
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

    if is_arabic:
        language_instruction = """
IMPORTANT LANGUAGE RULE:
The guest selected Arabic.

Write ALL text fields in clear, natural Arabic only.
Do not use English words or English sentences.
This applies to:
- priority
- sentiment
- summary
- reason
- recommended_action
- guest_response

The department field is the ONLY exception:
It MUST remain in English and MUST exactly match one
of the allowed department names.

Do not mix Arabic and English in any text field.
"""
    else:
        language_instruction = """
IMPORTANT LANGUAGE RULE:
The guest selected English.

Write ALL text fields in English only.
Do not use Arabic words or Arabic sentences.

The department field must remain in English and exactly
match one of the allowed department names.
Do not mix languages.
"""

    prompt = f"""
You are an expert hotel complaint analysis AI
for Al Shohada Hotel.

Analyze the actual meaning and context of the complaint.
Understand Saudi Arabic dialect when applicable.
Do not classify using isolated keywords.

{language_instruction}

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
- Telephone and Central: hotel telephone,
  central and call transfers.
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
Do not invent facts.
Write a useful, professional and empathetic response
to the guest.

Complaint:
{complaint}
"""

    payload = {
        "model": OLLAMA_MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "Analyze hotel complaints. "
                    "Follow the requested output language exactly. "
                    "Return valid JSON only."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        "format": schema,
        "stream": False,
        "options": {"temperature": 0.1}
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=180
    )
    response.raise_for_status()

    content = response.json()["message"]["content"]
    result = json.loads(content)

    if result["department"] not in DEPARTMENTS:
        raise ValueError("AI returned an unknown department.")

    if result["priority"] not in priority_values:
        raise ValueError("AI returned an invalid priority.")

    if result["sentiment"] not in sentiment_values:
        raise ValueError("AI returned an invalid sentiment.")

    text_fields = [
        "summary",
        "reason",
        "recommended_action",
        "guest_response"
    ]

    for field in text_fields:
        if not isinstance(result.get(field), str) or not result[field].strip():
            raise ValueError(f"AI returned an empty field: {field}")

    return result
def process_next_complaint(db_path):
    conn = sqlite3.connect(str(db_path), timeout=30)
    conn.row_factory = sqlite3.Row

    try:
        conn.execute("BEGIN IMMEDIATE")

        row = conn.execute("""
            SELECT id, complaint, language
            FROM complaints
            WHERE ai_status = 'Pending'
            ORDER BY id ASC
            LIMIT 1
        """).fetchone()

        if row is None:
            conn.commit()
            return False

        complaint_id = row["id"]

        conn.execute("""
            UPDATE complaints
            SET ai_status = 'Analyzing',
                analysis_error = NULL
            WHERE id = ?
        """, (complaint_id,))

        conn.commit()

        result = None
        error_message = None

        for attempt in range(3):
            try:
                result = analyze_complaint(
                    row["complaint"] or "",
                    row["language"] or "Arabic"
                )
                break
            except Exception as error:
                error_message = str(error)
                time.sleep(2)

        if result is not None:
            conn.execute("""
                UPDATE complaints
                SET department = ?,
                    priority = ?,
                    sentiment = ?,
                    summary = ?,
                    reason = ?,
                    recommended_action = ?,
                    guest_response = ?,
                    ai_status = 'Completed',
                    analysis_error = NULL,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                result["department"],
                result["priority"],
                result["sentiment"],
                result["summary"],
                result["reason"],
                result["recommended_action"],
                result["guest_response"],
                complaint_id
            ))
        else:
            conn.execute("""
                UPDATE complaints
                SET ai_status = 'Failed',
                    analysis_error = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (error_message or "Unknown error", complaint_id))

        conn.commit()
        return True

    finally:
        conn.close()


def worker_loop(db_path):
    while True:
        try:
            processed = process_next_complaint(db_path)
            if not processed:
                time.sleep(2)
        except Exception:
            time.sleep(5)


def start_worker(db_path):
    path = str(Path(db_path).resolve())

    with _lock:
        current = _threads.get(path)

        if current is not None and current.is_alive():
            return

        ensure_ai_columns(path)

        thread = threading.Thread(
            target=worker_loop,
            args=(path,),
            daemon=True
        )
        thread.start()
        _threads[path] = thread