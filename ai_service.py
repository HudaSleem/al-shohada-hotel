# I imported re to handle text patterns such as removing contact details,
# cleaning punctuation, and replacing spelling variations in guest complaints.
import re

# This library helps standardize Unicode text so similar characters
# are represented consistently before the complaint reaches the AI model.
import unicodedata

# lru_cache stores loaded models so they are initialized only once.
from functools import lru_cache

# Hugging Face pipeline loads pretrained translation and zero-shot AI models.
from transformers import pipeline


# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Arabic Translation + Hugging Face Zero-Shot AI
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"
TRANSLATION_MODEL_NAME = "Helsinki-NLP/opus-mt-ar-en"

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

DEPARTMENT_LABELS = {
    "Maintenance": (
        "technical faults, broken equipment and repair problems "
        "inside hotel rooms and bathrooms, air conditioner not cooling "
        "or not working, water leaking from pipes or plumbing, broken toilet, "
        "faulty shower, broken sink, electrical problems, lights not working, "
        "damaged doors and locks, equipment replacement and technical repairs. "
        "Not routine room cleaning, dust removal or general room tidiness"
    ),
    "Housekeeping": (
        "hotel room cleaning, bathroom cleaning, dirty toilet that needs cleaning, "
        "dirty floors, dust on furniture, dirty mirrors, dirty sheets and bed linen, "
        "making beds, changing used towels, cleaning the room, room tidiness "
        "and maintaining room cleanliness. Not broken air conditioners, plumbing "
        "faults, water leaks, electrical failures or equipment repairs"
    ),
    "Reception": (
        "hotel reception and front desk services, check in, check out, room keys, "
        "guest registration, payment problems, hotel bills and reception procedures"
    ),
    "Parking": (
        "hotel parking services, unavailable parking spaces, parking access, "
        "vehicle entry, valet parking and problems finding a parking space"
    ),
    "Food and Beverage": (
        "food quality and dining in the hotel restaurant, buffet, breakfast, lunch, "
        "dinner, spoiled food, cold food, restaurant cleanliness, food taste "
        "and restaurant staff service"
    ),
    "Room Service": (
        "delivering food orders to the guest room, room service requests, "
        "missing towels, pillows, blankets, bottled water, room amenities "
        "and missing room supplies"
    ),
    "Telephone and Central": (
        "hotel room telephone not working, operator services, central telephone "
        "calls, unanswered calls, wake up calls and telephone communication problems"
    ),
    "Bell Desk": (
        "hotel luggage and baggage handling, suitcases not delivered to the room, "
        "luggage storage, luggage collection, bellboy assistance and baggage transportation"
    ),
    "Laundry": (
        "washing and ironing guest clothes, laundry collection and delivery, "
        "lost clothes, damaged garments, clothes not returned and laundry service delays"
    ),
    "Information Technology": (
        "hotel internet and WiFi connection problems, computer systems, technical "
        "software errors, printers, hotel digital systems and network connectivity problems"
    ),
    "Guest Relations": (
        "complaints about hotel employee behavior, rude staff, poor customer service, "
        "guest dissatisfaction, unfair treatment, requests to speak to management, "
        "compensation requests and general guest experience"
    ),
    "Reservations": (
        "hotel room booking and reservations, booking confirmation, reservation "
        "cancellation, changing booking dates, room availability, booking errors "
        "and reservation modifications"
    )
}

UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(value):
    if value is None:
        return ""

    text = unicodedata.normalize("NFKC", str(value)).lower().strip()

    text = re.sub(
        r"[\\u0610-\\u061A\\u064B-\\u065F\\u0670\\u06D6-\\u06ED]",
        "",
        text
    )
    text = text.replace("ـ", "")

    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه",
        "ک": "ك", "ی": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    text = re.sub(r"(.)\\1{2,}", r"\\1\\1", text)
    text = re.sub(r"[^\\w\\s]", " ", text)
    text = re.sub(r"\\s+", " ", text).strip()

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
        "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "ريسبشن": "استقبال", "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping", "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance", "مانتننس": "maintenance",
        "روم سيرفس": "room service", "رومسيرفس": "room service",
        "لاندري": "laundry", "لاندرى": "laundry",
        "باركنق": "parking", "باركينج": "parking",
        "سيكيورتي": "security", "سكورتي": "security",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator", "اوبريتور": "operator"
    }

    for old, new in arabic_replacements.items():
        text = re.sub(
            r"(?<!\\w)" + re.escape(old) + r"(?!\\w)",
            new,
            text
        )

    return text


def clean_complaint(text):
    if not text:
        return ""

    text = str(text)
    text = re.sub(
        r"\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}\\b",
        " ",
        text
    )
    text = re.sub(
        r"(?<!\\w)(?:\\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\\w)",
        " ",
        text
    )
    return normalize_text(text)


@lru_cache(maxsize=1)
def get_classifier():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


@lru_cache(maxsize=1)
def get_translator():
    return pipeline(
        "translation",
        model=TRANSLATION_MODEL_NAME,
        device=-1
    )


def translate_arabic_to_english(text):
    # Correct Unicode range: detect actual Arabic characters.
    if not re.search(r"[\\u0600-\\u06FF]", text):
        return text

    translated = get_translator()(
        text,
        max_length=256,
        truncation=True
    )
    return translated[0]["translation_text"].strip()


def classify_obvious_department(text):
    # This function only applies reliable, clear intent patterns.
    # Text is normalized before checking Arabic or English expressions.
    t = normalize_text(text)

    def has_any(*phrases):
        return any(phrase in t for phrase in phrases)

    # Staff behavior and safety issues take priority over location.
    if has_any(
        "employee tried to hit me", "staff tried to hit me",
        "the employee tried to hit me", "he tried to hit me",
        "staff threatened me", "employee threatened me",
        "الموظف حاول يضربني", "موظف حاول يضربني",
        "الموظف حاول يعتدي علي", "هددني الموظف",
        "الموظف هددني", "اعتدى علي الموظف", "ضربني الموظف",
        "حاول يضربني", "تعرضت لاعتداء"
    ):
        return "Security"

    if has_any(
        "parking attendant is rude", "valet is rude", "staff is rude",
        "employee is rude", "the employee was rude", "rude employee",
        "parking staff was rude", "staff treated me badly",
        "staff ignored me", "bad staff attitude", "poor customer service",
        "employee was disrespectful", "the guy in parking is rude",
        "الموظف في المواقف وقح", "عامل المواقف وقح", "موظف المواقف سيء",
        "موظف المواقف ما يحترم", "موظف المواقف قليل ادب",
        "الموظف قليل ادب", "الموظف وقح", "الموظفه وقحه",
        "الموظف تعامل معي بشكل سيء", "الموظف اسلوبه سيء",
        "عامل الفاليت سيء", "الفاليت قليل ادب",
        "الموظف تعامل معايا بشكل سيء", "الموظفين تعاملهم سيء",
        "خدمتهم سيئه", "ما احترموني", "اسلوبهم مو كويس",
        "موظف ما تعاون", "الموظف تجاهلني", "شكوى على موظف",
        "تجربتي مع الموظفين سيئه", "سوء تعامل", "تعامل سيء",
        "اسلوب الموظف", "مو محترم", "غير محترم", "غير متعاون",
        "تجاهلني", "تجاهلونا", "ما احترمني", "ما احترمنا",
        "خدمه سيئه", "معامله سيئه", "ابغى المدير", "ابي اكلم المدير",
        "rude staff", "speak to the manager"
    ):
        return "Guest Relations"

    if has_any(
        "the room is too small", "room is too small", "change my room",
        "i want a different room", "need another room", "i want a bigger room",
        "please move me to another room",
        "الغرفه صغيره", "الغرفة صغيرة", "الغرفه مره صغيره",
        "الغرفة مرة صغيرة", "ابغى اغير الغرفه", "ابغى غرفه اكبر",
        "ابي غرفه اكبر", "احتاج غرفه اكبر", "ابغى غرفه ثانيه",
        "ابي غرفه ثانيه", "غيروا لي الغرفه"
    ):
        return "Guest Relations"

    # Housekeeping: cleaning, dirt, dust, linen or room tidiness.
    if has_any(
        "bathroom needs cleaning", "dirty bathroom", "bathroom is dirty",
        "bathroom is not clean", "toilet needs cleaning", "dirty toilet",
        "room needs cleaning", "room is dirty", "room is not clean",
        "room needs tidying", "room is messy", "dirty towels",
        "dirty sheets", "bed is not made", "dusty room",
        "there is dust in my room", "needs cleaning", "not clean",
        "dirty", "the bathroom needs cleaning", "the room needs tidying",
        "الحمام يحتاج تنظيف", "الحمامات تحتاج تنظيف",
        "دوره المياه تحتاج تنظيف", "المرحاض يحتاج تنظيف",
        "الحمام متسخ", "الحمام وسخ", "الحمام مو نظيف",
        "المغسله تحتاج تنظيف", "البانيو يحتاج تنظيف", "الدش يحتاج تنظيف",
        "المكيف يحتاج تنظيف", "فلتر المكيف يحتاج تنظيف",
        "المكيف مليان غبار", "الباب يحتاج تنظيف", "الباب متسخ",
        "الباب وسخ", "الباب عليه بقع", "الشباك يحتاج تنظيف",
        "الارض تحتاج تنظيف", "الارضيه تحتاج تنظيف", "فيه غبار",
        "عليه غبار", "عليها غبار", "بقع على", "وسخ على",
        "الحمام يبغاله تنظيف", "الحمام يبغى تنظيف", "الحمام يحتاج يتنظف",
        "الحمامات يبغالها تنظيف", "نظافه الحمام", "دوره المياه مو نظيفه",
        "دوره المياه وسخه", "الحمام مو مرتب", "الحمام غير مرتب",
        "الغرفه يبغالها ترتيب", "الغرفه تحتاج ترتب", "رتبوا الغرفه",
        "الغرفه مو نظيفه", "الغرفه وسخه", "الغرفه مليانه غبار",
        "السرير يبغاله ترتيب", "المناشف مو نظيفه", "الفوط مو نظيفه",
        "الشراشف مو نظيفه", "الملايه وسخه", "فيه غبار بالغرفه",
        "الجدار متسخ", "الارض مو نظيفه", "المكان يحتاج تنظيف",
        "يبغاله تنظيف", "يبغالها تنظيف", "يبغاله ترتيب", "يبغالها ترتيب",
        "الحمام غير نظيف", "الغرفة تحتاج تنظيف", "الغرفة غير نظيفة",
        "الغرفة متسخة", "الغرفة تحتاج ترتيب", "المناشف متسخة",
        "الشراشف وسخة", "السرير مو مرتب"
    ):
        return "Housekeeping"

    # Maintenance: actual technical failure, damage, blockage or leak.
    if has_any(
        "air conditioner is not cooling", "ac is not cooling",
        "air conditioner is broken", "broken bathroom fixture",
        "bathroom is leaking", "sink is leaking", "sink is blocked",
        "toilet is broken", "toilet won't flush", "shower is broken",
        "broken door", "door will not close", "broken lock",
        "broken window", "light is not working", "water pipe is leaking",
        "not working", "doesn't work", "won't turn on", "not cooling",
        "water is leaking", "leak in", "broken toilet", "blocked drain",
        "faulty shower", "light does not work", "repair needed",
        "الحمام فيه تسريب", "الحمام يسرب", "المغسله تسرب",
        "المغسله مسدوده", "الحنفيه تسرب", "الحنفيه تنقط",
        "السيفون خربان", "السيفون ما يسحب", "السيفون ما يشتغل",
        "الدش خربان", "الدش ما يشتغل", "الدش ما يطلع ماء",
        "المكيف خربان", "المكيف ما يشتغل", "المكيف ما يبرد",
        "المكيف يطلع هواء حار", "باب مكسور", "الباب مكسور",
        "الباب ما يقفل", "القفل خربان", "الشباك مكسور",
        "الشباك ما يقفل", "اللمبه خربانه", "النور ما يشتغل",
        "فيه تسريب ماء", "فيه تهريب ماء", "ماسوره مكسوره",
        "التكييف خربان", "التكييف ما يبرد", "النور طافي",
        "اللمبه محروقه", "الاضاءه ما تشتغل", "فيه تسريب",
        "المويه تنقط", "الماء ينقط", "المويه ما تنزل",
        "الماء ما ينزل", "البالوعة مسدوده", "الحمام مسدود",
        "المرحاض مسدود", "السيفون يهرب", "موية الدش بارده",
        "الباب ما ينفتح", "القفل ما يفتح", "القفل ما يقفل",
        "النافذه مكسوره", "فيه كسر", "شي مكسور", "الجهاز خربان",
        "الجهاز ما يشتغل", "الثلاجه ما تبرد", "التلفزيون خربان",
        "خربان", "خربانه", "عطلان", "متعطل", "ما يشتغل", "ما تشتغل",
        "لا يعمل", "لا تعمل", "ما يسخن", "ما فيه تبريد",
        "التبريد ضعيف", "تسريب ماء", "تهريب ماء", "الماء يتسرب",
        "البلاعه مسدوده", "حنفيه خربانه", "قفل خربان",
        "لمبه ما تشتغل", "الكهرباء مقطوعه", "فيش خربان",
        "مصعد عطلان", "ثلاجه خربانه", "تلفزيون ما يشتغل"
    ):
        return "Maintenance"

    # Room Service: requests or deliveries to the guest room.
    if has_any(
        "room service", "deliver to my room", "room delivery",
        "ordered towels", "ordered water", "extra pillow",
        "extra blanket", "my order has not arrived", "room order is late",
        "ابغى يجيبون لي", "ممكن تجيبون", "ارسلوا لي للغرفه",
        "جيبوا للغرفه", "احتاج مناشف اضافيه", "احتاج مخده اضافيه",
        "احتاج بطانيه اضافيه", "طلبت وما جاني", "طلبته وما وصل",
        "طلبت ولا وصلني", "ما جابوا الطلب", "ما وصلني الطلب",
        "توصيل الطلب متاخر", "ابغى ماء", "ابغى مويا",
        "ابغى ثلج للغرفه", "ابغى ادوات للغرفه", "ناقص اغراض بالغرفه",
        "طلب روم سيرفس", "طلب للغرفه", "توصيل للغرفه", "ارسلوا للغرفه",
        "ابغى مناشف للغرفه", "ابغى ماء للغرفه", "ابغى مخده",
        "ابغى بطانيه", "طلبت مناشف", "طلبت ماء", "طلبت مخده",
        "طلبت بطانيه", "الطلب ما وصل", "الطلب لم يصل", "تأخر الطلب"
    ):
        return "Room Service"

    if has_any(
        "change my booking", "cancel my booking", "booking not found",
        "duplicate booking", "reservation date", "booking issue",
        "booking confirmation", "ابغى اغير الحجز", "ابغى اعدل الحجز",
        "غيروا لي تاريخ الحجز", "تاريخ حجزي غلط", "حجزت وما لقيت الحجز",
        "ما عندهم حجزي", "ابغى الغي الحجز", "الحجز انلغى",
        "ابغى احجز غرفه", "تعديل الحجز", "الغاء الحجز", "تأكيد الحجز",
        "حجز غير موجود", "حجز مكرر", "الحجز مو موجود", "الحجز غير مؤكد",
        "تغيير تاريخ الحجز", "مشكلتي بالحجز"
    ):
        return "Reservations"

    if has_any(
        "check in", "check-in", "check out", "check-out", "front desk",
        "reception desk", "room key", "key card", "hotel bill",
        "billing issue", "guest registration", "موظف الاستقبال",
        "الاستقبال ما", "مشكله بالاستقبال", "تسجيل الدخول",
        "تسجيل الخروج", "تاخر تسجيل الدخول", "مفتاح الغرفه ما",
        "كرت الغرفه ما", "بطاقه الغرفه ما", "فاتوره غلط",
        "الفاتوره", "حساب الغرفه", "الدفع عند الاستقبال",
        "الاستقبال سيء", "الاستقبال ما يساعد", "انتظرت عند الاستقبال",
        "ما رضوا يسجلوني", "ما عطوني مفتاح", "ما استلمت مفتاح الغرفه",
        "الكرت ما يفتح الباب", "بطاقه الغرفه ما تفتح",
        "تسجيل الدخول تاخر", "تسجيل الخروج تاخر", "الفاتوره فيها غلط",
        "حاسبوني زياده", "دفعت مرتين", "ما رجعوا التامين"
    ):
        return "Reception"

    if has_any(
        "wifi not working", "wi fi is slow", "no internet",
        "internet is down", "hotel system is down", "software issue",
        "hotel app error", "النت يقطع", "الانترنت يفصل",
        "الواي فاي يفصل", "شبكه الواي فاي ضعيفه",
        "ما اقدر اشبك على النت", "ما يفتح الانترنت", "النت ما يشتغل",
        "الواي فاي ما", "الواي فاي ضعيف", "ما فيه انترنت",
        "النت ضعيف", "الانترنت ما يشتغل", "شبكه الفندق", "النظام معلق"
    ):
        return "Information Technology"

    if has_any(
        "room phone is not working", "hotel operator", "wake up call",
        "cannot call from my room", "telephone is not working",
        "تلفون الغرفه خربان", "جوال الغرفه ما يشتغل",
        "ما فيه حراره بالتلفون", "اتصلت على الاوبريتر وما رد",
        "ما احد يرد على الهاتف", "التلفون يفصل",
        "هاتف الغرفه ما", "تلفون الغرفه ما", "الهاتف ما يشتغل",
        "التلفون ما يشتغل", "ما اقدر اتصل من الغرفه",
        "مكالمة ايقاظ", "طلب ايقاظ", "الاوبريتر ما رد"
    ):
        return "Telephone and Central"

    if has_any(
        "no parking", "parking space", "parking is full", "car park",
        "valet parking", "parking access", "ما حصلت مواقف",
        "ما فيه مواقف فاضيه", "المواقف زحمه", "المواقف فل",
        "وين اوقف سيارتي", "ما لقيت مكان للسياره", "ما فيه باركنق",
        "ما فيه موقف", "مافي موقف", "ما حصلت موقف", "المواقف ممتلئه",
        "موقف سياره", "مواقف السيارات", "مواقف الفندق", "الفاليت",
        "صف السياره", "السياره بالمواقف"
    ):
        return "Parking"

    if has_any(
        "luggage not delivered", "baggage storage", "carry my bags",
        "bellboy", "luggage assistance", "شنطتي ما وصلت", "شنطنا ما وصلت",
        "وين شنطي", "اغراضي ما وصلت", "ما جابوا الشنط",
        "ابغى احد يشيل الشنط", "الشنط تاخرت", "الشنط ما وصلت",
        "توصيل الشنط", "حمل الشنط", "تخزين الشنط", "الحقائب ما وصلت",
        "عفشي ما وصل", "عامل الحقائب"
    ):
        return "Bell Desk"

    if has_any(
        "laundry", "washing my clothes", "ironing clothes", "lost laundry",
        "clothes not returned", "laundry is delayed", "dry cleaning",
        "غسيل ملابسي تاخر", "ملابسي ما رجعت", "رجعوا ملابسي ناقصه",
        "ملابسي انخربت بالغسيل", "ضيعوا ملابسي", "ابي اكوي ملابسي",
        "ابغى اغسل ملابسي", "غسيل ملابس", "كي الملابس", "غسيل وكوي",
        "ملابسي ضاعت", "ملابس ضاعت", "ملابس ما رجعت", "تأخر الغسيل",
        "المغسله تاخرت"
    ):
        return "Laundry"

    if has_any(
        "restaurant food", "food is cold", "food tastes bad", "bad food",
        "buffet", "breakfast", "lunch", "dinner", "food quality",
        "restaurant is dirty", "stale food", "اكل المطعم", "طعام المطعم",
        "وجبه المطعم", "البوفيه", "الفطور", "الغداء", "العشاء",
        "الاكل بارد", "الطعام بارد", "الاكل سيء", "الطعام سيء",
        "طعم الاكل", "اكل غير طازج", "طلب المطعم", "المطعم متسخ",
        "المطعم غير نظيف"
    ):
        return "Food and Beverage"

    return None


def analyze_complaint(complaint, language="Arabic"):
    original_text = clean_complaint(complaint)
    if not original_text or len(original_text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    # Translate Arabic first. Log a clear warning if translation fails.
    try:
        text = translate_arabic_to_english(original_text)
        if re.search(r"[\\u0600-\\u06FF]", text):
            raise ValueError("Arabic text remained after translation")
    except Exception as exc:
        print("Arabic-to-English translation failed:", repr(exc))
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    obvious = classify_obvious_department(text)
    if obvious:
        return {
            "department": obvious,
            "confidence": 0.99,
            "top_predictions": [{
                "department": obvious,
                "confidence": 0.99,
                "label": DEPARTMENT_LABELS.get(obvious, obvious)
            }]
        }

    try:
        result = get_classifier()(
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
            return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

        best = predictions[0]
        return {
            "department": best["department"],
            "confidence": best["confidence"],
            "top_predictions": predictions[:5]
        }
    except Exception as exc:
        print("Hugging Face classification failed:", repr(exc))
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}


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
        "الحمام يحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "المكيف ما يبرد",
        "طلبت عشاء للغرفة وما وصل",
        "الواي فاي يفصل",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The bathroom needs cleaning",
        "The room needs tidying",
        "The air conditioner is not cooling",
        "I have a problem"
    ]

    print("\\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)
    print("Loading Hugging Face models...")
    get_classifier()
    print("Classifier loaded. Translator loads on first Arabic complaint.")

    for complaint in tests:
        result = analyze_complaint(complaint)
        print("\\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Top Predictions:", result["top_predictions"])

    print("=" * 60)
