import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"
TRANSLATION_MODEL_NAME = "Helsinki-NLP/opus-mt-ar-en"

NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance",
    "Reception",
    "Parking",
    "Food and Beverage",
    "Telephone and Central",
    "Bell Desk",
    "Laundry",
    "Information Technology",
    "Guest Relations",
    "Reservations",
    "Housekeeping"
]

DEPARTMENT_LABELS = {
    "Maintenance": (
        "technical faults, broken equipment, air conditioning problems, "
        "air conditioner not cooling, electrical problems, broken lights, "
        "water leaks, plumbing faults, broken shower, broken sink, "
        "blocked toilet, damaged doors, broken locks and physical repairs"
    ),

    "Housekeeping": (
        "hotel housekeeping, cleaning guest rooms, cleaning bathrooms, "
        "dirty toilets, dirty floors, dirty rooms, dusty rooms, "
        "room tidiness, making beds, changing bed sheets, "
        "changing towels, missing towels, dirty towels, "
        "room cleanliness, bathroom cleanliness, cleaning the fifth floor, "
        "removing dust, cleaning and arranging guest rooms"
    ),

    "Reception": (
        "hotel reception, front desk, check in, check out, "
        "room keys, guest registration, payment problems, "
        "hotel bills and reception procedures"
    ),

    "Parking": (
        "hotel parking, unavailable parking spaces, parking access, "
        "vehicle entry, valet parking and problems finding parking"
    ),

    "Food and Beverage": (
        "hotel restaurant, food and drinks, restaurant orders, "
        "food delivery to guest rooms, breakfast, lunch, dinner, "
        "buffet, food quality, cold food, spoiled food, "
        "restaurant cleanliness and restaurant staff service"
    ),

    "Telephone and Central": (
        "hotel room telephone not working, operator services, "
        "central telephone calls, unanswered calls, wake up calls "
        "and telephone communication problems"
    ),

    "Bell Desk": (
        "hotel luggage handling, baggage delivery, suitcases, "
        "luggage storage, luggage collection, bellboy assistance "
        "and baggage transportation"
    ),

    "Laundry": (
        "washing and ironing guest clothes, laundry collection, "
        "lost clothes, damaged garments, clothes not returned "
        "and laundry service delays"
    ),

    "Information Technology": (
        "hotel internet, WiFi connection problems, computer systems, "
        "software errors, printers, digital systems and network problems"
    ),

    "Guest Relations": (
        "guest dissatisfaction, room change requests, changing rooms, "
        "room too small, uncomfortable room, guest complaints, "
        "employee behavior, rude staff, poor customer service, "
        "unfair treatment, compensation requests and general guest experience"
    ),

    "Reservations": (
        "hotel room booking, reservations, booking confirmation, "
        "reservation cancellation, changing booking dates, "
        "room availability, booking errors and reservation modifications"
    )
}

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
        r"[\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    # Remove Arabic text extension.
    text = text.replace("\u0640", "")

    # Standardize similar Arabic letters.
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

    # Convert Arabic and Persian numerals to English numerals.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Reduce repeated letters.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    # Remove punctuation and symbols.
    text = re.sub(r"[^\w\s]", " ", text)

    # Remove extra spaces.
    text = re.sub(r"\s+", " ", text).strip()

    # Standardize common Arabic hotel expressions.
    arabic_replacements = {
        "ابغا": "ابغى",
        "ابي": "ابغى",
        "ابيك": "ابغى",
        "عايز": "ابغى",
        "الحمامات": "حمام",
        "حمامات": "حمام",
        "الحمام": "حمام",
        "الغرف": "غرفه",
        "الغرفه": "غرفه",
        "غرفة": "غرفه",
        "الغرفة": "غرفه",
        "غرفتي": "غرفه",
        "وسخه": "وسخ",
        "متسخه": "متسخ",
        "قذره": "قذر",
        "نظيفه": "نظيف",
        "نظافه": "نظافه",
        "ترتب": "ترتيب",
        "رتب": "ترتيب",
        "تنظف": "تنظيف",
        "نظف": "تنظيف",
        "مويا": "مويه",
        "موية": "مويه",
        "مياية": "مياه",
        "وايفاي": "واي فاي",
        "وي فاي": "واي فاي",
        "اسانسير": "مصعد",
        "تواليت": "مرحاض",
        "المرحاض": "مرحاض",
        "مراحيض": "مرحاض",
        "ملايات": "شرشف",
        "الملايات": "شرشف",
        "ملااءات": "شرشف",
        "فوط": "مناشف",
        "فوطة": "منشفه",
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
        "بلاغات": "بلاغ",
        "سيفونات": "سيفون",
        "ريسبشن": "استقبال",
        "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping",
        "هاوسكيبينج": "housekeeping",
        "مينتيننس": "maintenance",
        "مانتننس": "maintenance",
        "لاندري": "laundry",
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


# =========================================================
# Complaint Cleaning
# =========================================================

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
# Clear Complaint Intent Recognition
# =========================================================

CLEAR_INTENT_PATTERNS = {

    "Housekeeping": [
        r"(?:حمام|مرحاض|تواليت|دوره المياه).{0,50}(?:تنظيف|نظيف|وسخ|متسخ|قذر|نظافه|ريح|رائحه|ريحة)",
        r"(?:تنظيف|نظيف|وسخ|متسخ|قذر|نظافه|ريح|رائحه|ريحة).{0,50}(?:حمام|مرحاض|تواليت|دوره المياه)",
        r"(?:غرفه|غرفتي|غرفه الفندق).{0,50}(?:ترتيب|تنظيف|نظافه|وسخ|متسخ|غبار|مبهدله|غير نظيف)",
        r"(?:ترتيب|تنظيف|نظافه|وسخ|متسخ|غبار|غير نظيف).{0,50}(?:غرفه|غرفتي|سرير)",
        r"(?:شرشف|مناشف|فوط|مخده|بطانيه).{0,40}(?:تغيير|تبديل|متسخ|وسخ|ناقص|ما تغير)",
        r"(?:ابغى|ابي|احتاج).{0,35}(?:تنظيف|ترتيب|مناشف|شرشف|مخده|بطانيه)",
        r"(?:floor|bathroom|toilet|room|bed|sheets|towels).{0,50}(?:dirty|dusty|messy|clean|cleaning|tidy)",
        r"(?:dirty|dusty|messy|clean|cleaning|tidy).{0,50}(?:floor|bathroom|toilet|room|bed|sheets|towels)",
        r"(?:bathroom|toilet|room).{0,40}(?:smell|smells|smelly|bad smell|dirty)",
        r"(?:smell|smells|smelly|bad smell).{0,40}(?:bathroom|toilet|room)",
        r"(?:the )?(?:\d+)(?:st|nd|rd|th)? floor.{0,40}(?:dirty|dusty|clean|messy)",
        r"(?:dirty|dusty|messy|clean).{0,40}(?:floor|floors)",
        r"(?:room|bathroom|floor).{0,40}(?:needs cleaning|not clean|is dirty)",
        r"(?:cleaning|housekeeping).{0,40}(?:room|bathroom|floor)"
    ],

    "Maintenance": [
        r"(?:مكيف|تكييف).{0,40}(?:خربان|عطلان|ما يبرد|لا يبرد|ما يشتغل|لا يعمل|عطل|ضعيف|حار)",
        r"(?:تسريب|تهريب|ينقط|ينزل ماء|ماسوره|سباكه|حنفيه|بلاعه|سيفون).{0,40}(?:ماء|مويه|حمام|مغسله|غرفه)?",
        r"(?:لمبه|نور|اضاءه|فيش|كهرباء|باب|قفل|دش|سخان|مصعد).{0,35}(?:خربان|ما يشتغل|لا يعمل|مكسور|عطل|معطل)",
        r"(?:air conditioner|ac|heater|light|lamp|door lock|shower|elevator).{0,40}(?:broken|not working|does not work|not cooling|leaking|faulty)",
        r"(?:broken|not working|does not work|not cooling|leaking|faulty).{0,40}(?:air conditioner|ac|heater|light|lamp|door lock|shower|elevator)",
        r"(?:the )?ac.{0,40}(?:not working|not cooling|broken|too hot)",
        r"(?:the )?air conditioner.{0,40}(?:not working|not cooling|broken|too hot)"
    ],

    "Guest Relations": [
        r"(?:الغرفه|غرفتي|الغرفه صغيره|الغرفه ضيقه).{0,50}(?:صغيره|ضيقه|ابغى اغير|تغيير|غير مريحه)",
        r"(?:ابغى|ابي|احتاج).{0,40}(?:تغيير الغرفه|اغير الغرفه|غرفه اكبر|غرفه ثانيه)",
        r"(?:تغيير|تبديل).{0,40}(?:الغرفه|غرفتي)",
        r"(?:room|my room).{0,40}(?:too small|very small|uncomfortable|need to change|want to change)",
        r"(?:change|switch|move).{0,40}(?:my room|the room|room)",
        r"(?:staff|employee|receptionist).{0,40}(?:rude|unprofessional|bad attitude|poor treatment)",
        r"(?:موظف|موظفه|استقبال).{0,40}(?:سيء|وقح|تعامل سيء|اسلوب سيء)"
    ],

    "Reservations": [
        r"(?:حجز).{0,40}(?:تغيير|الغاء|إلغاء|تعديل|تأكيد|تاريخ|مو موجود|مفقود)",
        r"(?:تغيير|الغاء|إلغاء|تعديل|تأكيد).{0,40}(?:حجز|موعد الحجز|تاريخ الحجز)",
        r"(?:reservation|booking).{0,40}(?:change|cancel|confirm|date|modify|availability)",
        r"(?:change|cancel|confirm|modify).{0,40}(?:reservation|booking)"
    ],

    "Information Technology": [
        r"(?:واي فاي|wifi|wi fi|انترنت|شبكه).{0,35}(?:يفصل|ضعيف|ما يشتغل|لا يعمل|مقطوع|بطيء|ما فيه)",
        r"(?:wifi|wi fi|internet|network).{0,35}(?:disconnect|slow|not working|no connection|weak)"
    ],

    "Telephone and Central": [
        r"(?:هاتف|تلفون|سنترال).{0,35}(?:ما يشتغل|لا يعمل|ما يرد|لا يرد|عطل)",
        r"(?:room phone|telephone|operator|central).{0,35}(?:not working|no answer|broken|fault)"
    ],

    "Parking": [
        r"(?:موقف|مواقف|باركنق|باركينج).{0,35}(?:ما فيه|ما لقيت|ممتلئ|مشكله|صعب)",
        r"(?:ما لقيت|ما فيه|ما حصلت|ممتلئ).{0,25}(?:موقف|مواقف|باركنق|باركينج)",
        r"(?:parking|car park).{0,35}(?:full|no space|unavailable|problem)"
    ],

    "Laundry": [
        r"(?:ملابس|ملابسي|غسيل الملابس|المغسله).{0,35}(?:ضاعت|تأخرت|ما رجعت|تلفت|غسيل|كي)",
        r"(?:laundry|clothes).{0,35}(?:lost|delayed|damaged|washing|ironing)"
    ],

    "Food and Beverage": [
        r"(?:مطعم|بوفيه|فطور|غداء|عشاء|اكل|الطعام).{0,35}(?:بارد|سيء|مو طيب|مو لذيذ|ناقص|جودته)",
        r"(?:food|restaurant|buffet|breakfast|lunch|dinner).{0,35}(?:cold|bad|poor|tasteless|quality|missing)",
        r"(?:ordered|order).{0,40}(?:dinner|food|breakfast|meal).{0,40}(?:room|never arrived|not delivered)",
        r"(?:dinner|food|breakfast|meal).{0,40}(?:ordered|not delivered|never arrived)"
    ],

    "Reception": [
        r"(?:استقبال|ريسبشن|مفتاح الغرفه|فاتوره|دفع).{0,35}(?:مشكله|ما يشتغل|خطا|غلط|تأخير|مفقود)",
        r"(?:reception|front desk|room key|bill|payment).{0,35}(?:problem|error|wrong|missing|delayed|not working)"
    ],

    "Bell Desk": [
        r"(?:شنطه|شنطتي|شنط|عفش|اغراضي|حقائبي).{0,35}(?:ما وصلت|لم تصل|ضاعت|تأخرت|للغرفه)",
        r"(?:luggage|suitcase|bags).{0,35}(?:not delivered|lost|delayed|missing)"
    ]
}


def _clear_intent_department(text):
    """Return a department only when the complaint clearly matches an intent."""

    for department, patterns in CLEAR_INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return department

    return None


# =========================================================
# Arabic-to-English Translation Model
# =========================================================

@lru_cache(maxsize=1)
def get_translator():

    return pipeline(
        "translation",
        model=TRANSLATION_MODEL_NAME,
        device=-1
    )


def translate_complaint_to_english(text, language="Arabic"):

    if not text:
        return ""

    language_name = str(language or "").lower()

    if language_name.startswith("en") or "english" in language_name:
        return text

    try:
        translator = get_translator()

        translated = translator(
            text,
            max_length=512,
            truncation=True
        )

        if translated and translated[0].get("translation_text"):
            return translated[0]["translation_text"].strip()

    except Exception:
        pass

    return text


# =========================================================
# Hugging Face Zero-Shot Classification Model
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

    if not text:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # Detect clear complaint intents before model classification.
    clear_department = _clear_intent_department(text)

    if clear_department:
        return {
            "department": clear_department,
            "confidence": 0.98,
            "top_predictions": [{
                "department": clear_department,
                "confidence": 0.98,
                "ai_confidence": 0.98,
                "weight_score": 0.0,
                "label": "clear complaint intent matched"
            }]
        }

    vague_phrases = [
        "عندي مشكله",
        "في مشكله",
        "مشكله بالفندق",
        "الخدمه سيئه",
        "i have a problem",
        "there is a problem",
        "bad service",
        "not good"
    ]

    if any(phrase in text for phrase in vague_phrases):
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    if len(text.split()) < 2:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # Translate Arabic complaint into English before AI classification.
    classification_text = translate_complaint_to_english(
        text,
        language
    )

    model = get_classifier()

    result = model(
        classification_text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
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


# =========================================================
# Background Worker Compatibility
# =========================================================

def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

if __name__ == "__main__":

    tests = [
        "المكيف ما يبرد",
        "الحمام يحتاج تنظيف",
        "الحمامات تحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "الحمام وسخ",
        "الحمام ريحته سيئة",
        "الغرفة فيها غبار",
        "الدور الخامس متسخ",
        "The bathroom needs cleaning",
        "The bathroom smell bad",
        "The fifth floor is dirty",
        "The room needs tidying",
        "The bed is so small, I need to change my room",
        "The room is too small, need to change my room",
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
        "شنطتي ما وصلت للغرفة",
        "My luggage was not delivered to my room",
        "عندي مشكلة",
        "I have a problem"
    ]

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    print("Loading Hugging Face models...")

    get_classifier()

    print("Classifier loaded successfully!")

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
