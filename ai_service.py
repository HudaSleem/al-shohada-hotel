import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Machine Learning Model
# =========================================================

DEPARTMENTS = [
    "Maintenance",
    "Reception",
    "Parking",
    "Food and Beverage",
    "Room Service",
    "Telephone and Central",
    "Bell Desk",
    "Laundry",
    "Information Technology",
    "Guest Relations",
    "Reservations"
]

NEEDS_REVIEW = "Needs Review"

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"

# Department descriptions used by the AI model.
# Each description explains the type of complaint handled
# by that hotel department.

DEPARTMENT_LABELS = {
    "Maintenance": (
        "a hotel maintenance complaint about broken equipment, "
        "air conditioning, electricity, plumbing, bathroom problems, "
        "water leaks, damaged doors, or room repairs"
    ),

    "Reception": (
        "a hotel reception complaint about check in, check out, "
        "front desk staff, room keys, payments, billing, "
        "or reception service"
    ),

    "Parking": (
        "a hotel parking complaint about car parking, valet service, "
        "parking spaces, or vehicle access"
    ),

    "Food and Beverage": (
        "a hotel restaurant, buffet, or dining complaint about "
        "food quality, taste, food cleanliness, restaurant service, "
        "or beverages"
    ),

    "Room Service": (
        "a hotel room service complaint about a guest ordering "
        "food, water, towels, pillows, blankets, cleaning supplies, "
        "or other items delivered to the room"
    ),

    "Telephone and Central": (
        "a hotel telephone or central switchboard complaint about "
        "room telephone problems, operator calls, unanswered calls, "
        "or wake up call service"
    ),

    "Bell Desk": (
        "a hotel bell desk complaint about luggage, suitcases, "
        "baggage delivery, luggage collection, or luggage storage"
    ),

    "Laundry": (
        "a hotel laundry complaint about washing clothes, ironing, "
        "missing clothes, delayed laundry, damaged garments, "
        "or laundry service"
    ),

    "Information Technology": (
        "a hotel information technology complaint about WiFi, "
        "internet connection, computer systems, printers, "
        "software, or digital services"
    ),

    "Guest Relations": (
        "a hotel guest relations complaint about poor guest experience, "
        "staff behavior, dissatisfaction, service quality, "
        "compensation, or requests to speak with management"
    ),

    "Reservations": (
        "a hotel reservation complaint about booking a room, "
        "reservation confirmation, cancellation, room availability, "
        "or changing reservation dates"
    )
}

UNCLEAR_LABEL = (
    "an unclear complaint that does not describe a specific "
    "hotel problem or service"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Text Cleaning
# =========================================================

def normalize_text(value):

    if value is None:
        return ""

    text = unicodedata.normalize(
        "NFKC",
        str(value)
    ).lower().strip()

    # Remove Arabic diacritics and elongation.
    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    text = text.replace("ـ", "")

    # Normalize Arabic letter variations.
    replacements = {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ؤ": "و",
        "ئ": "ي",
        "ة": "ه",
        "ک": "ك",
        "ی": "ي"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    # Convert Arabic and Persian digits to English digits.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Reduce repeated characters and remove extra symbols.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Normalize common Saudi Arabic and hotel expressions.
    replacements = {
        "ابغا": "ابغى",
        "ابي": "ابغى",
        "ابيك": "ابغى",
        "عايز": "ابغى",
        "مويا": "موية",
        "مويه": "موية",
        "مياة": "مياه",
        "وايفاي": "واي فاي",
        "وي فاي": "واي فاي",
        "اسانسير": "مصعد",
        "الاسانسير": "مصعد",
        "اوتيل": "فندق",
        "تواليت": "مرحاض",
        "المرحاض": "مرحاض",
        "مراحيض": "مرحاض",
        "الحمامات": "حمام",
        "حمامات": "حمام",
        "ملايات": "شراشف",
        "الملايات": "شراشف",
        "ملاءات": "شراشف",
        "فوط": "مناشف",
        "فوطه": "منشفه",
        "مخدات": "مخده",
        "وسادات": "مخده",
        "بطانيات": "بطانيه",
        "لمبات": "لمبه",
        "افياش": "فيش",
        "مكيفات": "مكيف",
        "حجوزات": "حجز",
        "ثلاجات": "ثلاجه",
        "مغاسل": "مغسله",
        "حنفيات": "حنفيه",
        "بلاعات": "بلاعه",
        "سيفونات": "سيفون",
        "ريسبشن": "استقبال",
        "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping",
        "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance",
        "مانتننس": "maintenance",
        "روم سيرفس": "room service",
        "رومسيرفس": "room service",
        "لاندري": "laundry",
        "لاندرى": "laundry",
        "باركنق": "parking",
        "باركينج": "parking",
        "سيكيورتي": "security",
        "سكورتي": "security",
        "ريزرفيشن": "reservations",
        "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator",
        "اوبريتور": "operator"
    }

    for old, new in replacements.items():
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    return text


def clean_complaint(text):

    if not text:
        return ""

    text = str(text)

    # Remove email addresses and phone numbers.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    return normalize_text(text)


# =========================================================
# Load the Pretrained AI Model
# =========================================================

@lru_cache(maxsize=1)
def get_classifier():

    # Load the pretrained multilingual zero-shot model.
    # The model can classify complaints without training
    # a new model on a hotel-specific dataset.

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
# =========================================================

def get_department_scores(complaint):

    text = clean_complaint(complaint)

    if not text:
        return {
            department: 0.0
            for department in DEPARTMENTS
        }

    model = get_classifier()

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        for department, description in DEPARTMENT_LABELS.items():

            if label == description:

                scores[department] = float(score)

    return scores


def classify_department(complaint, language="Arabic"):

    text = clean_complaint(complaint)

    if not text:
        return NEEDS_REVIEW

    model = get_classifier()

    # The AI compares the complaint with all department descriptions.
    # The department with the highest score is selected.

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    best_label = result["labels"][0]
    best_score = float(result["scores"][0])

    # If the AI identifies the unclear complaint category,
    # the complaint will be sent for human review.

    if best_label == UNCLEAR_LABEL:
        return NEEDS_REVIEW

    # Find the department that matches the AI prediction.
    for department, description in DEPARTMENT_LABELS.items():

        if best_label == description:
            return department

    return NEEDS_REVIEW


def analyze_complaint(complaint, language="Arabic"):

    department = classify_department(
        complaint,
        language
    )

    return {
        "department": department
    }


# Compatibility function for the existing Streamlit application.
def start_worker(db_path=None):
    return None


# =========================================================
# AI Classification Tests
# =========================================================

if __name__ == "__main__":

    tests = [
        "المكيف ما يبرد",
        "الحمام يحتاج تنظيف",
        "طلبت عشاء للغرفة وما وصل",
        "الواي فاي يفصل",
        "ملابسي ضاعت من المغسلة",
        "ما لقيت موقف لسيارتي",
        "ابغى اغير تاريخ الحجز",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "تلفون الغرفة ما يشتغل",
        "شنطي ما وصلت للغرفة",
        "عندي مشكلة"
    ]

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    print("Loading AI model...")

    get_classifier()

    print("AI model loaded successfully!")

    for complaint in tests:

        predicted = classify_department(complaint)

        print(
            f"Complaint: {complaint}\n"
            f"Predicted Department: {predicted}\n"
        )

    print("=" * 60)
