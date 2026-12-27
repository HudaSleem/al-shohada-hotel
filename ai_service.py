import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# I used these libraries to clean the complaint text and run the AI model.

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Model
# Supports Arabic and English complaints
# =========================================================

# I chose this multilingual model because the system needs to understand both Arabic and English complaints.
MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

# Complaints that the model cannot clearly classify are sent for review.
NEEDS_REVIEW = "Needs Review"

# These are the hotel departments available in the system.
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

# I added descriptions instead of using department names only,
# so the model can better understand the type of problem handled by each department.

DEPARTMENT_LABELS = {
    "Maintenance": (
        "repairing broken hotel room equipment, "
        "air conditioning not cooling, electrical faults, "
        "broken lights, plumbing problems, leaking water, "
        "broken toilets, damaged doors and bathroom repairs"
    ),

    "Reception": (
        "hotel reception and front desk services, "
        "check in, check out, room keys, guest registration, "
        "payment problems, hotel bills and reception procedures"
    ),

    "Parking": (
        "hotel parking services, unavailable parking spaces, "
        "parking access, vehicle entry, valet parking "
        "and problems finding a parking space"
    ),

    "Food and Beverage": (
        "food quality and dining in the hotel restaurant, "
        "buffet, breakfast, lunch, dinner, spoiled food, "
        "cold food, restaurant cleanliness, food taste "
        "and restaurant staff service"
    ),

    "Room Service": (
        "delivering food orders to the guest room, "
        "room service requests, missing towels, pillows, "
        "blankets, bottled water, room amenities, "
        "room cleaning requests and missing room supplies"
    ),

    "Telephone and Central": (
        "hotel room telephone not working, "
        "operator services, central telephone calls, "
        "unanswered calls, wake up calls "
        "and telephone communication problems"
    ),

    "Bell Desk": (
        "hotel luggage and baggage handling, "
        "suitcases not delivered to the room, "
        "luggage storage, luggage collection, "
        "bellboy assistance and baggage transportation"
    ),

    "Laundry": (
        "washing and ironing guest clothes, "
        "laundry collection and delivery, "
        "lost clothes, damaged garments, "
        "clothes not returned and laundry service delays"
    ),

    "Information Technology": (
        "hotel internet and WiFi connection problems, "
        "computer systems, technical software errors, "
        "printers, hotel digital systems "
        "and network connectivity problems"
    ),

    "Guest Relations": (
        "complaints about hotel employee behavior, "
        "rude staff, poor customer service, "
        "guest dissatisfaction, unfair treatment, "
        "requests to speak to management, "
        "compensation requests and general guest experience"
    ),

    "Reservations": (
        "hotel room booking and reservations, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, "
        "booking errors and reservation modifications"
    )
}

# This label helps the model recognize complaints that do not have enough information.
UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)

# The model compares the complaint with all department descriptions,
# including the unclear complaint option.
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English Text Normalization
# =========================================================

# I used this function to make Arabic and English complaint text easier to process.
def normalize_text(value):

    if value is None:
        return ""

    # Standardize the text, convert it to lowercase, and remove extra spaces.
    text = unicodedata.normalize(
        "NFKC",
        str(value)
    ).lower().strip()

    # Remove Arabic diacritics because they are not needed for classification.
    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    # Remove the extra Arabic elongation character.
    text = text.replace("ـ", "")

    # Convert different forms of Arabic letters into one standard form.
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

    # Convert Arabic and Persian numbers into English numbers.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Reduce repeated letters and remove unnecessary symbols and spaces.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # I added common Arabic words and hotel terms to help with different ways guests write complaints.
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

    # Apply the replacements only when the word matches.
    for old, new in arabic_replacements.items():
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    return text


# I used this function to remove personal contact information before processing the complaint.
def clean_complaint(text):

    if not text:
        return ""

    text = str(text)

    # Remove email addresses to avoid processing unnecessary personal information.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    # Remove phone numbers for the same reason.
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    # Normalize the complaint after removing contact details.
    return normalize_text(text)


# =========================================================
# Load the Hugging Face Pretrained Model
# =========================================================

# I used caching so the model is loaded once instead of loading it for every complaint.
@lru_cache(maxsize=1)
def get_classifier():

    # Load the pretrained zero-shot model for classifying complaints.
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
# =========================================================

# This is the main function that analyzes the complaint and predicts its department.
def analyze_complaint(complaint, language="Arabic"):

    # Clean and normalize the complaint before sending it to the model.
    text = clean_complaint(complaint)

    # Very short complaints do not provide enough information for classification.
    if not text or len(text.split()) < 2:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # Get the loaded classification model.
    model = get_classifier()

    # The model can classify Arabic or English text.
    # Department descriptions are in English to keep the candidate labels consistent.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint concerns {}.",
        multi_label=False
    )

    predictions = []

    # Match the model's description labels with the actual department names.
    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = NEEDS_REVIEW

        for name, description in DEPARTMENT_LABELS.items():

            if label == description:
                department = name
                break

        # If the model predicts an unclear complaint, send it for review.
        if label == UNCLEAR_LABEL:
            department = NEEDS_REVIEW

        # Save the department, confidence score, and matched label.
        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "label": label
        })

    # Return a review result if the model did not produce any predictions.
    if not predictions:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # The first prediction is the department with the highest model score.
    best = predictions[0]

    # Vague complaints are sent for manual review instead of being assigned automatically.
    if best["department"] == NEEDS_REVIEW:

        department = NEEDS_REVIEW

    else:

        department = best["department"]

    # Return the predicted department, its confidence, and the top five predictions.
    return {
        "department": department,
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


# =========================================================
# Department Scores
# =========================================================

# This function returns a score for each department based on the model predictions.
def get_department_scores(complaint):

    result = analyze_complaint(complaint)

    # Start all department scores at zero.
    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    # Update the scores using the predictions returned by the model.
    for prediction in result["top_predictions"]:

        department = prediction["department"]

        if department in scores:

            scores[department] = prediction["confidence"]

    return scores


# =========================================================
# Compatibility Function
# =========================================================

# I kept this function because the existing application uses it to get the department directly.
def classify_department(complaint, language="Arabic"):

    result = analyze_complaint(
        complaint,
        language
    )

    return result["department"]


# Keep compatibility with the existing application.
# This function is kept so the application can call it without errors.
def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

# I added these examples to test different complaints in Arabic and English
# and check whether the model predicts the expected hotel department.
if __name__ == "__main__":

    tests = [
        "المكيف ما يبرد",
        "The air conditioner is not cooling",
        "الحمام يحتاج تنظيف",
        "The bathroom needs cleaning",
        "طلبت عشاء للغرفة وما وصل",
        "I ordered dinner to my room but it never arrived",
        "الواي فاي يفصل",
        "The WiFi keeps disconnecting",
        "ملابسي ضاعت من المغسلة",
        "My clothes were lost by the laundry",
        "ما لقيت موقف لسيارتي",
        "I cannot find a parking space",
        "ابغى اغير تاريخ الحجز",
        "I want to change my reservation date",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The receptionist was rude to me",
        "تلفون الغرفة ما يشتغل",
        "The room telephone is not working",
        "شنطي ما وصلت للغرفة",
        "My luggage was not delivered to my room",
        "عندي مشكلة",
        "I have a problem"
    ]

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    print("Loading Hugging Face model...")

    # Load the model before running the test examples.
    get_classifier()

    print("Model loaded successfully!")

    # Run the classification test for each complaint.
    for complaint in tests:

        result = analyze_complaint(complaint)

        print("\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])

        print("Top Predictions:")

        # Display the top predicted departments and their scores.
        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    print("=" * 60)
