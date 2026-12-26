import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face multilingual Zero-Shot model
# تمت إضافة أمثلة عربية وإنجليزية ضمن أوصاف الأقسام المرشحة
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"
NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance", "Housekeeping", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations",
    "Public Areas", "Security", "Other Services"
]

# أوصاف الأقسام + أمثلة توضيحية على الشكاوى التي تنتمي لكل قسم.
# يرسل النظام هذه الأوصاف إلى نموذج Zero-Shot كـ candidate labels.
# هذا ليس تدريبًا للنموذج ولا Few-Shot prompt حقيقيًا؛ بل توسيع للأوصاف.

DEPARTMENT_LABELS = {
    "Housekeeping": (
        "Housekeeping department: guest room cleaning, bathroom hygiene, dirty or "
        "unclean rooms and bathrooms, dust, stains, bed sheets, towels, room tidiness "
        "and cleaning quality. Examples: الحمام مو نظيف؛ الغرفة وسخة؛ "
        "The bathroom is dirty; my room is not clean; there are stains on the sheets."
    ),
    "Public Areas": (
        "Public Areas department: cleanliness and upkeep of shared hotel spaces such "
        "as lobby, corridors, elevators, public restrooms and common areas. Examples: "
        "دورة المياه العامة مو نظيفة؛ اللوبي وسخ؛ The public restroom is dirty; the lobby is messy."
    ),
    "Security": (
        "Security department: safety, security incidents, suspicious activity and "
        "guest safety concerns. Examples: فيه مشكلة أمنية؛ I have a security concern."
    ),
    "Other Services": (
        "Other Services department: hotel complaints that do not clearly fit any "
        "specific department or service. Examples: عندي مشكلة غير واضحة؛ I have an issue."
    ),
    "Maintenance": (
        "Maintenance department: repairing broken hotel room equipment, air conditioning "
        "not cooling, electrical faults, broken lights, plumbing problems, leaking water, "
        "broken toilets, damaged doors and bathroom repairs. Examples: "
        "المكيف ما يبرد؛ فيه تسريب موية؛ اللمبة خربانة؛ "
        "The air conditioner is not cooling; water is leaking; the room light is broken."
    ),
    "Reception": (
        "Reception department: front desk, check in, check out, room keys, guest registration, "
        "payment problems, hotel bills and reception procedures. Examples: "
        "مفتاح الغرفة ما يفتح؛ فيه خطأ في الفاتورة؛ تأخر تسجيل الدخول؛ "
        "My room key does not work; there is an error in my bill; check-in took too long."
    ),
    "Parking": (
        "Parking department: parking spaces, parking access, vehicle entry, valet parking "
        "and finding a parking space. Examples: ما لقيت موقف؛ المواقف ممتلئة؛ "
        "I cannot find a parking space; the hotel parking lot is full."
    ),
    "Food and Beverage": (
        "Food and Beverage department: restaurant food quality, buffet, breakfast, lunch, "
        "dinner, spoiled or cold food, restaurant cleanliness, food taste and restaurant service. "
        "Examples: الأكل بارد؛ الفطور سيئ؛ المطعم مو نظيف؛ "
        "The food is cold; breakfast tasted bad; the restaurant is not clean."
    ),
    "Room Service": (
        "Room Service department: delivering food orders to guest rooms, room service requests, "
        "towels, pillows, blankets, bottled water, room amenities, room cleaning requests "
        "and missing room supplies. Examples: طلبت عشاء وما وصل؛ ابغى مناشف؛ الغرفة تحتاج تنظيف؛ "
        "I ordered dinner but it never arrived; please bring towels; my room needs cleaning."
    ),
    "Telephone and Central": (
        "Telephone and Central department: room telephone, operator, central telephone calls, "
        "unanswered calls, wake up calls and telephone communication problems. Examples: "
        "تلفون الغرفة ما يشتغل؛ السنترال ما يرد؛ ما جتني مكالمة الإيقاظ؛ "
        "The room phone is not working; nobody answered the operator; I missed my wake-up call."
    ),
    "Bell Desk": (
        "Bell Desk department: luggage and baggage handling, suitcases delivered to rooms, "
        "luggage storage, collection, bellboy assistance and baggage transportation. Examples: "
        "شنطي ما وصلت للغرفة؛ ابغى مساعدة في نقل العفش؛ "
        "My luggage was not delivered; I need help carrying my bags."
    ),
    "Laundry": (
        "Laundry department: washing and ironing guest clothes, laundry collection and delivery, "
        "lost clothes, damaged garments and laundry delays. Examples: ملابسي ضاعت؛ رجعت الملابس متضررة؛ "
        "My clothes were lost; my clothes came back damaged."
    ),
    "Information Technology": (
        "Information Technology department: hotel internet and WiFi, computer systems, software "
        "errors, printers, digital systems and network connectivity. Examples: الواي فاي يفصل؛ "
        "ما اقدر اتصل بالشبكة؛ النظام الإلكتروني لا يعمل؛ "
        "The WiFi keeps disconnecting; I cannot connect to the network; the computer system is down."
    ),
    "Guest Relations": (
        "Guest Relations department: complaints about employee behavior, rude staff, poor customer "
        "service, guest dissatisfaction, unfair treatment, requests to speak to management, "
        "compensation and general guest experience. Examples: الموظف تعامل معي بطريقة سيئة؛ "
        "ابغى أكلم المدير؛ الخدمة سيئة؛ A staff member was rude; I want to speak to a manager; "
        "the service was poor."
    ),
    "Reservations": (
        "Reservations department: room booking, booking confirmation, cancellation, changing dates, "
        "room availability, booking errors and reservation modifications. Examples: ابغى اغير تاريخ الحجز؛ "
        "ما وصلني تأكيد الحجز؛ حجزي انلغى بالغلط؛ "
        "I want to change my booking date; I did not receive confirmation; my reservation was cancelled by mistake."
    )
}

UNCLEAR_LABEL = (
    "an unclear hotel complaint with insufficient information to identify "
    "a specific department, for example: عندي مشكلة؛ I have a problem"
)
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English text normalization
# =========================================================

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




# =========================================================
# Clear complaint correction
# The Hugging Face model remains the primary classifier.
# This layer only corrects clear cleaning and repair complaints.
# =========================================================

def correct_clear_department(text, ai_department):
    text = normalize_text(text)

    public_area_patterns = [
        r"\bpublic restroom\b", r"\bpublic bathroom\b",
        r"\blobby\b", r"\bcorridor\b", r"\belevator\b",
        r"\bshared area\b", r"\bحمام عام\b", r"\bلوبي\b",
        r"\bالممر\b", r"\bمصعد\b", r"\bدوره المياه العامه\b"
    ]
    cleaning_patterns = [
        r"\bdirty\b", r"\bnot clean\b", r"\bunclean\b",
        r"\bneeds cleaning\b", r"\bneed cleaning\b",
        r"\bfilthy\b", r"\bdusty\b", r"\bstains?\b",
        r"\bmessy\b", r"\bوسخ\b", r"\bوصخ\b",
        r"\bمتسخ\b", r"\bغير نظيف\b", r"\bمو نظيف\b",
        r"\bمش نظيف\b", r"\bتحتاج تنظيف\b", r"\bيحتاج تنظيف\b",
        r"\bما تنظف\b", r"\bلم تنظف\b", r"\bنظافه\b",
        r"\bتنظيف\b", r"\bغبار\b", r"\bبقع\b"
    ]
    maintenance_patterns = [
        r"\bbroken\b", r"\bnot working\b", r"\bmalfunction\b",
        r"\bleaking\b", r"\bwater leak\b", r"\bleak\b",
        r"\bblocked\b", r"\bfaulty\b", r"\bخربان\b",
        r"\bخربانه\b", r"\bمعطل\b", r"\bما يشتغل\b",
        r"\bلا يعمل\b", r"\bتسريب\b", r"\bتهريب\b",
        r"\bانسداد\b", r"\bمكسور\b", r"\bعطل\b"
    ]
    bathroom_patterns = [
        r"\bbathroom\b", r"\btoilet\b", r"\bshower\b",
        r"\bsink\b", r"\brestroom\b", r"\bحمام\b",
        r"\bمرحاض\b", r"\bدوره المياه\b", r"\bمغسله\b"
    ]
    room_patterns = [
        r"\broom\b", r"\bbedroom\b", r"\bguest room\b",
        r"\bغرفه\b", r"\bغرفة\b"
    ]

    def matches(patterns):
        return any(re.search(pattern, text) for pattern in patterns)

    has_cleaning = matches(cleaning_patterns)
    has_maintenance = matches(maintenance_patterns)
    has_bathroom = matches(bathroom_patterns)
    has_room = matches(room_patterns)

    if has_cleaning and matches(public_area_patterns):
        return "Public Areas"
    if has_cleaning and (has_bathroom or has_room):
        return "Housekeeping"
    if has_maintenance and (has_bathroom or has_room):
        return "Maintenance"
    if has_cleaning:
        return "Housekeeping"

    return ai_department


# =========================================================
# Load the pretrained Hugging Face model
# =========================================================

@lru_cache(maxsize=1)
def get_classifier():
    """
    تحميل نموذج Hugging Face.
    إذا ظهر 401 فغالبًا توجد مشكلة صلاحية/وصول من Hugging Face،
    وليست مشكلة في نص الشكوى أو أوصاف الأقسام.
    """
    try:
        return pipeline(
            "zero-shot-classification",
            model=MODEL_NAME,
            device=-1
        )
    except Exception as exc:
        error_text = str(exc)

        if "401" in error_text or "Unauthorized" in error_text:
            raise RuntimeError(
                "تعذر الوصول إلى نموذج Hugging Face (401 Unauthorized). "
                "تحققي من أن النموذج عام وأن Hugging Face يسمح بتنزيل ملفاته. "
                "لم يتم تغيير اسم النموذج أو تجاوز صلاحياته."
            ) from exc

        raise RuntimeError(
            f"فشل تحميل نموذج Hugging Face: {error_text}"
        ) from exc


# =========================================================
# Complaint classification
# =========================================================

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
    except Exception as exc:
        # نرجع Needs Review بدل انهيار واجهة التطبيق بسبب فشل تحميل النموذج.
        # يمكن الاطلاع على تفاصيل الخطأ في سجلات Streamlit.
        print(f"AI model loading failed: {exc}")
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "error": str(exc)
        }

    # النموذج يقارن الشكوى بأوصاف الأقسام التي تتضمن أمثلة.
    # قالب Zero-Shot يظل جملة فرضية، وليس محادثة Few-Shot.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint concerns {}.",
        multi_label=False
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
            "label": label
        })

    if not predictions:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    best = predictions[0]
    department = correct_clear_department(text, best["department"])

    return {
        "department": department,
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


# =========================================================
# Department scores - compatible with the existing app
# =========================================================

def get_department_scores(complaint):
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}

    for prediction in result["top_predictions"]:
        department = prediction["department"]
        if department in scores:
            scores[department] = prediction["confidence"]

    return scores


# =========================================================
# Compatibility function
# =========================================================

def classify_department(complaint, language="Arabic"):
    result = analyze_complaint(complaint, language)
    return result["department"]


def start_worker(db_path=None):
    return None


# =========================================================
# Test complaints
# =========================================================

if __name__ == "__main__":
    tests = [
        "المكيف ما يبرد",
        "The air conditioner is not cooling",
        "الحمام يحتاج تنظيف",
        "The bathroom needs cleaning",
        "the bathroom is not clean",
        "The bathroom is dirty",
        "دورة المياه العامة مو نظيفة",
        "The public restroom is dirty",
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

    print("\\nAL SHOHADA HOTEL CLASSIFICATION TEST")
    print("=" * 60)
    print("Loading Hugging Face model...")
    get_classifier()
    print("Model loaded successfully!")

    for complaint in tests:
        result = analyze_complaint(complaint)
        print("\\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Top Predictions:")
        for prediction in result["top_predictions"]:
            print(prediction["department"], prediction["confidence"])

    print("=" * 60)
