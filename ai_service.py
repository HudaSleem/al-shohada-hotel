import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - Hugging Face AI Complaint Classification
# Pretrained Multilingual Zero-Shot Model
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"

NEEDS_REVIEW = "Needs Review"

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

# Detailed descriptions help the AI distinguish hotel departments.
DEPARTMENT_LABELS = {
    "Maintenance": (
        "a hotel room repair problem such as broken air conditioning, "
        "electricity, lights, plumbing, leaking water, broken toilet, "
        "damaged furniture, malfunctioning equipment or a room defect"
    ),

    "Reception": (
        "a hotel front desk problem such as check in, check out, "
        "room key, reception service, payment, billing, invoice "
        "or reception employee service"
    ),

    "Parking": (
        "a hotel parking problem such as unavailable parking spaces, "
        "difficulty parking a car, vehicle access, valet parking "
        "or parking attendant service"
    ),

    "Food and Beverage": (
        "a hotel restaurant or buffet problem such as breakfast, "
        "dinner, restaurant food, food quality, taste, cleanliness, "
        "missing restaurant items or dining service"
    ),

    "Room Service": (
        "a guest room service request or delivery problem such as "
        "food delivered to the room, water, towels, pillows, blankets, "
        "toiletries, room amenities or requested items not delivered"
    ),

    "Telephone and Central": (
        "a hotel telephone or operator problem such as a broken room phone, "
        "unanswered calls to the hotel operator, central telephone service "
        "or a wake up call not received"
    ),

    "Bell Desk": (
        "a hotel luggage and baggage handling problem such as suitcases, "
        "bags, luggage delivery, luggage storage, bellboy service "
        "or luggage not brought to the room"
    ),

    "Laundry": (
        "a hotel laundry service problem such as washing clothes, ironing, "
        "missing laundry, damaged clothing, delayed laundry delivery "
        "or clothes not returned"
    ),

    "Information Technology": (
        "a hotel technology problem such as WiFi, internet connection, "
        "network access, computer, printer, software, electronic system "
        "or digital service malfunction"
    ),

    "Guest Relations": (
        "a guest relations problem involving general dissatisfaction, "
        "staff behavior, rude treatment, poor hospitality, unfair treatment, "
        "a complaint about hotel service, compensation or a request "
        "to speak to hotel management"
    ),

    "Reservations": (
        "a hotel booking or reservation problem such as booking a room, "
        "changing reservation dates, cancellation, booking confirmation, "
        "room availability before arrival or a reservation mistake"
    )
}

# Short English candidate labels for the model.
MODEL_LABELS = {
    "Maintenance": "a hotel room maintenance or repair problem",
    "Reception": "a hotel reception or front desk service problem",
    "Parking": "a hotel parking or valet service problem",
    "Food and Beverage": "a hotel restaurant, buffet or food quality problem",
    "Room Service": "a hotel guest room service or requested room items problem",
    "Telephone and Central": "a hotel room telephone or operator service problem",
    "Bell Desk": "a hotel luggage, baggage or bellboy service problem",
    "Laundry": "a hotel laundry, washing or ironing service problem",
    "Information Technology": "a hotel WiFi, internet or computer technology problem",
    "Guest Relations": "a hotel guest dissatisfaction or staff behavior complaint",
    "Reservations": "a hotel booking, reservation or cancellation problem"
}

UNCLEAR_LABEL = (
    "a vague complaint that does not describe a specific hotel service problem"
)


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

    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    text = text.replace("ـ", "")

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

    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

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
# Load Hugging Face Model
# =========================================================

@lru_cache(maxsize=1)
def get_classifier():

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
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

    # Classify the complaint using detailed hotel department labels.
    result = model(
        text,
        candidate_labels=list(MODEL_LABELS.values()),
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    predictions = []

    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = NEEDS_REVIEW

        for name, description in MODEL_LABELS.items():

            if label == description:
                department = name
                break

        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "label": label
        })

    if not predictions:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    best = predictions[0]

    # Low confidence results are sent for manual review.
    if best["confidence"] < 0.35:

        department = NEEDS_REVIEW

    else:

        department = best["department"]

    return {
        "department": department,
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


# =========================================================
# Department Scores
# =========================================================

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


# =========================================================
# Compatibility Function
# =========================================================

def classify_department(complaint, language="Arabic"):

    result = analyze_complaint(
        complaint,
        language
    )

    return result["department"]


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
