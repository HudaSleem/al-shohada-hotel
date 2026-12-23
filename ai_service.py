import re
import unicodedata

# Al Shohada Hotel - expanded weighted complaint classification
# Public API preserved:
# DEPARTMENTS, NEEDS_REVIEW, normalize_text, clean_complaint,
# get_department_scores, classify_department, analyze_complaint, start_worker

# Active hotel departments approved by management. Removed departments are
# routed to the closest active department by the compatibility wrapper below.
DEPARTMENTS = [
    "Maintenance", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations"
]
NEEDS_REVIEW = "Needs Review"

DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


def normalize_text(value):
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = DIACRITICS.sub("", text).replace("ـ", "")
    for old, new in {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ک": "ك", "ی": "ي",
    }.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()

    # Frequent Saudi colloquial forms, transliterations and spelling variants.
    replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "ابيك": "ابغى", "عايز": "ابغى",
        "مويا": "موية", "مويه": "موية", "مياة": "مياه",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي", "واي فاي": "واي فاي",
        "اسانسير": "مصعد", "الاسانسير": "مصعد", "اوتيل": "فندق",
        "تواليت": "مرحاض", "المرحاض": "مرحاض", "مراحيض": "مرحاض",
        "الحمامات": "حمام", "حمامات": "حمام", "دورات المياه": "دورة المياه",
        "الملايات": "شراشف", "ملاءات": "شراشف", "ملايات": "شراشف",
        "فوط": "مناشف", "فوطه": "منشفه", "مناشفه": "منشفه",
        "مخدات": "مخده", "وسادات": "مخده", "بطانيات": "بطانيه",
        "لمبات": "لمبه", "افياش": "فيش", "مكيفات": "مكيف",
        "حجوزات": "حجز", "ثلاجات": "ثلاجه", "مغاسل": "مغسله",
        "حنفيات": "حنفيه", "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "ريسبشن": "استقبال", "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping", "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance", "مانتننس": "maintenance",
        "روم سيرفس": "room service", "رومسيرفس": "room service",
        "لاندري": "laundry", "لاندرى": "laundry",
        "باركنق": "parking", "باركينج": "parking",
        "سيكيورتي": "security", "سكورتي": "security",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "فود": "food", "بفريج": "beverage",
        "سنترال": "سنترال", "اوبريتر": "operator", "اوبريتور": "operator",
    }
    for old, new in replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)
    return text


def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    text = re.sub(r"(?:room|رقم الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+", " ", text, flags=re.I)
    return text.strip()
# =========================================================
# Hugging Face AI - Zero Shot Hotel Complaint Classification
# Al Shohada Hotel
# =========================================================

from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"

# Active hotel departments
DEPARTMENT_LABELS = {
    "Maintenance": (
        "a hotel maintenance problem involving broken equipment, "
        "air conditioning, plumbing, electricity, doors or repairs"
    ),
    "Reception": (
        "a hotel front desk problem involving check in, check out, "
        "billing, payments, room keys or reception service"
    ),
    "Parking": (
        "a hotel parking or valet problem involving cars, parking spaces "
        "or vehicle access"
    ),
    "Food and Beverage": (
        "a hotel restaurant or buffet problem involving food quality, "
        "meal service, restaurant cleanliness or beverages"
    ),
    "Room Service": (
        "a hotel guest room service request involving delivery of food, "
        "water, towels, supplies or other requested items to a guest room"
    ),
    "Telephone and Central": (
        "a hotel telephone or switchboard problem involving room phones, "
        "operator calls or wake up calls"
    ),
    "Bell Desk": (
        "a hotel luggage service problem involving baggage delivery, "
        "luggage collection, storage or carrying suitcases"
    ),
    "Laundry": (
        "a hotel laundry problem involving washing, ironing, missing "
        "clothes, delayed laundry or damaged garments"
    ),
    "Information Technology": (
        "a hotel information technology problem involving WiFi, internet, "
        "computer systems, printers, software or digital services"
    ),
    "Guest Relations": (
        "a hotel guest relations complaint involving staff behavior, "
        "poor guest experience, dissatisfaction, compensation or "
        "a request to speak with management"
    ),
    "Reservations": (
        "a hotel reservation problem involving booking, confirmation, "
        "cancellation, room availability or changing reservation dates"
    ),
}

UNCLEAR_LABEL = (
    "an unclear hotel complaint that does not provide enough information "
    "to identify the problem or department"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# Load the pretrained Hugging Face model once and reuse it.
@lru_cache(maxsize=1)
def get_classifier():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME
    )


def get_department_scores(complaint):
    text = clean_complaint(complaint)

    if not text or text.strip() == "":
        return {department: 0.0 for department in DEPARTMENTS}

    model = get_classifier()

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    scores = {department: 0.0 for department in DEPARTMENTS}

    for label, score in zip(result["labels"], result["scores"]):
        for department, description in DEPARTMENT_LABELS.items():
            if label == description:
                scores[department] = float(score)

    return scores


def classify_department(complaint, language="Arabic"):
    text = clean_complaint(complaint)

    if not text or text.strip() == "":
        return NEEDS_REVIEW

    model = get_classifier()

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False
    )

    best_label = result["labels"][0]
    best_score = float(result["scores"][0])

    # Return Needs Review when the model considers the complaint unclear
    # or its confidence score is too low.
    if best_label == UNCLEAR_LABEL or best_score < 0.35:
        return NEEDS_REVIEW

    for department, description in DEPARTMENT_LABELS.items():
        if best_label == description:
            return department

    return NEEDS_REVIEW


def analyze_complaint(complaint, language="Arabic"):
    return {
        "department": classify_department(complaint, language)
    }


def start_worker(db_path=None):
    # Backward compatibility with the existing Streamlit application.
    return None


# =========================================================
# AI Classification Test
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
    print("=" * 70)
    
    print("Loading AI model...")
    get_classifier()
    print("AI model loaded successfully!")
    for complaint in tests:
        predicted = classify_department(complaint)
        print(f"{complaint}  -->  {predicted}")

    print("=" * 70)

