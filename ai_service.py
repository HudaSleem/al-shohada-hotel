import re
import unicodedata

# Al Shohada Hotel - rule-based complaint routing
# Keeps the public API used by the existing application.

DEPARTMENTS = [
    "Food and Beverage", "Housekeeping", "Maintenance", "Reception",
    "Room Service", "Telephone and Central", "Bell Desk", "Security",
    "Laundry", "Information Technology", "Parking", "Guest Relations",
    "Reservations", "Public Areas", "Other Services"
]
NEEDS_REVIEW = "Needs Review"

DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")


def normalize_text(value):
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = DIACRITICS.sub("", text).replace("ـ", "")
    for old, new in {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ک": "ك", "ی": "ي",
    }.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = text.replace("ـ", "")
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()

    # Common Saudi colloquial forms and frequent spelling variants.
    replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "ابيك": "ابغى",
        "مويا": "موية", "مويه": "موية", "مويه": "موية",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي",
        "اسانسير": "مصعد", "الاسانسير": "مصعد",
        "تواليت": "مرحاض", "المرحاض": "مرحاض",
        "الحمامات": "حمام", "حمامات": "حمام",
        "دورات المياه": "دورة المياه", "دورات مياة": "دورة مياه",
        "الملايات": "شراشف", "ملاءات": "شراشف", "ملايات": "شراشف",
        "فوط": "مناشف", "فوطه": "منشفه", "مناشفه": "منشفه",
        "مخدات": "مخده", "وسادات": "مخده", "بطانيات": "بطانيه",
        "لمبات": "لمبه", "افياش": "فيش", "مكيفات": "مكيف",
        "حجوزات": "حجز", "ثلاجات": "ثلاجه", "مغاسل": "مغسله",
        "حنفيات": "حنفيه", "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "مراحيض": "مرحاض", "مراحيظ": "مرحاض", "الكرسي": "كرسي",
    }
    for old, new in replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)
    return text


def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    text = re.sub(r"(?:room|رقم الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+", " ", text, flags=re.I)
    return text.strip()


def contains(text, phrases):
    for phrase in phrases:
        p = normalize_text(phrase)
        if not p:
            continue
        variants = {p}
        # Arabic definite article is frequently omitted in dictionaries.
        # Match both "حوض" and "الحوض" without loose substring matching.
        words = p.split()
        if words and not words[0].startswith("ال") and re.search(r"[\u0600-\u06FF]", words[0]):
            variants.add("ال" + words[0] + (" " + " ".join(words[1:]) if len(words) > 1 else ""))
        for variant in variants:
            if re.search(r"(?<!\w)" + re.escape(variant) + r"(?!\w)", text):
                return True
    return False


# ============================================================
# ROOM & BATHROOM KNOWLEDGE BASE - highest coverage priority
# ============================================================
ROOM_OBJECTS = [
    # bed and linen
    "سرير", "السرير", "مرتبه", "مخده", "وساده", "كيس المخده", "غطاء المخده",
    "بطانيه", "لحاف", "مفرش", "شراشف", "شرشف", "ملايه", "غطاء السرير",
    "bed", "bed frame", "mattress", "pillow", "pillowcase", "blanket", "duvet", "bedsheet", "linen",
    # room furniture and fittings
    "كنبه", "اريكه", "كرسي", "طاولة", "طاوله", "مكتب", "دولاب", "خزانه", "ادراج",
    "كومدينه", "مرآه", "مرايه", "ستاره", "ستائر", "سجاد", "موكيت", "ارضيه", "جدار", "سقف",
    "باب", "قفل", "مقبض", "شباك", "نافذه", "زجاج", "بلكونه", "درج الغرفه",
    "sofa", "couch", "chair", "table", "desk", "wardrobe", "closet", "drawer", "mirror", "curtain", "carpet", "floor", "wall", "ceiling", "door", "lock", "handle", "window", "balcony",
    # climate, electrical, entertainment and appliances
    "مكيف", "تكييف", "ثرموستات", "ريموت المكيف", "فتحة التكييف", "تهويه", "لمبه", "نور", "اناره", "فيش", "مقبس", "كهرباء", "قاطع", "سلك",
    "تلفزيون", "شاشه", "ريموت", "رسيفر", "قنوات", "ثلاجه", "ميني بار", "غلايه", "ابريق", "مجفف شعر", "سشوار", "خزنه", "صندوق امانات",
    "air conditioner", "aircon", "thermostat", "vent", "light", "lamp", "socket", "outlet", "electricity", "power", "tv", "television", "screen", "remote", "refrigerator", "minibar", "kettle", "hair dryer", "safe",
    # room services / amenities
    "ماء", "موية", "قوارير", "مناديل", "مناشف", "منشفه", "روب", "شبشب", "صابون", "شامبو", "بلسم", "لوشن", "معجون", "فرشاه اسنان", "ورق حمام", "سله مهملات", "زباله",
    "water bottle", "tissue", "towel", "bathrobe", "slippers", "soap", "shampoo", "conditioner", "lotion", "toothbrush", "toothpaste", "toilet paper", "trash bin", "wastebasket",
]

BATHROOM_OBJECTS = [
    "مرحاض", "كرسي الحمام", "كرسي المرحاض", "قاعدة الحمام", "قاعدة المرحاض", "غطاء المرحاض",
    "سيفون", "طرد المياه", "زر السيفون", "خزان السيفون", "ماء المرحاض", "كرسي افرنجي", "كرسي عربي",
    "حوض", "حوض المغسله", "مغسله", "حنفيه", "خلاط", "شطاف", "لي الشطاف", "دش", "شاور", "رأس الدش", "بانيو", "حوض الاستحمام", "شفاط", "مروحة الحمام",
    "بلاعه", "مصرف", "صرف", "مواسير", "ماسوره", "سخان الماء", "ماء ساخن", "ماء حار", "ستارة الحمام", "باب الشاور", "زجاج الشاور",
    "مرآة الحمام", "رف الحمام", "حامل المناشف", "حامل الصابون", "شفاط الحمام", "تهوية الحمام", "ارضية الحمام", "سقف الحمام",
    "toilet", "toilet bowl", "toilet seat", "toilet lid", "flush", "cistern", "sink", "washbasin", "faucet", "tap", "bidet spray", "shattaf", "shower", "shower head", "bathtub", "bath tub", "drain", "floor drain", "pipe", "hot water", "bathroom fan", "bathroom mirror", "towel rack", "shower door",
]

BATHROOM_MAINTENANCE = [
    "مسدود", "انسداد", "مقفول", "ما يصرف", "الماء ما ينزل", "المويه ما تنزل", "الماء واقف", "المويه واقفه", "طفح", "طفحان", "يفيض", "فاض", "يرجع ماء", "رجوع الماء", "رجوع الصرف", "رجوع مياه الصرف", "طفح المجاري", "مياه مجاري", "ماء مجاري",
    "يسرب", "تسريب", "تهريب", "يقطر", "ينقط", "ينزل ماء", "موية تنزل", "خرير ماء", "تسرب من السقف", "ماسوره مكسوره",
    "خربان", "خربانه", "مكسور", "مكسوره", "مخلوع", "مرتخي", "يتحرك", "ما يثبت", "ما يشتغل", "ما يسحب", "السيفون يعلق", "السيفون ما يوقف", "الماء ما يوقف", "الحنفيه ما تقفل", "ضغط الماء ضعيف", "الماء ضعيف", "مافي ماء", "مافي موية", "مافي ماء حار", "مافي ماء ساخن", "الماء بارد فقط", "ما يطلع ماء حار", "ما يطلع ماء ساخن", "تقطر", "يقطر", "الحنفيه تنقط", "الحنفيه تقطر", "الشفاط لا يعمل", "شفاط الحمام ما يشتغل",
    "ريحة مجاري", "رائحة مجاري", "ريحة صرف", "رائحة صرف", "ريحة بيض فاسد", "رائحة كبريت", "صديد", "صدأ في الماء", "ماء لونه بني", "ماء اصفر", "ماء عكر",
    "blocked", "clogged", "overflow", "overflows", "backflow", "sewage", "sewage smell", "leaking", "leak", "dripping", "broken", "loose", "not working", "does not flush", "flush is stuck", "low water pressure", "no hot water", "no water", "rusty water", "brown water",
]

BATHROOM_HOUSEKEEPING = [
    "وسخ", "متسخ", "متسخه", "مو نظيف", "مو نظيفه", "غير نظيف", "غير نظيفه", "يحتاج تنظيف", "تحتاج تنظيف", "يبغاله تنظيف", "نظافه", "بقع", "شعر", "ترسبات", "كلس", "جير", "عفن", "فطريات", "صابون ناشف", "اثار صابون", "بصمات", "غبار",
    "مافي مناشف", "مافي منشفه", "ناقص مناشف", "مناشف ناقصه", "منشفه مستخدمه", "مناشف مستخدمه", "مناشف مبلله", "مناشف ريحتها", "مافي ورق حمام", "ورق الحمام مخلص", "مافي مناديل", "مافي صابون", "مافي شامبو", "مافي بلسم", "مستلزمات الحمام ناقصه", "سلة الزباله مليانه", "سله المهملات مليانه",
    "dirty", "unclean", "needs cleaning", "hair", "stains", "mold", "mould", "soap residue", "limescale", "no towels", "used towels", "no toilet paper", "no tissues", "no soap", "no shampoo", "missing toiletries",
]

# Room-wide cleaning signals. These only route to housekeeping when there is a room/cleaning context.
ROOM_CLEANING = [
    "الغرفه وسخه", "الغرفه متسخه", "الغرفه مو نظيفه", "الغرفه غير نظيفه", "الغرفه ما تنظفت", "ما نظفوا الغرفه", "ما جوا ينظفون", "ما رتبو الغرفه", "الغرفه مو مرتبه", "الغرفه فيها غبار", "ريحة الغرفه كريهه", "رائحة الغرفه كريهه", "فيه شعر بالغرفه", "بقع على السرير", "الشراشف وسخه", "المخده وسخه", "المفرش متسخ", "السجاد وسخ", "الارضيه وسخه", "الستائر متسخه", "سلة الزباله مليانه", "الغرفه فيها حشرات",
    "room is dirty", "room was not cleaned", "room needs cleaning", "dirty sheets", "dirty bedding", "dirty carpet", "dirty floor", "dusty room", "room smells bad", "room is messy",
]

# ============================================================
# ALL-DEPARTMENT KNOWLEDGE BASE
# ============================================================
DEPARTMENT_TERMS = {
    "Food and Beverage": [
        "مطعم", "بوفيه", "فطور", "افطار", "غداء", "عشاء", "وجبه", "اكل", "طعام", "اطباق", "صحن", "طبق", "ملعقه", "شوكة", "سكين", "كوب", "كاس", "فنجان", "قهوه", "شاي", "عصير", "مشروب", "حلويات", "سلطه", "مقبلات", "خبز", "لحم", "دجاج", "سمك", "ارز", "شيف", "طباخ", "ويتر", "جرسون", "نادل", "قائمه الطعام", "restaurant", "buffet", "breakfast", "lunch", "dinner", "food", "meal", "waiter", "chef", "menu", "dish", "coffee", "juice", "drink"
    ],
    "Housekeeping": [
        "تنظيف الغرف", "تنظيف الحمام", "ترتيب الغرف", "خدمة تنظيف", "مناشف", "منشفه", "شراشف", "شرشف", "ملايه", "مخده", "بطانيه", "لحاف", "مناديل", "ورق حمام", "صابون", "شامبو", "بلسم", "لوشن", "روب", "شبشب", "مستلزمات الحمام", "سله مهملات", "housekeeping", "room cleaning", "towels", "bedsheets", "toilet paper", "amenities"
    ],
    "Maintenance": [
        "صيانة", "مكيف", "تكييف", "كهرباء", "كهربا", "لمبه", "اناره", "فيش", "مقبس", "سخان", "حنفيه", "خلاط", "سيفون", "بلاعه", "صرف", "ماسوره", "مواسير", "تسريب", "دش", "شاور", "شطاف", "قفل الباب", "كالون", "باب مكسور", "شباك", "قزاز", "ريموت", "تلفزيون خربان", "ثلاجه خربانه", "مكيف ما يبرد", "air conditioner", "aircon", "plumbing", "electrical", "repair", "water leak", "broken door"
    ],
    "Reception": [
        "استقبال", "موظف استقبال", "موظفه استقبال", "كاونتر", "تسجيل دخول", "تسجيل خروج", "تشيك ان", "تشيك اوت", "بطاقه الغرفه", "مفتاح الغرفه", "فاتوره", "ايصال", "كاشير", "دفع", "سداد", "تامين الغرفه", "استرجاع مبلغ", "خصم مرتين", "مبلغ اضافي", "front desk", "reception desk", "check in", "check out", "invoice", "receipt", "cashier", "payment"
    ],
    "Room Service": [
        "خدمه الغرف", "طلبات الغرفه", "طلب للغرفه", "توصيل للغرفه", "جيبوا الطلب للغرفه", "وصلوا الاكل للغرفه", "طلب اكل للغرفه", "طلب مشروب للغرفه", "صينيه للغرفه", "ملاعق للغرفه", "صحون للغرفه", "room service", "in room dining", "deliver to my room", "food to my room", "water to my room"
    ],
    "Telephone and Central": [
        "سنترال", "اوبريتر", "اوبريتور", "تلفون", "تليفون", "هاتف", "تحويله", "خط الهاتف", "مكالمة ايقاظ", "اتصال الغرفه", "هاتف الغرفه", "التلفون ما يشتغل", "telephone", "operator", "switchboard", "extension", "wake up call", "room phone"
    ],
    "Bell Desk": [
        "شنطه", "شنط", "شنطتي", "حقائب", "حقيبه", "امتعه", "عفش", "عفشي", "عامل شنط", "حمال شنط", "حمل الحقائب", "عربه شنط", "تخزين الشنط", "توصيل الشنط", "نقل العفش", "luggage", "baggage", "suitcase", "porter", "bell desk", "luggage trolley"
    ],
    "Security": [
        "سرقه", "سرق", "انسرق", "انسرقت", "مسروق", "مسروقه", "تحرش", "متحرش", "تهديد", "هددني", "اعتداء", "اعتدى", "ضرب", "مضاربه", "شجار", "شخص غريب", "شخص مشبوه", "دخل غرفتي", "دخول بدون اذن", "انتهاك الخصوصيه", "حارس امن", "حريق", "دخان", "fire", "theft", "stolen", "harassment", "threat", "assault", "unauthorized entry", "security guard"
    ],
    "Laundry": [
        "مغسله", "غسيل", "غسيل ملابس", "غسيل ثياب", "ملابسي", "ثوبي", "ثياب", "كوي", "مكوى", "تنظيف جاف", "بقع الملابس", "ملابس ضاعت", "ملابسي ضاعت", "ملابسي ما رجعت", "ملابس انكمشت", "حرقوا ملابسي", "laundry", "dry cleaning", "ironing", "clothes washing", "pressing"
    ],
    "Information Technology": [
        "واي فاي", "انترنت", "نت", "شبكه", "شبكات", "باسورد الشبكه", "كلمه مرور الواي فاي", "كمبيوتر", "لابتوب", "طابعه", "سيرفر", "نظام الفندق", "التطبيق", "الايميل", "البريد الالكتروني", "دعم فني", "تقنيه المعلومات", "software", "internet", "wifi", "network", "printer", "computer", "server", "technical support"
    ],
    "Parking": [
        "موقف", "مواقف", "مواقف سيارات", "سيارتي", "السياره", "سياره", "فاليه", "فاليت", "صف السيارات", "مفتاح السياره", "جيبوا سيارتي", "استلام السياره", "تسليم السياره", "خدش السياره", "بوابه المواقف", "parking", "valet", "car park", "vehicle", "parking space"
    ],
    "Guest Relations": [
        "علاقات النزلاء", "شكوى", "شكاوى", "اشتكي", "اشتكيت", "تعويض", "اعتذار", "مدير الفندق", "اكلم المدير", "المسؤول", "سوء التعامل", "تعامل سيء", "اسلوب الموظف", "مو راضي", "غير راضي", "الخدمه سيئه", "تجربه سيئه", "customer service", "compensation", "guest relations", "dissatisfied"
    ],
    "Reservations": [
        "حجز", "حجزي", "احجز", "احجز غرفه", "تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "تمديد الحجز", "تأكيد الحجز", "رقم الحجز", "مرجع الحجز", "موعد الحجز", "تاريخ الحجز", "حجز مكرر", "حجز مزدوج", "booking", "reservation", "booking confirmation", "cancel booking", "modify reservation"
    ],
    "Public Areas": [
        "لوبي", "بهو", "ردهة", "ممر", "ممرات", "مصعد", "درج", "سلم", "مدخل الفندق", "حمام عام", "دورة المياه العامه", "مصلى", "صاله الانتظار", "جلسات عامه", "سجاد اللوبي", "منطقه الانتظار", "hotel lobby", "public restroom", "hallway", "corridor", "elevator", "public area", "entrance"
    ],
    "Other Services": [
        "خدمه غير موجوده", "قسم غير موجود", "طلب عام", "استفسار عام", "مساعده عامه", "خدمات اخرى", "other service", "general inquiry", "service not listed"
    ],
}

# Explicit complaint phrases for all departments.
STRONG_PHRASES = {
    "Food and Beverage": [
        "الاكل بارد", "الطعام بارد", "الوجبه بارده", "الاكل فاسد", "الاكل ني", "الاكل مالح", "الاكل مو مستوي", "البوفيه فاضي", "الطعام له ريحه", "تسمم غذائي", "حساسيه الطعام", "food poisoning", "food is cold", "food is undercooked", "buffet is empty"
    ],
    "Housekeeping": [
        "الغرفه مو نظيفه", "الغرفه وسخه", "الغرفه متسخه", "الغرفه ما تنظفت", "ما نظفوا الغرفه", "الحمام وسخ", "الحمام مو نظيف", "المرحاض متسخ", "المرحاض وسخ", "كرسي الحمام متسخ", "المرحاض يحتاج تنظيف", "دورة المياه تحتاج تنظيف", "الحمام يحتاج تنظيف", "مافي مناشف", "مافي مناديل", "ورق الحمام مخلص", "احتاج تغيير الشراشف", "no towels", "dirty bathroom", "room was not cleaned", "bathroom needs cleaning"
    ],
    "Maintenance": [
        "المرحاض مسدود", "التواليت مسدود", "كرسي الحمام مسدود", "المرحاض يسرب", "المرحاض خربان", "السيفون خربان", "السيفون ما يسحب", "السيفون ما يشتغل", "طرد المياه لا يعمل", "البلاعه مسدوده", "الصرف مسدود", "المغسله مسدوده", "الحنفيه تسرب", "المكيف ما يبرد", "المكيف يطلع هواء حار", "الكهرباء مقطوعه", "اللمبه ما تشتغل", "الباب ما يقفل", "القفل خربان", "مافي ماء ساخن", "فيه تسريب ماء", "رائحة مجاري", "ريحة مجاري", "طفح مجاري", "the toilet is blocked", "the toilet is leaking", "the flush is broken", "air conditioner is not cooling", "no hot water", "water is leaking", "the drain is clogged"
    ],
    "Reception": [
        "موظف الاستقبال ما يرد", "موظفه الاستقبال ما ترد", "الغرفه مو جاهزه عند الوصول", "خصموا المبلغ مرتين", "سحبوا المبلغ مرتين", "الفاتوره فيها خطا", "بطاقه الغرفه ما تشتغل", "مفتاح الغرفه ما يفتح", "انتظرت عند الاستقبال كثير", "charged me twice", "incorrect invoice", "key card does not work"
    ],
    "Room Service": [
        "طلبت اكل للغرفه وما وصل", "طلبت ماء للغرفه وما وصل", "الطلب ما وصل للغرفه", "خدمه الغرف تاخرت", "ابغى ماء للغرفه", "ابغى ثلج للغرفه", "جيبوا الطلب للغرفه", "room service order never arrived", "please bring water to my room"
    ],
    "Telephone and Central": [
        "تلفون الغرفه ما يشتغل", "هاتف الغرفه ما يشتغل", "التلفون ما يشتغل", "السنترال ما يرد", "الاوبريتر ما يرد", "مكالمة الايقاظ ما جت", "room telephone is not working", "operator does not answer"
    ],
    "Bell Desk": [
        "شنطي ما وصلت", "شنطتي ما وصلت", "ما وصلوا شنطي", "احتاج احد يشيل الشنط", "ابغى عامل شنط", "جيبوا شنطي للغرفه", "luggage has not arrived", "bring my bags to my room"
    ],
    "Security": [
        "انسرقت شنطتي", "سرقوا اغراضي", "اغراضي انسرقت", "احد سرق جوالي", "دخلوا غرفتي بدون اذني", "احد تحرش فيني", "احد هددني", "تعرضت للاعتداء", "اشعر اني غير امن", "someone stole my belongings", "someone entered my room without permission", "i was harassed", "i feel unsafe"
    ],
    "Laundry": [
        "ملابسي ضاعت من المغسله", "ملابسي ما رجعت من المغسله", "رجعوا ملابسي متسخه", "حرقوا ملابسي بالكوي", "الثوب انحرق بالكوي", "ملابسي انكمشت", "غسيل الملابس تاخر", "my clothes were lost by laundry", "laundry has not returned my clothes"
    ],
    "Information Technology": [
        "الواي فاي ما يشتغل", "النت يفصل كل شوي", "ما اقدر اتصل بالشبكه", "الطابعه ما تطبع", "نظام الفندق معلق", "الانترنت مقطوع", "wifi keeps disconnecting", "cannot connect to hotel wifi", "printer is not printing"
    ],
    "Parking": [
        "ما لقيت موقف لسيارتي", "المواقف ممتلئه", "الفاليه تاخر في احضار السياره", "ما جابوا سيارتي", "سيارتي ما وصلت", "بوابه المواقف ما تفتح", "no parking available", "valet has not brought my car"
    ],
    "Guest Relations": [
        "ابغى اكلم مدير الفندق", "الخدمه سيئه جدا", "تعامل الموظف غير محترم", "ابغى اقدم شكوى", "ابغى تعويض", "تجربتي في الفندق سيئه", "i want to speak to the hotel manager", "i want to make a complaint"
    ],
    "Reservations": [
        "ابغى اغير تاريخ الحجز", "ابغى اعدل حجزي", "ابغى الغي حجزي", "ما وصلني تاكيد الحجز", "حجزت تاريخ غلط", "حجزي مو موجود", "change my reservation dates", "cancel my reservation", "booking confirmation did not arrive"
    ],
    "Public Areas": [
        "اللوبي مو نظيف", "اللوبي وسخ", "الممرات وسخه", "المصعد وسخ", "حمام اللوبي وسخ", "دورات المياه العامه وسخه", "مدخل الفندق وسخ", "مصلى الفندق مو نظيف", "the hotel lobby is dirty", "public restroom is dirty", "the hallway is dirty"
    ],
}

VAGUE = {
    "سيء", "سيئ", "مو عاجبني", "ما عجبني", "ما اعجبني", "ما ناسبني",
    "bad", "not good", "i did not like it", "مشكله", "عندي مشكله",
    "فيه مشكله", "احتاج مساعده", "ابغى مساعده", "شكوى"
}


def _public_area(text):
    return contains(text, [
        "اللوبي", "البهو", "ردهة", "الممر", "الممرات", "المصعد", "مدخل الفندق",
        "حمام عام", "حمام اللوبي", "دورة المياه العامه", "مصلى الفندق", "صاله الانتظار",
        "hotel lobby", "public restroom", "public bathroom", "hallway", "corridor", "elevator", "public area", "hotel entrance"
    ])


def _bathroom_route(text):
    if not contains(text, BATHROOM_OBJECTS):
        return None
    if _public_area(text):
        return "Public Areas"
    # Explicit mechanical/plumbing/sanitation fault outranks cleanliness.
    if contains(text, BATHROOM_MAINTENANCE):
        return "Maintenance"
    if contains(text, BATHROOM_HOUSEKEEPING):
        return "Housekeeping"
    # A bathroom-specific request for supplies/cleaning belongs to housekeeping.
    if contains(text, ["ابغى تنظيف الحمام", "احتاج تنظيف الحمام", "نظفوا الحمام", "نظف الحمام", "تنظيف دورة المياه", "ابغى مناشف للحمام", "ورق حمام", "صابون الحمام", "شامبو الحمام"]):
        return "Housekeeping"
    # A named bathroom fixture without a described problem is not enough to guess.
    return None


def _special_route(text):
    # Safety and security overrides ordinary luggage handling.
    if contains(text, ["سرقه", "انسرقت", "انسرق", "سرقوا", "مسروق", "مسروقه", "تحرش", "تهديد", "اعتداء", "مضاربه", "شجار", "دخول بدون اذن", "دخل غرفتي بدون", "stolen", "theft", "harassment", "threat", "assault", "unauthorized entry"]):
        return "Security"

    # Public spaces are separate from a guest room.
    if _public_area(text):
        return "Public Areas"

    # Named service channels have priority over generic objects.
    if contains(text, ["خدمه الغرف", "طلب للغرفه", "طلبات الغرفه", "توصيل للغرفه", "in room dining", "room service", "deliver to my room", "food to my room", "water to my room"]):
        return "Room Service"
    if contains(text, ["للغرفه", "الى الغرفه", "للغرفة"]) and contains(text, ["اكل", "طعام", "عشاء", "غداء", "فطور", "قهوه", "شاي", "ماء", "موية", "ثلج", "طلب", "وجبه"]):
        return "Room Service"
    if contains(text, ["تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "تمديد الحجز", "تأكيد الحجز", "رقم الحجز", "تاريخ الحجز", "حجز مكرر", "booking", "reservation", "cancel booking", "modify reservation"]):
        return "Reservations"
    if contains(text, ["تلفون الغرفه", "هاتف الغرفه", "السنترال", "الاوبريتر", "تحويله", "مكالمة ايقاظ", "telephone operator", "switchboard", "room telephone", "wake up call"]):
        return "Telephone and Central"
    if contains(text, ["الفاليه", "الفاليت", "مواقف السيارات", "موقف السياره", "بوابه المواقف", "parking", "valet", "car park"]):
        return "Parking"
    if contains(text, ["غسيل الملابس", "غسيل الثياب", "كوي الملابس", "التنظيف الجاف", "ملابسي", "ثوبي", "غسيلي", "ملابس", "ثياب", "laundry", "dry cleaning", "ironing", "clothes"]):
        return "Laundry"
    if contains(text, ["عامل شنط", "حمال شنط", "عربه شنط", "حمل الحقائب", "توصيل الشنط", "تخزين الشنط", "شنطي ما وصلت", "ما وصلت شنطي", "luggage delivery", "porter", "bring my bags"]):
        return "Bell Desk"
    if contains(text, ["واي فاي", "الانترنت", "النت", "الشبكه", "الطابعه", "الكمبيوتر", "اللابتوب", "نظام الفندق", "التطبيق", "wifi", "wi fi", "internet", "network", "printer", "computer", "server", "technical support"]):
        return "Information Technology"
    if contains(text, ["الاستقبال", "موظف الاستقبال", "كاونتر الاستقبال", "تسجيل الدخول", "تسجيل الخروج", "بطاقه الغرفه", "مفتاح الغرفه", "الفاتوره", "الكاشير", "front desk", "receptionist", "check in", "check out", "key card", "invoice", "cashier"]):
        return "Reception"
    if contains(text, ["مطعم", "بوفيه", "الفطور", "الغداء", "العشاء", "الاكل", "الطعام", "قهوه المطعم", "restaurant", "buffet", "breakfast", "lunch", "dinner"]):
        return "Food and Beverage"
    if contains(text, ["تعويض", "اعتذار", "مدير الفندق", "علاقات النزلاء", "سوء التعامل", "تجربتي في الفندق", "customer service", "compensation", "guest relations", "speak to the manager"]):
        return "Guest Relations"
    return None


def get_department_scores(complaint):
    text = normalize_text(clean_complaint(complaint))
    scores = {d: 0 for d in DEPARTMENTS}
    if not text:
        return scores

    # Explicit bathroom/room logic is reflected in scores too.
    bathroom = _bathroom_route(text)
    if bathroom:
        scores[bathroom] += 30

    if contains(text, ROOM_CLEANING):
        scores["Housekeeping"] += 25

    for department, phrases in STRONG_PHRASES.items():
        if contains(text, phrases):
            scores[department] += 25

    for department, terms in DEPARTMENT_TERMS.items():
        hits = sum(1 for term in set(terms) if contains(text, [term]))
        if hits:
            scores[department] += min(hits * 4, 20)

    # Room objects only support the decision; they do not independently
    # determine Housekeeping or Maintenance without an issue/service context.
    if contains(text, ROOM_OBJECTS):
        if contains(text, BATHROOM_HOUSEKEEPING + ["وسخ", "متسخ", "تنظيف", "dirty", "cleaning", "ناقص", "مافي", "missing"]):
            scores["Housekeeping"] += 12
        if contains(text, BATHROOM_MAINTENANCE + ["خربان", "مكسور", "عطلان", "broken", "not working", "leaking"]):
            scores["Maintenance"] += 12

    return scores


def classify_department(complaint, language="Arabic"):
    text = normalize_text(clean_complaint(complaint))
    if not text or text in {normalize_text(x) for x in VAGUE}:
        return NEEDS_REVIEW

    # 1) High precision routing for bathroom and room complaints.
    bathroom = _bathroom_route(text)
    if bathroom:
        return bathroom

    if contains(text, ROOM_CLEANING):
        return "Housekeeping"

    # Guest-room fixtures and equipment: route by the stated fault, not by the object alone.
    room_maintenance_objects = [
        "مكيف", "تكييف", "كهرباء", "كهربا", "لمبه", "نور", "اناره", "فيش", "مقبس",
        "تلفزيون", "شاشه", "ريموت", "ثلاجه", "ميني بار", "غلايه", "سشوار", "مجفف شعر",
        "باب", "قفل", "مقبض", "شباك", "نافذه", "زجاج", "ستاره", "مواسير", "تسريب",
        "air conditioner", "aircon", "electricity", "power", "light", "lamp", "socket",
        "tv", "television", "remote", "refrigerator", "minibar", "door", "lock", "window", "curtain"
    ]
    room_faults = [
        "خربان", "خربانه", "مكسور", "مكسوره", "عطلان", "عطلانه", "ما يشتغل", "ما تشتغل",
        "لا يعمل", "لا تعمل", "ما يبرد", "ما تبرد", "ما يفتح", "ما يقفل", "ما يتسكر", "محروقه", "يفصل", "مافي كهرباء",
        "تسريب", "يسرب", "يقطر", "broken", "not working", "does not work", "not cooling", "leaking"
    ]
    if contains(text, room_maintenance_objects) and contains(text, room_faults):
        return "Maintenance"

    room_housekeeping_objects = [
        "مناشف", "منشفه", "فوطه", "شراشف", "شرشف", "ملايه", "مخده", "وساده", "بطانيه", "لحاف",
        "مناديل", "ورق حمام", "صابون", "شامبو", "بلسم", "روب", "شبشب", "سله مهملات", "سجاد", "موكيت",
        "towel", "towels", "bedsheet", "linen", "pillow", "blanket", "tissue", "toilet paper", "soap", "shampoo", "carpet"
    ]
    room_cleaning_or_supply = [
        "وسخ", "متسخ", "متسخه", "بقع", "شعر", "غبار", "ريحه", "رائحه", "كريهه", "مستخدمه", "مبلله",
        "ناقص", "ناقصه", "غير موجود", "مو موجود", "مفقود", "يحتاج تنظيف", "تنظيف",
        "dirty", "stained", "missing", "no towels", "no tissues", "needs cleaning", "smelly"
    ]
    if contains(text, room_housekeeping_objects) and contains(text, room_cleaning_or_supply):
        return "Housekeeping"

    # Explicit room-equipment faults, including short colloquial reports.
    if contains(text, ["مافي كهرباء", "الكهرباء مقطوعه", "الكهرباء تفصل", "اللمبه محروقه", "اللمبه ما تشتغل", "النور ما يشتغل", "الثلاجه ما تبرد", "الثلاجه خربانه", "الدش ما يطلع ماء حار", "الحنفيه تقطر", "الحنفيه تنقط", "الشفاط لا يعمل", "الشفاط ما يشتغل", "the fridge is not cooling", "no electricity", "the fan is not working"]):
        return "Maintenance"

    # 2) Explicit service and safety routing.
    special = _special_route(text)
    if special:
        return special

    # 3) Score-based fallback.
    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 8:
        return NEEDS_REVIEW
    if second_score and best_score < second_score * 1.35:
        return NEEDS_REVIEW
    return best


def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}


def start_worker(db_path=None):
    # Backward compatibility with the existing Streamlit application.
    return None


if __name__ == "__main__":
    tests = [
        # Bathrooms: Maintenance
        ("الحوض مسدود", "Maintenance"),
        ("رجوع مياه الصرف من البلاعة", "Maintenance"),
        ("الدش ما يطلع ماء حار", "Maintenance"),
        ("الحنفية تقطر", "Maintenance"),
        ("الشفاط لا يعمل", "Maintenance"),
        ("المرحاض يطلع صديد ورائحة غريبة", "Maintenance"),
        ("المرحاض يسرب ماء", "Maintenance"),
        ("السيفون ما يسحب", "Maintenance"),
        ("كرسي الحمام مكسور", "Maintenance"),
        ("رجوع مياه الصرف من البلاعة", "Maintenance"),
        ("الدش ما يطلع ماء حار", "Maintenance"),
        ("الحنفية تقطر", "Maintenance"),
        ("الشفاط لا يعمل", "Maintenance"),
        # Bathrooms: Housekeeping
        ("المرحاض متسخ", "Housekeeping"),
        ("كرسي الحمام عليه بقع", "Housekeeping"),
        ("الحمام يحتاج تنظيف", "Housekeeping"),
        ("مافي ورق حمام", "Housekeeping"),
        ("المناشف مستخدمة ووسخة", "Housekeeping"),
        ("مافي صابون ولا شامبو", "Housekeeping"),
        ("الحمام يحتاج تنظيف", "Housekeeping"),
        ("المناشف مستخدمة ووسخة", "Housekeeping"),
        ("فيه شعر في المغسلة", "Housekeeping"),
        ("فيه شعر في المغسلة", "Housekeeping"),
        # Room: Housekeeping / Maintenance
        ("الغرفة ما تنظفت", "Housekeeping"),
        ("الشراشف عليها بقع", "Housekeeping"),
        ("المخدة ريحتها كريهة", "Housekeeping"),
        ("السجاد متسخ", "Housekeeping"),
        ("المكيف ما يبرد", "Maintenance"),
        ("التلفزيون ما يشتغل", "Maintenance"),
        ("باب الغرفة ما يقفل", "Maintenance"),
        ("القفل خربان", "Maintenance"),
        ("الثلاجة ما تبرد", "Maintenance"),
        ("اللمبة محروقة", "Maintenance"),
        ("مافي كهرباء بالغرفة", "Maintenance"),
        ("التلفزيون ما يشتغل", "Maintenance"),
        ("باب الغرفة ما يقفل", "Maintenance"),
        ("الثلاجة ما تبرد", "Maintenance"),
        ("اللمبة محروقة", "Maintenance"),
        ("الستارة مكسورة", "Maintenance"),
        ("الستارة مكسورة", "Maintenance"),
        # Public Areas
        ("حمام اللوبي متسخ", "Public Areas"),
        ("المصعد وسخ", "Public Areas"),
        ("الممرات فيها قمامة", "Public Areas"),
        # Food and beverage
        ("الاكل بارد", "Food and Beverage"),
        ("البوفيه فاضي", "Food and Beverage"),
        ("القهوة سيئة في المطعم", "Food and Beverage"),
        ("طلبت عشاء للغرفة وما وصل", "Room Service"),
        ("الواي فاي يفصل", "Information Technology"),
        # Room service
        ("ابغى ماء للغرفة", "Room Service"),
        ("طلبت عشاء للغرفة وما وصل", "Room Service"),
        # Other departments
        ("انسرقت شنطتي", "Security"),
        ("شنطي ما وصلت للغرفة", "Bell Desk"),
        ("ملابسي ضاعت من المغسلة", "Laundry"),
        ("ابغى اغير تاريخ الحجز", "Reservations"),
        ("خصموا المبلغ مرتين", "Reception"),
        ("تلفون الغرفة ما يشتغل", "Telephone and Central"),
        ("الواي فاي يفصل", "Information Technology"),
        ("ما لقيت موقف لسيارتي", "Parking"),
        ("ابغى اكلم مدير الفندق", "Guest Relations"),
        ("عندي مشكلة", NEEDS_REVIEW),
    ]
    correct = 0
    print("\nAL SHOHADA HOTEL CLASSIFICATION TEST")
    print("=" * 100)
    for complaint, expected in tests:
        predicted = classify_department(complaint)
        passed = predicted == expected
        correct += int(passed)
        print(f"{'PASS' if passed else 'FAIL'} | {complaint} | Expected: {expected} | Got: {predicted}")
    print("=" * 100)
    print(f"Accuracy: {correct}/{len(tests)} ({correct / len(tests) * 100:.1f}%)")
