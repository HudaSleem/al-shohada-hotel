import re
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel
# Multilingual AI Complaint Classification
# Hugging Face Zero-Shot Model
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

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
# Department Descriptions
# =========================================================
# The model compares the full complaint with the meaning
# and responsibilities of each hotel department.
#
# No keyword matching.
# No manually calculated keyword weights.
# No rule-based department assignment.
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "technical repair of broken, malfunctioning, damaged, "
        "or faulty hotel room equipment and facilities. "
        "This department repairs air conditioning systems, "
        "heating and cooling equipment, plumbing, leaking pipes, "
        "water leaks caused by technical faults, electrical "
        "systems, lighting, broken showers, broken toilets, "
        "refrigerators, appliances, damaged doors, and other "
        "room equipment that needs repair or replacement. "
        "The guest is reporting a technical fault or equipment "
        "failure that requires maintenance work."
    ),

    "Housekeeping": (
        "hotel housekeeping services and guest room care. "
        "This department is responsible for room cleaning, "
        "bathroom cleaning, hygiene, room preparation, bed "
        "making, changing bedsheets, changing or replacing "
        "a bed as a guest service request, towels, blankets, "
        "pillows, bottled water, guest room amenities, "
        "replenishing room supplies, delivering requested "
        "items to the room, and fulfilling housekeeping "
        "requests. The guest is asking for room cleaning, "
        "room preparation, additional supplies, or ordinary "
        "guest room service rather than technical repairs."
    ),

    "Reception": (
        "hotel front desk and reception services including "
        "check in, check out, guest registration, room keys, "
        "room access, reception procedures, hotel bills, "
        "guest arrival and departure, and administrative "
        "assistance provided by reception staff."
    ),

    "Parking": (
        "hotel parking services involving parking availability, "
        "finding parking spaces, vehicle access, valet parking, "
        "parking arrangements, or guest vehicle entry and exit."
    ),

    "Food and Beverage": (
        "hotel restaurant, dining, buffet, and food services "
        "involving food quality, taste, food temperature, "
        "breakfast, lunch, dinner, beverages, restaurant "
        "staff, dining facilities, and meals served in "
        "the hotel's restaurant or dining areas."
    ),

    "Telephone and Central": (
        "hotel telephone and central operator services "
        "involving room telephones, telephone calls, operator "
        "assistance, switchboard services, wake up calls, "
        "and telephone communication."
    ),

    "Bell Desk": (
        "hotel bell desk and baggage services involving "
        "luggage handling, suitcase delivery, baggage "
        "transportation, luggage collection, luggage storage, "
        "and bellboy assistance."
    ),

    "Laundry": (
        "hotel guest laundry services involving washing, "
        "ironing, dry cleaning, collection and delivery "
        "of clothing, lost garments, damaged clothes, "
        "and delayed laundry service."
    ),

    "Information Technology": (
        "hotel information technology and digital services "
        "involving WiFi, internet access, computer systems, "
        "software, printers, electronic systems, and "
        "network connectivity."
    ),

    "Guest Relations": (
        "hotel guest relations and customer experience "
        "involving dissatisfaction with hospitality, rude "
        "staff behavior, unfair treatment, unresolved "
        "complaints, compensation requests, requests to "
        "speak to management, and general guest dissatisfaction "
        "when no more specific operational department "
        "is responsible."
    ),

    "Reservations": (
        "hotel room bookings and reservation services "
        "involving booking confirmation, reservation changes, "
        "booking dates, cancellations, room availability, "
        "reservation errors, and changes to booking details."
    ),

    "Security": (
        "hotel security and guest safety services involving "
        "unauthorized access, theft, suspicious activity, "
        "threats, dangerous situations, personal safety, "
        "and protection of hotel guests and belongings."
    ),

    "Public Areas": (
        "cleanliness, hygiene, appearance, and upkeep of "
        "shared hotel spaces outside guest rooms, including "
        "corridors, lobbies, elevators, shared bathrooms, "
        "and common guest facilities."
    ),

    "Other Services": (
        "a hotel operational or guest service complaint "
        "that does not belong to any of the other available "
        "hotel departments."
    )
}

UNCLEAR_LABEL = (
    "a vague or incomplete complaint that does not provide "
    "enough information to identify the responsible "
    "hotel department"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Basic Text Cleaning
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

    # Preserve the original complaint wording.
    # No department-related word normalization is applied.

    text = re.sub(r"\s+", " ", text).strip()

    return text


# =========================================================
# Load Hugging Face Model Once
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

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template=(
            "This hotel guest complaint concerns {}."
        ),
        multi_label=False
    )

    predictions = []

    # The AI ranks departments by semantic relevance.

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

        # Housekeeping
        "I need new towels",
        "I requested water for my room but it did not arrive",
        "I requested something for my room and nobody brought it",
        "I want to change the bed",
        "The bed is too small I want to change it",
        "The bathroom is not clean and there are bugs",
        "I need a new blanket",
        "Please clean my room",
        "ابغى مناشف جديدة",
        "طلبت موية للغرفة وما وصلت",
        "ابغى اغير السرير",
        "الحمام مو نظيف وفيه حشرات",
        "ابغى بطانية جديدة",

        # Maintenance
        "The air conditioner is hot",
        "The air conditioner is leaking water",
        "The AC needs to be replaced",
        "The shower is broken",
        "Water is leaking from the ceiling",
        "The refrigerator is not cooling",
        "المكيف حار",
        "المكيف ينقط ماء",
        "المكيف يحتاج تغيير",
        "الشاور خربان",
        "الثلاجة ما تبرد",

        # Food and Beverage
        "The restaurant food is cold",
        "The breakfast was terrible",
        "الأكل بارد",
        "الفطور سيئ",

        # Reception
        "The receptionist was rude to me",
        "موظف الاستقبال تعامل معي بطريقة سيئة",

        # Reservations
        "I want to change my reservation date",
        "ابغى اغير تاريخ الحجز",

        # Information Technology
        "The WiFi keeps disconnecting",
        "الواي فاي يفصل كل شوي",

        # Laundry
        "My clothes were lost by the laundry",
        "ملابسي ضاعت من المغسلة",

        # Parking
        "I cannot find a parking space",
        "ما لقيت موقف لسيارتي",

        # Telephone and Central
        "The room telephone is not working",
        "تلفون الغرفة ما يشتغل",

        # Bell Desk
        "My luggage was not delivered to my room",
        "شنطي ما وصلت للغرفة",

        # Guest Relations
        "I want to speak to the manager about poor service",
        "الخدمة سيئة وابغى اكلم المدير",

        # Unclear
        "I have a problem",
        "عندي مشكلة"
    ]

    print("\nAL SHOHHADA HOTEL AI CLASSIFICATION TEST")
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
