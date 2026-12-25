import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Al Shohada Hotel - Arabic/English complaint classification
# نموذج Hugging Face متعدد اللغات، مع أمثلة توضيحية داخل أوصاف الأقسام.
# لا يستخدم Gemini ولا يتطلب تدريبًا جديدًا.

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"
NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations"
]

# كل وصف يتضمن تعريف القسم وأمثلة مصنفة بالعربي والإنجليزي.
# النموذج Zero-Shot؛ الأمثلة جزء من وصف المرشح وليست تدريبًا فعليًا.
DEPARTMENT_LABELS = {
    "Maintenance": (
        "Maintenance department handles repair and faults in hotel room equipment, "
        "air conditioning, electrical, lights, plumbing, leaking water, broken toilet or doors. "
        "Examples: المكيف ما يبرد؛ فيه تسريب موية؛ اللمبة خربانة؛ "
        "The air conditioner is not cooling; water is leaking; the room light is broken"
    ),
    "Reception": (
        "Reception and front desk handles check in, check out, room keys, guest registration, "
        "payments, hotel bills and reception procedures. "
        "Examples: مفتاح الغرفة ما يفتح؛ خطأ في الفاتورة؛ تأخر تسجيل الدخول؛ "
        "My room key does not work; there is an error in my bill; check-in took too long"
    ),
    "Parking": (
        "Parking department handles parking spaces, access, vehicle entry and valet parking. "
        "Examples: ما لقيت موقف لسيارتي؛ المواقف ممتلئة؛ "
        "I cannot find a parking space; the hotel parking lot is full"
    ),
    "Food and Beverage": (
        "Food and Beverage handles hotel restaurant, buffet, breakfast, lunch, dinner, "
        "food quality, cold or spoiled food, restaurant cleanliness and dining service. "
        "Examples: الأكل في المطعم بارد؛ الفطور سيئ؛ المطعم مو نظيف؛ "
        "The restaurant food was cold; breakfast tasted bad; the restaurant was not clean"
    ),
    "Room Service": (
        "Room Service handles guest room food delivery, in-room requests, towels, pillows, "
        "blankets, bottled water, room amenities and room cleaning requests. "
        "Examples: طلبت عشاء للغرفة وما وصل؛ ابغى مناشف؛ الغرفة تحتاج تنظيف؛ "
        "I ordered dinner to my room but it never arrived; please bring towels; my room needs cleaning"
    ),
    "Telephone and Central": (
        "Telephone and Central handles room telephone, operator, central calls, unanswered calls "
        "and wake up calls. Examples: تلفون الغرفة ما يشتغل؛ السنترال ما يرد؛ "
        "The room telephone is not working; nobody answered the operator"
    ),
    "Bell Desk": (
        "Bell Desk handles luggage, baggage delivery, luggage storage, bellboy assistance "
        "and baggage transportation. Examples: شنطي ما وصلت للغرفة؛ ابغى مساعدة في نقل العفش؛ "
        "My luggage was not delivered to my room; I need help carrying my bags"
    ),
    "Laundry": (
        "Laundry handles washing, ironing, collection and delivery of guest clothes, lost or damaged garments. "
        "Examples: ملابسي ضاعت من المغسلة؛ رجعت الملابس متضررة؛ "
        "My clothes were lost by the laundry; my clothes came back damaged"
    ),
    "Information Technology": (
        "Information Technology handles hotel WiFi, internet, computer systems, software, printers "
        "and network issues. Examples: الواي فاي يفصل؛ ما اقدر اتصل بشبكة الفندق؛ "
        "The WiFi keeps disconnecting; I cannot connect to the hotel network"
    ),
    "Guest Relations": (
        "Guest Relations handles complaints about employee behavior, rude staff, poor service, "
        "guest dissatisfaction, unfair treatment and requests to speak to management. "
        "Examples: الموظف تعامل معي بطريقة سيئة؛ ابغى أكلم المدير؛ الخدمة سيئة؛ "
        "A staff member was rude; I want to speak to a manager; the service was poor"
    ),
    "Reservations": (
        "Reservations handles room booking, booking confirmation, cancellation, changing dates, "
        "availability and booking errors. Examples: ابغى اغير تاريخ الحجز؛ ما وصلني تأكيد الحجز؛ "
        "حجزي انلغى بالغلط؛ I want to change my booking date; I did not receive confirmation"
    )
}

UNCLEAR_LABEL = (
    "an unclear complaint with insufficient information to identify a hotel department, "
    "for example عندي مشكلة or I have a problem"
)
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(value):
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = text.replace("ـ", "")
    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ک": "ك", "ی": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"
    ))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    arabic_replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "ابيك": "ابغى", "عايز": "ابغى",
        "مويا": "موية", "مويه": "موية", "مياة": "مياه",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي",
        "اسانسير": "مصعد", "اوتيل": "فندق",
        "تواليت": "مرحاض", "المرحاض": "مرحاض", "مراحيض": "مرحاض",
        "الحمامات": "حمام", "حمامات": "حمام",
        "ملايات": "شراشف", "الملايات": "شراشف", "ملاءات": "شراشف",
        "فوط": "مناشف", "فوطه": "منشفه", "مخدات": "مخده",
        "وسادات": "مخده", "بطانيات": "بطانيه", "لمبات": "لمبه",
        "افياش": "فيش", "مكيفات": "مكيف", "حجوزات": "حجز",
        "ثلاجات": "ثلاجه", "مغاسل": "مغسله", "حنفيات": "حنفيه",
        "بلاعات": "بلاعه", "سيفونات": "سيفون", "ريسبشن": "استقبال",
        "فرونت ديسك": "استقبال", "هاوس كيبنق": "housekeeping",
        "هاوسكيبنج": "housekeeping", "مينتيننس": "maintenance",
        "مانتننس": "maintenance", "روم سيرفس": "room service",
        "رومسيرفس": "room service", "لاندري": "laundry",
        "لاندرى": "laundry", "باركنق": "parking", "باركينج": "parking",
        "سيكيورتي": "security", "سكورتي": "security",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator", "اوبريتور": "operator"
    }
    for old, new in arabic_replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)
    return text


def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text
    )
    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text
    )
    return normalize_text(text)


@lru_cache(maxsize=1)
def get_classifier():
    # نموذج صغير لتقليل وقت وحجم التنزيل في Streamlit Cloud.
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)
    if not text or len(text.split()) < 2:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    try:
        model = get_classifier()
        result = model(
            text,
            candidate_labels=MODEL_LABELS,
            hypothesis_template="This hotel complaint concerns {}.",
            multi_label=False
        )
    except Exception as exc:
        # تظهر تفاصيل الخطأ في Streamlit logs ولا نخفي فشل تحميل النموذج.
        print(f"Hugging Face model error: {exc}")
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "error": str(exc)
        }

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
    tests = [
        "المكيف ما يبرد", "The air conditioner is not cooling",
        "الحمام يحتاج تنظيف", "The bathroom needs cleaning",
        "طلبت عشاء للغرفة وما وصل", "I ordered dinner to my room but it never arrived",
        "الواي فاي يفصل", "The WiFi keeps disconnecting",
        "ملابسي ضاعت من المغسلة", "My clothes were lost by the laundry",
        "ما لقيت موقف لسيارتي", "I cannot find a parking space",
        "ابغى اغير تاريخ الحجز", "I want to change my reservation date",
        "موظف الاستقبال تعامل معي بطريقة سيئة", "The receptionist was rude to me",
        "تلفون الغرفة ما يشتغل", "The room telephone is not working",
        "شنطي ما وصلت للغرفة", "My luggage was not delivered to my room",
        "عندي مشكلة", "I have a problem"
    ]
    print("Testing Hugging Face model:", MODEL_NAME)
    for complaint in tests:
        print("\\nComplaint:", complaint)
        print("Result:", analyze_complaint(complaint))
