# Al Shohada Hotel - AI complaint department classification
# Multilingual Hugging Face zero-shot NLI model for Arabic and English.
# Public functions kept compatible with the existing Streamlit application:
# DEPARTMENTS, NEEDS_REVIEW, normalize_text, clean_complaint,
# get_classifier, analyze_complaint, get_department_scores,
# classify_department, start_worker.

import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# A different multilingual NLI model from the previous Horizon model.
# It supports Arabic and English zero-shot classification.
MODEL_NAME = "MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7"
NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance", "Housekeeping", "Reception", "Parking",
    "Food and Beverage", "Room Service", "Telephone and Central",
    "Bell Desk", "Laundry", "Information Technology",
    "Guest Relations", "Reservations"
]

# English descriptions make each department's actual responsibilities clear.
ENGLISH_LABELS = {
    "Maintenance": "technical repair and maintenance of broken or faulty hotel equipment, air conditioning that does not cool, plumbing leaks, blocked or broken toilets, faulty showers, electrical faults, lights, doors, locks and damaged fixtures",
    "Housekeeping": "cleaning and tidying guest rooms and bathrooms, dirty toilets that need cleaning, dirty floors, dust, stained sheets, changing bed linen and towels, making beds, arranging rooms and room cleanliness",
    "Reception": "front desk and reception procedures, check in, check out, guest registration, room keys, reception queues, hotel bills and payment at the front desk",
    "Parking": "hotel parking, finding a parking space, car park access, vehicle entry and exit, valet parking and parking attendant service",
    "Food and Beverage": "hotel restaurant and buffet dining, food quality, breakfast, meals, cold or spoiled food, restaurant cleanliness and restaurant staff service",
    "Room Service": "guest requests and deliveries directly to the room, room service food orders, missing requested amenities, extra pillows, blankets, bottled water and supplies delivered to the room",
    "Telephone and Central": "hotel room telephone, operator and central phone services, wake up calls, calls not answered and telephone communication problems",
    "Bell Desk": "guest luggage and baggage assistance, suitcases, luggage storage, baggage collection and delivery to guest rooms, bellboy service",
    "Laundry": "washing and ironing guest clothes, laundry collection and delivery, lost or damaged garments and delayed laundry service",
    "Information Technology": "hotel WiFi and internet connectivity, computer systems, printers, software, network and digital system faults",
    "Guest Relations": "guest dissatisfaction and complaints about staff behavior, rude or disrespectful employees, poor treatment, customer service, requests to speak to management and guest experience concerns",
    "Reservations": "hotel bookings and reservations, booking confirmation, cancellation, changing booking dates, room availability and reservation errors"
}

# Arabic candidate descriptions are used for Arabic complaints. They intentionally
# distinguish cleaning/tidiness from repair, and front desk tasks from staff conduct.
ARABIC_LABELS = {
    "Maintenance": "اعطال فنية واصلاحات في الفندق مثل المكيف الذي لا يعمل او لا يبرد وتسرب المياه والسباكة والمرحاض المسدود او المكسور والدش والاضاءة والكهرباء والابواب والاقفال والاثاث او الاجهزة التالفة. هذا القسم للاعطال والاصلاح وليس لتنظيف الحمام او ترتيب الغرفة",
    "Housekeeping": "تنظيف الغرف والحمامات وترتيبها ونظافتها مثل الحمام الذي يحتاج تنظيف والمرحاض المتسخ والارضية المتسخة والغبار وتغيير الشراشف والمناشف وترتيب السرير وتنظيف الغرفة وترتيبها. هذا القسم للنظافة والترتيب وليس للاعطال الفنية او اصلاح المكيف والسباكة",
    "Reception": "خدمات موظفي الاستقبال ومكتب الاستقبال مثل تسجيل الدخول والخروج وتسجيل النزيل ومفتاح الغرفة والفواتير والدفع واجراءات الاستقبال والانتظار عند مكتب الاستقبال",
    "Parking": "مواقف السيارات في الفندق وعدم توفر موقف وصعوبة دخول السيارة او خروجها وخدمة صف السيارات ومواقف النزلاء",
    "Food and Beverage": "مطعم الفندق والبوفيه والوجبات والفطور وجودة الطعام والطعام البارد او الفاسد ونظافة المطعم وخدمة موظفي المطعم",
    "Room Service": "طلبات النزلاء التي يتم توصيلها الى الغرفة مثل طلب الطعام من خدمة الغرف او طلب مناشف او مخدات او بطانيات او مياه او مستلزمات اضافية وتوصيل الطلبات للغرفة",
    "Telephone and Central": "هاتف الغرفة والسنترال وخدمة المشغل ومكالمات الفندق وطلب wake up call والهاتف الذي لا يعمل او المكالمات التي لا يتم الرد عليها",
    "Bell Desk": "خدمة حمل ونقل حقائب النزلاء والشنط وتخزينها واستلامها وتوصيلها الى الغرفة وخدمة عامل حمل الحقائب",
    "Laundry": "غسيل وكي ملابس النزلاء واستلام الملابس وتسليمها والتأخير في خدمة المغسلة او فقدان الملابس او تلفها",
    "Information Technology": "مشاكل الانترنت والواي فاي وشبكة الفندق والكمبيوتر والطابعة والبرامج والانظمة الرقمية والاعطال التقنية في النظام",
    "Guest Relations": "عدم رضا النزيل وشكوى سوء تعامل الموظفين او اسلوبهم او قلة الاحترام او الخدمة السيئة او المعاملة غير المناسبة او طلب التحدث مع المدير او شكوى عن تجربة النزيل",
    "Reservations": "الحجوزات وتأكيد الحجز والغاء الحجز وتغيير تاريخ الحجز وتوفر الغرف ومشاكل تعديل الحجز او اخطاء الحجز"
}

# The model compares the complaint with these department descriptions.
# No hand-written keyword score is mixed into the model's prediction.


def normalize_text(value):
    """Standardize Arabic/English text while preserving its meaning."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = text.replace("", "")
    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ك": "ك", "ي": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans("01234567890123456789", "01234567890123456789"))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    arabic_replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "عايز": "ابغى",
        "مويا": "موية", "مويه": "موية", "مياة": "مياه",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي",
        "اسانسير": "مصعد", "اوتيل": "فندق", "تواليت": "مرحاض",
        "المرحاض": "مرحاض", "مراحيض": "مرحاض", "الحمامات": "حمام",
        "حمامات": "حمام", "ملايات": "شراشف", "الملايات": "شراشف",
        "ملاءات": "شراشف", "فوط": "مناشف", "فوطه": "منشفه",
        "مخدات": "مخده", "وسادات": "مخده", "بطانيات": "بطانيه",
        "لمبات": "لمبه", "افياش": "فيش", "مكيفات": "مكيف",
        "حجوزات": "حجز", "ثلاجات": "ثلاجه", "مغاسل": "مغسله",
        "حنفيات": "حنفيه", "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "ريسبشن": "استقبال", "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping", "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance", "مانتننس": "maintenance",
        "روم سيرفس": "room service", "رومسيرفس": "room service",
        "لاندري": "laundry", "لاندرى": "laundry", "باركنق": "parking",
        "باركينج": "parking", "ريزرفيشن": "reservations",
        "رزرفيشن": "reservations", "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator", "اوبريتور": "operator"
    }
    for old, new in arabic_replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)
    return text


def clean_complaint(text):
    """Remove contact details and normalize the remaining complaint."""
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-90-90-9]{8,12}(?!\w)", " ", text)
    return normalize_text(text)


def _contains_arabic(text):
    return bool(re.search(r"[\u0600-\u06FF]", text or ""))


@lru_cache(maxsize=1)
def get_classifier():
    """Load and cache the Hugging Face multilingual zero-shot model."""
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


def analyze_complaint(complaint, language="Arabic"):
    """Return the AI-selected department, confidence and ranked alternatives."""
    text = clean_complaint(complaint)
    if not text or len(text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    is_arabic = _contains_arabic(text) or str(language).lower().startswith("ar")
    labels_by_department = ARABIC_LABELS if is_arabic else ENGLISH_LABELS
    candidate_labels = list(labels_by_department.values())
    label_to_department = {label: department for department, label in labels_by_department.items()}
    template = "هذه الشكوى تتعلق بقسم {} في الفندق." if is_arabic else "This hotel complaint concerns the {} department."

    try:
        result = get_classifier()(
            text,
            candidate_labels=candidate_labels,
            hypothesis_template=template,
            multi_label=False
        )
    except Exception as exc:
        # Return the compatible response shape so the app does not crash.
        # The error is logged to the hosting console for deployment debugging.
        print(f"Hugging Face classification error: {exc}")
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": [], "error": str(exc)}

    predictions = []
    for label, score in zip(result.get("labels", []), result.get("scores", [])):
        department = label_to_department.get(label, NEEDS_REVIEW)
        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "ai_confidence": round(float(score), 4),
            "weight_score": 0.0,
            "label": label
        })

    if not predictions:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    # A clear, non-empty complaint is assigned to the AI's highest-ranked
    # department instead of being rejected by an arbitrary low-score threshold.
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


def get_department_scores(complaint):
    """Return a score for every department, preserving the existing app API."""
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}
    for prediction in result.get("top_predictions", []):
        department = prediction.get("department")
        if department in scores:
            scores[department] = prediction.get("confidence", 0.0)
    return scores


def classify_department(complaint, language="Arabic"):
    """Compatibility wrapper returning only the department name."""
    return analyze_complaint(complaint, language).get("department", NEEDS_REVIEW)


def start_worker(db_path=None):
    """Compatibility placeholder; classification runs when a complaint is submitted."""
    return None


if __name__ == "__main__":
    # Representative Arabic and English examples for manual deployment checks.
    test_cases = [
        ("الحمامات تحتاج تنظيف", "Housekeeping"),
        ("الغرفة تحتاج ترتيب", "Housekeeping"),
        ("المكيف خربان وما يبرد", "Maintenance"),
        ("الحمام فيه تسريب مياه", "Maintenance"),
        ("موظف الاستقبال تعامل معي بطريقة سيئة", "Guest Relations"),
        ("ابغى اغير تاريخ الحجز", "Reservations"),
        ("طلبت عشاء للغرفة وما وصل", "Room Service"),
        ("الواي فاي يفصل", "Information Technology"),
        ("The bathroom needs cleaning", "Housekeeping"),
        ("The air conditioner is broken and not cooling", "Maintenance"),
        ("The receptionist was rude to me", "Guest Relations"),
        ("I want to change my reservation date", "Reservations"),
        ("I ordered dinner to my room but it never arrived", "Room Service"),
        ("The WiFi keeps disconnecting", "Information Technology"),
        ("عندي مشكلة", "Needs Review")
    ]
    print(f"Loading model: {MODEL_NAME}")
    get_classifier()
    for complaint, expected in test_cases:
        result = analyze_complaint(complaint)
        print(f"Complaint: {complaint}\nExpected: {expected}\nPredicted: {result['department']} | Confidence: {result['confidence']}\n")
