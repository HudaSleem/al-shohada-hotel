import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"
NEEDS_REVIEW = "Needs Review"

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
    "Reservations",
]

DEPARTMENT_LABELS = {
    "Maintenance": (
        "technical faults, broken equipment, air conditioning, plumbing leaks, "
        "electrical problems, broken lights, locks, showers, and repairs"
    ),
    "Reception": (
        "front desk, check in, check out, room keys, guest registration, "
        "hotel bills, payment, and reception procedures"
    ),
    "Parking": (
        "hotel parking, unavailable parking spaces, valet service, "
        "vehicle access, and finding a parking space"
    ),
    "Food and Beverage": (
        "restaurant, buffet, breakfast, lunch, dinner, food quality, "
        "cold or spoiled food, dining service, and restaurant staff"
    ),
    "Room Service": (
        "guest room service, food delivery to the room, towels, pillows, "
        "blankets, water, room amenities, room cleaning, bathroom cleaning, "
        "dirty toilet, dust, messy room, tidying, bed making, and changing sheets"
    ),
    "Telephone and Central": (
        "room telephone, hotel operator, central phone service, wake up calls, "
        "unanswered calls, and telephone problems"
    ),
    "Bell Desk": (
        "luggage, suitcases, baggage delivery, luggage storage, bellboy, "
        "and baggage assistance"
    ),
    "Laundry": (
        "washing and ironing clothes, laundry collection, delayed laundry, "
        "lost clothes, and damaged garments"
    ),
    "Information Technology": (
        "hotel internet, WiFi, network connection, computer systems, "
        "software, printers, and digital system problems"
    ),
    "Guest Relations": (
        "rude staff, employee behavior, poor customer service, guest dissatisfaction, "
        "unfair treatment, complaints to management, and guest experience"
    ),
    "Reservations": (
        "hotel bookings, reservation confirmation, cancellation, changing booking dates, "
        "room availability, and reservation errors"
    ),
}

UNCLEAR_LABEL = "an unclear complaint without enough information to identify a department"
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(value):
    if value is None:
        return ""

    text = unicodedata.normalize("NFKC", str(value)).lower().strip()

    # Remove Arabic diacritics and decorative elongation.
    text = re.sub(r"[\u064b-\u065f\u0670\u06d6-\u06ed]", "", text)
    text = text.replace("\u0640", "")

    # Normalize common Arabic letter variations.
    text = text.translate(str.maketrans({
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه",
        "ک": "ك", "ی": "ي",
    }))

    # Normalize Arabic and Persian numerals to English numerals.
    text = text.translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789"
    ))

    # Reduce exaggerated repeated letters and standardize punctuation/spaces.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Common Saudi Arabic wording and hotel-related spelling variants.
    replacements = {
        "ابغا": "ابغى",
        "ابي": "ابغى",
        "عايز": "ابغى",
        "الحمامات": "حمام",
        "حمامات": "حمام",
        "التواليت": "حمام",
        "المرحاض": "حمام",
        "مراحيض": "حمام",
        "الغرفة": "غرفه",
        "غرفتي": "غرفه",
        "غرفه": "غرفه",
        "متسخه": "وسخه",
        "وسخه": "وسخ",
        "قذره": "وسخ",
        "نظيفه": "نظيف",
        "تنظيف": "نظافه",
        "نظف": "نظافه",
        "ترتب": "ترتيب",
        "رتب": "ترتيب",
        "مويه": "مياه",
        "موية": "مياه",
        "وايفاي": "واي فاي",
        "واي فاي": "واي فاي",
        "تواليت": "حمام",
        "مناشف": "منشفه",
        "فوط": "منشفه",
        "مخدات": "مخده",
        "بطانيات": "بطانيه",
        "مكيفات": "مكيف",
        "حجوزات": "حجز",
    }

    for old, new in replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)

    return text


def clean_complaint(text):
    if not text:
        return ""

    text = str(text)
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text,
    )
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text,
    )
    return normalize_text(text)


# Direct matching handles clear everyday complaints before the model fallback.
# These rules are written in normal Arabic and English, not corrupted encoding.
CLEAR_INTENT_PATTERNS = {
    "Room Service": [
        r"(حمام|حمامه|دوره المياه|الحمام).{0,50}(تنظيف|نظافه|وسخ|متسخ|قذر|مو نظيف|غير نظيف)",
        r"(تنظيف|نظافه|وسخ|متسخ|قذر|مو نظيف|غير نظيف).{0,50}(حمام|حمامه|دوره المياه|الحمام)",
        r"(غرفه|غرفتي|الغرفه).{0,50}(ترتيب|تنظيف|نظافه|وسخ|غبار|مبهدله|مو نظيف|غير نظيف)",
        r"(ترتيب|تنظيف|نظافه|وسخ|غبار|مبهدله|مو نظيف|غير نظيف).{0,50}(غرفه|غرفتي|الغرفه|سرير)",
        r"(مناشف|منشفه|مخده|مخدات|بطانيه|بطانيات|مياه|مويه|اغراض الغرفه)",
        r"(ابغى|ابغي|احتاج|طلبت|جيب|توصيل).{0,35}(مناشف|منشفه|مخده|مخدات|بطانيه|بطانيات|مياه|مويه)",
        r"(bathroom|toilet|room|bed|sheets|towels).{0,45}(clean|dirty|messy|tidy|dust|cleaning|needs cleaning)",
        r"(clean|dirty|messy|tidy|dust|cleaning|needs cleaning).{0,45}(bathroom|toilet|room|bed|sheets|towels)",
        r"(room service|room).{0,35}(cleaning|tidying|dirty|messy|not clean|needs cleaning)",
        r"(extra towels|extra pillow|blanket|water|food|dinner|breakfast).{0,35}(room|deliver|missing|not delivered)",
    ],
    "Maintenance": [
        r"(مكيف|التكييف).{0,40}(خربان|عطلان|ما يبرد|لا يبرد|ما يشتغل|عطل|حار)",
        r"(تسريب|تهريب|ينقط|ينزل ماء|ماسوره|سباكه|حنفيه|بلاعه|سيفون).{0,40}(ماء|مياه|حمام|مغسله|غرفه)?",
        r"(لمبه|نور|اضاءه|فيش|كهرباء|باب|قفل|دش|سخان|مصعد).{0,35}(خربان|ما يشتغل|لا يعمل|مكسور|عطل|معطل)",
        r"(air conditioner|ac|heater|light|lamp|door lock|shower|elevator).{0,40}(broken|not working|does not work|not cooling|leaking|faulty)",
        r"(broken|not working|does not work|not cooling|leaking|faulty).{0,40}(air conditioner|ac|heater|light|lamp|door lock|shower|elevator)",
    ],
    "Reservations": [
        r"(حجز|الحجز).{0,40}(تغيير|الغاء|إلغاء|تعديل|تأكيد|تاريخ)",
        r"(تغيير|الغاء|إلغاء|تعديل|تأكيد|ابغى اغير|ابغى اعدل).{0,40}(حجز|الحجز|تاريخ الحجز)",
        r"(reservation|booking).{0,40}(change|cancel|confirm|date|modify|availability)",
        r"(change|cancel|confirm|modify).{0,40}(reservation|booking|booking date)",
    ],
    "Information Technology": [
        r"(واي فاي|wifi|wi fi|انترنت|الانترنت|شبكه|الشبكه).{0,35}(يفصل|ضعيف|ما يشتغل|لا يعمل|مقطوع|بطيء|ما فيه)",
        r"(wifi|wi fi|internet|network).{0,35}(disconnect|slow|not working|no connection|weak)",
    ],
    "Telephone and Central": [
        r"(هاتف|التلفون|تلفون|سنترال).{0,35}(ما يشتغل|لا يعمل|ما يرد|لا يرد|عطل)",
        r"(room phone|telephone|operator|central).{0,35}(not working|no answer|broken|fault)",
    ],
    "Parking": [
        r"(موقف|مواقف|باركنق|باركينج).{0,35}(ما فيه|ما لقيت|ممتلئ|مشكل|صعب)",
        r"(ما لقيت|ما فيه|ما حصلت|ممتلئ).{0,25}(موقف|مواقف|باركنق|باركينج)",
        r"(parking|car park).{0,35}(full|no space|unavailable|problem)",
    ],
    "Laundry": [
        r"(ملابس|ملابسي|غسيل الملابس|المغسله).{0,35}(ضاعت|تأخرت|ما رجعت|تلفت|غسيل)",
        r"(laundry|clothes).{0,35}(lost|delayed|damaged|washing|ironing)",
    ],
    "Food and Beverage": [
        r"(مطعم|بوفيه|فطور|غداء|عشاء|اكل|الاكل|الطعام).{0,35}(بارد|سيء|مو طيب|مو لذيذ|ناقص|جودته|نظيف)",
        r"(food|restaurant|buffet|breakfast|lunch|dinner).{0,35}(cold|bad|poor|tasteless|quality|missing)",
    ],
    "Reception": [
        r"(استقبال|ريسبشن|مفتاح الغرفه|فاتوره|الفاتوره|دفع).{0,35}(مشكله|ما يشتغل|خطا|غلط|تأخير|مفقود)",
        r"(reception|front desk|room key|bill|payment).{0,35}(problem|error|wrong|missing|delayed|not working)",
    ],
    "Guest Relations": [
        r"(موظف|الموظف|موظفه|الموظفه|استقبال).{0,50}(سيء|سيئ|وقح|ما احترم|تعامل سيء|اسلوب سيء|بطريقه سيئه)",
        r"(تعامل|اسلوب|خدمه).{0,40}(سيء|سيئ|وقح|سيئه|ما عجبني)",
        r"(staff|employee|receptionist).{0,35}(rude|unprofessional|bad attitude|poor treatment)",
    ],
    "Bell Desk": [
        r"(شنطه|شنطتي|شنط|عفش|اغراضي|حقائبي).{0,35}(ما وصلت|لم تصل|ضاعت|تأخرت|للغرفه)",
        r"(luggage|suitcase|bags).{0,35}(not delivered|lost|delayed|missing)",
    ],
}


def _clear_intent_department(text):
    for department, patterns in CLEAR_INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return department
    return None


@lru_cache(maxsize=1)
def get_classifier():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1,
    )


def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)

    if not text:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
        }

    direct_department = _clear_intent_department(text)
    if direct_department:
        return {
            "department": direct_department,
            "confidence": 0.98,
            "top_predictions": [{
                "department": direct_department,
                "confidence": 0.98,
                "ai_confidence": 0.98,
                "weight_score": 0.0,
                "label": "clear complaint intent matched",
            }],
        }

    vague_phrases = [
        "عندي مشكله",
        "في مشكله",
        "مشكله بالفندق",
        "الخدمه سيئه",
        "i have a problem",
        "there is a problem",
        "bad service",
        "not good",
    ]
    if any(phrase in text for phrase in vague_phrases):
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
        }

    if len(text.split()) < 2:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
        }

    model = get_classifier()
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint is about {}.",
        multi_label=False,
    )

    predictions = []
    for label, score in zip(result["labels"], result["scores"]):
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
            "label": label,
        })

    if not predictions:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
        }

    best = predictions[0]
    return {
        "department": best["department"],
        "confidence": best["confidence"],
        "top_predictions": predictions[:5],
    }


def get_department_scores(complaint):
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}

    for prediction in result["top_predictions"]:
        department = prediction["department"]
        if department in scores:
            scores[department] = prediction["confidence"]

    return scores


def classify_department(complaint, language="Arabic"):
    return analyze_complaint(complaint, language)["department"]


def start_worker(db_path=None):
    return None


if __name__ == "__main__":
    test_complaints = [
        "الحمامات تحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "الحمام وسخ",
        "الغرفة فيها غبار",
        "المكيف ما يبرد",
        "ابغى مناشف اضافية",
        "طلبت عشاء للغرفة وما وصل",
        "الواي فاي يفصل",
        "ملابسي ضاعت من المغسلة",
        "ما لقيت موقف لسيارتي",
        "ابغى اغير تاريخ الحجز",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "تلفون الغرفة ما يشتغل",
        "شنطتي ما وصلت للغرفة",
        "عندي مشكلة",
    ]

    print("اختبار تصنيف شكاوى فندق الشهداء")
    print("=" * 50)
    for complaint in test_complaints:
        result = analyze_complaint(complaint)
        print("الشكوى:", complaint)
        print("القسم:", result["department"])
        print("الثقة:", result["confidence"])
        print("-" * 50)
