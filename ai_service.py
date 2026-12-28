import re

import unicodedata

from functools import lru_cache

from transformers import pipeline

# =========================================================

# Al Shohada Hotel - AI Complaint Classification

# Hugging Face Multilingual Zero-Shot Model

# Supports Arabic and English complaints

# =========================================================

# Name of the pretrained multilingual model.

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

# Used when a complaint cannot be classified clearly.

NEEDS_REVIEW = "Needs Review"

# List of hotel departments available in the system.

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

# Descriptions help the AI understand the responsibilities of each department.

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

# Label for complaints that do not match a specific department.

UNCLEAR_LABEL = (

    "an unclear complaint without enough information "

    "to identify a specific hotel department or service"

)

# Combine department descriptions with the unclear label.

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]

# =========================================================

# Department Keywords for Fallback Classification

# =========================================================

# These keywords are used only when the AI result is not confident.

DEPARTMENT_KEYWORDS = {

    "Maintenance": [

        "عطل", "اعطال", "خربان", "خربانه", "مكسور",

        "ما يشتغل", "ما يعمل", "لا يعمل", "لا تشتغل",

        "ما تشتغل", "ما يبرد", "لا يبرد", "تسريب",

        "تهريب", "مويه تنزل", "ماء ينزل", "انسداد",

        "مسدود", "بلاعه", "حنفيه", "سيفون", "فيش",

        "كهرباء", "تماس كهربائي", "لمبه خربانه",

        "المكيف", "مكيف", "التكييف", "تكييف",

        "الباب ما يقفل", "الباب لا يقفل",

        "الشباك ما يقفل",

        "broken", "not working", "does not work",

        "doesn't work", "malfunction", "faulty",

        "repair", "leaking", "water leak",

        "blocked drain", "clogged drain",

        "broken toilet", "broken door",

        "air conditioner", "air conditioning",

        "ac not cooling", "electrical problem",

        "plumbing problem", "light not working"

    ],

    "Reception": [

        "استقبال", "ريسبشن", "فرونت ديسك",

        "تسجيل الدخول", "تسجيل الخروج",

        "مفتاح الغرفه", "فاتوره الفندق", "دفع",

        "front desk", "reception", "check in",

        "check out", "room key", "hotel bill",

        "payment", "guest registration"

    ],

    "Parking": [

        "موقف", "مواقف", "سيارتي", "موقف السيارات",

        "ما لقيت موقف", "valet",

        "parking", "parking space", "car parking",

        "parking access"

    ],

    "Food and Beverage": [

        "اكل", "طعام", "حليب", "وجبه", "فطور",

        "غداء", "عشاء", "مطعم", "بوفيه",

        "الاكل بارد", "الاكل سيء", "حشره في الاكل",

        "حشره في الحليب", "الطعام فاسد",

        "الاكل ما عجبني", "طعم الاكل",

        "food", "milk", "meal", "breakfast",

        "lunch", "dinner", "restaurant", "buffet",

        "cold food", "bad food", "bug in the milk",

        "bug in food", "food quality", "spoiled food",

        "food taste", "food was cold"

    ],

    "Room Service": [

        "طلب غرفه", "طلب للغرفه", "خدمه الغرف",

        "طلب ما وصل", "مناشف", "مخده", "بطانيه",

        "موية للغرفه", "اغراض الغرفه",

        "room service", "room order", "food delivery",

        "towels", "pillow", "blanket",

        "room supplies", "order did not arrive",

        "bottled water", "room amenities"

    ],

    "Telephone and Central": [

        "تلفون الغرفه", "الهاتف ما يشتغل",

        "السنترال", "الاتصال", "اوبريتر",

        "تلفون", "operator", "telephone",

        "room phone", "wake up call",

        "phone not working", "central telephone"

    ],

    "Bell Desk": [

        "شنطه", "شنط", "حقائب", "عفش",

        "حمل الحقائب", "الشنط ما وصلت",

        "luggage", "baggage", "suitcase",

        "bags not delivered", "bellboy",

        "luggage delivery", "luggage storage"

    ],

    "Laundry": [

        "غسيل الملابس", "مغسله", "ملابسي ضاعت",

        "ملابس ما رجعت", "كي الملابس",

        "laundry", "washing clothes", "ironing",

        "lost clothes", "clothes not returned",

        "laundry service", "damaged clothes"

    ],

    "Information Technology": [

        "واي فاي", "انترنت", "شبكه", "كمبيوتر",

        "نظام الفندق", "الطابعه",

        "wifi", "internet", "network",

        "computer", "software", "printer",

        "system error", "connection problem"

    ],

    "Guest Relations": [

        "موظف سيء", "تعامل سيء", "سوء معامله",

        "ابغى المدير", "شكوى على موظف",

        "تعويض", "غير راضي", "تغيير غرفتي",

        "خدمه سيئه", "سرير صغير",

        "rude staff", "bad service", "compensation",

        "speak to manager", "unfair treatment",

        "change my room", "small bed",

        "guest complaint", "poor customer service"

    ],

    "Reservations": [

        "حجز", "تعديل الحجز", "الغاء الحجز",

        "تغيير تاريخ الحجز", "تأكيد الحجز",

        "حجز غرفه", "موعد الحجز",

        "reservation", "booking", "cancel booking",

        "change booking", "booking date",

        "booking confirmation", "room availability",

        "reservation change"

    ],

    "Housekeeping": [

        "تنظيف", "نظيف", "نظافه", "وسخ", "متسخ",

        "غبار", "مغبر", "ترتيب الغرفه",

        "الغرفه تحتاج ترتيب", "الغرفه مو مرتبه",

        "الغرفه غير مرتبه", "ترتيب السرير",

        "السرير يحتاج ترتيب", "شراشف متسخه",

        "مناشف متسخه", "حمام يحتاج تنظيف",

        "الحمام يحتاج تنظيف", "الحمام غير نظيف",

        "رائحه الحمام", "الحمام ريحته سيئه",

        "dirty room", "dirty bathroom",

        "room needs cleaning", "bathroom is not clean",

        "bathroom smells bad", "room cleaning",

        "dusty room", "cleaning required",

        "bed needs to be made", "room is messy"

    ]

}

# Minimum AI confidence required to accept its prediction.

CONFIDENCE_THRESHOLD = 0.50

# =========================================================

# Arabic and English Text Normalization

# =========================================================

# This function prepares complaint text before classification.

def normalize_text(value):

    # Return an empty string if no text was provided.

    if value is None:

        return ""

    # Normalize the text, convert it to lowercase and remove extra spaces.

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

    # Remove the Arabic tatweel character.

    text = text.replace("ـ", "")

    # Normalize different forms of Arabic letters.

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

    # Apply the Arabic letter replacements.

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

    # Replace common expressions only when they appear as complete words.

    for old, new in arabic_replacements.items():

        text = re.sub(

            r"(?<!\w)" + re.escape(old) + r"(?!\w)",

            new,

            text

        )

    # Return the normalized text.

    return text

# This function removes personal information before classification.

def clean_complaint(text):

    # Return an empty string if no complaint was entered.

    if not text:

        return ""

    # Convert the complaint into a string.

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

    # Normalize the remaining complaint text.

    return normalize_text(text)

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

        return {

            "department": NEEDS_REVIEW,

            "confidence": 0.0,

            "top_predictions": []

        }

    # Load the pretrained AI classification model.

    model = get_classifier()

    # Let the AI classify the complaint before using keyword rules.

    result = model(

        text,

        candidate_labels=MODEL_LABELS,

        hypothesis_template="This hotel complaint concerns {}.",

        multi_label=False

    )

    # Store the AI department predictions and their scores.

    predictions = []

    # Loop through the labels and scores returned by the AI model.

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

    # Get the AI's highest-ranked prediction.

    best = predictions[0] if predictions else None

    # Accept the AI result if its confidence is high enough.

    if best and best["department"] != NEEDS_REVIEW:

        if best["confidence"] >= CONFIDENCE_THRESHOLD:

            return {

                "department": best["department"],

                "confidence": best["confidence"],

                "top_predictions": predictions[:5]

            }

    # Use keyword rules if the AI result is unclear or has low confidence.

    rule_scores = {

        department: 0

        for department in DEPARTMENT_KEYWORDS

    }

    # Compare the complaint with the keywords of each department.

    for department, keywords in DEPARTMENT_KEYWORDS.items():

        # Check every keyword in the current department.

        for keyword in keywords:

            # Give more points to longer and more specific phrases.

            if keyword in text:

                rule_scores[department] += len(keyword.split()) + 1

    # Sort departments from highest to lowest keyword score.

    ranked_rules = sorted(

        rule_scores.items(),

        key=lambda item: item[1],

        reverse=True

    )

    # Get the department with the highest rule score.

    best_rule = ranked_rules[0]

    # Use the rule-based result only if there is a clear match.

    if best_rule[1] > 0:

        # Check that the highest score is greater than the second score.

        if len(ranked_rules) > 1:

            if best_rule[1] > ranked_rules[1][1]:

                # Return the department selected by the fallback rules.

                return {

                    "department": best_rule[0],

                    "confidence": 0.90,

                    "top_predictions": [

                        {

                            "department": best_rule[0],

                            "confidence": 0.90,

                            "label": "Rule-Based Fallback"

                        }

                    ]

                }

    # Send the complaint for manual review if neither method is clear.

    return {

        "department": NEEDS_REVIEW,

        "confidence": 0.0,

        "top_predictions": predictions[:5]

    }

# =========================================================

# Department Scores

# =========================================================

# This function returns the scores of all departments.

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

# Keep the same function interface used by the existing application.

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

# Run these tests only when the file is executed directly.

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
