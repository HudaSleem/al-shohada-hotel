import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Model
# Supports Arabic and English complaints
# Priority: Maintenance, Housekeeping, Reception
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance",
    "Housekeeping",
    "Reception",
    "Parking",
    "Food and Beverage",
    "Room Service",
    "Telephone and Central",
    "Bell Desk",
    "Laundry",
    "Information Technology",
    "Security",
    "Guest Relations",
    "Reservations",
    "Public Areas",
    "Other Services"
]

# =========================================================
# AI Department Descriptions
# Priority departments have more detailed descriptions
# to improve classification accuracy.
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "hotel maintenance and engineering department responsible "
        "for repairing broken equipment and technical problems, "
        "air conditioning not cooling or not working, "
        "broken air conditioners, electrical faults, "
        "broken lights, faulty power outlets, "
        "water leaks, leaking pipes, plumbing failures, "
        "blocked drains, broken toilets, broken bathroom fixtures, "
        "damaged doors, broken furniture, malfunctioning equipment, "
        "physical damage, repair requests, technical faults, "
        "and hotel facilities that are broken or need fixing. "
        "This department handles functional failures and repairs, "
        "not ordinary cleaning or dirt."
    ),

    "Housekeeping": (
        "hotel housekeeping department responsible for cleanliness "
        "and hygiene of guest rooms and bathrooms, "
        "dirty bathroom, dirty toilet, dirty shower, "
        "dirty sink, unclean restroom, toilet stains, "
        "bathroom smells caused by poor cleaning, "
        "dirty guest room, dusty furniture, dirty floor, "
        "stained bedsheets, dirty blankets, dirty pillows, "
        "unclean towels, room cleaning not completed, "
        "cleaning service delayed, room not cleaned, "
        "request for bathroom cleaning, request for room cleaning, "
        "poor hygiene, dust, stains, dirt and cleanliness complaints. "
        "This department handles cleaning and hygiene, "
        "not broken equipment, plumbing failures or technical repairs."
    ),

    "Reception": (
        "hotel reception and front desk department responsible "
        "for guest check in, guest check out, room registration, "
        "room assignment, room keys, key cards, "
        "reception waiting time, long queues at the front desk, "
        "guest registration problems, booking information at reception, "
        "hotel bills, payment processing, incorrect charges handled "
        "at the front desk, reception procedures, "
        "reception employee behavior, rude reception staff, "
        "poor service at the front desk, receptionist complaints, "
        "and problems communicating with reception employees. "
        "This department handles front desk operations "
        "and reception service problems."
    ),

    "Parking": (
        "hotel parking services, unavailable parking spaces, "
        "full parking lot, parking access, vehicle entry, "
        "valet parking, parking attendants, parking charges "
        "and problems finding a parking space"
    ),

    "Food and Beverage": (
        "hotel restaurant and food services, restaurant dining, "
        "buffet, breakfast, lunch, dinner, food quality, "
        "spoiled food, cold food, food taste, incorrect restaurant orders, "
        "restaurant service delays, dirty restaurant tables, "
        "restaurant hygiene and restaurant staff service"
    ),

    "Room Service": (
        "delivering food and beverages to guest rooms, "
        "in room dining orders, food delivery delays, "
        "incorrect room service orders, missing food items, "
        "requests for extra pillows, blankets, bottled water, "
        "room amenities and supplies delivered to the room"
    ),

    "Telephone and Central": (
        "hotel room telephone and central operator services, "
        "broken room phones, telephone calls not connecting, "
        "unanswered calls to the hotel operator, wake up calls "
        "and telephone communication problems"
    ),

    "Bell Desk": (
        "hotel bell desk and bellboy services, luggage transportation, "
        "baggage delivery to guest rooms, luggage collection, "
        "luggage storage, delayed suitcase delivery, "
        "porter assistance and baggage handling"
    ),

    "Laundry": (
        "hotel guest laundry and clothing care services, "
        "washing clothes, ironing, dry cleaning, laundry collection, "
        "laundry delivery, delayed laundry, lost clothes, "
        "damaged garments, clothes not returned and laundry charges"
    ),

    "Information Technology": (
        "hotel information technology systems and digital services, "
        "guest WiFi and internet connection problems, network failures, "
        "computer systems, software errors, printers, hotel applications, "
        "digital systems and technical IT issues"
    ),

    "Security": (
        "hotel security and guest safety, unauthorized access, theft, "
        "suspected theft, suspicious people, safety incidents, "
        "security staff response, disturbances, threats, "
        "security investigations and protection of hotel guests"
    ),

    "Guest Relations": (
        "hotel guest relations and complaint handling, "
        "general guest dissatisfaction, unfair treatment, "
        "requests to speak to management, compensation requests, "
        "guest feedback, complaint follow up, "
        "employee behavior complaints and guest experience issues"
    ),

    "Reservations": (
        "hotel room reservations and booking management, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, booking errors, "
        "incorrect reservation details and reservation modifications"
    ),

    "Public Areas": (
        "cleanliness and maintenance of shared hotel spaces, "
        "dirty hotel lobbies, dirty corridors, unclean elevators, "
        "dirty public restrooms, dusty common areas, "
        "unclean public floors, public area cleaning delays, "
        "damaged public area furniture and shared hotel facilities"
    ),

    "Other Services": (
        "miscellaneous hotel services and guest requests "
        "that do not clearly belong to another specific department, "
        "unusual hotel service requests and other hotel operations "
        "requiring further investigation"
    )
}

UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English Text Normalization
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

    # Convert Arabic and Persian digits into English digits.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Remove repeated characters and extra symbols.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Normalize common Arabic hotel expressions.
    arabic_replacements = {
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

    for old, new in arabic_replacements.items():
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
# Load the Hugging Face Pretrained Model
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

    # The pretrained Hugging Face model performs zero-shot classification.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint concerns {}.",
        multi_label=False
    )

    predictions = []

    # Convert model descriptions into hotel department names.
    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = NEEDS_REVIEW

        for name, description in DEPARTMENT_LABELS.items():

            if label == description:
                department = name
                break

        if label == UNCLEAR_LABEL:
            department = NEEDS_REVIEW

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

    if best["department"] == NEEDS_REVIEW:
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


# Keep compatibility with the existing application.
def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

if __name__ == "__main__":

    tests = [
        "الحمام وسخ",
        "الحمام يحتاج تنظيف",
        "المرحاض متسخ",
        "الغرفة ما تنظفت",
        "الشراشف عليها بقع",
        "The bathroom is dirty",
        "The bathroom needs cleaning",
        "The room has not been cleaned",
        "المكيف ما يبرد",
        "فيه تسريب ماء",
        "المرحاض خربان",
        "اللمبة ما تشتغل",
        "The air conditioner is broken",
        "The toilet is broken",
        "The bathroom has a water leak",
        "انتظرت كثير عند الاستقبال",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "مفتاح الغرفة ما يفتح",
        "ابغى اسوي تسجيل خروج",
        "I waited too long at reception",
        "The receptionist was rude",
        "My room key does not work",
        "عندي مشكلة",
        "I have a problem"
    ]

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    print("Loading Hugging Face model...")

    get_classifier()

    print("Model loaded successfully!")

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
