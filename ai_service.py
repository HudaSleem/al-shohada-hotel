import re
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel
# AI-Based Multilingual Complaint Classification
# Hugging Face Zero-Shot + Confidence Validation
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

NEEDS_REVIEW = "Needs Review"

# Confidence and prediction separation are used to detect
# uncertain cases, not to manually assign departments.
MIN_CONFIDENCE = 0.25
MIN_SCORE_GAP = 0.035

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
# Department Semantic Descriptions
# =========================================================

DEPARTMENT_LABELS = {

    "Maintenance": (
        "a technical maintenance problem requiring repair "
        "or replacement of broken or malfunctioning hotel "
        "equipment, room facilities, air conditioning, "
        "heating, cooling, plumbing, electrical systems, "
        "leaking pipes, water leaks caused by faulty equipment, "
        "broken showers, faulty toilets, refrigerators, "
        "damaged doors, lights, appliances, or technical "
        "equipment. The guest reports an actual technical "
        "fault that requires maintenance staff."
    ),

    "Housekeeping": (
        "a housekeeping request or room cleanliness problem "
        "involving cleaning guest rooms, dirty bathrooms, "
        "room hygiene, insects or pests in an unclean room, "
        "changing bedsheets, making beds, changing or replacing "
        "a bed as a guest service request, towels, blankets, "
        "pillows, bottled water, room amenities, missing room "
        "supplies, delivering requested items, or replenishing "
        "guest room supplies. The guest needs room cleaning, "
        "room preparation, supplies, or ordinary room service "
        "rather than technical repair."
    ),

    "Reception": (
        "a front desk reception service issue involving "
        "check in, check out, guest registration, room keys, "
        "room access, reception staff behavior, reception "
        "procedures, guest arrival, departure, hotel bills, "
        "or administrative assistance at the front desk."
    ),

    "Parking": (
        "a hotel parking service issue involving parking "
        "availability, finding a parking space, vehicle access, "
        "valet parking, parking arrangements, or guest vehicle "
        "entry and exit."
    ),

    "Food and Beverage": (
        "a hotel restaurant, dining, buffet, or food service "
        "complaint involving food quality, taste, cold food, "
        "breakfast, lunch, dinner, beverages, restaurant staff, "
        "dining facilities, or meals served in the restaurant."
    ),

    "Telephone and Central": (
        "a hotel telephone or central operator service issue "
        "involving room telephones, phone calls, operator "
        "assistance, switchboard services, wake up calls, "
        "or telephone communication."
    ),

    "Bell Desk": (
        "a hotel bell desk or baggage service issue involving "
        "luggage handling, suitcase delivery, baggage "
        "transportation, luggage collection, luggage storage, "
        "or bellboy assistance."
    ),

    "Laundry": (
        "a hotel laundry service issue involving washing, "
        "ironing, dry cleaning, collection and delivery "
        "of clothing, lost garments, damaged clothes, "
        "or delayed laundry service."
    ),

    "Information Technology": (
        "a hotel information technology issue involving "
        "WiFi, internet access, network connectivity, "
        "computer systems, software, printers, electronic "
        "systems, or digital services."
    ),

    "Guest Relations": (
        "a hotel guest relations or customer experience "
        "complaint involving general dissatisfaction, poor "
        "hospitality, unfair treatment, unresolved complaints, "
        "compensation requests, requests to speak to management, "
        "or a general service complaint that is not more "
        "specifically the responsibility of another department."
    ),

    "Reservations": (
        "a hotel booking or reservation issue involving "
        "booking confirmation, reservation changes, booking "
        "dates, cancellations, room availability, reservation "
        "errors, or changes to booking details."
    ),

    "Security": (
        "a hotel security or guest safety issue involving "
        "unauthorized access, theft, suspicious activity, "
        "threats, dangerous situations, personal safety, "
        "or protection of hotel guests and belongings."
    ),

    "Public Areas": (
        "a cleanliness, hygiene, or maintenance issue in "
        "shared hotel spaces outside guest rooms, including "
        "corridors, lobbies, elevators, shared bathrooms, "
        "and common guest facilities."
    ),

    "Other Services": (
        "a hotel operational or guest service complaint "
        "that does not clearly belong to any other available "
        "hotel department."
    )
}

UNCLEAR_LABEL = (
    "an unclear, vague, incomplete, or ambiguous hotel "
    "complaint that does not provide enough information "
    "to identify the responsible department"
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

    # Remove repeated spaces without changing complaint meaning.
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
# Convert AI Labels to Department Names
# =========================================================

def get_department_from_label(label):

    for department, description in DEPARTMENT_LABELS.items():

        if label == description:
            return department

    if label == UNCLEAR_LABEL:
        return NEEDS_REVIEW

    return NEEDS_REVIEW


# =========================================================
# AI Complaint Classification
# =========================================================

def analyze_complaint(complaint, language="Arabic"):

    text = clean_complaint(complaint)

    # Empty or extremely short complaints need review.
    if not text or len(text.split()) < 2:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    model = get_classifier()

    # The model compares the meaning of the entire complaint
    # against semantic descriptions of hotel departments.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template=(
            "This hotel guest complaint is about {}."
        ),
        multi_label=False
    )

    predictions = []

    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = get_department_from_label(label)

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

    # The highest AI prediction.
    best = predictions[0]

    # The second highest prediction.
    second = (
        predictions[1]
        if len(predictions) > 1
        else None
    )

    best_score = best["confidence"]

    second_score = (
        second["confidence"]
        if second
        else 0.0
    )

    score_gap = best_score - second_score

    # Detect low-confidence or ambiguous classifications.
    uncertain = (
        best["department"] == NEEDS_REVIEW
        or best_score < MIN_CONFIDENCE
        or score_gap < MIN_SCORE_GAP
    )

    # Do not force a department when the AI result is uncertain.
    department = (
        NEEDS_REVIEW
        if uncertain
        else best["department"]
    )

    return {
        "department": department,
        "confidence": best_score,
        "score_gap": round(score_gap, 4),
        "needs_review": uncertain,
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


# =========================================================
# Compatibility with Existing Application
# =========================================================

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
        print("Score Gap:", result["score_gap"])
        print("Needs Review:", result["needs_review"])

        print("Top Predictions:")

        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    print("=" * 60)
