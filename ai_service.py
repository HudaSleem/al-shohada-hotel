import re
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI-Based Complaint Classification
# Multilingual Zero-Shot Semantic Classification
# Arabic and English complaint support
# =========================================================

MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"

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
    "Guest Relations",
    "Reservations",
    "Security",
    "Public Areas",
    "Other Services"
]

# =========================================================
# Semantic Department Descriptions
# =========================================================
# These descriptions explain the actual responsibilities
# of each hotel department.
#
# Classification is performed by the AI model using
# semantic understanding of the complete complaint.
# No keyword matching, keyword scoring, or rule-based
# department assignment is used.
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "a hotel maintenance problem requiring technical "
        "repair or restoration of a room facility, building "
        "equipment, plumbing, electrical systems, air "
        "conditioning, lighting, or mechanical equipment"
    ),

    "Housekeeping": (
        "a hotel housekeeping problem involving the cleanliness, "
        "hygiene, tidiness, preparation, or upkeep of a guest "
        "room, bathroom, bed, bedding, linen, or room environment, "
        "including dissatisfaction with room cleanliness "
        "or housekeeping standards"
    ),

    "Reception": (
        "a hotel front desk service issue involving guest "
        "arrival, departure, check-in, check-out, room access, "
        "guest registration, front desk procedures, or "
        "administrative assistance provided by reception"
    ),

    "Parking": (
        "a hotel parking service issue concerning vehicle "
        "access, parking availability, parking arrangements, "
        "valet parking, or difficulty using the hotel's "
        "vehicle parking facilities"
    ),

    "Food and Beverage": (
        "a hotel dining or restaurant experience involving "
        "food preparation, food quality, meals, beverages, "
        "restaurant service, buffet service, dining facilities, "
        "or the quality of food served outside the guest room"
    ),

    "Room Service": (
        "a hotel service request delivered directly to a guest "
        "room, including in-room dining orders, delivery of "
        "requested guest supplies, room service assistance, "
        "or fulfillment of a guest's in-room service request"
    ),

    "Telephone and Central": (
        "a hotel telephone communication service issue "
        "involving room telephone operation, the telephone "
        "operator, central switchboard, internal calls, "
        "external calls, or telephone-based guest assistance"
    ),

    "Bell Desk": (
        "a hotel bell desk service issue involving luggage "
        "handling, baggage transportation, suitcase delivery, "
        "luggage collection, baggage storage, or assistance "
        "with transporting a guest's belongings"
    ),

    "Laundry": (
        "a hotel laundry service issue involving the washing, "
        "cleaning, ironing, handling, collection, delivery, "
        "return, or care of a guest's personal clothing "
        "and garments"
    ),

    "Information Technology": (
        "a hotel information technology problem involving "
        "digital systems, internet connectivity, wireless "
        "network access, computer systems, software, "
        "printers, or electronic technology services"
    ),

    "Guest Relations": (
        "a hotel guest relations issue involving dissatisfaction "
        "with the overall guest experience, employee behavior, "
        "unfair treatment, poor hospitality, unresolved "
        "complaints, requests for management intervention, "
        "compensation, or assistance resolving a guest concern"
    ),

    "Reservations": (
        "a hotel booking and reservation issue involving "
        "room bookings, reservation confirmation, booking "
        "availability, reservation cancellation, changes "
        "to booking dates, or discrepancies in a reservation"
    ),

    "Security": (
        "a hotel security and safety issue involving personal "
        "safety, unauthorized access, suspicious activity, "
        "theft, threats, dangerous situations, or protection "
        "of hotel guests and their belongings"
    ),

    "Public Areas": (
        "a hotel public facilities and shared spaces issue "
        "involving the cleanliness, condition, comfort, "
        "or maintenance of common areas outside guest rooms, "
        "including shared guest facilities and corridors"
    ),

    "Other Services": (
        "a hotel service issue that belongs to a specific "
        "hotel operation or guest service not adequately "
        "represented by the other available departments"
    )
}

UNCLEAR_LABEL = (
    "a complaint that is too vague, incomplete, or ambiguous "
    "to identify which hotel service or department is responsible"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Text Cleaning
# =========================================================
# This function removes irrelevant personal information
# and formatting noise.
#
# It does not search for department keywords or replace
# words with department-specific terms.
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

    # Remove phone numbers without altering complaint meaning.
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    # Remove excessive whitespace only.
    text = re.sub(r"\s+", " ", text).strip()

    return text


# =========================================================
# Load Hugging Face Multilingual AI Model
# =========================================================

@lru_cache(maxsize=1)
def get_classifier():

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Semantic Complaint Classification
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

    # The AI compares the complete complaint meaning
    # with the semantic responsibilities of each department.
    #
    # Arabic and English complaints are processed directly.
    # No keyword-based department rules are applied.

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template=(
            "This hotel guest complaint concerns {}."
        ),
        multi_label=False
    )

    predictions = []

    # Convert AI predictions into hotel department names.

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

    # The model returns the departments ranked
    # according to semantic relevance.

    best = predictions[0]

    department = best["department"]

    # The AI can select the unclear complaint category
    # when the complaint does not provide enough context.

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

        # Housekeeping
        "الحمام مو نظيف",
        "The bathroom is dirty and there are bugs",
        "The bed is too small and I want to change the bed",
        "My room has not been cleaned properly",

        # Reception
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The receptionist was rude to me",

        # Room Service
        "طلبت عشاء للغرفة وما وصل",
        "I ordered dinner to my room but it never arrived",

        # Food and Beverage
        "الفطور كان سيئ والأكل بارد",
        "The restaurant food was cold and tasted terrible",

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
