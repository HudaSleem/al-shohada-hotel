import re
import unicodedata

# Al Shohada Hotel - expanded weighted complaint classification
# Public API preserved:
# DEPARTMENTS, NEEDS_REVIEW, normalize_text, clean_complaint,
# get_department_scores, classify_department, analyze_complaint, start_worker

# Active hotel departments approved by management. Removed departments are
# routed to the closest active department by the compatibility wrapper below.
DEPARTMENTS = [
    "Maintenance", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations"
]
NEEDS_REVIEW = "Needs Review"

DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")
ARABIC_RE = re.compile(r"[\u0600-\u06FF]")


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
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()

    # Frequent Saudi colloquial forms, transliterations and spelling variants.
    replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "ابيك": "ابغى", "عايز": "ابغى",
        "مويا": "موية", "مويه": "موية", "مياة": "مياه",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي", "واي فاي": "واي فاي",
        "اسانسير": "مصعد", "الاسانسير": "مصعد", "اوتيل": "فندق",
        "تواليت": "مرحاض", "المرحاض": "مرحاض", "مراحيض": "مرحاض",
        "الحمامات": "حمام", "حمامات": "حمام", "دورات المياه": "دورة المياه",
        "الملايات": "شراشف", "ملاءات": "شراشف", "ملايات": "شراشف",
        "فوط": "مناشف", "فوطه": "منشفه", "مناشفه": "منشفه",
        "مخدات": "مخده", "وسادات": "مخده", "بطانيات": "بطانيه",
        "لمبات": "لمبه", "افياش": "فيش", "مكيفات": "مكيف",
        "حجوزات": "حجز", "ثلاجات": "ثلاجه", "مغاسل": "مغسله",
        "حنفيات": "حنفيه", "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "ريسبشن": "استقبال", "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping", "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance", "مانتننس": "maintenance",
        "روم سيرفس": "room service", "رومسيرفس": "room service",
        "لاندري": "laundry", "لاندرى": "laundry",
        "باركنق": "parking", "باركينج": "parking",
        "سيكيورتي": "security", "سكورتي": "security",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "فود": "food", "بفريج": "beverage",
        "سنترال": "سنترال", "اوبريتر": "operator", "اوبريتور": "operator",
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


def _variants(phrase):
    p = normalize_text(phrase)
    if not p:
        return set()
    result = {p}
    words = p.split()
    # Allow optional Arabic definite article on the first word.
    if words and ARABIC_RE.search(words[0]) and not words[0].startswith("ال"):
        result.add("ال" + words[0] + (" " + " ".join(words[1:]) if len(words) > 1 else ""))
    return result


def contains(text, phrases):
    for phrase in phrases:
        for variant in _variants(phrase):
            if re.search(r"(?<!\w)" + re.escape(variant) + r"(?!\w)", text):
                return True
    return False


def _count_hits(text, phrases):
    # Count distinct matching dictionary phrases; a phrase is counted once.
    return sum(1 for phrase in set(phrases) if contains(text, [phrase]))


# ---------------------------------------------------------------------
# HIGH-PRIORITY ROUTING TERMS
# A named department by itself is an explicit routing request.
# ---------------------------------------------------------------------
DEPARTMENT_NAMES = {
    "Food and Beverage": [
        "food and beverage", "food beverage", "f and b", "f&b",
        "قسم الاغذيه والمشروبات", "الاغذيه والمشروبات", "قسم المطاعم",
        "قسم الطعام", "قسم الاطعمه", "المطعم", "مطعم", "بوفيه"
    ],
    "Housekeeping": [
        "housekeeping", "house keeping", "قسم هاوس كيبنق", "قسم النظافه",
        "قسم تنظيف الغرف", "التدبير الفندقي", "النظافه", "تنظيف الغرف"
    ],
    "Maintenance": [
        "maintenance", "engineering", "قسم الصيانه", "قسم الصيانة",
        "الصيانه", "الصيانة", "فني الصيانه", "قسم الهندسه"
    ],
    "Reception": [
        "reception", "front desk", "قسم الاستقبال", "الاستقبال", "استقبال",
        "كاونتر الاستقبال", "موظف الاستقبال", "موظفه الاستقبال"
    ],
    "Room Service": [
        "room service", "in room dining", "قسم خدمه الغرف", "خدمه الغرف",
        "خدمة الغرف", "روم سيرفس"
    ],
    "Telephone and Central": [
        "telephone and central", "telephone", "central", "switchboard",
        "قسم السنترال", "السنترال", "قسم الهاتف", "قسم الاتصالات الداخليه"
    ],
    "Bell Desk": [
        "bell desk", "bell service", "قسم حمل الحقائب", "قسم الشنط",
        "خدمه الحقائب", "خدمة الحقائب", "البيل ديسك"
    ],
    "Security": [
        "security", "قسم الامن", "الامن", "الامن والسلامه", "الحراسات",
        "قسم الحراسات", "امن الفندق"
    ],
    "Laundry": [
        "laundry", "قسم المغسله", "المغسله", "قسم غسيل الملابس",
        "خدمه غسيل الملابس", "غسيل الملابس"
    ],
    "Information Technology": [
        "information technology", "it", "technical support",
        "تقنيه المعلومات", "تقنية المعلومات", "قسم الكمبيوتر",
        "قسم الدعم الفني", "الدعم الفني", "قسم الشبكات"
    ],
    "Parking": [
        "parking", "valet", "قسم المواقف", "المواقف", "مواقف السيارات",
        "قسم صف السيارات", "الفاليه", "الفاليت"
    ],
    "Guest Relations": [
        "guest relations", "guest relation", "قسم علاقات النزلاء",
        "علاقات النزلاء", "خدمه النزلاء", "خدمة النزلاء"
    ],
    "Reservations": [
        "reservations", "reservation", "booking", "قسم الحجوزات",
        "الحجوزات", "قسم الحجز"
    ],
    "Public Areas": [
        "public areas", "public area", "قسم المناطق العامه",
        "المناطق العامه", "الاماكن العامه", "المرافق العامه"
    ],
    "Other Services": [
        "other services", "other service", "الخدمات الاخرى",
        "خدمات اخرى", "قسم الخدمات الاخرى"
    ],
}
# Weighted phrase groups: highly distinctive terms carry the greatest weight.
# Each section deliberately includes room items, facilities, faults and requests.
WEIGHTED_TERMS = {
    "Food and Beverage": {
        95: ["food and beverage", "قسم الاغذيه والمشروبات", "تسمم غذائي", "حساسيه الطعام", "طعام فاسد", "اكل فاسد", "وجبه نيئه", "اكل ني", "food poisoning", "food allergy", "spoiled food", "undercooked food"],
        85: ["مطعم", "بوفيه", "كافيه", "كافتيريا", "مطبخ الفندق", "خدمه المطعم", "قسم المطاعم", "restaurant", "buffet", "cafe", "hotel kitchen", "dining area"],
        70: ["فطور", "افطار", "غداء", "عشاء", "وجبه", "اكل", "طعام", "اطباق", "قائمه الطعام", "منيو", "شيف", "طباخ", "ويتر", "جرسون", "نادل", "breakfast", "lunch", "dinner", "meal", "food", "menu", "chef", "waiter", "server"],
        65: ["صحن", "طبق", "ملعقه", "شوكة", "سكين", "كوب", "كاس", "فنجان", "صينيه المطعم", "قهوه", "شاي", "عصير", "مشروب", "حلويات", "سلطه", "مقبلات", "خبز", "لحم", "دجاج", "سمك", "ارز", "مكرونه", "ماء المطعم", "plate", "spoon", "fork", "knife", "cup", "coffee", "tea", "juice", "dessert", "salad", "bread", "meat", "chicken", "fish", "rice"],
        55: ["الاكل بارد", "الطعام بارد", "الوجبه بارده", "الاكل مالح", "الاكل مو مستوي", "البوفيه فاضي", "الطعام له ريحه", "الطعم سيئ", "الاكل ناشف", "الاكل محروق", "food is cold", "food is salty", "buffet is empty", "bad taste", "food smells"],
    },
    "Housekeeping": {
        100: ["housekeeping", "قسم النظافه", "قسم تنظيف الغرف", "التدبير الفندقي"],
        95: ["المرحاض متسخ", "المرحاض وسخ", "الحمام وسخ", "الحمام متسخ", "الغرفه وسخه", "الغرفه متسخه", "الغرفه ما تنظفت", "ما نظفوا الغرفه", "dirty toilet", "dirty bathroom", "dirty room", "room was not cleaned"],
        85: ["تنظيف الغرف", "تنظيف الحمام", "ترتيب الغرف", "عامله النظافه", "عامل النظافه", "خادمه الغرف", "خدمه تنظيف", "room cleaning", "bathroom cleaning", "maid service", "cleaning service"],
        75: ["مناشف", "منشفه", "فوطه", "شراشف", "شرشف", "ملايه", "مخده", "وساده", "بطانيه", "لحاف", "مفرش", "كيس المخده", "غطاء السرير", "مناديل", "ورق حمام", "صابون", "شامبو", "بلسم", "لوشن", "روب", "شبشب", "سله مهملات", "towel", "towels", "bedsheet", "linen", "pillow", "blanket", "duvet", "tissue", "toilet paper", "soap", "shampoo", "bathrobe", "slippers"],
        70: ["غبار", "وسخ", "متسخ", "متسخه", "بقع", "شعر", "عفن", "فطريات", "كلس", "جير", "اثار صابون", "بصمات", "قمامه", "زباله", "dirty", "dust", "stain", "hair", "mold", "mould", "soap residue", "garbage", "trash"],
        65: ["سرير", "مرتبه", "كنبه", "اريكه", "كرسي", "طاوله", "مكتب", "دولاب", "خزانه", "ادراج", "كومدينه", "مرآه", "مرايه", "ستاره", "سجاد", "موكيت", "ارضيه", "جدار", "سقف", "bed", "mattress", "sofa", "chair", "table", "desk", "wardrobe", "closet", "mirror", "curtain", "carpet", "floor"],
        60: ["مافي مناشف", "ناقص مناشف", "مناشف ناقصه", "منشفه مستخدمه", "مناشف مستخدمه", "مناشف مبلله", "مافي ورق حمام", "ورق الحمام مخلص", "مافي مناديل", "مافي صابون", "مافي شامبو", "مستلزمات الحمام ناقصه", "no towels", "used towels", "no toilet paper", "no tissues", "no soap", "no shampoo", "missing toiletries"],
    },
    "Maintenance": {
        100: ["maintenance", "engineering", "قسم الصيانه", "الصيانه", "قسم الهندسه"],
        95: ["المكيف ما يبرد", "المكيف يطلع هواء حار", "المكيف حار", "مافي كهرباء", "الكهرباء مقطوعه", "السيفون ما يسحب", "السيفون خربان", "المرحاض مسدود", "البلاعه مسدوده", "المغسله مسدوده", "حنفيه تسرب", "مواسير مكسوره", "air conditioner not cooling", "ac not working", "no electricity", "toilet is blocked", "flush is broken", "drain is clogged"],
        85: ["صيانة", "فني", "عطل", "اعطال", "تصليح", "اصلاح", "خلل فني", "بلاغ صيانه", "سباك", "كهربائي", "maintenance request", "repair", "technician", "plumber", "electrician", "malfunction"],
        80: ["مكيف", "تكييف", "ثرموستات", "ريموت المكيف", "فتحه التكييف", "تهويه", "لمبه", "نور", "اناره", "فيش", "مقبس", "كهرباء", "قاطع", "سلك", "تلفزيون", "شاشه", "ريموت", "رسيفر", "قنوات", "ثلاجه", "ميني بار", "غلايه", "ابريق", "مجفف شعر", "سشوار", "خزنه", "صندوق امانات", "air conditioner", "aircon", "thermostat", "vent", "light", "lamp", "socket", "outlet", "electricity", "power", "tv", "television", "screen", "remote", "refrigerator", "minibar", "kettle", "hair dryer", "safe"],
        78: ["مرحاض", "كرسي الحمام", "كرسي المرحاض", "قاعدة الحمام", "غطاء المرحاض", "سيفون", "طرد المياه", "زر السيفون", "خزان السيفون", "حوض", "مغسله", "حنفيه", "خلاط", "شطاف", "لي الشطاف", "دش", "شاور", "راس الدش", "بانيو", "حوض الاستحمام", "شفاط", "مروحه الحمام", "بلاعه", "مصرف", "صرف", "مواسير", "ماسوره", "سخان الماء", "ماء ساخن", "ماء حار", "باب الشاور", "زجاج الشاور", "toilet", "toilet bowl", "toilet seat", "flush", "cistern", "sink", "washbasin", "faucet", "tap", "bidet spray", "shower", "shower head", "bathtub", "drain", "pipe", "hot water", "bathroom fan"],
        75: ["باب", "قفل", "مقبض", "شباك", "نافذه", "زجاج", "بلكونه", "ستاره", "مواسير", "تسريب", "تسرب", "تهريب", "يقطر", "ينقط", "ينزل ماء", "خرير ماء", "انسداد", "مسدود", "ما يصرف", "طفح", "رجوع الماء", "خربان", "مكسور", "مخلوع", "مرتخي", "ما يشتغل", "ما يفتح", "ما يقفل", "broken", "leaking", "dripping", "blocked", "clogged", "overflow", "not working", "loose"],
        70: ["ضغط الماء ضعيف", "الماء ضعيف", "مافي ماء", "مافي موية", "مافي ماء حار", "مافي ماء ساخن", "الماء بارد فقط", "رائحه مجاري", "ريحه مجاري", "طفح مجاري", "ماء لونه بني", "ماء اصفر", "صدأ في الماء", "low water pressure", "no hot water", "no water", "sewage smell", "rusty water", "brown water"],
    },
    "Reception": {
        100: ["reception", "front desk", "قسم الاستقبال", "الاستقبال"],
        95: ["خصموا المبلغ مرتين", "سحبوا المبلغ مرتين", "الفاتوره فيها خطا", "بطاقه الغرفه ما تشتغل", "مفتاح الغرفه ما يفتح", "charged me twice", "incorrect invoice", "key card does not work"],
        85: ["موظف الاستقبال", "موظفه الاستقبال", "كاونتر", "تسجيل دخول", "تسجيل خروج", "تشيك ان", "تشيك اوت", "بطاقه الغرفه", "مفتاح الغرفه", "فاتوره", "ايصال", "كاشير", "دفع", "سداد", "تامين الغرفه", "استرجاع مبلغ", "front desk", "receptionist", "check in", "check out", "key card", "invoice", "receipt", "cashier", "payment", "refund"],
        75: ["انتظار عند الاستقبال", "الغرفه مو جاهزه عند الوصول", "تسجيل الوصول", "تسجيل المغادره", "تأخير الدخول", "تأخير الخروج", "رسوم اضافيه", "مبلغ اضافي", "خصم", "سحب", "فاتوره", "حساب", "نقدا", "بطاقه ائتمانيه", "waiting at reception", "extra charge", "double charge", "billing issue"],
    },
    "Room Service": {
        100: ["room service", "in room dining", "قسم خدمه الغرف", "خدمه الغرف"],
        95: ["طلبت اكل للغرفه وما وصل", "طلبت ماء للغرفه وما وصل", "الطلب ما وصل للغرفه", "خدمه الغرف تاخرت", "room service order never arrived", "order was not delivered to my room"],
        85: ["طلب للغرفه", "طلبات الغرفه", "توصيل للغرفه", "جيبوا الطلب للغرفه", "وصلوا الاكل للغرفه", "طلب اكل للغرفه", "طلب مشروب للغرفه", "صينيه للغرفه", "ملاعق للغرفه", "صحون للغرفه", "room delivery", "deliver to my room", "food to my room", "water to my room"],
        75: ["ابغى ماء للغرفه", "ابغى ثلج للغرفه", "ابغى قهوه للغرفه", "ابغى شاي للغرفه", "اطلب من الغرفه", "توصيل طلب", "تاخر الطلب", "ناقص في الطلب", "الطلب بارد", "طلبت منيو", "ice to my room", "water to my room", "late room order", "missing item in order"],
    },
    "Telephone and Central": {
        100: ["telephone and central", "switchboard", "قسم السنترال", "السنترال", "قسم الهاتف"],
        90: ["تلفون الغرفه", "هاتف الغرفه", "تلفون الفندق", "هاتف الفندق", "تحويله", "مكالمة ايقاظ", "الاوبريتر", "operator", "extension", "wake up call", "room phone", "room telephone"],
        80: ["التلفون ما يشتغل", "الهاتف ما يشتغل", "السنترال ما يرد", "الاوبريتر ما يرد", "ما اقدر اتصل من هاتف الغرفه", "الخط مشغول", "مافي حراره بالهاتف", "telephone is not working", "operator does not answer", "phone line", "cannot call from room"],
    },
    "Bell Desk": {
        100: ["bell desk", "قسم حمل الحقائب", "قسم الشنط", "البيل ديسك"],
        90: ["عامل شنط", "حمال شنط", "عربه شنط", "حمل الحقائب", "توصيل الشنط", "تخزين الشنط", "نقل العفش", "luggage", "baggage", "suitcase", "porter", "luggage trolley", "luggage storage"],
        85: ["شنطتي ما وصلت", "شنطي ما وصلت", "ما وصلوا شنطي", "جيبوا شنطي للغرفه", "احتاج احد يشيل الشنط", "bring my bags", "luggage has not arrived", "help with bags"],
        70: ["شنطه", "شنط", "حقائب", "حقيبه", "امتعه", "عفش", "عفشي", "حقيبه سفر", "حقيبه يد", "bag", "bags", "suitcase", "baggage"],
    },
    "Security": {
        100: ["security", "قسم الامن", "الامن", "الامن والسلامه", "الحراسات"],
        100: ["سرقه", "سرق", "انسرق", "انسرقت", "مسروق", "مسروقه", "تحرش", "متحرش", "تهديد", "هددني", "اعتداء", "اعتدى", "ضرب", "مضاربه", "شجار", "دخول بدون اذن", "دخل غرفتي بدون", "انتهاك الخصوصيه", "theft", "stolen", "harassment", "threat", "assault", "unauthorized entry"],
        85: ["شخص غريب", "شخص مشبوه", "حارس امن", "حارس", "خطر", "اشعر اني غير امن", "مشكله امنيه", "بلاغ امني", "حريق", "دخان", "fire", "smoke", "suspicious person", "security guard", "unsafe", "safety concern"],
    },
    "Laundry": {
        100: ["laundry", "قسم المغسله", "قسم غسيل الملابس", "المغسله"],
        95: ["ملابسي ضاعت من المغسله", "ملابسي ما رجعت من المغسله", "حرقوا ملابسي بالكوي", "الثوب انحرق بالكوي", "my clothes were lost by laundry", "laundry lost my clothes"],
        85: ["غسيل ملابس", "غسيل ثياب", "كوي الملابس", "تنظيف جاف", "مكوى", "مكواه", "بقع الملابس", "ملابس ضاعت", "ملابسي ضاعت", "ملابسي ما رجعت", "ملابس انكمشت", "dry cleaning", "ironing", "clothes washing", "pressing", "clothes stain"],
        75: ["ملابسي", "ثوبي", "ثياب", "ملابس", "غسيل", "غساله", "مكواه", "كي", "كوي", "تنشيف", "طي الملابس", "استلام الملابس", "تسليم الملابس", "clothes", "laundry bag", "washing", "drying", "folding"],
    },
    "Information Technology": {
        100: ["information technology", "قسم تقنيه المعلومات", "تقنيه المعلومات", "it department", "technical support"],
        95: ["الواي فاي ما يشتغل", "النت يفصل كل شوي", "ما اقدر اتصل بالشبكه", "الانترنت مقطوع", "wifi keeps disconnecting", "cannot connect to hotel wifi", "internet is down"],
        85: ["واي فاي", "انترنت", "الانترنت", "نت", "شبكه", "شبكات", "باسورد الشبكه", "كلمه مرور الواي فاي", "كمبيوتر", "لابتوب", "طابعه", "سيرفر", "نظام الفندق", "التطبيق", "الايميل", "البريد الالكتروني", "دعم فني", "software", "internet", "wifi", "wi fi", "network", "printer", "computer", "server", "email", "system"],
        75: ["الشبكه بطيئه", "النت بطيء", "كلمه المرور لا تعمل", "الطابعه ما تطبع", "نظام الفندق معلق", "التطبيق معلق", "الجهاز لا يعمل", "ما اقدر اسجل دخول", "slow internet", "printer is not printing", "system is frozen", "login problem", "password not working"],
    },
    "Parking": {
        100: ["parking", "valet", "قسم المواقف", "مواقف السيارات", "الفاليه", "الفاليت"],
        95: ["ما لقيت موقف لسيارتي", "المواقف ممتلئه", "الفاليه تاخر في احضار السياره", "ما جابوا سيارتي", "بوابه المواقف ما تفتح", "no parking available", "valet has not brought my car"],
        85: ["موقف", "مواقف", "سيارتي", "السياره", "سياره", "صف السيارات", "مفتاح السياره", "استلام السياره", "تسليم السياره", "خدش السياره", "بوابه المواقف", "parking space", "car park", "vehicle", "car key", "parking gate"],
    },
    "Guest Relations": {
        100: ["guest relations", "قسم علاقات النزلاء", "علاقات النزلاء"],
        95: ["ابغى اكلم مدير الفندق", "ابغى اقدم شكوى", "ابغى تعويض", "تجربتي في الفندق سيئه", "i want to speak to the hotel manager", "i want to make a complaint", "i want compensation"],
        85: ["تعويض", "اعتذار", "مدير الفندق", "اكلم المدير", "المسؤول", "سوء التعامل", "تعامل سيء", "اسلوب الموظف", "مو راضي", "غير راضي", "الخدمه سيئه", "تجربه سيئه", "customer service", "compensation", "dissatisfied", "bad service", "rude staff"],
        65: ["شكوى", "شكاوى", "اشتكي", "اشتكيت", "ملاحظه", "اقتراح", "تقييم", "رضا النزيل", "guest complaint", "feedback", "suggestion"],
    },
    "Reservations": {
        100: ["reservations", "reservation", "booking", "قسم الحجوزات", "الحجوزات", "قسم الحجز"],
        95: ["ابغى اغير تاريخ الحجز", "ابغى اعدل حجزي", "ابغى الغي حجزي", "ما وصلني تاكيد الحجز", "حجزي مو موجود", "change my reservation", "cancel my reservation", "booking confirmation did not arrive"],
        85: ["حجز", "حجزي", "احجز", "احجز غرفه", "تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "تمديد الحجز", "تأكيد الحجز", "رقم الحجز", "مرجع الحجز", "موعد الحجز", "تاريخ الحجز", "حجز مكرر", "حجز مزدوج", "booking confirmation", "cancel booking", "modify reservation", "booking date"],
        75: ["توفر غرف", "غرفه متاحه", "سعر الحجز", "تأكيد غرفه", "حجز جديد", "حجز عائلي", "عدد الليالي", "تاريخ الوصول", "تاريخ المغادره", "availability", "room availability", "booking price", "new reservation", "arrival date", "departure date"],
    },
    "Public Areas": {
        100: ["public areas", "public area", "قسم المناطق العامه", "المناطق العامه", "الاماكن العامه"],
        95: ["اللوبي وسخ", "اللوبي مو نظيف", "الممرات وسخه", "المصعد وسخ", "حمام اللوبي وسخ", "دورات المياه العامه وسخه", "مدخل الفندق وسخ", "مصلى الفندق مو نظيف", "hotel lobby is dirty", "public restroom is dirty", "hallway is dirty"],
        85: ["لوبي", "بهو", "ردهة", "ممر", "ممرات", "مصعد", "درج", "سلم", "مدخل الفندق", "حمام عام", "دورة المياه العامه", "مصلى", "صاله الانتظار", "جلسات عامه", "سجاد اللوبي", "منطقه الانتظار", "hotel lobby", "public restroom", "hallway", "corridor", "elevator", "entrance", "prayer room", "waiting area"],
        70: ["الاماكن المشتركه", "المرافق العامه", "دورات المياه", "نظافه اللوبي", "نظافه الممر", "نظافه المصعد", "public facilities", "common area", "public bathroom", "lobby cleaning"],
    },
    "Other Services": {
        100: ["other services", "other service", "قسم الخدمات الاخرى", "الخدمات الاخرى"],
        60: ["خدمه غير موجوده", "قسم غير موجود", "طلب عام", "استفسار عام", "مساعده عامه", "خدمات اخرى", "general inquiry", "service not listed"],
    },
}

VAGUE = {
    "سيء", "سيئ", "مو عاجبني", "ما عجبني", "ما اعجبني", "ما ناسبني",
    "bad", "not good", "i did not like it", "مشكله", "عندي مشكله",
    "فيه مشكله", "احتاج مساعده", "ابغى مساعده", "شكوى", "شكوى فقط"
}


def _department_name_route(text):
    # Exact/near-exact department labels route immediately.
    for department, phrases in DEPARTMENT_NAMES.items():
        if contains(text, phrases):
            return department
    return None


def _public_area(text):
    return contains(text, [
        "اللوبي", "البهو", "ردهة", "الممر", "الممرات", "المصعد", "مدخل الفندق",
        "حمام عام", "حمام اللوبي", "دورة المياه العامه", "مصلى الفندق",
        "صاله الانتظار", "hotel lobby", "public restroom", "public bathroom",
        "hallway", "corridor", "elevator", "public area", "hotel entrance"
    ])


BATHROOM_OBJECTS = [
    "حمام", "دورة المياه", "مرحاض", "كرسي الحمام", "كرسي المرحاض", "قاعدة الحمام", "قاعدة المرحاض",
    "غطاء المرحاض", "سيفون", "طرد المياه", "زر السيفون", "خزان السيفون",
    "حوض", "حوض المغسله", "مغسله", "حنفيه", "خلاط", "شطاف", "لي الشطاف",
    "دش", "شاور", "راس الدش", "بانيو", "حوض الاستحمام", "شفاط", "مروحه الحمام",
    "بلاعه", "مصرف", "صرف", "مواسير", "ماسوره", "سخان الماء", "ماء ساخن",
    "ماء حار", "ستاره الحمام", "باب الشاور", "زجاج الشاور", "toilet",
    "toilet bowl", "toilet seat", "flush", "cistern", "sink", "washbasin",
    "faucet", "tap", "bidet spray", "shattaf", "shower", "shower head",
    "bathtub", "drain", "floor drain", "pipe", "hot water", "bathroom fan"
]
BATHROOM_FAULTS = [
    "مسدود", "انسداد", "مقفول", "ما يصرف", "الماء ما ينزل", "المويه ما تنزل",
    "الماء واقف", "المويه واقفه", "طفح", "طفحان", "يفيض", "فاض", "يرجع ماء",
    "رجوع الماء", "رجوع الصرف", "رجوع مياه الصرف", "طفح المجاري", "مياه مجاري",
    "يسرب", "تسريب", "تهريب", "يقطر", "ينقط", "ينزل ماء", "خرير ماء",
    "ماسوره مكسوره", "خربان", "خربانه", "مكسور", "مكسوره", "مخلوع",
    "مرتخي", "يتحرك", "ما يثبت", "ما يشتغل", "ما يسحب", "السيفون يعلق",
    "السيفون ما يوقف", "الماء ما يوقف", "الحنفيه ما تقفل", "ضغط الماء ضعيف",
    "مافي ماء", "مافي موية", "مافي ماء حار", "مافي ماء ساخن",
    "ما يطلع ماء حار", "ما يطلع ماء ساخن", "الشفاط لا يعمل",
    "الشفاط ما يشتغل", "رائحه مجاري", "ريحه مجاري", "رائحة صرف",
    "sewage", "blocked", "clogged", "overflow", "backflow", "leaking",
    "dripping", "broken", "loose", "not working", "does not flush",
    "low water pressure", "no hot water", "no water", "rusty water"
]
BATHROOM_CLEANLINESS = [
    "وسخ", "متسخ", "متسخه", "مو نظيف", "مو نظيفه", "غير نظيف",
    "غير نظيفه", "يحتاج تنظيف", "تحتاج تنظيف", "يبغاله تنظيف", "يحتاج تنظيف الحمام", "الحمام يحتاج تنظيف",
    "نظافه", "بقع", "شعر", "ترسبات", "كلس", "جير", "عفن", "فطريات",
    "صابون ناشف", "اثار صابون", "بصمات", "غبار", "dirty", "unclean",
    "needs cleaning", "hair", "stains", "mold", "mould", "soap residue"
]


def _bathroom_route(text):
    if not contains(text, BATHROOM_OBJECTS):
        return None
    if _public_area(text):
        return "Public Areas"
    # Mechanical faults beat cleaning only when an actual fault is stated.
    if contains(text, BATHROOM_FAULTS):
        return "Maintenance"
    if contains(text, BATHROOM_CLEANLINESS):
        return "Housekeeping"
    if contains(text, [
        "ورق حمام", "مناديل الحمام", "مناشف الحمام", "صابون الحمام",
        "شامبو الحمام", "ابغى تنظيف الحمام", "احتاج تنظيف الحمام",
        "نظفوا الحمام", "تنظيف دورة المياه", "toilet paper", "bathroom towels"
    ]):
        return "Housekeeping"
    # A fixture name alone is ambiguous; use the weighted fallback.
    return None


def _special_route(text):
    # Safety incidents must never be diverted to ordinary luggage/service teams.
    if contains(text, [
        "سرقه", "انسرقت", "انسرق", "سرقوا", "مسروق", "مسروقه", "تحرش",
        "تهديد", "اعتداء", "مضاربه", "شجار", "دخول بدون اذن",
        "دخل غرفتي بدون", "stolen", "theft", "harassment", "threat",
        "assault", "unauthorized entry"
    ]):
        return "Security"

    if _public_area(text):
        return "Public Areas"
        # Specific service-channel phrases have priority over generic objects.
    if contains(text, [
        "خدمه الغرف", "طلب للغرفه", "طلبات الغرفه", "توصيل للغرفه",
        "in room dining", "room service", "deliver to my room",
        "food to my room", "water to my room"
    ]):
        return "Room Service"
    if contains(text, ["للغرفه", "الى الغرفه"]) and contains(text, [
        "اكل", "طعام", "عشاء", "غداء", "فطور", "قهوه", "شاي",
        "ماء", "موية", "ثلج", "طلب", "وجبه", "مناشف", "مناديل"
    ]):
        return "Room Service"

    if contains(text, [
        "تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "تمديد الحجز",
        "تأكيد الحجز", "رقم الحجز", "تاريخ الحجز", "حجز مكرر",
        "booking", "reservation", "cancel booking", "modify reservation"
    ]):
        return "Reservations"

    if contains(text, [
        "تلفون الغرفه", "هاتف الغرفه", "السنترال", "الاوبريتر",
        "تحويله", "مكالمة ايقاظ", "telephone operator", "switchboard",
        "room telephone", "wake up call"
    ]):
        return "Telephone and Central"

    if contains(text, [
        "الفاليه", "الفاليت", "مواقف السيارات", "موقف السياره",
        "بوابه المواقف", "parking", "valet", "car park"
    ]):
        return "Parking"

    if contains(text, [
        "غسيل الملابس", "غسيل الثياب", "كوي الملابس", "التنظيف الجاف",
        "ملابسي", "ثوبي", "غسيلي", "ملابس", "ثياب", "laundry",
        "dry cleaning", "ironing", "clothes"
    ]):
        return "Laundry"

    if contains(text, [
        "عامل شنط", "حمال شنط", "عربه شنط", "حمل الحقائب",
        "توصيل الشنط", "تخزين الشنط", "شنطي ما وصلت",
        "ما وصلت شنطي", "luggage delivery", "porter", "bring my bags"
    ]):
        return "Bell Desk"

    if contains(text, [
        "واي فاي", "الانترنت", "النت", "الشبكه", "الطابعه",
        "الكمبيوتر", "اللابتوب", "نظام الفندق", "التطبيق",
        "wifi", "wi fi", "internet", "network", "printer",
        "computer", "server", "technical support"
    ]):
        return "Information Technology"

    if contains(text, [
        "الاستقبال", "موظف الاستقبال", "كاونتر الاستقبال",
        "تسجيل الدخول", "تسجيل الخروج", "بطاقه الغرفه",
        "مفتاح الغرفه", "الفاتوره", "الكاشير", "front desk",
        "receptionist", "check in", "check out", "key card",
        "invoice", "cashier"
    ]):
        return "Reception"

    if contains(text, [
        "مطعم", "بوفيه", "الفطور", "الغداء", "العشاء",
        "الاكل", "الطعام", "قهوه المطعم", "restaurant",
        "buffet", "breakfast", "lunch", "dinner"
    ]):
        return "Food and Beverage"

    if contains(text, [
        "تعويض", "اعتذار", "مدير الفندق", "علاقات النزلاء",
        "سوء التعامل", "تجربتي في الفندق", "customer service",
        "compensation", "guest relations", "speak to the manager"
    ]):
        return "Guest Relations"

    return None


def get_department_scores(complaint):
    text = normalize_text(clean_complaint(complaint))
    scores = {d: 0 for d in DEPARTMENTS}
    if not text:
        return scores

    # Named departments get a strong explicit signal.
    for department, phrases in DEPARTMENT_NAMES.items():
        if contains(text, phrases):
            scores[department] += 120

    # Weighted dictionaries: multiple independent clues accumulate.
    for department, groups in WEIGHTED_TERMS.items():
        for weight, phrases in groups.items():
            hits = _count_hits(text, phrases)
            if hits:
                # First hit receives full weight; further distinct clues add weight.
                scores[department] += weight + min((hits - 1) * 12, 48)

    # Room/bathroom context adds extra evidence without overriding explicit faults.
    bathroom = _bathroom_route(text)
    if bathroom:
        scores[bathroom] += 100

    if contains(text, [
        "الغرفه وسخه", "الغرفه متسخه", "الغرفه مو نظيفه",
        "الغرفه غير نظيفه", "الغرفه ما تنظفت", "ما نظفوا الغرفه",
        "ما جوا ينظفون", "ما رتبو الغرفه", "الغرفه مو مرتبه",
        "الغرفه فيها غبار", "ريحة الغرفه كريهه", "فيه شعر بالغرفه",
        "بقع على السرير", "الشراشف وسخه", "المخده وسخه",
        "المفرش متسخ", "السجاد وسخ", "الارضيه وسخه",
        "room is dirty", "room was not cleaned", "dirty sheets",
        "dirty bedding", "dusty room"
    ]):
        scores["Housekeeping"] += 100

    return scores


def classify_department(complaint, language="Arabic"):
    text = normalize_text(clean_complaint(complaint))
    if not text or text in {normalize_text(x) for x in VAGUE}:
        return NEEDS_REVIEW

    # 1) Department name alone or explicit department label.
    named = _department_name_route(text)
    if named:
        return named

    # 2) High-precision special cases.
    bathroom = _bathroom_route(text)
    if bathroom:
        return bathroom

    special = _special_route(text)
    if special:
        return special

    # 3) Short, clear fault phrases involving room fixtures.
    room_maintenance_objects = [
        "مكيف", "تكييف", "كهرباء", "كهربا", "لمبه", "نور", "اناره",
        "فيش", "مقبس", "تلفزيون", "شاشه", "ريموت", "ثلاجه", "ميني بار",
        "غلايه", "سشوار", "مجفف شعر", "باب", "قفل", "مقبض", "شباك",
        "نافذه", "زجاج", "ستاره", "مواسير", "تسريب", "air conditioner",
        "aircon", "electricity", "power", "light", "lamp", "socket",
        "tv", "television", "remote", "refrigerator", "minibar",
        "door", "lock", "window", "curtain"
    ]
    room_faults = [
        "خربان", "خربانه", "مكسور", "مكسوره", "عطلان", "عطلانه",
        "ما يشتغل", "ما تشتغل", "لا يعمل", "لا تعمل", "ما يبرد",
        "ما تبرد", "ما يفتح", "ما يقفل", "ما يتسكر", "محروقه",
        "يفصل", "مافي كهرباء", "تسريب", "يسرب", "يقطر",
        "broken", "not working", "does not work", "not cooling", "leaking"
    ]
    if contains(text, room_maintenance_objects) and contains(text, room_faults):
        return "Maintenance"

    room_housekeeping_objects = [
        "مناشف", "منشفه", "فوطه", "شراشف", "شرشف", "ملايه",
        "مخده", "وساده", "بطانيه", "لحاف", "مناديل", "ورق حمام",
        "صابون", "شامبو", "بلسم", "روب", "شبشب", "سله مهملات",
        "سجاد", "موكيت", "towel", "towels", "bedsheet", "linen",
        "pillow", "blanket", "tissue", "toilet paper", "soap",
        "shampoo", "carpet"
    ]
    room_cleaning_or_supply = [
        "وسخ", "متسخ", "متسخه", "بقع", "شعر", "غبار", "ريحه",
        "رائحه", "كريهه", "مستخدمه", "مبلله", "ناقص", "ناقصه",
        "غير موجود", "مو موجود", "مفقود", "يحتاج تنظيف", "تنظيف",
        "dirty", "stained", "missing", "no towels", "no tissues",
        "needs cleaning", "smelly"
    ]
    if contains(text, room_housekeeping_objects) and contains(text, room_cleaning_or_supply):
        return "Housekeeping"

    # 4) Weighted fallback.
    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 45:
        return NEEDS_REVIEW

    # If the top score comes from an explicit department label, accept it.
    if best_score >= 120:
        return best

    # A substantial margin is required only when evidence is genuinely tied.
    if second_score and best_score < second_score * 1.18:
        return NEEDS_REVIEW

    return best


def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}


def start_worker(db_path=None):
    # Backward compatibility with the existing Streamlit application.
    return None


if __name__ == "__main__":
    tests = [
        ("الصيانة", "Maintenance"),
        ("قسم الصيانة", "Maintenance"),
        ("استقبال", "Reception"),
        ("هاوس كيبنق", "Housekeeping"),
        ("لاندري", "Laundry"),
        ("باركنق", "Parking"),
        ("سيكيورتي", "Security"),
        ("ريزرفيشن", "Reservations"),
        ("مرحاض", "Maintenance"),
        ("المرحاض متسخ", "Housekeeping"),
        ("الحمام يحتاج تنظيف", "Housekeeping"),
        ("مافي ورق حمام", "Housekeeping"),
        ("السيفون ما يسحب", "Maintenance"),
        ("الحوض مسدود", "Maintenance"),
        ("الحنفية تقطر", "Maintenance"),
        ("المكيف حار مره", "Maintenance"),
        ("المكيف ما يبرد", "Maintenance"),
        ("الغرفة ما تنظفت", "Housekeeping"),
        ("الشراشف عليها بقع", "Housekeeping"),
        ("المخدة ريحتها كريهة", "Housekeeping"),
        ("التلفزيون ما يشتغل", "Maintenance"),
        ("باب الغرفة ما يقفل", "Maintenance"),
        ("الاكل بارد", "Food and Beverage"),
        ("البوفيه فاضي", "Food and Beverage"),
        ("طلبت عشاء للغرفة وما وصل", "Room Service"),
        ("ابغى ماء للغرفة", "Room Service"),
        ("الواي فاي يفصل", "Information Technology"),
        ("تلفون الغرفة ما يشتغل", "Telephone and Central"),
        ("شنطي ما وصلت للغرفة", "Bell Desk"),
        ("ملابسي ضاعت من المغسلة", "Laundry"),
        ("ابغى اغير تاريخ الحجز", "Reservations"),
        ("خصموا المبلغ مرتين", "Reception"),
        ("ما لقيت موقف لسيارتي", "Parking"),
        ("ابغى اكلم مدير الفندق", "Guest Relations"),
        ("حمام اللوبي متسخ", "Public Areas"),
        ("انسرقت شنطتي", "Security"),
        ("عندي مشكلة", NEEDS_REVIEW),
    ]
    correct = 0
    print("\\nAL SHOHADA HOTEL CLASSIFICATION TEST")
    print("=" * 100)
    for complaint, expected in tests:
        predicted = classify_department(complaint)
        passed = predicted == expected
        correct += int(passed)
        print(f"{'PASS' if passed else 'FAIL'} | {complaint} | Expected: {expected} | Got: {predicted}")
    print("=" * 100)
    print(f"Accuracy: {correct}/{len(tests)} ({correct / len(tests) * 100:.1f}%)")


# =====================================================================
# EXPANDED HOTEL COMPLAINT VOCABULARY (v2)
# This section intentionally extends the original dictionaries and
# overrides routing with context-aware rules. Existing public API stays.
# =====================================================================

# Department names/aliases that should work even when the guest enters
# only the department name. Generic objects (e.g. "restaurant", "car")
# are deliberately NOT treated as department names by themselves.
EXACT_DEPARTMENT_ALIASES = {
    "Food and Beverage": [
        "food and beverage", "food beverage", "f and b", "f&b",
        "الاغذيه والمشروبات", "الأغذية والمشروبات", "قسم المطاعم",
        "قسم الاغذيه", "قسم المشروبات"
    ],
    "Housekeeping": [
        "housekeeping", "house keeping", "هاوس كيبنق", "هاوسكيبنج",
        "قسم النظافه", "قسم النظافة", "قسم التدبير الفندقي",
        "التدبير الفندقي", "قسم تنظيف الغرف"
    ],
    "Maintenance": [
        "maintenance", "engineering", "مينتيننس", "مانتننس",
        "قسم الصيانه", "قسم الصيانة", "الصيانه", "الصيانة",
        "قسم الهندسه", "قسم الهندسة"
    ],
    "Reception": [
        "reception", "front desk", "ريسبشن", "الريسبشن",
        "قسم الاستقبال", "الاستقبال", "الاستعلامات"
    ],
    "Room Service": [
        "room service", "in room dining", "روم سيرفس", "رومسيرفس",
        "قسم خدمه الغرف", "قسم خدمة الغرف", "خدمه الغرف", "خدمة الغرف"
    ],
    "Telephone and Central": [
        "telephone and central", "telephone", "switchboard", "central",
        "قسم السنترال", "السنترال", "قسم الهاتف", "قسم الاتصالات"
    ],
    "Bell Desk": [
        "bell desk", "bell service", "بيل ديسك", "قسم حمل الحقائب",
        "قسم الشنط", "خدمات الحقائب"
    ],
    "Security": [
        "security", "سيكيورتي", "سكورتي", "قسم الامن", "قسم الأمن",
        "الامن", "الأمن", "قسم السلامه", "قسم السلامة"
    ],
    "Laundry": [
        "laundry", "لاندري", "لاندرى", "قسم المغسله", "قسم المغسلة",
        "قسم غسيل الملابس"
    ],
    "Information Technology": [
        "information technology", "it department", "تقنيه المعلومات",
        "تقنية المعلومات", "قسم تقنية المعلومات", "قسم الدعم الفني",
        "الدعم الفني", "قسم الشبكات"
    ],
    "Parking": [
        "parking", "باركنق", "باركينج", "قسم المواقف",
        "قسم مواقف السيارات", "الفاليه", "الفاليت"
    ],
    "Guest Relations": [
        "guest relations", "guest relation", "قسم علاقات النزلاء",
        "علاقات النزلاء", "قسم خدمة النزلاء"
    ],
    "Reservations": [
        "reservations", "reservation", "booking", "ريزرفيشن",
        "رزرفيشن", "قسم الحجوزات", "قسم الحجز", "الحجوزات"
    ],
    "Public Areas": [
        "public areas", "public area", "قسم المناطق العامه",
        "قسم المناطق العامة", "المناطق العامه", "المناطق العامة"
    ],
    "Other Services": [
        "other services", "other service", "قسم الخدمات الاخرى",
        "قسم الخدمات الأخرى", "الخدمات الاخرى", "الخدمات الأخرى"
    ],
}

# Expanded vocabulary is organized by hotel objects, services, guest
# requests, and complaint descriptions. These are clues, not blind routes.
EXTRA_TERMS = {
"Housekeeping": [
"تنظيف", "تنظيف يومي", "تنظيف يومي للغرفه", "تنظيف الغرفه", "تنظيف غرفتي",
"ترتيب", "ترتيب الغرفه", "ترتيب السرير", "تغيير الشراشف", "تغيير الملايه",
"تغيير المفارش", "تغيير المناشف", "تبديل المناشف", "تبديل الفوط",
"تجهيز الغرفه", "خدمة الغرفه", "عامل النظافه", "عاملة النظافه",
"مشرفة النظافه", "مشرفه هاوس كيبنق", "ادوات التنظيف", "مواد التنظيف",
"مكنسه", "مكنسه كهربائيه", "مساحه", "ممسحه", "سطل", "منظف", "معطر",
"ريحة الغرفه", "رائحة الغرفه", "ريحة الحمام", "رائحة الحمام",
"ريحة دخان بالغرفه", "ريحة عفن", "ريحة كريهه", "رائحه كريهه",
"حشرات بالغرفه", "نمل بالغرفه", "صراصير بالغرفه", "بعوض", "ناموس",
"بق الفراش", "حشرة", "حشرات", "وبر", "غبار على الاثاث", "غبار على الطاوله",
"بقع على الموكيت", "بقع على الكنبه", "بقع على المرتبه", "بقع على الملايه",
"مخده اضافيه", "مخده زيادة", "بطانيه اضافيه", "لحاف اضافي",
"مناشف اضافيه", "منشفه اضافيه", "ماء اضافي", "مناديل اضافيه",
"كيس زباله", "سلة النفايات", "سله النفايات", "سلة المهملات",
"bed making", "room attendant", "clean my room", "cleaning room",
"extra pillow", "extra blanket", "extra towel", "extra toiletries",
"housekeeping staff", "dirty sheets", "dirty pillow", "dirty mattress",
"dirty furniture", "dust on furniture", "bad smell in room",
"smell of smoke", "insects in room", "cockroach", "ants", "mosquito",
"bed bugs", "vacuum cleaner", "mop", "cleaning supplies"
],
"Maintenance": [
"فني", "فني تكييف", "فني كهرباء", "فني سباكة", "بلاغ عطل", "بلاغ صيانة",
"عطل فني", "الجهاز خربان", "الجهاز عطلان", "ما يشتغل", "ما يشتغل نهائيا",
"يشتغل ويفصل", "يفصل لحاله", "يصدر صوت", "صوت طقطقه", "صوت مزعج",
"اهتزاز", "حراره عاليه", "حرارة عالية", "بارد مره", "بارد جدا",
"المكيف يهرب ماء", "المكيف ينقط", "المكيف يطلع ريحه", "فلتر المكيف",
"ضعف التبريد", "التبريد ضعيف", "الهواء ضعيف", "المكيف صوته عالي",
"الريموت ما يستجيب", "الريموت خربان", "الثرموستات خربان",
"لمبة محروقه", "لمبه محترقه", "الاناره ضعيفه", "النور يرمش",
"الكهرباء تفصل", "تماس كهربائي", "شراره كهرباء", "فيش محروق",
"مقبس خربان", "سلك مكشوف", "قاطع الكهرباء", "لوحة الكهرباء",
"الباب يعلق", "الباب ثقيل", "الباب ما ينفتح", "الباب ما يتقفل",
"مقبض الباب مكسور", "القفل الالكتروني", "بطارية القفل",
"الشباك ما يقفل", "الزجاج مكسور", "ستارة عالقه", "الستاره ما تتحرك",
"درج مكسور", "اثاث مكسور", "كرسي مكسور", "طاولة مكسوره",
"التلفزيون معلق", "الشاشه سوداء", "مافي قنوات", "الصوت ما يطلع",
"الرسيفر لا يعمل", "الثلاجه تصدر صوت", "الثلاجه تسرب ماء",
"الميني بار لا يعمل", "الغلايه لا تعمل", "السشوار لا يعمل",
"الخزنه لا تفتح", "الخزنه لا تقفل", "البطاريه ضعيفه",
"تسريب من السقف", "السقف ينقط", "الجدار رطب", "رطوبه بالجدار",
"مواسير الماء", "انفجار ماسوره", "ماسوره تنقط", "انسداد المجاري",
"المجاري مسدوده", "طفح الحمام", "طفح المغسله", "الماء يرجع",
"الماء ما ينزل", "الماء ما يطلع", "الماء ضعيف", "ضغط الماء",
"الماء الحار مقطوع", "السخان لا يعمل", "السخان خربان",
"الماء حار جدا", "الماء بارد جدا", "الخلاط مكسور", "رأس الدش مكسور",
"لي الشطاف مقطوع", "الشطاف يرش", "الشطاف يسرب", "السيفون يهرب",
"السيفون يشتغل باستمرار", "زر السيفون مكسور", "غطاء المرحاض مكسور",
"كرسي الحمام يتحرك", "مروحة الشفط لا تعمل", "مصرف الحمام مسدود",
"الارضيه تغرق", "الماء متجمع", "رائحة الصرف بسبب التسريب",
"elevator breakdown", "lift not working", "air conditioning noise",
"air conditioner leaking", "weak cooling", "thermostat not responding",
"power outage", "electrical short", "sparking outlet", "burnt socket",
"flickering light", "door stuck", "door lock broken", "window will not close",
"broken furniture", "tv screen black", "no tv signal", "fridge leaking",
"safe will not open", "ceiling leak", "wet wall", "pipe burst",
"drain overflowing", "water pressure low", "water heater broken",
"shower drain blocked", "toilet keeps running", "flush button broken",
"bidet hose leaking", "bathroom extractor fan broken"
],
"Reception": [
"موظف الكاونتر", "موظفة الكاونتر", "موظفين الاستقبال", "موظفات الاستقبال",
"موظف الاستقبال ما يرد", "الاستقبال ما يرد", "الاستقبال زحمه",
"طابور الاستقبال", "انتظار تسجيل الدخول", "تأخر تسجيل الدخول",
"تأخر تسجيل الخروج", "الغرفه غير جاهزه", "الغرفة غير جاهزة",
"الغرفه ما استلمتها", "استلام الغرفه", "تسليم الغرفه",
"بطاقة الدخول", "كرت الغرفه", "كرت الباب", "الكرت ما يفتح",
"الكرت لا يعمل", "مفتاح الكتروني", "تغيير بطاقة الغرفه",
"فاتورة الاقامه", "فاتورة السكن", "تفاصيل الفاتوره", "مبلغ التأمين",
"استرجاع التأمين", "التأمين ما رجع", "خصم غير صحيح", "مبلغ مخصوم",
"دفع بالبطاقه", "جهاز الشبكه", "جهاز الدفع", "ايصال الدفع",
"خطأ في الحساب", "الحساب غلط", "رسوم غير مفهومه",
"front desk staff", "reception queue", "long check in", "long checkout",
"room not ready", "room key card", "key card replacement",
"deposit refund", "incorrect charge", "payment terminal",
"billing error", "hotel invoice", "check-in delay"
],
"Room Service": [
"خدمة توصيل للغرفه", "توصيل اغراض للغرفه", "طلب من الغرفه",
"طلب داخل الغرفه", "خدمة طلبات الغرف", "قائمة خدمة الغرف",
"منيو خدمة الغرف", "اطلب منيو للغرفه", "ارسال منيو",
"ابغى اكل", "ابغى وجبه", "ابغى فطور للغرفه", "ابغى غداء للغرفه",
"ابغى عشاء للغرفه", "ابغى قهوه للغرفه", "ابغى شاي للغرفه",
"ابغى عصير للغرفه", "ابغى موية للغرفه", "ابغى ثلج",
"ابغى ملاعق", "ابغى شوك", "ابغى صحون", "ابغى اكواب",
"ابغى مناديل للغرفه", "ابغى صابون للغرفه", "ابغى شامبو للغرفه",
"ابغى مخده للغرفه", "ابغى بطانيه للغرفه", "ابغى مناشف للغرفه",
"طلبت وما وصل", "الطلب متأخر", "الطلب تاخر", "الطلب ناقص",
"نسوا طلبي", "وصلني طلب غلط", "الطلب مو طلبي", "الاكل وصل بارد",
"الموظف ما جاب الطلب", "ما حد رد على طلب الغرفه",
"room delivery", "order to room", "in-room order", "room dining menu",
"breakfast to room", "ice to room", "extra cutlery", "missing room order",
"wrong room service order", "late room service", "cold food delivery"
],
"Food and Beverage": [
"جودة الاكل", "جودة الطعام", "الاكل مو طازج", "الطعام مو طازج",
"الاكل بائت", "الاكل مالح مره", "الاكل بدون ملح", "الاكل حار مره",
"الاكل بارد مره", "الاكل محروق", "الدجاج ني", "اللحم ني",
"الرز مو مستوي", "الطعام غير ناضج", "ريحة الاكل", "شعر في الاكل",
"حشرة في الاكل", "شيء غريب في الاكل", "نظافة المطعم",
"نظافة الطاولات", "الطاولات وسخه", "الملاعق وسخه", "الكاسات وسخه",
"تأخر البوفيه", "البوفيه ما تجدد", "الاصناف خلصت", "مافي خيارات",
"قلة الاصناف", "تنوع الطعام", "موظف المطعم", "خدمة المطعم بطيئه",
"الجرسون ما يجي", "الويتر ما يرد", "السعر غالي", "الحساب مرتفع",
"مطعم مزدحم", "طاولة غير نظيفه", "حجز طاولة", "food quality",
"food is stale", "overcooked food", "undercooked chicken",
"hair in food", "insect in food", "dirty table", "dirty cutlery",
"buffet not replenished", "items ran out", "slow restaurant service",
"restaurant staff", "overpriced food", "restaurant is crowded"
],
"Telephone and Central": [
"هاتف الغرفه لا يعمل", "سماعة الهاتف خربانه", "ازرار الهاتف",
"خط الهاتف", "تحويل المكالمه", "تحويل المكالمات", "ما اقدر اتصل",
"ما اقدر اكلم الاستقبال من الهاتف", "الاتصال ينقطع", "الصوت غير واضح",
"ما اسمع الطرف الثاني", "الطرف الثاني ما يسمعني", "السنترال مشغول",
"ما يردون على الهاتف", "طلب مكالمة ايقاظ", "خدمة الايقاظ",
"wake-up service", "phone handset broken", "call keeps dropping",
"cannot reach operator", "no dial tone", "poor phone audio"
],
"Bell Desk": [
"توصيل الشنط", "استلام الشنط", "نقل الشنط", "حفظ الشنط",
"تخزين الحقائب", "غرفة حفظ الامتعه", "عرباية الشنط",
"عربه الحقائب", "عامل يحمل الشنط", "مساعدة في حمل الحقائب",
"شنط كثيرة", "شنطة سفر", "حقيبة سفر", "حقيبة مفقوده",
"شنطة مفقوده", "شنطة تالفه", "شنطتي انكسرت", "تأخر وصول الشنط",
"luggage collection", "luggage delivery", "bag storage",
"baggage room", "luggage assistance", "damaged suitcase",
"missing suitcase", "delayed luggage"
],
"Security": [
"احد دخل الغرفه", "شخص دخل الغرفه", "دخول شخص غريب",
"احد يحاول يفتح الباب", "محاولة دخول الغرفه", "الباب انفتح بدون اذن",
"فقدان اغراض", "اختفاء اغراض", "سرقة من الغرفه", "سرقة من السيارة",
"سرقة جوال", "سرقة محفظه", "مفقودات بسبب سرقه", "تهديد من نزيل",
"مضايقه", "ملاحقه", "تصرف غير امن", "مشاجره", "ازعاج وتهديد",
"حريق في الفندق", "انذار حريق", "طفاية حريق", "مخرج طوارئ",
"باب الطوارئ", "ممر الطوارئ", "اصابة داخل الفندق", "حادث",
"someone entered my room", "someone tried to open my door",
"missing belongings", "stolen phone", "stolen wallet",
"threatening guest", "physical fight", "fire alarm", "emergency exit",
"unsafe behavior", "security incident"
],
"Laundry": [
"استلام الغسيل", "تسليم الغسيل", "كيس الغسيل", "كيس الملابس",
"فاتورة المغسله", "سعر الغسيل", "تكلفة الكوي", "غسيل مستعجل",
"غسيل سريع", "غسيل عادي", "غسيل جاف", "غسيل بالبخار",
"تأخر الغسيل", "الغسيل ما رجع", "ملابس ناقصه", "قطعة ملابس مفقوده",
"رجعوا ملابسي لشخص ثاني", "ملابسي تبدلت", "لون الملابس تغير",
"الملابس بهت لونها", "الملابس انكمشت", "الملابس تمددت",
"الملابس انحرقت", "زر انقطع", "قماش تالف", "بقعة ما راحت",
"الكوي حرق الثوب", "الثوب فيه لمعة من الكوي", "رائحة الملابس بعد الغسيل",
"laundry pickup", "laundry return", "express laundry",
"steam pressing", "clothes shrunk", "color faded", "garment damaged",
"missing garment", "wrong laundry returned", "stain not removed",
"burnt shirt", "laundry price"
],
"Information Technology": [
"شبكة الفندق", "شبكة الانترنت", "اتصال الانترنت", "رمز الواي فاي",
"كلمة سر الواي فاي", "باسورد الواي فاي", "الواي فاي ضعيف",
"الواي فاي بطيء", "النت بطيء", "النت ضعيف", "الشبكه تفصل",
"الشبكه ما تظهر", "ما اقدر ادخل الشبكه", "تسجيل دخول الواي فاي",
"صفحة تسجيل الشبكه", "انترنت الغرفه", "انترنت اللوبي",
"الكمبيوتر معلق", "الشاشة لا تعمل", "الطابعة عالقه", "الطابعه خربانه",
"النظام بطيء", "النظام لا يستجيب", "برنامج الفندق", "حساب المستخدم",
"كلمة المرور", "نسيت كلمة المرور", "البريد لا يعمل",
"hotel network", "wifi password", "weak wifi", "slow wifi",
"network disconnects", "network not visible", "cannot log in",
"room internet", "lobby internet", "computer frozen",
"printer jam", "hotel software", "system not responding",
"password reset", "email not working"
],
"Parking": [
"مواقف الفندق", "موقف ذوي الاحتياجات", "موقف قريب", "موقف مظلل",
"المواقف بعيده", "مافي مواقف", "الموقف محجوز", "سيارتي محبوسه",
"السياره محشوره", "الفاليه ما يرد", "الفاليه فقد المفتاح",
"مفتاح سيارتي ضاع", "تأخروا في السيارة", "السياره فيها خدش",
"السياره تضررت", "السياره متسخه", "مكان استلام السياره",
"بوابة الخروج", "بوابة الدخول", "رسوم المواقف", "مواقف مدفوعه",
"parking attendant", "accessible parking", "shaded parking",
"car is blocked", "valet not answering", "lost car key",
"car scratched", "vehicle damaged", "parking fee", "exit gate"
],
"Guest Relations": [
"الموظف وقح", "الموظفه وقحه", "اسلوبه سيء", "اسلوبها سيء",
"كلمني بطريقه سيئه", "كلمني باسلوب غير محترم", "ما احترمني",
"ما تعامل معي باحترام", "تعاملهم سيء", "سوء معامله", "سوء معاملة",
"موظف قليل ادب", "موظفه قليلة ادب", "الموظف عصبي", "الموظفه عصبيه",
"صرخ علي", "رفع صوته علي", "تجاهلني الموظف", "ما اهتموا فيني",
"ما احد ساعدني", "ما تجاوبوا معي", "رفضوا مساعدتي",
"ابغى اشتكي على موظف", "شكوى على موظف", "شكوى على موظفه",
"ابغى اقابل المدير", "ابغى اكلم المسؤول", "تجربه غير مرضيه",
"تجربتي سيئه", "غير راضي عن الخدمه", "غير راضيه عن الخدمه",
"ما انصح بالفندق", "لن اكرر الزياره", "اطلب تعويض", "ابغى اعتذار",
"the staff was rude", "the receptionist was rude",
"the reception guy was mean", "the reception guy was so mean to me",
"the receptionist was mean", "staff treated me badly",
"staff was disrespectful", "rude employee", "employee shouted at me",
"ignored my request", "nobody helped me", "poor guest experience",
"unhappy with service", "complaint about staff", "want to speak to manager"
],
"Reservations": [
"حجز غرفة", "حجز غرفتين", "حجز ليله", "حجز ليالي", "حجز مؤكد",
"تأكيد الحجز", "رقم التأكيد", "رقم المرجع", "تعديل عدد النزلاء",
"تغيير عدد الاشخاص", "اضافة طفل للحجز", "اضافة سرير", "الغاء غرفة",
"الغاء ليلة", "تمديد الاقامه", "تقليل مدة الاقامه", "تغيير تاريخ الوصول",
"تغيير تاريخ المغادره", "تعديل الاسم في الحجز", "الاسم في الحجز غلط",
"حجز غير موجود", "الحجز مكرر", "حجزت وما وصلني تأكيد",
"حجز من الموقع", "حجز عن طريق التطبيق", "سعر الحجز", "فرق السعر",
"سياسة الالغاء", "رسوم الالغاء", "تأكيد التوفر", "الغرف المتاحه",
"booking reference", "confirmation number", "change guest count",
"add child to reservation", "extra bed reservation", "extend stay",
"shorten stay", "change arrival date", "change departure date",
"wrong name on booking", "duplicate reservation", "booking not found",
"cancellation policy", "cancellation fee", "room availability"
],
"Public Areas": [
"نظافة اللوبي", "نظافة البهو", "نظافة الممرات", "نظافة المصعد",
"المصعد عالق", "المصعد بطيء", "المصعد مزدحم", "الدرج وسخ",
"المدخل وسخ", "المدخل زلق", "الارض مبلله", "ماء في اللوبي",
"دورة مياه عامة", "حمام عام", "حمامات عامة", "حمام الرجال",
"حمام النساء", "مصلى الرجال", "مصلى النساء", "مكان الصلاة",
"سجاد اللوبي", "كراسي الانتظار", "منطقة الانتظار", "اللوبي مزدحم",
"الممر مظلم", "انارة الممر", "رائحة اللوبي", "سلة النفايات باللوبي",
"public lobby", "public corridor", "elevator stuck", "slow elevator",
"crowded elevator", "wet floor", "slippery entrance",
"public men's restroom", "public women's restroom",
"prayer area", "waiting lounge", "lobby carpet", "dark hallway"
],
"Other Services": [
"استفسار عن الخدمات", "خدمة غير مدرجة", "خدمة غير متوفرة",
"طلب غير تابع لقسم", "مساعدة عامة", "اقتراح عام",
"general assistance", "general question", "unlisted service"
]
}

DEPARTMENT_TERMS = {department: [] for department in DEPARTMENTS}

for _dept, _terms in EXTRA_TERMS.items():
    # Extend existing legacy dictionary when available.
    if _dept in DEPARTMENT_TERMS:
        DEPARTMENT_TERMS[_dept].extend(_terms)
    else:
        DEPARTMENT_TERMS[_dept] = list(_terms)

# Context-specific issue words for each major room/bathroom object.
# This catches combinations not written as a complete memorized phrase.
OBJECT_CONTEXTS = {
    "Maintenance": {
        "objects": [
            "مكيف", "تكييف", "ثرموستات", "ريموت", "لمبه", "نور", "اناره",
            "فيش", "مقبس", "كهرباء", "تلفزيون", "شاشه", "ثلاجه", "غلايه",
            "سشوار", "باب", "قفل", "مقبض", "شباك", "نافذه", "ستاره",
            "حنفيه", "خلاط", "سيفون", "مرحاض", "حوض", "مغسله", "شطاف",
            "دش", "شاور", "بانيو", "بلاعه", "مصرف", "مواسير", "سخان",
            "شفاط", "مصعد", "درج", "كرسي", "طاوله", "سرير", "خزنه",
            "air conditioner", "ac", "light", "socket", "tv", "fridge",
            "door", "lock", "window", "faucet", "toilet", "sink", "shower",
            "drain", "pipe", "water heater", "elevator"
        ],
        "issues": [
            "خربان", "خربانه", "عطلان", "عطلانه", "مكسور", "مكسوره",
            "ما يشتغل", "ما تشتغل", "لا يعمل", "لا تعمل", "ما يفتح",
            "ما تفتح", "ما يقفل", "ما تقفل", "يعلق", "معلق", "يفصل",
            "ينقط", "يقطر", "يسرب", "تسريب", "تهريب", "مسدود",
            "انسداد", "ما يصرف", "ما ينزل", "ما يبرد", "حار",
            "بارد", "صوت", "يهتز", "ضعيف", "ما يستجيب", "محروق",
            "مقطوع", "broken", "not working", "does not work", "stuck",
            "leaking", "dripping", "blocked", "clogged", "not cooling",
            "no power", "no hot water", "no water", "making noise"
        ]
    },
    "Housekeeping": {
        "objects": [
            "غرفه", "حمام", "مرحاض", "سرير", "مرتبه", "مخده", "وساده",
            "شراشف", "شرشف", "ملايه", "بطانيه", "لحاف", "مناشف",
            "منشفه", "سجاد", "موكيت", "كنبه", "كرسي", "طاوله", "دولاب",
            "ستاره", "ارضيه", "مغسله", "حوض", "مرآه", "سله مهملات",
            "room", "bathroom", "toilet", "bed", "mattress", "pillow",
            "sheets", "towel", "carpet", "sofa", "floor", "sink", "mirror"
        ],
        "issues": [
            "وسخ", "وسخه", "متسخ", "متسخه", "غير نظيف", "مو نظيف",
            "ما تنظف", "ما تنظفت", "يحتاج تنظيف", "تحتاج تنظيف",
            "بقع", "شعر", "غبار", "عفن", "ريحه", "رائحه", "كريهه",
            "مستخدم", "مستخدمه", "مبلل", "مبلله", "ناقص", "ناقصه",
            "غير موجود", "مو موجود", "مفقود", "مليان زباله",
            "dirty", "unclean", "not cleaned", "needs cleaning",
            "stain", "hair", "dust", "mold", "smelly", "used", "wet",
            "missing", "not provided"
        ]
    }
}

# Additional high-confidence patterns. The order is intentional:
# safety > public-area context > named service channel > complaint intent.
def _v2_explicit_route(text):
    if contains(text, [
        "سرقه", "سرق", "انسرق", "انسرقت", "تحرش", "تهديد", "اعتداء",
        "مضاربه", "شجار", "دخل غرفتي بدون", "دخول بدون اذن",
        "theft", "stolen", "harassment", "threat", "assault",
        "someone entered my room", "unauthorized entry"
    ]):
        return "Security"

    # Public-area context beats room housekeeping/maintenance.
    if _public_area(text):
        return "Public Areas"

    # Room-service intent: a request/delivery to the guest room.
    if contains(text, [
        "room service", "in room dining", "خدمه الغرف", "خدمة الغرف",
        "طلب للغرفه", "طلبات الغرفه", "توصيل للغرفه", "للغرفه"
    ]) and contains(text, [
        "طلب", "ابغى", "ابي", "احتاج", "ماء", "موية", "ثلج", "اكل",
        "طعام", "فطور", "غداء", "عشاء", "قهوه", "شاي", "مناشف",
        "مناديل", "صابون", "شامبو", "deliver", "order", "water",
        "food", "ice", "towel"
    ]):
        return "Room Service"

    # Reservation actions.
    if contains(text, [
        "تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "إلغاء الحجز",
        "تمديد الحجز", "تأكيد الحجز", "رقم الحجز", "تاريخ الحجز",
        "حجز مكرر", "حجزي مو موجود", "booking", "reservation",
        "cancel booking", "modify reservation", "booking confirmation"
    ]):
        return "Reservations"

    # Telephone/central, distinct from general IT/network issues.
    if contains(text, [
        "تلفون الغرفه", "هاتف الغرفه", "السنترال", "الاوبريتر",
        "تحويله", "مكالمة ايقاظ", "wake up call", "switchboard",
        "room telephone", "room phone", "operator"
    ]):
        return "Telephone and Central"

    # Laundry should be distinguished from housekeeping towels/linen requests.
    if contains(text, [
        "غسيل الملابس", "غسيل الثياب", "كوي الملابس", "التنظيف الجاف",
        "ملابسي", "ثوبي", "ملابس", "ثياب", "laundry", "dry cleaning",
        "ironing", "clothes washing"
    ]) and contains(text, [
        "غسيل", "كوي", "مغسله", "ضاعت", "تاخرت", "تأخر", "انحرقت",
        "انكمشت", "بقع", "رجعت", "washing", "ironing", "lost",
        "late", "damaged", "stain", "shrunk"
    ]):
        return "Laundry"

    if contains(text, [
        "فاليه", "الفاليه", "الفاليت", "مواقف السيارات", "موقف السياره",
        "بوابه المواقف", "parking", "valet", "car park"
    ]):
        return "Parking"

    if contains(text, [
        "واي فاي", "الانترنت", "النت", "الشبكه", "الطابعه",
        "الكمبيوتر", "اللابتوب", "نظام الفندق", "التطبيق",
        "wifi", "wi fi", "internet", "network", "printer",
        "computer", "server", "software", "email"
    ]):
        return "Information Technology"

    # Reception transactions and check-in/out.
    if contains(text, [
        "موظف الاستقبال", "موظفه الاستقبال", "كاونتر الاستقبال",
        "تسجيل الدخول", "تسجيل الخروج", "تشيك ان", "تشيك اوت",
        "بطاقه الغرفه", "مفتاح الغرفه", "الفاتوره", "الايصال",
        "الكاشير", "خصموا", "سحبوا", "استرجاع التأمين",
        "front desk", "check in", "check out", "key card",
        "invoice", "receipt", "cashier", "charged me"
    ]):
        # If the complaint is about disrespect, rudeness or poor treatment,
        # route to Guest Relations rather than the operational desk.
        if contains(text, [
            "وقح", "وقحه", "قليل ادب", "سيء التعامل", "سوء تعامل",
            "ما احترمني", "غير محترم", "صرخ", "رفع صوته", "تجاهلني",
            "mean to me", "so mean", "rude", "disrespectful",
            "treated me badly", "shouted at me", "ignored me"
        ]):
            return "Guest Relations"
        return "Reception"

    # Staff behavior complaints go to Guest Relations even without a title.
    if contains(text, [
        "موظف", "موظفه", "موظفين", "موظفات", "staff", "employee",
        "reception guy", "receptionist", "waiter", "driver"
    ]) and contains(text, [
        "وقح", "وقحه", "قليل ادب", "سيء", "سيئ", "غير محترم",
        "ما احترمني", "صرخ", "رفع صوته", "تجاهلني", "ما ساعدني",
        "mean", "rude", "badly", "disrespectful", "shouted",
        "ignored", "unhelpful", "unprofessional"
    ]):
        return "Guest Relations"

    if contains(text, [
        "تعويض", "اعتذار", "مدير الفندق", "علاقات النزلاء",
        "سوء التعامل", "تجربتي في الفندق", "ابغى اشتكي",
        "شكوى على موظف", "customer service", "compensation",
        "guest relations", "speak to the manager", "make a complaint"
    ]):
        return "Guest Relations"

    if contains(text, [
        "مطعم", "بوفيه", "الفطور", "الافطار", "الغداء", "العشاء",
        "الاكل", "الطعام", "قهوه المطعم", "restaurant", "buffet",
        "breakfast", "lunch", "dinner", "food quality"
    ]) and not contains(text, ["للغرفه", "room service", "توصيل للغرفه"]):
        return "Food and Beverage"

    return None


def _department_name_route(text):
    # Exact name/alias only; avoids routing generic object words as departments.
    for department, phrases in EXACT_DEPARTMENT_ALIASES.items():
        for phrase in phrases:
            normalized = normalize_text(phrase)
            if text == normalized:
                return department
            # Also accept "قسم ..." aliases as exact full phrase.
            if normalized.startswith("قسم ") and text == normalized:
                return department
    return None


def get_department_scores(complaint):
    text = normalize_text(clean_complaint(complaint))
    scores = {d: 0 for d in DEPARTMENTS}
    if not text:
        return scores

    named = _department_name_route(text)
    if named in scores:
        scores[named] += 200

    # Ignore legacy dictionary entries for departments removed by management.
    # Their complaints are routed by classify_department's compatibility rules.
    for department, terms in DEPARTMENT_TERMS.items():
        if department not in scores:
            continue
        hits = _count_hits(text, terms)
        if hits:
            scores[department] += min(hits * 18, 180)

    # Original weighted terms remain active for currently approved departments.
    for department, groups in WEIGHTED_TERMS.items():
        if department not in scores:
            continue
        for weight, phrases in groups.items():
            hits = _count_hits(text, phrases)
            if hits:
                scores[department] += min(weight + (hits - 1) * 14, weight + 56)

    # Compositional object + issue matching, excluding removed departments.
    for department, data in OBJECT_CONTEXTS.items():
        if department not in scores:
            continue
        if contains(text, data["objects"]) and contains(text, data["issues"]):
            scores[department] += 125

    return scores


def classify_department(complaint, language="Arabic"):
    text = normalize_text(clean_complaint(complaint))
    if not text or text in {normalize_text(x) for x in VAGUE}:
        return NEEDS_REVIEW

    # Exact department name, including common Arabic transliterations.
    named = _department_name_route(text)
    if named:
        return named

    # Explicit intent and incident rules.
    explicit = _v2_explicit_route(text)
    if explicit:
        return explicit

    # Bathroom fixtures: fault vs cleanliness vs supplies.
    bathroom = _bathroom_route(text)
    if bathroom:
        return bathroom

    # Guest-room object + fault/cleanliness combinations.
    for department, data in OBJECT_CONTEXTS.items():
        if contains(text, data["objects"]) and contains(text, data["issues"]):
            return department

    # Strong room cleaning signals.
    if contains(text, [
        "الغرفه وسخه", "الغرفه متسخه", "الغرفه مو نظيفه",
        "الغرفه غير نظيفه", "الغرفه ما تنظفت", "ما نظفوا الغرفه",
        "ما جوا ينظفون", "ما رتبو الغرفه", "الغرفه مو مرتبه",
        "الغرفه فيها غبار", "ريحة الغرفه كريهه", "فيه شعر بالغرفه",
        "بقع على السرير", "الشراشف وسخه", "المخده وسخه",
        "المفرش متسخ", "السجاد وسخ", "الارضيه وسخه",
        "room is dirty", "room was not cleaned", "dirty sheets",
        "dirty bedding", "dusty room", "room needs cleaning"
    ]):
        return "Housekeeping"

    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 35:
        return NEEDS_REVIEW
    if second_score and best_score < second_score * 1.20:
        return NEEDS_REVIEW
    return best


def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}


# Expanded regression tests, including the previously failing English staff complaint.
if __name__ == "__main__":
    _v2_tests = [
        ("reception", "Reception"),
        ("الريسبشن", "Reception"),
        ("قسم الصيانة", "Maintenance"),
        ("هاوس كيبنق", "Housekeeping"),
        ("لاندري", "Laundry"),
        ("باركنق", "Parking"),
        ("سيكيورتي", "Security"),
        ("ريزرفيشن", "Reservations"),
        ("the reception guy was so mean to me !!", "Guest Relations"),
        ("the receptionist was rude", "Guest Relations"),
        ("موظف الاستقبال تأخر في تسجيل دخولي", "Reception"),
        ("موظف الاستقبال قليل ادب", "Guest Relations"),
        ("المرحاض وسخ", "Housekeeping"),
        ("المرحاض مسدود", "Maintenance"),
        ("المكيف حار مره", "Maintenance"),
        ("الواي فاي ضعيف", "Information Technology"),
        ("طلبت مناشف للغرفة", "Room Service"),
        ("مناشف الغرفة ناقصة", "Housekeeping"),
        ("ملابسي ضاعت من المغسلة", "Laundry"),
        ("شنطتي ما وصلت", "Bell Desk"),
        ("انسرق جوالي", "Security"),
        ("حمام اللوبي وسخ", "Public Areas"),
        ("البوفيه ما تجدد", "Food and Beverage"),
        ("حجزي مو موجود", "Reservations"),
        ("عندي مشكلة", NEEDS_REVIEW),
    ]
    _v2_correct = 0
    print("\\nAL SHOHADA HOTEL CLASSIFICATION V2 TEST")
    print("=" * 100)
    for _complaint, _expected in _v2_tests:
        _predicted = classify_department(_complaint)
        _passed = _predicted == _expected
        _v2_correct += int(_passed)
        print(f"{'PASS' if _passed else 'FAIL'} | {_complaint} | Expected: {_expected} | Got: {_predicted}")
    print("=" * 100)
    print(f"Accuracy: {_v2_correct}/{len(_v2_tests)} ({_v2_correct / len(_v2_tests) * 100:.1f}%)")


# =====================================================================
# FINAL ROUTING PATCH — broader real-world hotel complaints
# This overrides the earlier conservative threshold so clear complaints
# are routed instead of being left in Needs Review.
# =====================================================================

def classify_department(complaint, language="Arabic"):
    raw = clean_complaint(complaint)
    text = normalize_text(raw)

    if not text or text in {normalize_text(x) for x in VAGUE}:
        return NEEDS_REVIEW

    # 1) Safety incidents always take priority.
    if contains(text, [
        "سرقه", "انسرق", "انسرقت", "سرقوا", "ضرب", "اعتداء", "تحرش",
        "تهديد", "شجار", "مضاربه", "شخص غريب", "يحاول فتح", "دخل الغرفه",
        "دخول غرفه بدون اذن", "مفقود جواز", "ضاع جوازي",
        "theft", "stolen", "someone tried to enter", "stranger",
        "unauthorized entry", "harassment", "threat", "assault", "fight"
    ]):
        return "Security"

    # 2) Complaint about staff conduct / poor treatment.
    if contains(text, [
        "موظف", "موظفه", "موظفين", "موظفات", "استقبال", "ريسبشن",
        "staff", "employee", "receptionist", "waiter", "driver"
    ]) and contains(text, [
        "وقح", "قليل ادب", "اسلوب", "اسلوبه", "اسلوبها", "ما احترم",
        "ما ساعد", "تجاهل", "صرخ", "رفع صوته", "تعامل سيء",
        "سيء التعامل", "غير محترم", "ما يهتم", "ما يرد",
        "rude", "mean", "disrespectful", "ignored", "shouted",
        "unhelpful", "bad attitude", "treated me badly"
    ]):
        return "Guest Relations"

    # 3) Complaints about the quality/care of reception service go to Guest Relations.
    if contains(text, [
        "the receptionist did not handle my request with care",
        "receptionist did not handle my request",
        "did not handle my request with care",
        "موظف الاستقبال ما اهتم بطلب",
        "موظف الاستقبال ما تعامل مع طلبي",
        "الاستقبال ما اهتم بطلب",
        "ما تعاملوا مع طلبي باهتمام"
    ]):
        return "Guest Relations"

    # 4) Reservations — booking changes, availability and confirmation.
    if contains(text, [
        "حجز", "حجزي", "الحجز", "تأكيد الحجز", "رقم الحجز",
        "تعديل الحجز", "الغاء الحجز", "الغاء حجزي", "تمديد الاقامه",
        "تغيير تاريخ", "غرفتين متصلتين", "غرفه متصله", "حجز غرفه",
        "booking", "reservation", "confirmation", "cancel my booking",
        "modify my booking", "connecting rooms", "room availability"
    ]):
        return "Reservations"

    # 4) Reception — check-in/out, billing, keys, deposit and front-desk process.
    if contains(text, [
        "تسجيل الدخول", "تسجيل الخروج", "تشيك ان", "تشيك اوت",
        "فاتوره", "الفاتوره", "ايصال", "استرجاع التامين", "التامين",
        "خصم", "خصموا", "سحبوا", "مبلغ", "الدفع", "الكاشير",
        "بطاقه الغرفه", "مفتاح الغرفه", "انتظار عند الاستقبال",
        "front desk", "check in", "check-in", "check out", "checkout",
        "invoice", "receipt", "deposit", "refund", "charged", "payment",
        "room key", "key card"
    ]):
        return "Reception"

    # 5) Telephone and Central — room telephone / operator / wake-up calls.
    if contains(text, [
        "هاتف الغرفه", "تلفون الغرفه", "سماعه الهاتف", "سماعه التلفون",
        "السنترال", "البداله", "تحويله", "مشغل الهاتف", "مكالمة ايقاظ",
        "مكالمة للاستقبال", "الاتصال من الغرفه", "room phone",
        "room telephone", "telephone handset", "operator", "switchboard",
        "wake up call", "wake-up call"
    ]):
        return "Telephone and Central"

    # 6) IT — Wi-Fi, network, guest portal, computers and digital systems.
    if contains(text, [
        "واي فاي", "الواي فاي", "انترنت", "الانترنت", "النت", "الشبكه",
        "شبكه", "كلمه المرور للواي", "باسورد الواي", "الكمبيوتر",
        "اللابتوب", "الطابعه", "النظام الالكتروني", "تطبيق الفندق",
        "wifi", "wi fi", "internet", "network", "computer", "laptop",
        "printer", "hotel system", "software", "email", "password reset"
    ]):
        return "Information Technology"

    # 7) Parking and valet.
    if contains(text, [
        "موقف", "مواقف", "سيارتي", "السياره", "الفاليه", "فاليت",
        "مفتاح السياره", "بوابه المواقف", "parking", "valet", "car park",
        "my car", "vehicle"
    ]) and contains(text, [
        "مواقف", "موقف", "سياره", "السياره", "الفاليه", "فاليت",
        "parking", "valet", "car", "vehicle"
    ]):
        return "Parking"

    # 8) Bell Desk — luggage collection, delivery and storage.
    if contains(text, [
        "شنطه", "شنط", "شنطتي", "شنطي", "حقائب", "حقيبه",
        "عفش", "امتعه", "توصيل الشنط", "حمل الشنط", "استلام الشنط",
        "luggage", "baggage", "suitcase", "bags", "bell desk",
        "collect my bags", "deliver my luggage"
    ]):
        return "Bell Desk"

    # 9) Laundry — guest clothing washing, pressing, return and damage.
    if contains(text, [
        "المغسله", "غسيل الملابس", "غسيل الثياب", "كوي الملابس",
        "ملابسي", "ثوبي", "ملابس", "ثياب", "laundry", "dry cleaning",
        "ironing", "my clothes", "garment"
    ]):
        return "Laundry"

    # 10) Room service — a request/order intended to be delivered to the room.
    if contains(text, [
        "خدمه الغرف", "خدمة الغرف", "طلب للغرفه", "للغرفه",
        "توصيل للغرفه", "اطلب للغرفه", "طلبات الغرفه", "room service",
        "in room dining", "deliver to my room"
    ]) or (
        contains(text, ["ابغى", "احتاج", "ارسلوا", "جيبوا", "اطلب", "طلبت",
                        "please send", "please bring", "i requested", "i ordered"])
        and contains(text, ["الغرفه", "غرفتي", "room"])
        and contains(text, ["ماء", "موية", "ثلج", "قهوه", "شاي", "اكل",
                            "فطور", "عشاء", "مناشف", "مناديل", "صابون",
                            "شامبو", "مخده", "بطانيه", "water", "ice",
                            "coffee", "tea", "food", "towel", "tissue"])
    ):
        return "Room Service"

    # 11) Food and Beverage — restaurant / buffet / food quality.
    if contains(text, [
        "مطعم", "بوفيه", "الفطور", "الافطار", "الغداء", "العشاء",
        "الاكل", "الطعام", "وجبه", "قهوه المطعم", "المشروبات",
        "restaurant", "buffet", "breakfast", "lunch", "dinner",
        "food", "meal", "drink", "beverage"
    ]):
        return "Food and Beverage"

    # 12) Public areas — shared spaces, corridors, lifts, public toilets, prayer areas.
    if contains(text, [
        "اللوبي", "البهو", "الممر", "الممرات", "المصعد", "الاسانسير",
        "الدرج", "السلالم", "المدخل", "المخرج", "حمام اللوبي",
        "الحمام العام", "دوره المياه العامه", "مصلى", "المواقف العامه",
        "hallway", "corridor", "lobby", "elevator", "lift", "stairs",
        "entrance", "public restroom", "public bathroom", "prayer room"
    ]):
        return "Public Areas"

    # 13) Plumbing / hot-water faults take precedence over bathroom cleaning.
    if contains(text, [
        "الماء في الحمام بارد", "المويه في الحمام بارده",
        "موية الحمام بارده", "الماء بارد في الحمام",
        "مافي ماء حار", "مافي موية حاره", "الماء لا يسخن",
        "no hot water", "water in the bathroom is cold",
        "bathroom water is cold"
    ]):
        return "Maintenance"

    # 14) Housekeeping — room cleanliness, linen, room supplies and odor.
    if contains(text, [
        "الغرفه", "غرفتي", "الحمام", "حمام الغرفه", "المرحاض",
        "التواليت", "الشراشف", "الشرشف", "الملايه", "المناشف",
        "المنشفه", "المخده", "البطانيه", "اللحاف", "السجاد",
        "الموكيت", "ريحة الغرفه", "رائحه الغرفه", "رائحه كريهه",
        "ريحة كريهه", "نظافه", "تنظيف", "وسخ", "متسخ", "غبار",
        "بقع", "شعر", "مناديل", "ورق حمام", "صابون", "شامبو",
        "room", "my room", "bathroom", "toilet", "sheets", "towels",
        "pillow", "blanket", "carpet", "dirty", "cleaning", "dust",
        "stain", "hair", "bad smell", "smell in the room", "tissue",
        "toilet paper", "soap", "shampoo"
    ]):
        # If a bathroom/room fixture is broken, it is Maintenance, not cleaning.
        if contains(text, [
            "ما يشتغل", "ما تشتغل", "خربان", "خربانه", "عطلان",
            "مكسور", "مكسوره", "مسدود", "تسريب", "يسرب", "يقطر",
            "ما يقفل", "ما يفتح", "ما يبرد", "حار مره", "بارد مره",
            "الماء بارد", "المويه بارده", "مافي ماء حار", "no hot water",
            "not working", "broken", "leaking", "blocked", "clogged",
            "not cooling", "door handle", "handle is not working"
        ]):
            return "Maintenance"
        return "Housekeeping"

    # 15) Maintenance — equipment, fixtures, HVAC, plumbing, electricity and doors.
    if contains(text, [
        "مكيف", "تكييف", "هواء", "تبريد", "تدفئه", "ماء حار", "موية حاره",
        "سخان", "حنفيه", "حوض", "مغسله", "سيفون", "بلاعه", "صرف",
        "دش", "شاور", "شطاف", "باب", "مقبض", "يد الباب", "قفل",
        "لمبه", "اناره", "نور", "كهرباء", "فيش", "ثلاجه", "تلفزيون",
        "شاشه", "ستاره", "شباك", "نافذه", "مصعد", "سرير", "طاول",
        "air conditioner", "ac", "heater", "hot water", "faucet",
        "sink", "flush", "drain", "shower", "door", "handle", "lock",
        "light", "electricity", "socket", "fridge", "television", "tv",
        "window", "curtain", "bed", "table"
    ]):
        return "Maintenance"

    # 16) Clear general service / guest experience requests.
    if contains(text, [
        "اقتراح", "استفسار", "مساعده عامه", "خدمه غير موجوده",
        "خدمات الفندق", "تجربه", "غير راضي", "تعويض", "مدير الفندق",
        "suggestion", "inquiry", "general assistance", "guest experience",
        "compensation", "manager"
    ]):
        return "Guest Relations"

    # 16) Weighted dictionary fallback, with a lower bar than the old
    # conservative cutoff. Do not send ordinary identifiable issues to review.
    scores = get_department_scores(raw)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score >= 18 and (best_score >= second_score * 1.10 or best_score >= 55):
        return best

    # A non-empty, non-vague complaint that does not match a department
    # is routed to Other Services so it is not stranded in Needs Review.
    return "Other Services"


# =====================================================================
# MANAGEMENT DEPARTMENT UPDATE — 2026-12-15
# Active departments: 11. Housekeeping/Public Areas are removed and their
# complaints are handled by Room Service (الإشراف الداخلي).
# Security/Other Services are not active choices in the approved department
# list; incidents and general guest-experience matters go to Guest Relations.
# =====================================================================
_previous_classify_department = classify_department

def classify_department(complaint, language="Arabic"):
    department = _previous_classify_department(complaint, language)
    if department in ("Housekeeping", "Public Areas"):
        return "Room Service"
    if department in ("Security", "Other Services", NEEDS_REVIEW, None, ""):
        # Keep vague complaints reviewable; route identifiable unmatched
        # complaints to Guest Relations rather than a deleted department.
        text = normalize_text(clean_complaint(complaint))
        if not text or text in {normalize_text(x) for x in VAGUE}:
            return NEEDS_REVIEW
        return "Guest Relations" if department in ("Security", "Other Services") else "Guest Relations"
    return department
