import re
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Multilingual Zero-Shot Semantic AI
# Arabic and English
# =========================================================

MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"

NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance",
    "Housekeeping",
    "Reception",
    "Parking",
    "Food and Beverage",
    "Telephone and Central",
    "Bell Desk",
    "Laundry",
    "Information Technology",
    "Guest Relations",
    "Reservations",
    "Security",
    "Public Areas",
    "Other Services"
]

# =========================================================
# Semantic Department Responsibilities
# =========================================================
# The AI compares the meaning of the complete complaint
# with the responsibilities of hotel departments.
#
# No keyword matching.
# No manually calculated keyword scores.
# No rule-based department assignment.
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "a hotel technical maintenance problem involving "
        "broken, damaged, malfunctioning, or improperly "
        "working equipment and facilities that require "
        "technical repair, replacement, or inspection. "
        "This department is responsible for air conditioning "
        "and cooling failures, heating problems, ventilation "
        "malfunctions, water leaks caused by equipment or "
        "plumbing failures, electrical faults, broken lights, "
        "damaged fixtures, faulty appliances, plumbing repairs, "
        "broken showers, broken toilets, and mechanical "
        "equipment that does not work correctly. "
        "The complaint concerns a technical fault or physical "
        "equipment failure rather than room cleanliness, "
        "delivery of guest supplies, or ordinary housekeeping."
    ),

    "Housekeeping": (
        "a hotel housekeeping and guest room service problem "
        "involving room cleaning, bathroom cleaning, hygiene, "
        "tidiness, room preparation, bed making, changing "
        "bedsheets, replacing bedding, changing or preparing "
        "the bed, dirty linen, towels, blankets, pillows, "
        "bottled water, guest room supplies, room amenities, "
        "delivery of requested room items, replenishment of "
        "guest supplies, or failure to fulfill a housekeeping "
        "request. This department is responsible for keeping "
        "guest rooms clean, comfortable, properly prepared, "
        "and supplied with requested amenities. It also handles "
        "requests for additional towels, water, pillows, "
        "blankets, and ordinary guest room supplies. "
        "The complaint concerns room cleanliness, room "
        "preparation, guest amenities, or housekeeping "
        "services rather than technical equipment repair."
    ),

    "Reception": (
        "a hotel front desk problem involving check in, "
        "check out, guest registration, room keys, room access, "
        "reception procedures, guest arrival or departure, "
        "front desk administrative services, hotel bills, "
        "or assistance provided by reception staff."
    ),

    "Parking": (
        "a hotel parking problem involving parking availability, "
        "finding a parking space, vehicle entry or exit, "
        "parking access, valet parking, or arrangements "
        "for guest vehicles."
    ),

    "Food and Beverage": (
        "a hotel restaurant and dining problem involving "
        "food quality, food temperature, taste, freshness, "
        "meals, buffet service, breakfast, lunch, dinner, "
        "beverages, restaurant staff, or dining facilities."
    ),

    "Telephone and Central": (
        "a hotel telephone communication problem involving "
        "room telephones, operator assistance, central "
        "switchboard services, internal or external calls, "
        "wake up calls, or telephone communication."
    ),

    "Bell Desk": (
        "a hotel bell desk problem involving luggage handling, "
        "baggage delivery, suitcase transportation, luggage "
        "collection, luggage storage, or bellboy assistance."
    ),

    "Laundry": (
        "a hotel laundry service problem involving washing, "
        "ironing, dry cleaning, clothing collection, garment "
        "delivery, lost clothes, damaged garments, or delays "
        "in returning guest clothing."
    ),

    "Information Technology": (
        "a hotel information technology problem involving "
        "internet connectivity, WiFi access, digital systems, "
        "computer systems, software, printers, network "
        "infrastructure, or electronic technology services."
    ),

    "Guest Relations": (
        "a hotel guest relations problem involving overall "
        "guest dissatisfaction, poor hospitality, rude "
        "employee behavior, unfair treatment, unresolved "
        "complaints, requests to speak to management, "
        "compensation requests, or dissatisfaction with "
        "the guest experience when no more specific "
        "operational department is responsible."
    ),

    "Reservations": (
        "a hotel booking and reservation problem involving "
        "booking confirmation, reservation changes, booking "
        "dates, room availability, cancellation, reservation "
        "errors, or changes to booking details."
    ),

    "Security": (
        "a hotel security and safety problem involving "
        "unauthorized access, suspicious activity, theft, "
        "threats, dangerous situations, personal safety, "
        "or protection of hotel guests and their belongings."
    ),

    "Public Areas": (
        "a hotel common area problem involving cleanliness, "
        "hygiene, condition, or maintenance of shared spaces "
        "outside guest rooms, including corridors, lobbies, "
        "elevators, shared bathrooms, and common facilities."
    ),

    "Other Services": (
        "a hotel operational or guest service problem that "
        "does not reasonably belong to any of the other "
        "available hotel departments."
    )
}

UNCLEAR_LABEL = (
    "a complaint that is too vague or incomplete to identify "
    "the actual problem or responsible hotel department"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Text Cleaning
# =========================================================

def clean_complaint(text):

    if text is None:
        return ""

    text = str(text).strip()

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

    # Remove excessive whitespace only.
    text = re.sub(r"\s+", " ", text).strip()

    return text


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
# AI Semantic Classification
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

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template=(
            "This hotel guest complaint concerns {}."
        ),
        multi_label=False
    )

    predictions = []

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

    return {
        "department": best["department"],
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
        "المكيف حار",
        "المكيف ما يبرد",
        "المكيف ينقط ماء",
        "المكيف يحتاج تغيير",
        "التكييف يطلع صوت غريب",
        "الغرفة حارة بسبب التكييف",
        "الشاور خربان",
        "الموية تتسرب من السقف",
        "النور يفصل",
        "الثلاجة ما تبرد",

        # English Maintenance
        "The air conditioner is hot",
        "The AC is leaking water",
        "The AC needs to be replaced",
        "The shower is broken",
        "Water is leaking from the ceiling",

        # Housekeeping
        "الحمام مو نظيف",
        "الحمام فيه حشرات",
        "الغرفة تحتاج تنظيف",
        "السرير مو مرتب",
        "ابغى اغير السرير",
        "السرير صغير وابغى اغيره",
        "ابغى منشفة جديدة",
        "طلبت موية للغرفة وما وصلت",
        "طلبت شيء للغرفة وما جاء",
        "I need a new towel",
        "I requested water but it did not arrive",
        "I want to change the bed",
        "The bed is too small I want to change it",
        "The bathroom is dirty and there are bugs",

        # Reception
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The receptionist was rude to me",

        # Food and Beverage
        "الفطور كان سيئ والأكل بارد",
        "The restaurant food was cold",

        # Information Technology
        "الواي فاي يفصل كل شوي",
        "The WiFi keeps disconnecting",

        # Laundry
        "ملابسي ضاعت من المغسلة",
        "My clothes were lost by the laundry",

        # Parking
        "ما لقيت موقف لسيارتي",
        "I cannot find a parking space",

        # Reservations
        "ابغى اغير تاريخ الحجز",
        "I want to change my reservation date",

        # Telephone and Central
        "تلفون الغرفة ما يشتغل",
        "The room telephone is not working",

        # Bell Desk
        "شنطي ما وصلت للغرفة",
        "My luggage was not delivered to my room",

        # Guest Relations
        "الخدمة سيئة وأبغى أكلم المدير",
        "I am unhappy with the hotel and want to speak to management",

        # Public Areas
        "الممرات في الفندق مو نظيفة",
        "The hotel corridors are dirty",

        # Security
        "شخص غريب دخل غرفتي بدون إذن",
        "Someone entered my room without permission",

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
