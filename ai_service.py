import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Pretrained Multilingual Zero-Shot Machine Learning Model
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

# Detailed descriptions help the AI distinguish hotel departments.

DEPARTMENT_LABELS = {

    "Maintenance": (
        "hotel maintenance and repair problems such as "
        "broken air conditioners, electrical failures, "
        "plumbing, water leaks, damaged bathrooms, "
        "broken doors, lights, and room facilities"
    ),

    "Reception": (
        "front desk and reception problems during hotel stay "
        "such as check in, check out, room keys, payment, "
        "billing, reception staff, and front desk service"
    ),

    "Parking": (
        "hotel parking and vehicle problems such as "
        "finding a parking space, valet service, "
        "car access, and parking availability"
    ),

    "Food and Beverage": (
        "hotel restaurant and buffet problems involving "
        "dining inside the restaurant, food taste, food quality, "
        "food cleanliness, breakfast, dinner, beverages, "
        "restaurant staff, and buffet service"
    ),

    "Room Service": (
        "problems with items or food requested for delivery "
        "directly to the guest hotel room such as room food orders, "
        "water, towels, pillows, blankets, amenities, "
        "and delayed room delivery"
    ),

    "Telephone and Central": (
        "hotel room telephone and operator problems such as "
        "broken room phones, calls to the hotel operator, "
        "unanswered calls, and wake up call service"
    ),

    "Bell Desk": (
        "hotel luggage and baggage service problems such as "
        "delayed luggage delivery, missing suitcases, "
        "luggage collection, luggage storage, "
        "and bellboy assistance"
    ),

    "Laundry": (
        "hotel laundry and clothing service problems such as "
        "washing clothes, ironing, missing garments, "
        "delayed laundry, damaged clothes, "
        "and laundry collection or delivery"
    ),

    "Information Technology": (
        "hotel technology and digital service problems such as "
        "WiFi, internet connection, computer systems, "
        "hotel software, printers, and technical network issues"
    ),

    "Guest Relations": (
        "hotel guest satisfaction and customer relations problems "
        "such as complaints about staff behavior, poor experience, "
        "unfair treatment, dissatisfaction, compensation requests, "
        "and requests to speak with hotel management"
    ),

    "Reservations": (
        "hotel booking and reservation problems such as "
        "room booking, reservation confirmation, cancellation, "
        "booking dates, room availability before arrival, "
        "and reservation changes"
    )
}

UNCLEAR_LABEL = (
    "a vague or unclear complaint that does not describe "
    "a specific hotel problem or service"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic Text Normalization
# =========================================================

def normalize_text(value):

    if value is None:
        return ""

    text = unicodedata.normalize(
        "NFKC",
        str(value)
    ).lower().strip()

    # Remove Arabic diacritics.
    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    text = text.replace("ـ", "")

    # Normalize Arabic letters.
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

    # Convert Arabic and Persian numbers to English numbers.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Remove unnecessary symbols and repeated spaces.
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

    # Remove email addresses.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    # Remove phone numbers.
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
    # The model predicts a department without hotel-specific training.

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Classification and Confidence Scores
# =========================================================

def analyze_complaint(complaint, language="Arabic"):

    text = clean_complaint(complaint)

    if not text or len(text.split()) < 2:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    model = get_classifier()

    # Ask the AI to compare the complaint with all department descriptions.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    predictions = []

    # Convert the AI labels into the actual hotel department names.
    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = NEEDS_REVIEW

        for name, description in DEPARTMENT_LABELS.items():

            if label == description:
                department = name
                break

        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "label": label
        })

    # The first result is the department with the highest AI score.
    best = predictions[0]

    # Return the prediction and its confidence score.
    return {
        "department": best["department"],
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


def get_department_scores(complaint):

    result = analyze_complaint(complaint)

    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    for prediction in result["top_predictions"]:

        department = prediction["department"]

        if department in scores:

            scores[department] = prediction["confidence"]

    return scores


def classify_department(complaint, language="Arabic"):

    result = analyze_complaint(
        complaint,
        language
    )

    return result["department"]


# Compatibility function for the existing application.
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

        result = analyze_complaint(complaint)

        print("\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])

        print("Top Predictions:")

        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    print("=" * 60)
