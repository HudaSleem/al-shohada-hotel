import re
import unicodedata
from collections import defaultdict

# =========================================================
# HOTEL AI COMPLAINT CLASSIFIER
# Al Shohada Hotel
# =========================================================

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


# =========================================================
# 1. TEXT NORMALIZATION
# =========================================================

DIACRITICS = re.compile(
    r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]"
)


def normalize_text(value):

    if value is None:
        return ""

    text = unicodedata.normalize("NFKC", str(value)).lower().strip()

    text = DIACRITICS.sub("", text)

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
        "ی": "ي",
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Remove Arabic and English elongation
    text = text.replace("ـ", "")

    # Normalize repeated characters
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)

    text = re.sub(r"\s+", " ", text).strip()

    # Common Saudi spelling variations
    replacements = {
        "ابغا": "ابغى",
        "ابي": "ابغى",
        "عايز": "ابغى",
        "اريد": "ابغى",
        "مويا": "موية",
        "مويه": "موية",
        "موية": "ماء",
        "وايفاي": "واي فاي",
        "وي فاي": "واي فاي",
        "اسانسير": "مصعد",
        "الاسانسير": "مصعد",
        "تواليت": "مرحاض",
        "المرحاض": "مرحاض",
        "الحمامات": "حمام",
        "حمامات": "حمام",
        "دورات المياه": "دورة المياه",
        "الملايات": "شراشف",
        "ملاءات": "شراشف",
        "فوط": "مناشف",
        "فوطه": "منشفه",
        "مناشفه": "منشفه",
        "مخدات": "مخده",
        "بطانيات": "بطانيه",
        "لمبات": "لمبه",
        "افياش": "فيش",
        "مكيفات": "مكيف",
        "حجوزات": "حجز",
    }

    for old, new in replacements.items():
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    return text


def clean_complaint(text):

    if not text:
        return ""

    text = str(text)

    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    text = re.sub(
        r"(?:room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+",
        " ",
        text,
        flags=re.I
    )

    return text.strip()


# =========================================================
# 2. OBJECT VOCABULARY
# What exists in every hotel department?
# =========================================================

OBJECTS = {

    "Food and Beverage": [
        "مطعم", "مطاعم", "بوفيه", "بوفيهات",
        "فطور", "افطار", "غداء", "عشاء",
        "وجبه", "وجبات", "اكل", "طعام",
        "اطباق", "صحن", "صحون", "طبق",
        "ملعقه", "شوكة", "سكين",
        "كوب", "كاس", "فنجان",
        "قهوه", "شاي", "عصير", "مشروب",
        "مشروبات", "مياه", "حلويات",
        "سلطه", "مقبلات", "خبز",
        "لحم", "دجاج", "سمك", "ارز",
        "شيف", "طباخ", "ويتر", "جرسون",
        "نادل", "قائمه الطعام",
        "restaurant", "buffet", "breakfast",
        "lunch", "dinner", "food", "meal",
        "waiter", "chef", "menu", "dish",
        "coffee", "juice", "drink"
    ],

    "Housekeeping": [
        "غرفه", "غرفتي", "غرف النوم",
        "حمام", "مرحاض", "كرسي الحمام",
        "مغسله", "حوض", "بانيو",
        "دش", "شاور", "شطاف",
        "سرير", "مرتبه", "مخده",
        "وساده", "بطانيه", "لحاف",
        "شراشف", "شرشف", "ملايه",
        "مناشف", "منشفه", "فوطه",
        "مناديل", "ورق حمام",
        "صابون", "شامبو", "بلسم",
        "لوشن", "مشط", "شبشب",
        "روب", "سله مهملات",
        "ستائر", "سجاد", "ارضيه",
        "مكتب", "طاوله", "خزانه",
        "مرايه", "غبار", "شعر",
        "housekeeping", "room cleaning",
        "bed", "pillow", "blanket",
        "bedsheet", "towel", "tissue",
        "toilet paper", "soap", "shampoo",
        "bathroom", "toilet", "bathtub"
    ],

    "Maintenance": [
        "مكيف", "تكييف", "ثرموستات",
        "فتحه تهويه", "لمبه", "اناره",
        "نور", "كهرباء", "كهربا",
        "فيش", "مقبس", "سلك",
        "قاطع كهرباء", "لوحه كهرباء",
        "سخان", "حنفيه", "خلاط",
        "سيفون", "طرد المياه",
        "بلاعه", "صرف", "ماسوره",
        "مواسير", "تسريب", "حنفيه",
        "باب", "قفل", "كالون",
        "مقبض", "مفصلات", "شباك",
        "نافذه", "قزاز", "زجاج",
        "ريموت", "تلفزيون", "ثلاجه",
        "ميني بار", "جهاز", "ارضيه",
        "جدار", "سقف", "دهان",
        "مصعد", "درايش",
        "air conditioner", "aircon",
        "plumbing", "electrical",
        "heater", "faucet", "tap",
        "flush", "drain", "pipe",
        "door lock", "window", "remote",
        "television", "refrigerator",
        "elevator", "ceiling", "wall"
    ],

    "Reception": [
        "استقبال", "كاونتر", "موظف استقبال",
        "موظفه استقبال", "موظف", "موظفه",
        "بطاقه الغرفه", "مفتاح الغرفه",
        "فاتوره", "ايصال", "حساب",
        "دفع", "سداد", "كاشير",
        "تسجيل دخول", "تسجيل خروج",
        "تشيك ان", "تشيك اوت",
        "وديعه", "تامين", "مبلغ",
        "خصم", "استرجاع مبلغ",
        "front desk", "reception",
        "receptionist", "check in",
        "check out", "key card",
        "invoice", "receipt", "payment"
    ],

    "Room Service": [
        "خدمه الغرف", "طلب الغرفه",
        "طلبات الغرفه", "توصيل للغرفه",
        "صينيه الغرفه", "وجبه للغرفه",
        "اكل للغرفه", "طعام للغرفه",
        "ماء للغرفه", "ثلج للغرفه",
        "قهوه للغرفه", "شاي للغرفه",
        "ملاعق للغرفه", "صحون للغرفه",
        "room service", "in room dining",
        "room order", "delivery to room",
        "food to my room", "water to my room"
    ],

    "Telephone and Central": [
        "سنترال", "اوبريتر", "اوبريتور",
        "تلفون", "تليفون", "هاتف",
        "هاتف الغرفه", "تلفون الغرفه",
        "تحويله", "خط الهاتف",
        "مكالمة", "اتصال", "مكالمة ايقاظ",
        "اتصال داخلي", "اتصال خارجي",
        "telephone", "operator",
        "switchboard", "extension",
        "wake up call", "room phone"
    ],

    "Bell Desk": [
        "شنطه", "شنط", "شنطتي",
        "حقيبه", "حقائب", "امتعه",
        "عفش", "عفشي", "عامل شنط",
        "حمال شنط", "عربه شنط",
        "حمل الحقائب", "توصيل الشنط",
        "تخزين الشنط", "نقل العفش",
        "luggage", "baggage", "suitcase",
        "porter", "bell desk", "luggage trolley"
    ],

    "Security": [
        "سرقه", "انسرق", "انسرقت",
        "مسروق", "مسروقه", "تحرش",
        "متحرش", "تهديد", "اعتداء",
        "اعتدى", "ضرب", "مضاربه",
        "شجار", "شخص غريب", "شخص مشبوه",
        "دخول بدون اذن", "خصوصيه",
        "حارس امن", "امن وسلامه",
        "حريق", "دخان", "انذار حريق",
        "كاميرات مراقبه", "كاميرا",
        "theft", "stolen", "harassment",
        "threat", "assault", "security",
        "unauthorized entry", "fire alarm",
        "cctv", "suspicious person"
    ],

    "Laundry": [
        "مغسله", "غسيل", "غسيل ملابس",
        "غسيل ثياب", "ملابس", "ثوب",
        "ثيابي", "ملابسي", "كوي",
        "مكوى", "تنظيف جاف",
        "بقع الملابس", "ملابس ضاعت",
        "ملابسي ضاعت", "ملابس انكمشت",
        "حرق الملابس", "حرق الثوب",
        "laundry", "dry cleaning",
        "ironing", "clothes washing",
        "pressing", "garment"
    ],

    "Information Technology": [
        "واي فاي", "وايفاي", "انترنت",
        "نت", "شبكه", "شبكات",
        "باسورد", "كلمه مرور",
        "كمبيوتر", "لابتوب", "طابعه",
        "سيرفر", "نظام الفندق",
        "التطبيق", "ايميل",
        "بريد الكتروني", "دعم فني",
        "تقنيه المعلومات", "برنامج",
        "software", "hardware",
        "wifi", "wi fi", "internet",
        "network", "password", "printer",
        "computer", "laptop", "server",
        "application", "technical support"
    ],

    "Parking": [
        "موقف", "مواقف", "سياره",
        "سيارتي", "مواقف سيارات",
        "فاليه", "فاليت", "صف السيارات",
        "مفتاح السياره", "استلام السياره",
        "تسليم السياره", "خدش السياره",
        "بوابه المواقف", "تذكره المواقف",
        "parking", "valet", "car park",
        "vehicle", "parking space",
        "parking ticket"
    ],

    "Guest Relations": [
        "علاقات النزلاء", "شكوى", "شكاوى",
        "اشتكي", "اشتكيت", "تعويض",
        "اعتذار", "مدير الفندق",
        "اكلم المدير", "المسؤول",
        "سوء التعامل", "تعامل سيء",
        "اسلوب الموظف", "قليل ادب",
        "تجربه سيئه", "مو راضي",
        "غير راضي", "غير راضيه",
        "الخدمه سيئه", "عدم رضا",
        "customer service", "compensation",
        "guest relations", "manager",
        "complaint", "dissatisfied"
    ],

    "Reservations": [
        "حجز", "حجزي", "احجز",
        "حجز غرفه", "تعديل الحجز",
        "تغيير الحجز", "الغاء الحجز",
        "تمديد الحجز", "تأكيد الحجز",
        "رقم الحجز", "مرجع الحجز",
        "موعد الحجز", "تاريخ الحجز",
        "حجز مكرر", "حجز مزدوج",
        "booking", "reservation",
        "booking confirmation",
        "cancel booking", "modify reservation",
        "booking date", "extend reservation"
    ],

    "Public Areas": [
        "لوبي", "بهو", "ردهة",
        "ممر", "ممرات", "مصعد",
        "درج", "سلم", "مدخل الفندق",
        "حمام عام", "دوره المياه العامه",
        "مصلى", "صاله الانتظار",
        "جلسات عامه", "سجاد اللوبي",
        "منطقه الانتظار", "دورات المياه",
        "hotel lobby", "public restroom",
        "hallway", "corridor", "elevator",
        "lobby", "public area", "entrance"
    ],

    "Other Services": [
        "خدمه غير موجوده",
        "قسم غير موجود",
        "طلب عام",
        "استفسار عام",
        "مساعده عامه",
        "خدمات اخرى",
        "other service",
        "general inquiry",
        "service not listed",
        "miscellaneous request"
    ]
}


# =========================================================
# 3. PROBLEM VOCABULARY
# What can go wrong?
# =========================================================

ISSUES = {

    "cleaning": [
        "وسخ", "متسخ", "مو نظيف", "غير نظيف",
        "متسخه", "مو نظيفه", "dirty", "unclean",
        "needs cleaning", "يحتاج تنظيف",
        "تحتاج تنظيف", "تنظيف", "نظافه",
        "غبار", "شعر", "بقع", "اوساخ",
        "زباله", "قمامه", "ريحة كريهه",
        "رائحه كريهه", "متعفن"
    ],

    "broken": [
        "خربان", "خربانه", "مكسور",
        "مكسوره", "عطلان", "عطلانه",
        "ما يشتغل", "ما تشتغل",
        "لا يعمل", "لا تعمل",
        "تالف", "تالفه", "معطل",
        "معطله", "broken", "not working",
        "does not work", "malfunction"
    ],

    "leak": [
        "يسرب", "تسريب", "تهريب",
        "يقطر", "ينقط", "ينزل ماء",
        "موية تنزل", "تسرب ماء",
        "تسرب موية", "مويه تتسرب",
        "leaking", "water leak", "dripping"
    ],

    "blocked": [
        "مسدود", "انسداد", "مقفول",
        "ما ينزل", "ما تصرف",
        "الصرف واقف", "الماء واقف",
        "المويه واقفه", "ما يسحب",
        "مكتوم", "clogged", "blocked",
        "drain blockage"
    ],

    "missing": [
        "ناقص", "مفقود", "مو موجود",
        "غير موجود", "مافي", "ما فيه",
        "ما عندي", "اختفى", "ضايع",
        "missing", "not available",
        "not provided"
    ],

    "delay": [
        "تاخر", "متاخر", "تأخر",
        "ما وصل", "ما جاني", "ما جت",
        "ما رجع", "ما رجعت", "انتظر",
        "انتظرت", "بطيء", "متاخرين",
        "delayed", "late", "never arrived",
        "not delivered"
    ],

    "noise": [
        "ازعاج", "صوت عالي", "صوت مزعج",
        "ضوضاء", "صراخ", "ازعاج مستمر",
        "noisy", "noise", "loud sound"
    ],

    "smell": [
        "ريحه", "رائحه", "ريحة",
        "رائحة", "نتنه", "كريهه",
        "ريحة مجاري", "رائحة مجاري",
        "ريحة صرف", "رائحة صرف",
        "bad smell", "odor", "smell"
    ],

    "quality": [
        "سيء", "سيئ", "رديء", "جوده سيئه",
        "مو كويس", "ما عجبني",
        "ما ناسبني", "سيئ جدا",
        "poor quality", "bad quality"
    ],

    "wrong": [
        "غلط", "خطا", "خطأ",
        "غير صحيح", "مو نفس الطلب",
        "طلب مختلف", "غير اللي طلبته",
        "wrong", "incorrect", "mistake"
    ],

    "hot": [
        "حار", "حراره عاليه",
        "ما يبرد", "هواء حار",
        "hot", "too hot"
    ],

    "cold": [
        "بارد", "بارده", "بارد مره",
        "مو دافي", "ما يسخن",
        "cold", "too cold"
    ],

    "refund": [
        "استرجاع", "استرداد", "ارجاع المبلغ",
        "رجعوا المبلغ", "refund", "reimbursement"
    ],

    "request": [
        "ابغى", "احتاج", "ابي",
        "اريد", "ممكن", "لو سمحت",
        "جيبوا", "ارسلوا", "وفروا",
        "طلب", "provide", "please bring",
        "i need", "i want", "request"
    ]
}


# =========================================================
# 4. HIGH-CONFIDENCE PHRASES
# =========================================================

VERY_STRONG_PHRASES = {

    "Food and Beverage": [
        "الاكل بارد", "الطعام بارد", "الوجبه بارده",
        "الاكل فاسد", "الاكل ني", "الاكل مالح",
        "الاكل مو مستوي", "الطعام مو مستوي",
        "البوفيه فاضي", "الطعام له ريحه",
        "تسمم غذائي", "حساسيه الطعام",
        "food poisoning", "food is cold",
        "food is undercooked", "buffet is empty",
        "food allergy"
    ],

    "Housekeeping": [
        "الغرفه مو نظيفه", "الغرفه وسخه",
        "الغرفه ما تنظفت", "ما نظفوا الغرفه",
        "الحمام وسخ", "الحمام مو نظيف",
        "المرحاض متسخ", "المرحاض وسخ",
        "كرسي الحمام متسخ",
        "المرحاض يحتاج تنظيف",
        "دورة المياه تحتاج تنظيف",
        "مافي مناشف", "مافي مناديل",
        "ورق الحمام مخلص",
        "احتاج تغيير الشراشف",
        "الغرفه مو مرتبه",
        "no towels", "dirty bathroom",
        "room was not cleaned",
        "bathroom needs cleaning"
    ],

    "Maintenance": [
        "المرحاض مسدود", "التواليت مسدود",
        "كرسي الحمام مسدود",
        "المرحاض يسرب", "المرحاض خربان",
        "السيفون خربان", "السيفون ما يسحب",
        "السيفون ما يشتغل", "طرد المياه لا يعمل",
        "البلاعه مسدوده", "الصرف مسدود",
        "المغسله مسدوده", "الحنفيه تسرب",
        "المكيف ما يبرد", "المكيف يطلع هواء حار",
        "الكهرباء مقطوعه", "اللمبه ما تشتغل",
        "الباب ما يقفل", "القفل خربان",
        "مافي ماء ساخن", "مافي ماء حار",
        "فيه تسريب ماء", "الماء يتسرب",
        "the toilet is blocked",
        "the toilet is leaking",
        "the flush is broken",
        "air conditioner is not cooling",
        "no hot water", "water is leaking",
        "the drain is clogged"
    ],

    "Reception": [
        "موظف الاستقبال ما يرد",
        "موظفه الاستقبال ما ترد",
        "الغرفه مو جاهزه عند الوصول",
        "خصموا المبلغ مرتين",
        "سحبوا المبلغ مرتين",
        "الفاتوره فيها خطا",
        "بطاقه الغرفه ما تشتغل",
        "مفتاح الغرفه ما يفتح",
        "انتظرت عند الاستقبال كثير",
        "charged me twice",
        "incorrect invoice",
        "key card does not work"
    ],

    "Room Service": [
        "طلبت اكل للغرفه وما وصل",
        "طلبت ماء للغرفه وما وصل",
        "الطلب ما وصل للغرفه",
        "خدمه الغرف تاخرت",
        "ابغى ماء للغرفه",
        "ابغى ثلج للغرفه",
        "جيبوا الطلب للغرفه",
        "room service order never arrived",
        "please bring water to my room"
    ],

    "Telephone and Central": [
        "تلفون الغرفه ما يشتغل",
        "هاتف الغرفه ما يشتغل",
        "التلفون ما يشتغل",
        "السنترال ما يرد",
        "الاوبريتر ما يرد",
        "مكالمة الايقاظ ما جت",
        "room telephone is not working",
        "operator does not answer"
    ],

    "Bell Desk": [
        "شنطي ما وصلت",
        "شنطتي ما وصلت",
        "ما وصلوا شنطي",
        "احتاج احد يشيل الشنط",
        "ابغى عامل شنط",
        "جيبوا شنطي للغرفه",
        "luggage has not arrived",
        "bring my bags to my room"
    ],

    "Security": [
        "انسرقت شنطتي",
        "سرقوا اغراضي",
        "اغراضي انسرقت",
        "احد سرق جوالي",
        "دخلوا غرفتي بدون اذني",
        "احد تحرش فيني",
        "احد هددني",
        "تعرضت للاعتداء",
        "اشعر اني غير امن",
        "someone stole my belongings",
        "someone entered my room without permission",
        "i was harassed",
        "i feel unsafe"
    ],

    "Laundry": [
        "ملابسي ضاعت من المغسله",
        "ملابسي ما رجعت من المغسله",
        "رجعوا ملابسي متسخه",
        "حرقوا ملابسي بالكوي",
        "الثوب انحرق بالكوي",
        "ملابسي انكمشت",
        "غسيل الملابس تاخر",
        "my clothes were lost by laundry",
        "laundry has not returned my clothes"
    ],

    "Information Technology": [
        "الواي فاي ما يشتغل",
        "النت يفصل كل شوي",
        "ما اقدر اتصل بالشبكه",
        "الطابعه ما تطبع",
        "نظام الفندق معلق",
        "الانترنت مقطوع",
        "wifi keeps disconnecting",
        "cannot connect to hotel wifi",
        "printer is not printing"
    ],

    "Parking": [
        "ما لقيت موقف لسيارتي",
        "المواقف ممتلئه",
        "الفاليه تاخر في احضار السياره",
        "ما جابوا سيارتي",
        "سيارتي ما وصلت",
        "بوابه المواقف ما تفتح",
        "no parking available",
        "valet has not brought my car"
    ],

    "Guest Relations": [
        "ابغى اكلم مدير الفندق",
        "الخدمه سيئه جدا",
        "تعامل الموظف غير محترم",
        "ابغى اقدم شكوى",
        "ابغى تعويض",
        "تجربتي في الفندق سيئه",
        "i want to speak to the hotel manager",
        "i want to make a complaint"
    ],

    "Reservations": [
        "ابغى اغير تاريخ الحجز",
        "ابغى اعدل حجزي",
        "ابغى الغي حجزي",
        "ما وصلني تاكيد الحجز",
        "حجزت تاريخ غلط",
        "حجزي مو موجود",
        "change my reservation dates",
        "cancel my reservation",
        "booking confirmation did not arrive"
    ],

    "Public Areas": [
        "اللوبي مو نظيف",
        "اللوبي وسخ",
        "الممرات وسخه",
        "المصعد وسخ",
        "حمام اللوبي وسخ",
        "دورات المياه العامه وسخه",
        "مدخل الفندق وسخ",
        "مصلى الفندق مو نظيف",
        "the hotel lobby is dirty",
        "public restroom is dirty",
        "the hallway is dirty"
    ],

    "Other Services": [
        "الخدمه غير موجوده بالقائمه",
        "ما لقيت القسم المناسب",
        "استفسار عام عن الفندق",
        "service is not listed"
    ]
}


# =========================================================
# 5. STRONG DEPARTMENT VOCABULARY
# =========================================================

HIGH_WEIGHT = {

    "Food and Beverage": [
        "مطعم", "بوفيه", "فطور", "غداء", "عشاء",
        "الاكل", "الطعام", "الوجبه",
        "قهوه", "عصير", "مشروبات",
        "صحن", "طبق", "نادل", "شيف",
        "food", "restaurant", "buffet", "waiter"
    ],

    "Housekeeping": [
        "تنظيف الغرفه", "تنظيف الحمام",
        "مناشف", "مناديل", "ورق حمام",
        "شراشف", "مخده", "بطانيه",
        "صابون", "شامبو", "مستلزمات الحمام",
        "الغرفه وسخه", "الحمام وسخ",
        "housekeeping", "room cleaning",
        "towels", "bedsheets", "toilet paper"
    ],

    "Maintenance": [
        "مكيف", "تكييف", "كهرباء",
        "تسريب ماء", "تسريب موية",
        "سيفون", "حنفيه", "بلاعه",
        "سخان", "قفل الباب", "تلفزيون خربان",
        "air conditioner", "plumbing",
        "water leak", "electrical", "broken door"
    ],

    "Reception": [
        "الاستقبال", "كاونتر الاستقبال",
        "تسجيل الدخول", "تسجيل الخروج",
        "بطاقه الغرفه", "مفتاح الغرفه",
        "الفاتوره", "الكاشير", "الدفع",
        "front desk", "check in", "check out",
        "key card", "invoice", "cashier"
    ],

    "Room Service": [
        "خدمه الغرف", "طلب للغرفه",
        "توصيل الطلب للغرفه", "طلبات الغرفه",
        "طلبت اكل للغرفه", "in room dining",
        "room service", "deliver to my room"
    ],

    "Telephone and Central": [
        "السنترال", "الاوبريتر",
        "تلفون الغرفه", "هاتف الغرفه",
        "تحويله", "مكالمة ايقاظ",
        "telephone operator", "switchboard",
        "room telephone", "extension"
    ],

    "Bell Desk": [
        "حمل الحقائب", "عامل الشنط",
        "عربه الشنط", "توصيل الشنط",
        "تخزين الشنط", "شنطي ما وصلت",
        "luggage delivery", "porter", "bell desk"
    ],

    "Security": [
        "سرقه", "انسرقت", "انسرق",
        "تحرش", "تهديد", "اعتداء",
        "مضاربه", "شخص مشبوه",
        "دخول بدون اذن", "حارس الامن",
        "stolen", "theft", "harassment",
        "threatened", "assault", "security"
    ],

    "Laundry": [
        "المغسله", "غسيل الملابس",
        "غسيل الثياب", "كوي الملابس",
        "التنظيف الجاف", "ملابسي ضاعت",
        "laundry", "dry cleaning", "ironing"
    ],

    "Information Technology": [
        "الواي فاي", "الانترنت", "النت",
        "الشبكه", "الطابعه", "الدعم الفني",
        "النظام معلق", "wifi", "internet",
        "network", "printer", "technical support"
    ],

    "Parking": [
        "المواقف", "مواقف السيارات",
        "موقف السياره", "الفاليه",
        "صف السيارات", "استلام السياره",
        "parking", "valet", "car park"
    ],

    "Guest Relations": [
        "علاقات النزلاء", "سوء التعامل",
        "تعامل الموظف", "اكلم المدير",
        "تعويض", "اعتذار", "تجربه سيئه",
        "customer service", "compensation",
        "poor service", "guest relations"
    ],

    "Reservations": [
        "الحجز", "حجزي", "تعديل الحجز",
        "تغيير الحجز", "الغاء الحجز",
        "تأكيد الحجز", "رقم الحجز",
        "reservation", "booking", "cancel booking"
    ],

    "Public Areas": [
        "اللوبي", "البهو", "الممرات",
        "الممر", "المصعد", "حمام اللوبي",
        "دورات المياه العامه", "مدخل الفندق",
        "مصلى الفندق", "public restroom",
        "hotel lobby", "hallway", "elevator"
    ],

    "Other Services": [
        "استفسار عام", "طلب عام",
        "خدمه غير موجوده", "other service",
        "general inquiry"
    ]
}


# =========================================================
# 6. SPECIAL ROUTING RULES
# These rules resolve overlapping departments.
# =========================================================

def has_any(text, phrases):

    return any(
        phrase_in_text(text, phrase)
        for phrase in phrases
    )


def phrase_in_text(text, phrase):

    phrase = normalize_text(phrase)

    if not phrase:
        return False

    return re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        text
    ) is not None


def route_special_cases(text):

    # ----------------------------------
    # SECURITY vs BELL DESK
    # ----------------------------------

    theft_words = [
        "انسرقت", "انسرق", "سرقوا",
        "سرقه", "مسروق", "مسروقه",
        "stolen", "theft", "someone stole"
    ]

    luggage_words = [
        "شنطه", "شنط", "شنطتي",
        "حقيبه", "حقائب", "امتعه",
        "عفش", "luggage", "baggage", "suitcase"
    ]

    if has_any(text, theft_words) and has_any(text, luggage_words):
        return "Security"

    if has_any(text, [
        "تحرش", "تهديد", "اعتداء",
        "سرقه", "انسرقت", "انسرق",
        "مضاربه", "شجار", "دخول بدون اذن",
        "harassment", "theft", "threat",
        "assault", "stolen", "unauthorized entry"
    ]):
        return "Security"

    # ----------------------------------
    # PUBLIC AREAS vs HOUSEKEEPING
    # ----------------------------------

    public_places = [
        "اللوبي", "البهو", "الممر",
        "الممرات", "المصعد", "مدخل الفندق",
        "حمام عام", "حمام اللوبي",
        "دوره المياه العامه", "مصلى الفندق",
        "صاله الانتظار", "hotel lobby",
        "public restroom", "hallway",
        "corridor", "elevator", "public area"
    ]

    if has_any(text, public_places):
        return "Public Areas"

    # ----------------------------------
    # ROOM SERVICE vs RESTAURANT
    # ----------------------------------

    room_delivery = [
        "خدمه الغرف", "طلب للغرفه",
        "طلب الغرفه", "طلبات الغرفه",
        "توصيل للغرفه", "للغرفه",
        "in room dining", "room service",
        "to my room", "deliver to my room"
    ]

    if has_any(text, room_delivery):
        return "Room Service"

    # ----------------------------------
    # RESERVATIONS vs RECEPTION
    # ----------------------------------

    reservation_intents = [
        "تعديل الحجز", "تغيير الحجز",
        "الغاء الحجز", "تمديد الحجز",
        "تأكيد الحجز", "رقم الحجز",
        "تاريخ الحجز", "حجز مكرر",
        "booking", "reservation",
        "cancel booking", "modify reservation"
    ]

    if has_any(text, reservation_intents):
        return "Reservations"

    # ----------------------------------
    # TELEPHONE vs IT
    # ----------------------------------

    phone_objects = [
        "تلفون الغرفه", "هاتف الغرفه",
        "السنترال", "الاوبريتر",
        "تحويله", "مكالمة ايقاظ",
        "telephone operator", "switchboard",
        "room telephone", "wake up call"
    ]

    if has_any(text, phone_objects):
        return "Telephone and Central"

    # ----------------------------------
    # PARKING vs BELL DESK
    # ----------------------------------

    parking_words = [
        "الفاليه", "الفاليت", "مواقف السيارات",
        "موقف السياره", "سيارتي", "بوابه المواقف",
        "parking", "valet", "car park"
    ]

    if has_any(text, parking_words):
        return "Parking"

    # ----------------------------------
    # LAUNDRY vs HOUSEKEEPING
    # ----------------------------------

    laundry_context = [
        "المغسله", "غسيل الملابس",
        "غسيل الثياب", "كوي الملابس",
        "التنظيف الجاف", "ملابسي",
        "ثوبي", "غسيلي", "laundry",
        "dry cleaning", "ironing"
    ]

    if has_any(text, laundry_context):
        return "Laundry"

    # ----------------------------------
    # BELL DESK
    # ----------------------------------

    luggage_service = [
        "عامل شنط", "حمال شنط",
        "عربه شنط", "حمل الحقائب",
        "توصيل الشنط", "تخزين الشنط",
        "شنطي ما وصلت", "ما وصلت شنطي",
        "luggage delivery", "porter",
        "bring my bags"
    ]

    if has_any(text, luggage_service):
        return "Bell Desk"

    return None


# =========================================================
# 7. BATHROOM INTELLIGENCE
# A bathroom object does not always mean the same department.
# =========================================================

BATHROOM_OBJECTS = [
    "مرحاض", "كرسي الحمام", "قاعدة الحمام",
    "سيفون", "طرد المياه", "دورة المياه",
    "الحمام", "مغسله", "حوض", "حنفيه",
    "بانيو", "دش", "شاور", "شطاف",
    "بلاعه", "صرف", "toilet", "bathroom",
    "flush", "sink", "shower", "bathtub",
    "faucet", "drain"
]


def classify_bathroom(text):

    if not has_any(text, BATHROOM_OBJECTS):
        return None

    # Public bathroom
    if has_any(text, [
        "حمام عام", "حمام اللوبي",
        "دوره المياه العامه", "دورات المياه العامه",
        "public restroom", "public bathroom"
    ]):
        return "Public Areas"

    # Cleaning and hygiene
    cleaning_signals = [
        "وسخ", "متسخ", "متسخه",
        "مو نظيف", "غير نظيف",
        "يحتاج تنظيف", "تحتاج تنظيف",
        "نظافه", "شعر", "بقع",
        "صابون", "شامبو", "مناديل",
        "ورق حمام", "مناشف",
        "dirty", "unclean", "cleaning",
        "toilet paper", "towels"
    ]

    # Maintenance and mechanical problems
    maintenance_signals = [
        "مسدود", "انسداد", "خربان",
        "خربانه", "عطلان", "عطلانه",
        "يسرب", "تسريب", "يقطر",
        "ما يشتغل", "ما يسحب",
        "ما ينزل", "ما يصرف",
        "الماء واقف", "ضغط الماء",
        "ماء حار", "موية حاره",
        "ماء ساخن", "ريحه مجاري",
        "رائحه مجاري", "صرف",
        "broken", "blocked", "clogged",
        "leaking", "not working",
        "no hot water", "drain"
    ]

    # Maintenance takes priority when a mechanical fault is explicit.
    if has_any(text, maintenance_signals):
        return "Maintenance"

    if has_any(text, cleaning_signals):
        return "Housekeeping"

    return None


# =========================================================
# 8. DEPARTMENT SCORING
# =========================================================

WEIGHTS = {
    "very_strong": 20,
    "high": 8,
    "object": 5,
    "issue": 2,
    "medium": 1
}


def get_department_scores(complaint):

    text = normalize_text(clean_complaint(complaint))

    scores = {
        department: 0
        for department in DEPARTMENTS
    }

    if not text:
        return scores

    for department in DEPARTMENTS:

        matched = set()

        # Specific complete complaint phrases
        for phrase in VERY_STRONG_PHRASES.get(department, []):

            if phrase_in_text(text, phrase):
                matched.add(("very_strong", phrase))

        # Department-specific anchors
        for phrase in HIGH_WEIGHT.get(department, []):

            if phrase_in_text(text, phrase):
                matched.add(("high", phrase))

        # Objects and equipment
        for phrase in OBJECTS.get(department, []):

            if phrase_in_text(text, phrase):
                matched.add(("object", phrase))

        for category, phrase in matched:

            scores[department] += WEIGHTS[category]

    # Add context clues without allowing them to decide alone.
    for category, phrases in ISSUES.items():

        if has_any(text, phrases):

            for department in DEPARTMENTS:

                if scores[department] > 0:
                    scores[department] += WEIGHTS["issue"]

    return scores


# =========================================================
# 9. VAGUE COMPLAINTS
# =========================================================

VAGUE = {
    "سيء",
    "سيئ",
    "مو عاجبني",
    "ما عجبني",
    "ما اعجبني",
    "ما ناسبني",
    "bad",
    "not good",
    "i did not like it",
    "خدمه سيئه",
    "مشكله",
    "عندي مشكله",
    "فيه مشكله",
    "احتاج مساعده",
    "ابغى مساعده",
    "شكوى"
}


# =========================================================
# 10. MAIN CLASSIFICATION FUNCTION
# =========================================================

def classify_department(complaint, language="Arabic"):

    text = normalize_text(clean_complaint(complaint))

    if not text:
        return NEEDS_REVIEW

    if text in {
        normalize_text(item)
        for item in VAGUE
    }:
        return NEEDS_REVIEW

    # ----------------------------------
    # First: Specific bathroom routing
    # ----------------------------------

    bathroom_department = classify_bathroom(text)

    if bathroom_department:
        return bathroom_department

    # ----------------------------------
    # Second: Special routing rules
    # ----------------------------------

    special_department = route_special_cases(text)

    if special_department:
        return special_department

    # ----------------------------------
    # Third: Score all departments
    # ----------------------------------

    scores = get_department_scores(complaint)

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 8:
        return NEEDS_REVIEW

    # Avoid random classification when departments compete.
    if second_score > 0:

        if best_score < second_score * 1.45:
            return NEEDS_REVIEW

    return best


# =========================================================
# 11. ANALYZE COMPLAINT
# Keeps compatibility with existing application.
# =========================================================

def analyze_complaint(complaint, language="Arabic"):

    department = classify_department(
        complaint,
        language
    )

    return {
        "department": department
    }


# =========================================================
# 12. BACKWARD COMPATIBILITY
# =========================================================

def start_worker(db_path=None):

    return None


# =========================================================
# 13. TEST CASES
# Run this file directly to test classification.
# =========================================================

if __name__ == "__main__":

    test_cases = [

        # Housekeeping
        ("المرحاض متسخ وفيه بقع", "Housekeeping"),
        ("الحمام يحتاج تنظيف", "Housekeeping"),
        ("الغرفة مليانة غبار", "Housekeeping"),
        ("مافي مناشف في الغرفة", "Housekeeping"),
        ("ورق الحمام مخلص", "Housekeeping"),
        ("المخدة عليها بقع", "Housekeeping"),
        ("الشراشف مو نظيفة", "Housekeeping"),

        # Maintenance
        ("المرحاض مسدود", "Maintenance"),
        ("التواليت يسرب موية", "Maintenance"),
        ("السيفون ما يسحب", "Maintenance"),
        ("الحنفية تقطر", "Maintenance"),
        ("المكيف ما يبرد", "Maintenance"),
        ("مافي ماء ساخن", "Maintenance"),
        ("الكهرباء تفصل", "Maintenance"),
        ("الباب ما يقفل", "Maintenance"),
        ("المغسلة مسدودة", "Maintenance"),

        # Public Areas
        ("اللوبي وسخ", "Public Areas"),
        ("المصعد متسخ", "Public Areas"),
        ("حمام اللوبي يحتاج تنظيف", "Public Areas"),
        ("الممرات فيها قمامة", "Public Areas"),

        # Food and Beverage
        ("الاكل بارد", "Food and Beverage"),
        ("البوفيه فاضي", "Food and Beverage"),
        ("القهوة سيئة", "Food and Beverage"),
        ("الطعام غير مستوي", "Food and Beverage"),

        # Room Service
        ("ابغى ماء للغرفة", "Room Service"),
        ("طلبت عشاء للغرفة وما وصل", "Room Service"),
        ("جيبوا ثلج للغرفة", "Room Service"),

        # Security
        ("انسرقت شنطتي", "Security"),
        ("احد دخل غرفتي بدون اذني", "Security"),
        ("تعرضت للتحرش", "Security"),

        # Bell Desk
        ("شنطي ما وصلت للغرفة", "Bell Desk"),
        ("احتاج عامل شنط", "Bell Desk"),

        # Laundry
        ("ملابسي ضاعت من المغسلة", "Laundry"),
        ("الثوب انحرق بالكوي", "Laundry"),

        # Reservations
        ("ابغى اغير تاريخ الحجز", "Reservations"),
        ("ما وصلني تأكيد الحجز", "Reservations"),

        # Reception
        ("خصموا المبلغ مرتين", "Reception"),
        ("بطاقة الغرفة ما تشتغل", "Reception"),

        # Telephone
        ("تلفون الغرفة ما يشتغل", "Telephone and Central"),
        ("السنترال ما يرد", "Telephone and Central"),

        # IT
        ("الواي فاي يفصل", "Information Technology"),
        ("الطابعة ما تطبع", "Information Technology"),

        # Parking
        ("ما لقيت موقف لسيارتي", "Parking"),
        ("الفاليه تأخر في احضار السيارة", "Parking"),

        # Guest Relations
        ("ابغى اكلم مدير الفندق", "Guest Relations"),
        ("ابغى تعويض عن سوء الخدمة", "Guest Relations"),

        # Needs Review
        ("عندي مشكلة", "Needs Review"),
        ("ما عجبني", "Needs Review"),
    ]

    correct = 0

    print("\nHOTEL CLASSIFICATION TEST")
    print("=" * 75)

    for complaint, expected in test_cases:

        predicted = classify_department(complaint)

        passed = predicted == expected

        if passed:
            correct += 1

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"{complaint} | "
            f"Expected: {expected} | "
            f"Got: {predicted}"
        )

    print("=" * 75)

    print(
        f"Accuracy: {correct}/{len(test_cases)} "
        f"({correct / len(test_cases) * 100:.1f}%)"
    )
