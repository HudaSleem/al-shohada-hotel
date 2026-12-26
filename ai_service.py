import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Model
# Supports Arabic and English complaints
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

NEEDS_REVIEW = "Needs Review"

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

# =========================================================
# AI Department Descriptions
# Detailed descriptions help the AI distinguish
# departments based on complaint meaning and responsibility.
# =========================================================

DEPARTMENT_LABELS = {

    "Food and Beverage": (
        "hotel restaurant and food services, "
        "restaurant dining, buffet, breakfast, lunch, dinner, "
        "food quality, spoiled food, cold food, food taste, "
        "incorrect food orders in the restaurant, "
        "restaurant service delays, dirty restaurant tables, "
        "restaurant hygiene and restaurant staff service"
    ),

    "Housekeeping": (
        "hotel housekeeping and cleaning services, "
        "dirty guest rooms, dirty bathrooms, dirty toilets, "
        "unclean showers, dirty sinks, bathroom hygiene, "
        "dust, dirty floors, stains, dirty bedsheets, "
        "unclean rooms, room cleaning delays, "
        "missing room cleaning, dirty towels, dirty pillows, "
        "room cleanliness and requests to clean guest rooms "
        "or bathrooms, cleaning and hygiene problems "
        "inside guest rooms"
    ),

    "Maintenance": (
        "hotel engineering, repair and maintenance services, "
        "broken air conditioners, air conditioning not cooling, "
        "electrical faults, broken lights, faulty power outlets, "
        "water leaks, leaking pipes, blocked drains, "
        "broken toilets, plumbing failures, broken showers, "
        "damaged doors, broken furniture, malfunctioning equipment "
        "and physical repair problems, technical faults "
        "and damaged hotel facilities"
    ),

    "Reception": (
        "hotel front desk and reception operations, "
        "check in, check out, room keys, key cards, "
        "guest registration, reception waiting times, "
        "hotel bills, payment processing, reception procedures, "
        "incorrect room assignment, front desk operations "
        "and problems with reception staff procedures"
    ),

    "Room Service": (
        "delivering food and beverages to guest rooms, "
        "in room dining orders, food delivery delays, "
        "incorrect room service orders, missing food items, "
        "guest requests for extra pillows, blankets, bottled water, "
        "room amenities, extra towels and supplies delivered "
        "to the room, room service staff response "
        "and requests for items to be brought to the room"
    ),

    "Telephone and Central": (
        "hotel room telephone and central operator services, "
        "broken room phones, telephone calls not connecting, "
        "unanswered calls to the hotel operator, "
        "wake up call requests, telephone communication failures "
        "and problems contacting hotel departments by phone"
    ),

    "Bell Desk": (
        "hotel bell desk and bellboy services, "
        "luggage transportation, baggage delivery to guest rooms, "
        "luggage collection, luggage storage, lost luggage handled "
        "by the bell desk, delayed suitcase delivery, "
        "porter assistance and baggage handling"
    ),

    "Security": (
        "hotel security and guest safety services, "
        "unauthorized access, theft, suspected theft, "
        "suspicious people, safety incidents, security staff response, "
        "disturbances, threats, unsafe situations, "
        "security investigations, protection of hotel guests "
        "and property, lost belongings involving security concerns"
    ),

    "Laundry": (
        "hotel guest laundry and clothing care services, "
        "washing clothes, ironing, dry cleaning, "
        "laundry collection and delivery, delayed laundry, "
        "lost clothes during laundry service, damaged garments, "
        "incorrect laundry charges, clothes not returned "
        "and laundry service quality"
    ),

    "Information Technology": (
        "hotel information technology systems and digital services, "
        "guest WiFi and internet connection problems, "
        "network failures, computer systems, software errors, "
        "hotel applications, printers, electronic systems, "
        "digital check in systems, system failures "
        "and technical IT issues"
    ),

    "Parking": (
        "hotel parking facilities and parking operations, "
        "unavailable parking spaces, full parking lot, "
        "difficulty finding a parking space, vehicle entry, "
        "parking access, parking attendants, valet parking, "
        "parking charges and parking service problems"
    ),

    "Guest Relations": (
        "hotel guest relations, guest satisfaction and complaint handling, "
        "rude hotel employees, disrespectful staff, poor customer service, "
        "unfair treatment, general dissatisfaction, "
        "requests to speak to management, compensation requests, "
        "guest feedback, complaint follow up, "
        "employee behavior complaints and guest experience issues"
    ),

    "Reservations": (
        "hotel room reservations and booking management, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, "
        "booking errors, incorrect reservation details, "
        "reservation modifications, booking policies "
        "and problems before arrival related to room bookings"
    ),

    "Public Areas": (
        "cleanliness and maintenance of shared hotel spaces, "
        "dirty hotel lobbies, dirty corridors, unclean elevators, "
        "dirty public restrooms, dusty common areas, "
        "unclean public floors, unpleasant smells in shared spaces, "
        "public area cleaning delays, damaged public area furniture "
        "and problems in hotel spaces outside guest rooms, "
        "cleaning and hygiene issues in shared hotel facilities"
    ),

    "Other Services": (
        "miscellaneous hotel services and guest requests "
        "that do not clearly belong to another specific department, "
        "unusual hotel service requests, general hotel facilities, "
        "special guest assistance and other hotel operations "
        "requiring further investigation"
    )
}

# =========================================================
# Unclear Complaint Description
# =========================================================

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

    # Classify Arabic or English complaint text.
    # Candidate department descriptions remain in English.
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

    # The model ranks candidate departments by relevance.
    best = predictions[0]

    # Send vague complaints for manual review.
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
        # Maintenance
        "المكيف ما يبرد",
        "The air conditioner is not cooling",
        "فيه تسريب ماء من السقف",
        "The bathroom toilet is broken",

        # Housekeeping
        "الحمام وسخ",
        "The bathroom needs cleaning",
        "المرحاض متسخ",
        "The room has not been cleaned",
        "الشراشف عليها بقع",

        # Food and Beverage
        "الأكل في المطعم بارد",
        "The restaurant food is cold",
        "الفطور سيء",

        # Reception
        "انتظرت كثير عند الاستقبال",
        "I have a problem with check in",
        "مفتاح الغرفة ما يفتح",

        # Room Service
        "طلبت عشاء للغرفة وما وصل",
        "I ordered dinner to my room but it never arrived",
        "ابغى مخدات اضافية للغرفة",

        # Telephone and Central
        "تلفون الغرفة ما يشتغل",
        "The room telephone is not working",

        # Bell Desk
        "شنطي ما وصلت للغرفة",
        "My luggage was not delivered to my room",

        # Security
        "انسرقت اغراضي من الفندق",
        "I feel unsafe because someone entered my room",

        # Laundry
        "ملابسي ضاعت من المغسلة",
        "My clothes were lost by the laundry",

        # Information Technology
        "الواي فاي يفصل",
        "The WiFi keeps disconnecting",

        # Parking
        "ما لقيت موقف لسيارتي",
        "I cannot find a parking space",

        # Guest Relations
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The receptionist was rude to me",
        "ابغى اشتكي للمدير عن سوء المعاملة",

        # Reservations
        "ابغى اغير تاريخ الحجز",
        "I want to change my reservation date",

        # Public Areas
        "لوبي الفندق وسخ",
        "The hotel corridor is dirty",
        "المصعد العام غير نظيف",

        # Other Services
        "ابغى خدمة خاصة غير موجودة في الاقسام",
        "I need an unusual hotel service",

        # Unclear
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
