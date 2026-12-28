# Al Shohada Hotel - Multilingual AI Complaint Classification
# Hugging Face Zero-Shot model: Arabic and English
# This module keeps the same public functions used by the hotel application.

import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "joeddav/xlm-roberta-large-xnli"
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
    "Reservations"
]

# Bilingual descriptions help the model compare Arabic or English complaints
# with the real responsibilities of each hotel department.
DEPARTMENT_LABELS = {
    "Maintenance": (
        "Maintenance: technical faults, repairs, broken equipment, air conditioner not cooling, "
        "water leaks, plumbing, electrical faults, broken locks or doors. "
        "الصيانة: الأعطال والإصلاحات، المكيف لا يبرد، تسريب المياه، الكهرباء، "
        "الأبواب والأقفال المعطلة، الأجهزة التي لا تعمل"
    ),
    "Housekeeping": (
        "Housekeeping: room or bathroom cleaning, dirt, dust, dirty toilet, dirty sheets, "
        "making the bed, room tidiness, towels or linen that need cleaning or changing. "
        "التدبير المنزلي: تنظيف الغرفة أو الحمام، الاتساخ والغبار، ترتيب الغرفة، "
        "الشراشف والمناشف غير النظيفة، ترتيب السرير"
    ),
    "Reception": (
        "Reception: front desk, check in, check out, guest registration, room keys, "
        "hotel bills, payment at the front desk and reception procedures. "
        "الاستقبال: تسجيل الدخول والخروج، تسجيل النزلاء، مفاتيح الغرف، "
        "الفواتير والدفع وإجراءات الاستقبال"
    ),
    "Parking": (
        "Parking: parking spaces, car park access, valet parking, finding a place for a car. "
        "المواقف: مواقف السيارات، الدخول للمواقف، خدمة صف السيارات، عدم توفر موقف"
    ),
    "Food and Beverage": (
        "Food and Beverage: restaurant, buffet, breakfast, meals, food quality, cold or spoiled "
        "food, restaurant cleanliness or restaurant service. "
        "الأطعمة والمشروبات: المطعم، البوفيه، الإفطار والوجبات، جودة الطعام، "
        "الطعام البارد أو الفاسد، نظافة المطعم وخدمة المطعم"
    ),
    "Room Service": (
        "Room Service: delivering guest requests to the room, food orders to the room, "
        "extra towels, pillows, blankets, water or room supplies, delayed room delivery. "
        "خدمة الغرف: توصيل الطلبات للغرفة، الطعام للغرفة، المناشف والمخدات والبطانيات "
        "والمياه ومستلزمات الغرفة، تأخر توصيل الطلب"
    ),
    "Telephone and Central": (
        "Telephone and Central: room phone, hotel operator, central telephone, wake up calls, "
        "phone calls not answered or telephone not working. "
        "الهاتف والسنترال: هاتف الغرفة، موظف السنترال، مكالمات الفندق، "
        "طلب الإيقاظ، الهاتف لا يعمل أو لا يوجد رد"
    ),
    "Bell Desk": (
        "Bell Desk: luggage, baggage, suitcases, bellboy assistance, luggage delivery or storage. "
        "مكتب حمل الحقائب: الشنط والحقائب، عامل حمل الحقائب، توصيل الحقائب أو تخزينها"
    ),
    "Laundry": (
        "Laundry: washing or ironing guest clothes, dry cleaning, missing clothes, "
        "laundry delays or damaged clothes. "
        "المغسلة: غسل وكي ملابس النزلاء، التنظيف الجاف، الملابس المفقودة، "
        "تأخر الغسيل أو تلف الملابس"
    ),
    "Information Technology": (
        "Information Technology: hotel WiFi, internet connection, computer systems, "
        "software, printers or network problems. "
        "تقنية المعلومات: واي فاي الفندق، الإنترنت، أنظمة الكمبيوتر، البرامج، "
        "الطابعات أو مشاكل الشبكة"
    ),
    "Guest Relations": (
        "Guest Relations: complaints about staff attitude, rude employees, poor treatment, "
        "guest dissatisfaction, service complaints, asking for a manager or compensation. "
        "علاقات النزلاء: سوء تعامل الموظفين، الموظف الوقح، سوء الخدمة، "
        "عدم رضا النزيل، الشكوى من التعامل أو طلب المدير أو التعويض"
    ),
    "Reservations": (
        "Reservations: booking a room, reservation confirmation, changing or cancelling a booking, "
        "booking dates, room availability or reservation errors. "
        "الحجوزات: حجز غرفة، تأكيد الحجز، تعديل أو إلغاء الحجز، تاريخ الحجز، "
        "توفر الغرف أو أخطاء الحجز"
    )
}

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [
    "Unclear complaint or not enough information to identify the hotel department: "
    "شكوى غير واضحة أو لا توجد معلومات كافية لتحديد القسم"
]
LABEL_TO_DEPARTMENT = {label: department for department, label in DEPARTMENT_LABELS.items()}
UNCLEAR_LABEL = MODEL_LABELS[-1]


def normalize_text(value):
    if value is None:
        return ""

    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = text.replace("ـ", "")

    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه",
        "ک": "ك", "ی": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def clean_complaint(text):
    if not text:
        return ""

    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    return normalize_text(text)


def contains_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", text))


@lru_cache(maxsize=1)
def get_classifier():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)

    if not text:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    try:
        classifier = get_classifier()

        # Use an Arabic hypothesis for Arabic complaints and English for English complaints.
        if contains_arabic(text):
            hypothesis = "هذه الشكوى تتعلق بـ {}."
        else:
            hypothesis = "This hotel complaint concerns {}."

        result = classifier(
            text,
            candidate_labels=MODEL_LABELS,
            hypothesis_template=hypothesis,
            multi_label=False
        )

        predictions = []
        for label, score in zip(result["labels"], result["scores"]):
            department = LABEL_TO_DEPARTMENT.get(label, NEEDS_REVIEW)
            if label == UNCLEAR_LABEL:
                department = NEEDS_REVIEW

            predictions.append({
                "department": department,
                "confidence": round(float(score), 4),
                "label": label
            })

        if not predictions:
            return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

        best = predictions[0]
        # Avoid assigning an uncertain prediction automatically.
        second_score = predictions[1]["confidence"] if len(predictions) > 1 else 0.0
        if best["department"] == NEEDS_REVIEW or best["confidence"] < 0.30:
            department = NEEDS_REVIEW
        elif best["confidence"] - second_score < 0.025:
            department = NEEDS_REVIEW
        else:
            department = best["department"]

        return {
            "department": department,
            "confidence": best["confidence"],
            "top_predictions": predictions[:5]
        }

    except Exception as exc:
        print("Hugging Face classification failed:", repr(exc))
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "error": str(exc)
        }


def get_department_scores(complaint):
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}

    for prediction in result.get("top_predictions", []):
        department = prediction.get("department")
        if department in scores:
            scores[department] = prediction.get("confidence", 0.0)

    return scores


def classify_department(complaint, language="Arabic"):
    return analyze_complaint(complaint, language)["department"]


def start_worker(db_path=None):
    return None


if __name__ == "__main__":
    tests = [
        "استقبال",
        "الموظف سيئ",
        "إزعاج",
        "تنظيف",
        "الحمامات تحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "المكيف ما يبرد",
        "طلبت عشاء للغرفة وما وصل",
        "الواي فاي يفصل",
        "The bathroom needs cleaning",
        "The room needs tidying",
        "The air conditioner is not cooling",
        "Reception staff were rude",
        "Noisy room",
        "I have a problem"
    ]

    print("AL SHOHADA HOTEL - HUGGING FACE MODEL TEST")
    print("Model:", MODEL_NAME)
    print("Loading model. The first download may take time...")
    get_classifier()
    print("Model loaded.")

    for complaint in tests:
        result = analyze_complaint(complaint)
        print("\nComplaint:", complaint)
        print("Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Top predictions:", result["top_predictions"])
