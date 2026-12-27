import re
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Multilingual Zero-Shot Semantic Classification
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
# AI Semantic Department Descriptions
# =========================================================
# The model classifies complaints according to their meaning
# and the responsibilities of each hotel department.
#
# No keyword matching or manual classification rules.
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "a technical maintenance or repair problem with hotel "
        "facilities or equipment, including air conditioning, "
        "heating, cooling, ventilation, plumbing, water leaks, "
        "electrical systems, lighting, broken appliances, "
        "damaged fixtures, malfunctioning equipment, or any "
        "room facility that needs repair, replacement, "
        "technical inspection, or restoration. The problem "
        "is that something is broken, malfunctioning, damaged, "
        "or not working correctly and requires technical repair."
    ),

    "Housekeeping": (
        "a housekeeping and room cleanliness problem involving "
        "dirty rooms, unclean bathrooms, poor hygiene, "
        "dust, stains, dirty floors, dirty beds, unclean linen, "
        "poor room preparation, untidy rooms, unpleasant room "
        "cleanliness, or failure to clean or maintain the "
        "hygiene and appearance of a guest room. The problem "
        "is cleanliness, tidiness, or hygiene rather than "
        "a technical equipment failure."
    ),

    "Reception": (
        "a front desk and reception service problem involving "
        "check in, check out, guest registration, room access, "
        "room keys, reception procedures, guest arrival or "
        "departure, front desk assistance, or administrative "
        "services provided directly by hotel reception."
    ),

    "Parking": (
        "a hotel parking service problem involving parking "
        "availability, finding a parking space, vehicle entry "
        "or exit, parking access, valet parking, or problems "
        "with the arrangements for guest vehicles."
    ),

    "Food and Beverage": (
        "a restaurant, dining, buffet, or food quality problem "
        "involving meals eaten in hotel dining facilities, "
        "food taste, food freshness, food temperature, "
        "restaurant service, breakfast, lunch, dinner, "
        "beverages, or the dining experience outside the room."
    ),

    "Room Service": (
        "a guest room service fulfillment problem involving "
        "a guest request for food delivery, beverages, towels, "
        "pillows, blankets, bottled water, amenities, or other "
        "supplies or services requested for delivery to the room. "
        "The problem is that a requested service or item was "
        "not delivered, arrived late, or was delivered incorrectly. "
        "This department does not repair broken room equipment."
    ),

    "Telephone and Central": (
        "a hotel telephone and central operator service problem "
        "involving room telephones, telephone calls, operator "
        "assistance, internal or external calls, wake up calls, "
        "or telephone communication services."
    ),

    "Bell Desk": (
        "a bell desk and baggage assistance problem involving "
        "luggage delivery, suitcase transportation, baggage "
        "collection, luggage storage, bellboy assistance, "
        "or handling and transporting guest belongings."
    ),

    "Laundry": (
        "a guest laundry service problem involving washing, "
        "dry cleaning, ironing, clothing collection, garment "
        "delivery, lost clothing, damaged clothing, or delayed "
        "return of clothes handled by the hotel laundry."
    ),

    "Information Technology": (
        "a hotel information technology problem involving "
        "WiFi connectivity, internet access, computer systems, "
        "software, electronic systems, printers, network "
        "infrastructure, or digital technology services."
    ),

    "Guest Relations": (
        "a guest relations and customer experience problem "
        "involving poor hospitality, dissatisfaction with "
        "service, employee behavior, rude treatment, unfair "
        "treatment, unresolved complaints, requests to speak "
        "to management, compensation requests, or general "
        "guest dissatisfaction that does not identify a more "
        "specific operational department as responsible."
    ),

    "Reservations": (
        "a hotel reservation and booking problem involving "
        "booking confirmation, reservation changes, booking "
        "dates, room availability, cancellation, booking "
        "errors, reservation details, or modifying a booking "
        "before or during the guest stay."
    ),

    "Security": (
        "a hotel security or personal safety problem involving "
        "unauthorized access, suspicious activity, theft, "
        "threats, dangerous situations, personal safety, "
        "or protection of hotel guests and their belongings."
    ),

    "Public Areas": (
        "a cleanliness, hygiene, appearance, or facility "
        "condition problem in shared hotel spaces outside "
        "guest rooms, such as corridors, lobbies, elevators, "
        "shared bathrooms, and common guest facilities."
    ),

    "Other Services": (
        "a hotel operational or guest service problem that "
        "cannot reasonably be assigned to any of the other "
        "available hotel departments."
    )
}

UNCLEAR_LABEL = (
    "a complaint that is too vague, incomplete, or ambiguous "
    "to identify the actual problem or responsible hotel department"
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

    # Remove unnecessary whitespace.
    text = re.sub(r"\s+", " ", text).strip()

    return text


# =========================================================
# Load Hugging Face AI Model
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

    # AI understands the complete complaint and compares
    # its meaning with hotel department responsibilities.

    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template=(
            "This hotel guest complaint concerns {}."
        ),
        multi_label=False
    )

    predictions = []

    # Convert AI semantic predictions into department names.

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
        "الغرفة حارة مرة بسبب التكييف",
        "الشاور خربان",
        "الموية تتسرب من السقف",
        "النور يفصل",
        "الثلاجة ما تبرد",

        # English Maintenance
        "The air conditioner is hot",
        "The air conditioner is leaking water",
        "The AC needs to be replaced",
        "The room is too hot because the AC is not working",
        "The shower is broken",
        "Water is leaking from the ceiling",
        "The refrigerator is not cooling",

        # Housekeeping
        "الحمام مو نظيف",
        "الغرفة تحتاج تنظيف",
        "السرير مو مرتب",
        "The bathroom is dirty",
        "My room has not been cleaned properly",

        # Room Service
        "طلبت شيء للغرفة وما وصل",
        "طلبت مناشف للغرفة وما جابوها",
        "طلبت عشاء للغرفة وما وصل",
        "I requested towels but they were never delivered",
        "I ordered dinner to my room but it never arrived",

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
