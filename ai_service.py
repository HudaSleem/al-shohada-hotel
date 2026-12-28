import re  # Used to search for patterns and clean text.
import unicodedata  # Helps normalize Arabic and English text.
from functools import lru_cache  # Saves the loaded model to avoid loading it again.
from transformers import pipeline  # Used to load and run the AI classification model.

# Name of the pretrained multilingual model from Hugging Face.
MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

# Used when the complaint is unclear and needs manual review.
NEEDS_REVIEW = "Needs Review"

# List of hotel departments available in the classification system.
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

# Department descriptions help the AI understand each department's responsibilities.

DEPARTMENT_LABELS = {
    # Describes maintenance complaints related to repairs and equipment.
    "Maintenance": (
        "repairing broken hotel room equipment, "
        "air conditioning not cooling, electrical faults, "
        "broken lights, plumbing problems, leaking water, "
        "broken toilets, damaged doors and bathroom repairs"
    ),

    # Describes reception services and front desk complaints.
    "Reception": (
        "hotel reception and front desk services, "
        "check in, check out, room keys, guest registration, "
        "payment problems, hotel bills and reception procedures"
    ),

    # Describes complaints related to hotel parking services.
    "Parking": (
        "hotel parking services, unavailable parking spaces, "
        "parking access, vehicle entry, valet parking "
        "and problems finding a parking space"
    ),

    # Describes restaurant and food-related complaints.
    "Food and Beverage": (
        "food quality and dining in the hotel restaurant, "
        "buffet, breakfast, lunch, dinner, spoiled food, "
        "cold food, restaurant cleanliness, food taste "
        "and restaurant staff service"
    ),

    # Describes requests and complaints related to room service.
    "Room Service": (
        "delivering food orders to the guest room, "
        "room service requests, missing towels, pillows, "
        "blankets, bottled water, room amenities, "
        "room cleaning requests and missing room supplies"
    ),

    # Describes hotel telephone and operator services.
    "Telephone and Central": (
        "hotel room telephone not working, "
        "operator services, central telephone calls, "
        "unanswered calls, wake up calls "
        "and telephone communication problems"
    ),

    # Describes luggage handling and bell desk services.
    "Bell Desk": (
        "hotel luggage and baggage handling, "
        "suitcases not delivered to the room, "
        "luggage storage, luggage collection, "
        "bellboy assistance and baggage transportation"
    ),

    # Describes guest laundry and clothing-related complaints.
    "Laundry": (
        "washing and ironing guest clothes, "
        "laundry collection and delivery, "
        "lost clothes, damaged garments, "
        "clothes not returned and laundry service delays"
    ),

    # Describes internet, computer and hotel system problems.
    "Information Technology": (
        "hotel internet and WiFi connection problems, "
        "computer systems, technical software errors, "
        "printers, hotel digital systems "
        "and network connectivity problems"
    ),

    # Describes complaints about staff behavior and guest experience.
    "Guest Relations": (
        "complaints about hotel employee behavior, "
        "rude staff, poor customer service, "
        "guest dissatisfaction, unfair treatment, "
        "requests to speak to management, "
        "compensation requests and general guest experience"
    ),

    # Describes booking, cancellation and reservation problems.
    "Reservations": (
        "hotel room booking and reservations, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, "
        "booking errors and reservation modifications"
    )
}

# Description used when the complaint does not clearly match a department.
UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)

# Combines all department descriptions with the unclear complaint label.
# These labels are passed to the AI model during classification.
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English Text Normalization
# =========================================================

# This function prepares the complaint text before classification.
def normalize_text(value):

    # Return an empty string if no text was provided.
    if value is None:
        return ""

    # Normalize the text, convert it to lowercase and remove extra spaces.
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

    # Remove the Arabic tatweel character.
    text = text.replace("ـ", "")

    # Replace different forms of Arabic letters with one standard form.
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

    # Apply the Arabic letter replacements to the text.
    for old, new in replacements.items():
        text = text.replace(old, new)

    # Convert Arabic and Persian digits into English digits.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Reduce repeated characters and remove unnecessary symbols.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)

    # Remove extra spaces between words.
    text = re.sub(r"\s+", " ", text).strip()

    # Replace common Arabic hotel expressions with standard words.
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

    # Replace common expressions only when they appear as complete words.
    for old, new in arabic_replacements.items():
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    # Return the cleaned and normalized complaint.
    return text


# This function removes personal information before classification.
def clean_complaint(text):

    # Return an empty string if no complaint was entered.
    if not text:
        return ""

    # Convert the complaint into a string.
    text = str(text)

    # Remove email addresses from the complaint.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    # Remove phone numbers to avoid using personal information.
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    # Normalize the remaining complaint text.
    return normalize_text(text)


# =========================================================
# Special Classification Rules
# Maintenance and Housekeeping
# =========================================================

# Keywords related to room cleaning and housekeeping complaints.
HOUSEKEEPING_KEYWORDS = [
    "تنظيف",
    "نظيف",
    "نظافه",
    "وسخ",
    "متسخ",
    "غبار",
    "مغبر",
    "ترتيب الغرفه",
    "الغرفه تحتاج ترتيب",
    "الغرفه مو مرتبه",
    "الغرفه غير مرتبه",
    "ترتيب السرير",
    "السرير يحتاج ترتيب",
    "شراشف متسخه",
    "مناشف متسخه",
    "حمام يحتاج تنظيف",
    "الحمام يحتاج تنظيف",
    "bathroom needs cleaning",
    "room needs cleaning",
    "room needs to be cleaned",
    "room cleaning",
    "housekeeping",
    "dirty room",
    "dirty bathroom",
    "dust",
    "dusty room",
    "not clean",
    "needs cleaning",
    "cleaning required",
    "bed needs to be made",
    "room is messy"
]

# Keywords related to repairs and maintenance problems.
MAINTENANCE_KEYWORDS = [
    "عطل",
    "اعطال",
    "خربان",
    "خربانه",
    "مكسور",
    "ما يشتغل",
    "ما يعمل",
    "لا يعمل",
    "لا تشتغل",
    "ما تشتغل",
    "ما يبرد",
    "لا يبرد",
    "تسريب",
    "تهريب",
    "مويه تنزل",
    "ماء ينزل",
    "انسداد",
    "مسدود",
    "بلاعه",
    "حنفيه",
    "سيفون",
    "فيش",
    "كهرباء",
    "تماس كهربائي",
    "لمبه خربانه",
    "المكيف",
    "مكيف",
    "التكييف",
    "تكييف",
    "الباب ما يقفل",
    "الباب لا يقفل",
    "الشباك ما يقفل",
    "broken",
    "not working",
    "does not work",
    "doesn't work",
    "malfunction",
    "faulty",
    "repair",
    "leaking",
    "water leak",
    "blocked drain",
    "clogged drain",
    "broken toilet",
    "broken door",
    "air conditioner",
    "air conditioning",
    "ac not cooling",
    "electricity problem",
    "electrical problem",
    "light not working",
    "light is broken",
    "plumbing problem"
]


# This function compares housekeeping and maintenance keywords.
def classify_maintenance_housekeeping(text):

    # Start both department scores at zero.
    housekeeping_score = 0
    maintenance_score = 0

    # Check if the complaint contains housekeeping keywords.
    for keyword in HOUSEKEEPING_KEYWORDS:

        # Add two points when a housekeeping keyword is found.
        if keyword in text:
            housekeeping_score += 2

    # Check if the complaint contains maintenance keywords.
    for keyword in MAINTENANCE_KEYWORDS:

        # Add two points when a maintenance keyword is found.
        if keyword in text:
            maintenance_score += 2

    # Select housekeeping if its score is higher.
    if housekeeping_score > maintenance_score:

        # Return the department and its predefined confidence score.
        return "Housekeeping", 0.98

    # Select maintenance if its score is higher.
    elif maintenance_score > housekeeping_score:

        # Return the department and its predefined confidence score.
        return "Maintenance", 0.98

    # If both scores are equal, let the AI model classify the complaint.
    return None, 0.0


# =========================================================
# Load the Hugging Face Pretrained Model
# =========================================================

# Cache the model so it only needs to be loaded once.
@lru_cache(maxsize=1)
def get_classifier():

    # Load the pretrained zero-shot classification model.
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
# =========================================================

# Main function that analyzes a complaint and returns its department.
def analyze_complaint(complaint, language="Arabic"):

    # Clean the complaint before classification.
    text = clean_complaint(complaint)

    # Send empty or very short complaints for manual review.
    if not text or len(text.split()) < 2:

        # Return the review status with no confidence score.
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # Apply the special rules for maintenance and housekeeping.
    # Other departments continue to use Zero-Shot Classification.

    # Get the department selected by the keyword rules.
    special_department, special_confidence = (
        classify_maintenance_housekeeping(text)
    )

    # If the rules identify a department, return it directly.
    if special_department:

        return {
            "department": special_department,
            "confidence": special_confidence,
            "top_predictions": [
                {
                    "department": special_department,
                    "confidence": special_confidence,
                    "label": "Rule-based keyword match"
                }
            ]
        }

    # Load the AI model if the special rules do not decide.
    model = get_classifier()

    # Classify the complaint using the department descriptions.
    # The model compares the complaint with the available labels.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint concerns {}.",
        multi_label=False
    )

    # Store the department predictions and their scores.
    predictions = []

    # Loop through the labels and scores returned by the model.
    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        # Set the default department to manual review.
        department = NEEDS_REVIEW

        # Match the AI label with the original department name.
        for name, description in DEPARTMENT_LABELS.items():

            # If the description matches, get the department name.
            if label == description:
                department = name
                break

        # Mark unclear complaints for manual review.
        if label == UNCLEAR_LABEL:
            department = NEEDS_REVIEW

        # Save the department, confidence score and model label.
        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "label": label
        })

    # Return manual review if the model did not produce predictions.
    if not predictions:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # The first prediction is the department with the highest score.
    best = predictions[0]

    # Check if the highest prediction needs manual review.
    if best["department"] == NEEDS_REVIEW:

        # Set the final department to manual review.
        department = NEEDS_REVIEW

    else:

        # Use the highest-ranked department as the final result.
        department = best["department"]

    # Return the final department, confidence and top five predictions.
    return {
        "department": department,
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


# =========================================================
# Department Scores
# =========================================================

# This function returns the scores of all available departments.
def get_department_scores(complaint):

    # Analyze the complaint and get the classification results.
    result = analyze_complaint(complaint)

    # Create a dictionary with all departments and zero scores.
    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    # Loop through the predictions returned by the classifier.
    for prediction in result["top_predictions"]:

        # Get the department name from the prediction.
        department = prediction["department"]

        # Save the score only if the department exists in the list.
        if department in scores:

            scores[department] = prediction["confidence"]

    # Return the department scores.
    return scores


# =========================================================
# Compatibility Function
# =========================================================

# This function keeps the same interface used by the existing application.
def classify_department(complaint, language="Arabic"):

    # Analyze the complaint using the main classification function.
    result = analyze_complaint(
        complaint,
        language
    )

    # Return only the department name for the application.
    return result["department"]


# Keep compatibility with the existing application.
# This function currently does not start any background worker.
def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

# Run these tests only when this file is executed directly.
if __name__ == "__main__":

    # Sample complaints used to test Arabic and English classification.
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

    # Print the title of the classification test.
    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    # Load the AI model before running the tests.
    print("Loading Hugging Face model...")

    get_classifier()

    # Confirm that the model has been loaded.
    print("Model loaded successfully!")

    # Test each complaint and display its classification result.
    for complaint in tests:

        # Analyze the current complaint.
        result = analyze_complaint(complaint)

        # Print the complaint and its predicted department.
        print("\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])

        # Display the top predictions for the complaint.
        print("Top Predictions:")

        # Print the department and score for each prediction.
        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    # Print the ending line of the test output.
    print("=" * 60)
