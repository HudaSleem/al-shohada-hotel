import re

import unicodedata

from functools import lru_cache

from transformers import pipeline

# =========================================================
# My AI complaint classification system for Al Shohada Hotel
# I used a multilingual Hugging Face model to work with Arabic and English complaints.
# =========================================================

# I selected this pretrained model because the system needs to understand both languages.
MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

# I use this status when the system cannot decide on a suitable department.
NEEDS_REVIEW = "Needs Review"

# These are the hotel departments that my classification system can identify.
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

# I wrote a description for each department to help the AI understand what kind of complaints belong to it.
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

# I added a general label for complaints that do not provide enough information to identify a department.

UNCLEAR_LABEL = (

    "an unclear complaint without enough information "

    "to identify a specific hotel department or service"

)

# I combine all department descriptions with the unclear option so the model can compare them together.

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]

# =========================================================
# Keyword Rules I Added as a Backup Classification Method
# =========================================================

# I use these keywords when the AI prediction is not clear enough.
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

# I set a minimum confidence score so the AI does not automatically accept weak predictions.

CONFIDENCE_THRESHOLD = 0.50

# =========================================================
# Preparing Arabic and English Complaint Text
# =========================================================

# I created this function to make the complaint text easier for the model to process.

def normalize_text(value):

    # Handle missing complaint text without causing an error.

    if value is None:

        return ""

    # Standardize the text, make English letters lowercase and remove spaces around it.

    text = unicodedata.normalize(

        "NFKC",

        str(value)

    ).lower().strip()

    # Arabic diacritics are removed because they are not needed for classification.

    text = re.sub(

        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",

        "",

        text

    )

    # I remove tatweel to keep Arabic words in a simpler form.

    text = text.replace("ـ", "")

    # Some Arabic letters can be written in different forms, so I standardize them here.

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

    # Apply the changes to the complaint one letter at a time.

    for old, new in replacements.items():

        text = text.replace(old, new)

    # I convert Arabic and Persian numbers into English digits to make them consistent.

    text = text.translate(

        str.maketrans(

            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",

            "01234567890123456789"

        )

    )

    # Shorten repeated letters and replace punctuation with spaces.

    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    text = re.sub(r"[^\w\s]", " ", text)

    # Remove extra spaces so the words are easier to compare.

    text = re.sub(r"\s+", " ", text).strip()

    # I also included common hotel expressions and different ways guests may write them.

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

    # I replace these expressions only when they appear as separate words.

    for old, new in arabic_replacements.items():

        text = re.sub(

            r"(?<!\w)" + re.escape(old) + r"(?!\w)",

            new,

            text

        )

    # The function returns the text after all the preparation steps.

    return text

# I use this function to remove personal details before sending a complaint for classification.

def clean_complaint(text):

    # If the guest did not enter a complaint, there is nothing to process.

    if not text:

        return ""

    # Make sure the input is treated as text.

    text = str(text)

    # Remove email addresses to avoid including personal information in the analysis.

    text = re.sub(

        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",

        " ",

        text

    )

    # Remove phone numbers from the complaint as well.

    text = re.sub(

        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",

        " ",

        text

    )

    # After removing personal details, I normalize the remaining text.

    return normalize_text(text)

# =========================================================
# Loading the Pretrained Hugging Face Model
# =========================================================

# I used caching here so the model does not have to load again every time a complaint is submitted.

@lru_cache(maxsize=1)

def get_classifier():

    # Load the zero-shot classification pipeline that I selected for the project.

    return pipeline(

        "zero-shot-classification",

        model=MODEL_NAME,

        device=-1

    )

# =========================================================
# Main Complaint Classification Process
# =========================================================

# This is the main function I use to analyze a guest complaint and identify its department.

def analyze_complaint(complaint, language="Arabic"):

    # First, I prepare the complaint text before passing it to the model.

    text = clean_complaint(complaint)

    # Very short or empty complaints do not provide enough context, so I send them for review.

    if not text or len(text.split()) < 2:

        return {

            "department": NEEDS_REVIEW,

            "confidence": 0.0,

            "top_predictions": []

        }

    # Get the pretrained model that I loaded through the previous function.

    model = get_classifier()

    # I let the AI compare the complaint with the department descriptions and choose the closest match.

    result = model(

        text,

        candidate_labels=MODEL_LABELS,

        hypothesis_template="This hotel complaint concerns {}.",

        multi_label=False

    )

    # I prepare a list to keep the department predictions and their confidence scores.

    predictions = []

    # Go through the labels and scores that the model returned.

    for label, score in zip(

        result["labels"],

        result["scores"]

    ):

        # Start with the review status until a department is identified.

        department = NEEDS_REVIEW

        # I connect the AI description back to the department name used in the hotel system.

        for name, description in DEPARTMENT_LABELS.items():

            # When the description matches the AI label, I save its department name.

            if label == description:

                department = name

                break

        # If the model selects the unclear label, the complaint needs a human to check it.

        if label == UNCLEAR_LABEL:

            department = NEEDS_REVIEW

        # Keep the department name together with its score and original label.

        predictions.append({

            "department": department,

            "confidence": round(float(score), 4),

            "label": label

        })

    # The first item in the list is the prediction with the highest score.

    best = predictions[0] if predictions else None

    # I accept the AI prediction only when it identifies a department with enough confidence.

    if best and best["department"] != NEEDS_REVIEW:

        if best["confidence"] >= CONFIDENCE_THRESHOLD:

            return {

                "department": best["department"],

                "confidence": best["confidence"],

                "top_predictions": predictions[:5]

            }

    # If the AI is uncertain, I use the keyword method as another way to classify the complaint.

    rule_scores = {

        department: 0

        for department in DEPARTMENT_KEYWORDS

    }

    # Check the complaint against the words and phrases assigned to each department.

    for department, keywords in DEPARTMENT_KEYWORDS.items():

        # Each department has its own list of terms related to its services.

        for keyword in keywords:

            # I increase the score whenever a department keyword appears in the complaint.

            if keyword in text:

                rule_scores[department] += len(keyword.split()) + 1

    # Arrange the departments according to their keyword scores.

    ranked_rules = sorted(

        rule_scores.items(),

        key=lambda item: item[1],

        reverse=True

    )

    # Select the department that received the highest score from the keyword method.

    best_rule = ranked_rules[0]

    # I use this result only if the complaint contains at least one matching keyword.

    if best_rule[1] > 0:

        # Compare the top two scores to make sure the result is not tied with another department.

        if len(ranked_rules) > 1:

            if best_rule[1] > ranked_rules[1][1]:

                # Return the department identified by the fallback method.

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

    # If both methods fail to identify a clear department, the complaint is sent for review.

    return {

        "department": NEEDS_REVIEW,

        "confidence": 0.0,

        "top_predictions": predictions[:5]

    }

# =========================================================
# Getting the Scores for Each Department
# =========================================================

# I added this function to make the classification scores available to other parts of the system.

def get_department_scores(complaint):

    # Run the complaint through the main classification process.

    result = analyze_complaint(complaint)

    # Start with every department having a score of zero.

    scores = {

        department: 0.0

        for department in DEPARTMENTS

    }

    # Read the predictions produced by the classification function.

    for prediction in result["top_predictions"]:

        # Extract the department from the current prediction.

        department = prediction["department"]

        # Only update the score when the department is part of the system's department list.

        if department in scores:

            scores[department] = prediction["confidence"]

    # Return the scores so they can be used by the application.

    return scores

# =========================================================
# Function Used by the Existing Application
# =========================================================

# I kept this function name and structure so the classification code remains compatible with my application.

def classify_department(complaint, language="Arabic"):

    # Use the main function to get the complaint classification.

    result = analyze_complaint(

        complaint,

        language

    )

    # The application only needs the department name from this result.

    return result["department"]

# I kept this function to avoid breaking the existing application interface.

# It currently does not run a background worker.

def start_worker(db_path=None):

    return None

# =========================================================
# Testing the Classification Results
# =========================================================

# These tests run when I execute this Python file directly, rather than importing it into the application.

if __name__ == "__main__":

    # I prepared Arabic and English examples to check how the system handles different hotel complaints.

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

    # Print a heading so the classification results are easy to recognize in the terminal.

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")

    print("=" * 60)

    # Load the model before starting the examples.

    print("Loading Hugging Face model...")

    get_classifier()

    # Display a message once the model is ready.

    print("Model loaded successfully!")

    # Go through the sample complaints and check the department predicted for each one.

    for complaint in tests:

        # Analyze one complaint at a time.

        result = analyze_complaint(complaint)

        # Show the original complaint and the department selected by the system.

        print("\nComplaint:", complaint)

        print("Predicted Department:", result["department"])

        print("Confidence:", result["confidence"])

        # Display the other predictions returned by the model.

        print("Top Predictions:")

        # Print each predicted department with its confidence score.

        for prediction in result["top_predictions"]:

            print(

                prediction["department"],

                prediction["confidence"]

            )

    # Add a final line to separate the test output.

    print("=" * 60)
