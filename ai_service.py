import re
import unicodedata


# =====================================================
# SETTINGS
# =====================================================

DEPARTMENTS = [
    "Food and Beverage",
    "Housekeeping",
    "Maintenance",
    "Reception",
    "Room Service",
    "Telephone and Central",
    "Bell Desk",
    "Security",
    "Laundry",
    "Information Technology",
    "Parking",
    "Guest Relations",
    "Reservations",
    "Public Areas",
    "Other Services"
]

NEEDS_REVIEW = "Needs Review"


# =====================================================
# TEXT NORMALIZATION
# =====================================================

def normalize_text(text):
    """Normalize Arabic and English complaint text."""

    if not text:
        return ""

    text = str(text).lower().strip()

    # Remove Arabic diacritics
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)

    # Normalize Arabic letters
    text = text.replace("أ", "ا")
    text = text.replace("إ", "ا")
    text = text.replace("آ", "ا")
    text = text.replace("ى", "ي")
    text = text.replace("ة", "ه")

    # Normalize Arabic and Persian digits
    digit_map = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789"
    )
    text = text.translate(digit_map)

    # Remove punctuation and extra spaces
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =====================================================
# PRIVACY FILTER
# =====================================================

def clean_complaint(text):

    if not text:
        return ""

    text = str(text)

    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL REMOVED]",
        text
    )

    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        "[PHONE REMOVED]",
        text
    )

    text = re.sub(
        r"(room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+",
        "[ROOM REMOVED]",
        text,
        flags=re.IGNORECASE
    )

    return text.strip()


# =====================================================
# DEPARTMENT KEYWORDS
# =====================================================

DEPARTMENT_KEYWORDS = {

    "Food and Beverage": [
        "restaurant", "buffet", "breakfast", "lunch", "dinner",
        "food", "meal", "food quality", "cold food", "raw food",
        "spoiled food", "bad food", "drink", "juice", "coffee",
        "tea", "waiter", "waitress", "menu", "dining",
        "المطعم", "بوفيه", "الفطور", "الافطار", "الغداء",
        "العشاء", "الاكل", "الطعام", "الوجبه", "وجبه",
        "الاكل بارد", "الاكل سيء", "الاكل مو طازج",
        "الاكل مو مستوي", "الاكل فاسد", "المشروبات",
        "العصير", "القهوه", "الشاي", "النادل", "المنيو"
    ],

    "Housekeeping": [
        "room cleaning", "cleaning room", "dirty room",
        "room is dirty", "unclean room", "clean my room",
        "towels", "bedsheet", "bed sheets", "pillow",
        "blanket", "dust", "dirty bathroom", "dirty floor",
        "room cleanliness", "cleaning service",
        "تنظيف الغرفه", "نظافه الغرفه", "الغرفه وسخه",
        "الغرفه غير نظيفه", "الغرفه مو نظيفه",
        "الغرفه متسخه", "ابغى تنظيف", "ابي تنظيف",
        "تنظيف الغرف", "المناشف", "الفوط", "المخدات",
        "المخده", "البطانيه", "الشراشف", "الملايات",
        "الحمام وسخ", "الغبار", "النظافه"
    ],

    "Maintenance": [
        "air conditioning", "air conditioner", "ac not working",
        "ac broken", "aircon", "heater", "heating",
        "electricity", "electrical", "power outage",
        "light not working", "broken light", "plumbing",
        "water leak", "leaking water", "blocked drain",
        "broken shower", "broken toilet", "broken door",
        "broken furniture", "not working", "repair",
        "المكيف", "التكييف", "المكيف خربان",
        "المكيف ما يبرد", "المكيف ما يشتغل",
        "المكيف ضعيف", "التكييف ضعيف",
        "الكهرباء", "الكهربا", "انقطاع الكهرباء",
        "النور", "اللمبه", "الاضاءه",
        "تسريب ماء", "تسريب موية", "تهريب موية",
        "ماسوره", "السباكه", "الحنفيه",
        "الدش خربان", "الشاور خربان",
        "المرحاض خربان", "الباب خربان",
        "الاثاث خربان", "عطل", "خربان", "صيانة",
        "صيانه", "اصلاح", "مكسور"
    ],

    "Reception": [
        "check in", "check-in", "check out", "check-out",
        "reception desk", "front desk", "receptionist",
        "waiting at reception", "room key", "key card",
        "wrong bill", "billing", "invoice", "payment",
        "long wait at reception",
        "الاستقبال", "موظف الاستقبال", "موظفه الاستقبال",
        "تسجيل الدخول", "تسجيل الخروج",
        "تشيك ان", "تشيك اوت", "مفتاح الغرفه",
        "بطاقه الغرفه", "الفاتوره", "الحساب",
        "الدفع", "المحاسبه", "انتظار الاستقبال"
    ],

    "Room Service": [
        "room service", "order to room", "food delivery",
        "deliver to room", "room order", "in room dining",
        "missing room order", "late room service",
        "خدمه الغرف", "خدمة الغرف", "طلب غرفه",
        "طلب للغرفه", "توصيل للغرفه", "اطلب للغرفه",
        "ابغى اطلب للغرفه", "ابي اطلب للغرفه",
        "توصيل الطلب", "طلب متاخر", "الطلب ما وصل",
        "الطلب ما جاني", "تأخر الطلب", "تاخر الطلب"
    ],

    "Telephone and Central": [
        "hotel phone", "room phone", "telephone",
        "phone line", "phone not working", "call center",
        "operator", "cannot call", "no dial tone",
        "التليفون", "التلفون", "الهاتف",
        "هاتف الغرفه", "تلفون الغرفه",
        "السنترال", "الاتصالات", "الاتصال",
        "ما اقدر اتصل", "الهاتف لا يعمل",
        "التلفون خربان", "الخط مشغول"
    ],

    "Bell Desk": [
        "luggage", "baggage", "suitcase", "baggage delivery",
        "luggage delivery", "bell boy", "bell desk",
        "carry bags", "lost luggage",
        "الحقائب", "الشنط", "الشنطه", "الحقائب",
        "حمل الشنط", "توصيل الشنط", "نقل الحقائب",
        "عامل الحقائب", "موظف حمل الحقائب",
        "العفش", "الامتعه"
    ],

    "Security": [
        "security", "theft", "stolen", "missing belongings",
        "harassment", "threat", "fight", "unsafe",
        "suspicious person", "unauthorized entry",
        "سرقه", "انسرقت", "مسروق", "مفقودات",
        "تحرش", "تهديد", "مضايقه", "مضايقات",
        "مشكله امنيه", "شخص غريب", "دخول بدون اذن",
        "عدم الامان", "الامن", "السلامه", "شجار"
    ],

    "Laundry": [
        "laundry", "washing clothes", "dry cleaning",
        "ironing", "clothes damaged", "missing clothes",
        "clothes not returned", "laundry service",
        "المغسله", "الغسيل", "غسيل الملابس",
        "كي الملابس", "كوي الملابس", "تنظيف الملابس",
        "ملابسي", "ملابس ضاعت", "الملابس ضاعت",
        "الملابس تضررت", "ملابس تالفه",
        "ملابس ما رجعت", "المكوى"
    ],

    "Information Technology": [
        "wifi", "wi-fi", "internet", "network",
        "connection", "slow internet", "no internet",
        "internet not working", "password wifi",
        "computer", "printer", "system error",
        "application", "software", "technical issue",
        "الواي فاي", "الوايفاي", "الانترنت",
        "الشبكه", "الشبكة", "الشبكه ضعيفه",
        "النت ضعيف", "النت فاصل", "النت ما يشتغل",
        "ما فيه انترنت", "كلمه مرور الواي فاي",
        "الكمبيوتر", "الطابعه", "النظام",
        "مشكله تقنيه", "مشكله فنيه", "التطبيق"
    ],

    "Parking": [
        "parking", "car park", "valet", "parking space",
        "parking spot", "car parking", "vehicle",
        "مواقف", "المواقف", "موقف السياره",
        "مواقف السيارات", "الفاليه", "صف السيارات",
        "السياره", "سيارتي", "موقف", "ركن السياره"
    ],

    "Guest Relations": [
        "guest relations", "customer service",
        "complaint handling", "bad experience",
        "unhappy with service", "general dissatisfaction",
        "staff behavior", "rude staff", "unprofessional staff",
        "تجربه سيئه", "تجربة سيئة", "غير راضي",
        "مو راضي", "غير راضيه", "مو راضيه",
        "تعامل الموظفين", "اسلوب الموظف",
        "الموظف غير محترم", "الموظفه غير محترمه",
        "سوء التعامل", "خدمه سيئه", "شكوى عامه"
    ],

    "Reservations": [
        "reservation", "booking", "book a room",
        "cancel booking", "booking cancellation",
        "change reservation", "modify booking",
        "booking confirmation", "booking date",
        "double booking", "room reservation",
        "حجز", "الحجز", "حجوزات", "تأكيد الحجز",
        "تاكيد الحجز", "الغاء الحجز", "الغاء حجز",
        "تعديل الحجز", "تغيير الحجز",
        "موعد الحجز", "تاريخ الحجز",
        "حجز غرفه", "حجز غرفة", "حجز مكرر"
    ],

    "Public Areas": [
        "lobby", "corridor", "hallway", "elevator",
        "lift", "public bathroom", "public toilet",
        "public area", "hotel entrance", "waiting area",
        "common area", "public facilities",
        "اللوبي", "الردهة", "الممر", "الممرات",
        "المصعد", "الاسانسير", "دورات المياه العامه",
        "دوره المياه العامه", "مدخل الفندق",
        "المدخل", "المرافق العامه", "المناطق العامه",
        "الصاله", "صاله الانتظار"
    ],

    "Other Services": [
        "other service", "miscellaneous service"
    ]
}


# =====================================================
# CLASSIFICATION ENGINE
# =====================================================

def get_department_scores(complaint):

    normalized = normalize_text(clean_complaint(complaint))

    scores = {}

    for department in DEPARTMENTS:

        score = 0

        keywords = DEPARTMENT_KEYWORDS.get(department, [])

        for keyword in keywords:

            normalized_keyword = normalize_text(keyword)

            if not normalized_keyword:
                continue

            # Multi-word phrases receive stronger scores
            if " " in normalized_keyword:

                if normalized_keyword in normalized:
                    score += 3

            else:

                # English words use word boundaries
                if re.search(
                    r"(?<!\w)" + re.escape(normalized_keyword) + r"(?!\w)",
                    normalized
                ):
                    score += 1.5

                # Arabic words can have attached prefixes/suffixes
                elif re.search(
                    re.escape(normalized_keyword),
                    normalized
                ):
                    score += 1

        scores[department] = score

    return scores


def classify_department(complaint, language="Arabic"):

    if not complaint or not str(complaint).strip():
        return NEEDS_REVIEW

    scores = get_department_scores(complaint)

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_department, best_score = ranked[0]
    second_score = ranked[1][1]

    # No meaningful keyword match
    if best_score < 1.5:
        return NEEDS_REVIEW

    # If two departments have very similar scores,
    # leave the complaint for manager review
    if best_score - second_score < 1:
        return NEEDS_REVIEW

    return best_department


# =====================================================
# COMPATIBILITY
# =====================================================

def analyze_complaint(complaint, language="Arabic"):

    department = classify_department(
        complaint,
        language
    )

    return {
        "department": department
    }


def start_worker(db_path=None):
    return None
