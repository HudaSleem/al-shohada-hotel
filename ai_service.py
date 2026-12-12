import re
import unicodedata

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
    text = DIACRITICS.sub("", text)
    for old, new in {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ک": "ك", "ی": "ي",
    }.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    text = re.sub(r"\s+", " ", text).strip()
    # Common colloquial spelling normalization.
    text = re.sub(r"\bابغا\b", "ابغى", text)
    text = re.sub(r"\bمناشف\b", "مناشف", text)
    text = re.sub(r"الحمامات", "الحمام", text)
    text = re.sub(r"حمامات", "حمام", text)
    return text


def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    text = re.sub(r"(?:room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+", " ", text, flags=re.I)
    return text.strip()


# Explicit, intent-based phrases. More specific rules are evaluated first.
RULES = {
    "Security": [
        "انسرقت شنطتي", "شنطتي انسرقت", "سرقوا شنطتي", "انسرقت اغراضي", "اغراضي انسرقت",
        "سرقوا اغراضي", "فلوسي انسرقت", "جوالي انسرق", "تعرضت للتحرش", "احد تحرش فيني",
        "احد هددني", "فيه تهديد", "صار شجار", "فيه مضاربه", "احد اعتدى علي", "اشعر اني مو بأمان",
        "شخص مشبوه", "دخلوا غرفتي بدون اذني", "حريق في الفندق", "fire alarm", "my bag was stolen",
        "my luggage was stolen", "my phone was stolen", "someone entered my room", "i was harassed",
        "someone threatened me", "i feel unsafe", "security issue"
    ],
    "Reservations": [
        "ابغى اغير حجزي", "ابي اغير حجزي", "ابغى اعدل حجزي", "ابي اعدل حجزي", "تعديل الحجز",
        "تغيير الحجز", "الغاء الحجز", "ابي الغي حجزي", "ابغى الغي الحجز", "تمديد الحجز",
        "ابغى احجز غرفة", "ابي احجز غرفة", "تأكيد الحجز", "ما وصل تأكيد الحجز", "الحجز مو مؤكد",
        "حجزت تاريخ غلط", "حجز مكرر", "modify my reservation", "change booking dates", "cancel my booking",
        "booking confirmation", "reservation not confirmed", "extend my stay", "book a room"
    ],
    "Room Service": [
        "خدمة الغرف", "طلب للغرفة", "طلبت اكل للغرفة", "طلبت طعام للغرفة", "طلبت عشاء للغرفة",
        "طلبت فطور للغرفة", "طلبت غداء للغرفة", "طلبت موية للغرفة", "طلبت قهوة للغرفة",
        "الطلب ما وصل للغرفة", "ما جابوا طلبي للغرفة", "توصيل الطلب للغرفة", "طلبات الغرفة",
        "room service", "in room dining", "order to my room", "food to my room", "deliver to my room",
        "my room order never arrived"
    ],
    "Bell Desk": [
        "ما وصلت شنطي", "ما وصلت الشنط", "شنطي ما وصلت", "شنطتي ما وصلت", "الشنط ما وصلت",
        "الحقائب ما وصلت", "ابغى احد يشيل الشنط", "احتاج عامل شنط", "عربة شنط", "توصيل الشنط",
        "حمل الحقائب", "تخزين الشنط", "luggage delivery", "carry my bags", "porter", "my bags did not arrive"
    ],
    "Laundry": [
        "ملابسي ضاعت بالمغسلة", "ملابسي ضاعت من المغسلة", "ملابسي ما رجعت من المغسلة", "ضيعوا ملابسي", "الغسيل ما رجع",
        "غسيل الملابس", "غسيل ملابسي", "كوي الملابس", "تنظيف جاف", "ملابسي انكمشت", "حرقوا الثوب",
        "بقع بعد الغسيل", "laundry service", "dry cleaning", "laundry has not returned my clothes",
        "clothes were lost by laundry", "ironing was poor"
    ],
    "Parking": [
        "ما لقيت موقف", "ما حصلت موقف", "مافي مواقف", "المواقف فل", "المواقف مليانه", "وين اوقف سيارتي",
        "الفاليه تأخر", "ما جابوا سيارتي", "وين سيارتي", "خدمة الفاليه", "مواقف السيارات",
        "no available parking", "parking is full", "valet parking", "my car has not been brought"
    ],
    "Information Technology": [
        "الواي فاي ما يشتغل", "الواي فاي يفصل", "الواي فاي بطيء", "النت ما يشتغل", "النت يفصل",
        "النت ضعيف", "ما اقدر اشبك على الشبكة", "الانترنت مقطوع", "الطابعة ما تطبع", "النظام معلق",
        "التطبيق ما يشتغل", "مشكلة في الشبكة", "wifi keeps disconnecting", "cannot connect to wifi",
        "internet is down", "printer is not printing", "hotel system is down"
    ],
    "Telephone and Central": [
        "تلفون الغرفة خربان", "هاتف الغرفة خربان", "تلفون الغرفة ما يشتغل", "ما اقدر اتصل من التلفون",
        "السنترال ما يرد", "الاوبريتر ما يرد", "الهاتف لا يعمل", "المكالمة تنقطع", "الخط مشغول",
        "مكالمة ايقاظ", "room telephone", "telephone operator", "operator does not answer", "call keeps dropping"
    ],
    "Public Areas": [
        "اللوبي وسخ", "اللوبي مو نظيف", "البهو وسخ", "الممر وسخ", "الممرات مو نظيفه", "المصعد وسخ",
        "الاسانسير مو نظيف", "الدرج وسخ", "مدخل الفندق وسخ", "الحمام العام وسخ", "دورات المياه العامة",
        "مصلى الفندق", "مكان الصلاة وسخ", "lobby is not clean", "public restroom is dirty", "hallway is dirty",
        "elevator is dirty", "hotel entrance is dirty"
    ],
    "Maintenance": [
        "المكيف حار", "المكيف يطلع حار", "هواء المكيف حار", "المكيف ما يشتغل", "المكيف خربان", "المكيف ما يبرد", "المكيف يطلع هواء حار", "المكيف يقطر",
        "الكهرباء تفصل", "مافي كهرباء بالغرفة", "اللمبة محروقة", "النور يطفي", "تسريب موية", "الموية تسرب",
        "الحنفية تنقط", "مافي موية حارة", "السخان ما يشتغل", "البلاعة مسدودة", "السيفون ما يشتغل",
        "الباب ما يقفل", "قفل الغرفة عطلان", "التلفزيون خربان", "الريموت خربان", "الثلاجة خربانة",
        "air conditioner is not cooling", "no hot water", "water is leaking", "drain is clogged",
        "power keeps tripping", "tv is broken", "remote is not working"
    ],
    "Reception": [
        "موظف الاستقبال", "موظفة الاستقبال", "الاستقبال ما يرد", "مافي احد بالاستقبال", "انتظرت عند الاستقبال",
        "الطابور طويل", "تسجيل الدخول", "تسجيل الخروج", "مفتاح الغرفة", "بطاقة الغرفة", "الفاتورة فيها خطأ",
        "حسبوا علي مبلغ زيادة", "خصموا مرتين", "ابغى فاتورة", "ما عطوني ايصال", "front desk", "check in",
        "check out", "key card does not work", "charged me twice", "incorrect invoice"
    ],
    "Food and Beverage": [
        "الاكل بارد", "الطعام بارد", "الوجبة باردة", "الاكل فاسد", "الاكل ني", "الاكل مالح", "الاكل مو مستوي",
        "ريحة الاكل", "طعم الاكل", "الصحن وسخ", "الكاس وسخ", "الطاولة وسخة", "البوفيه فاضي", "مافي اكل بالبوفيه",
        "الفطور سيء", "الغداء سيء", "العشاء سيء", "القهوة سيئة", "طلب المطعم غلط", "food tastes bad",
        "food is cold", "food is undercooked", "dirty dishes", "buffet is empty", "wrong restaurant order"
    ],
    "Housekeeping": [
        "احتاج احد يجي ينظف الحمام", "احتاج احد ينظف الحمام", "ابغى احد ينظف الحمام", "ابي احد ينظف الحمام",
        "ممكن احد ينظف الحمام", "احتاج تنظيف الحمام", "الحمام يحتاج تنظيف", "تنظيف الحمامات",
        "المناديل مافي في الغرفة", "المناديل مافي بالغرفة", "مافي مناديل في الغرفة", "مافي مناديل بالغرفة",
        "المناديل مو موجودة في الغرفة", "احتاج مناشف جديد", "احتاج مناشف جديدة", "احتاج مناشف جديدة للغرفة",
        "ابغى مناشف للغرفة", "ابي مناشف للغرفة", "مناشف جديدة للغرفة", "الغرفة ما فيها مناشف", "مافي فوط",
        "احتاج فوط", "مافي ورق حمام", "ورق الحمام مخلص", "مافي صابون", "مافي شامبو", "الغرفة ما تنظفت",
        "ما نظفوا الغرفة", "ما جوا ينظفون", "الغرفة مو نظيفة", "الغرفة وسخة", "الحمام وسخ", "الحمام مو نظيف",
        "الشراشف وسخة", "تغيير الشراشف", "احتاج تغيير الشراشف", "المناشف مو نظيفة", "الفوطة وسخة",
        "ريحة كريهة بالغرفة", "سلة الزبالة مليانة", "حشرات بالغرفة", "شعر في الحمام", "bedroom cleaning",
        "please clean the bathroom", "send someone to clean the bathroom", "fresh towels in my room",
        "no tissues in my room", "no towels in the room", "room was not cleaned", "change the bedsheets",
        "dirty bathroom", "bathroom needs cleaning", "no toilet paper", "no shampoo", "no soap"
    ],
    "Guest Relations": [
        "الخدمة سيئة", "الخدمه سيئه", "ما عجبني التعامل", "التعامل مو كويس", "تعاملهم سيء", "الموظفين تعاملهم سيء",
        "الموظف اسلوبه سيء", "ما احترموني", "ما اهتموا فيني", "ما احد ساعدني", "تجربتي في الفندق سيئة",
        "مو راضي عن الفندق", "انا غير راضي", "ابغى ارفع شكوى", "ابي ارفع شكوى", "ابغى اشتكي", "ابغى المدير",
        "ابغى اكلم المدير", "ابغى تعويض", "احتاج اعتذار", "ما عجبني مستوى الخدمة", "الاطلالة مو عاجبتني",
        "الفيو مو حلو", "customer service was poor", "staff were rude", "i want to speak to the manager",
        "i want compensation", "not satisfied with my stay", "the view is disappointing"
    ],
    "Other Services": [
        "خدمة غير موجودة بالقائمة", "ما لقيت القسم المناسب", "طلب مختلف", "استفسار عام", "احتاج مساعدة عامة",
        "other hotel service", "service not listed", "general hotel inquiry"
    ],
}

# Avoid treating vague phrases as a department.
VAGUE = {"ما عجبني", "مو عاجبني", "سيء", "سيئ", "ما ناسبني", "ما اعجبني", "bad", "not good", "i did not like it"}


def _contains(text, phrase):
    p = normalize_text(phrase)
    if not p:
        return False
    # Substring matching intentionally catches common suffix changes such as
    # الحمام/الحمامات and جديد/جديدة after normalization.
    return p in text


# Weighted indicators: highly distinctive terms carry more weight than generic words.
# A phrase can match as a complete word sequence; longer phrases are not
# automatically stronger just because they contain more words.
HIGH_WEIGHT = {
    "Food and Beverage": [
        "المطعم", "البوفيه", "الفطور", "الغداء", "العشاء", "الاكل بارد", "الطعام بارد",
        "الاكل فاسد", "تسمم غذائي", "حساسية الطعام", "food poisoning", "food allergy",
        "restaurant", "buffet", "waiter", "food is cold", "food is undercooked"
    ],
    "Housekeeping": [
        "احتاج احد يجي ينظف الحمام", "احتاج احد ينظف الحمام", "ابغى احد ينظف الحمام", "تنظيف الحمامات", "الحمام يحتاج تنظيف", "احتاج تنظيف الحمام", "تغيير الشراشف", "احتاج تغيير الشراشف", "التدبير المنزلي", "تنظيف الغرفة", "تنظيف الحمام", "الحمام وسخ", "الحمام مو نظيف",
        "المناشف", "مناشف", "الشراشف", "الملايات", "المناديل", "ورق الحمام", "الصابون",
        "الشامبو", "مستلزمات الحمام", "الغرفة ما تنظفت", "no towels", "no tissues",
        "housekeeping", "room cleaning", "bathroom cleaning", "bedsheets", "toilet paper"
    ],
    "Maintenance": [
        "المكيف", "التكييف", "الكهرباء", "تسريب ماء", "تسريب موية", "السيفون", "الحنفية",
        "البلاعة", "السخان", "قفل الباب", "التلفزيون خربان", "air conditioner", "aircon",
        "plumbing", "water leak", "power outage", "electrical", "broken door", "heater"
    ],
    "Reception": [
        "الاستقبال", "موظف الاستقبال", "كاونتر الاستقبال", "تسجيل الدخول", "تسجيل الخروج",
        "بطاقة الغرفة", "مفتاح الغرفة", "الفاتورة", "الكاشير", "front desk", "receptionist",
        "check in", "check out", "key card", "invoice", "cashier"
    ],
    "Room Service": [
        "خدمة الغرف", "طلب للغرفة", "توصيل الطلب للغرفة", "طلبات الغرفة", "طلبت اكل للغرفة",
        "طلبت طعام للغرفة", "in room dining", "room service", "deliver to my room",
        "food to my room", "room order"
    ],
    "Telephone and Central": [
        "السنترال", "الاوبريتر", "الأوبريتر", "تلفون الغرفة", "هاتف الغرفة", "تحويلة",
        "مكالمة ايقاظ", "telephone operator", "switchboard", "room telephone", "extension"
    ],
    "Bell Desk": [
        "حمل الحقائب", "عامل الشنط", "عربة الشنط", "توصيل الشنط", "تخزين الشنط",
        "شنطي ما وصلت", "ما وصلت شنطي", "luggage", "baggage", "bell desk", "porter"
    ],
    "Security": [
        "سرقة", "انسرقت", "انسرق", "تحرش", "تهديد", "اعتداء", "مضاربة", "شخص مشبوه",
        "دخول بدون اذن", "حارس الأمن", "security guard", "stolen", "theft", "harassment",
        "threatened", "assault", "unauthorized entry", "fire alarm"
    ],
    "Laundry": [
        "المغسلة", "غسيل الملابس", "غسيل الثياب", "كوي الملابس", "التنظيف الجاف",
        "ملابسي ضاعت", "ملابسي ما رجعت", "laundry", "dry cleaning", "ironing", "clothes washing"
    ],
    "Information Technology": [
        "الواي فاي", "واي فاي", "الوايفاي", "الانترنت", "الإنترنت", "النت", "الشبكة",
        "الطابعة", "الدعم الفني", "النظام معلق", "wifi", "wi fi", "internet", "network",
        "printer", "technical support", "software", "server"
    ],
    "Parking": [
        "ما لقيت موقف", "ما حصلت موقف", "مافي مواقف", "المواقف فل", "وين اوقف سيارتي", "المواقف", "مواقف السيارات", "موقف السيارة", "الفاليه", "صف السيارات", "استلام السيارة",
        "valet", "parking", "car park", "parking space"
    ],
    "Guest Relations": [
        "علاقات النزلاء", "الخدمة سيئة", "سوء التعامل", "تعامل الموظف", "ابغى اكلم المدير",
        "ابي اكلم المدير", "تعويض", "اعتذار", "تجربة سيئة", "customer service", "speak to the manager",
        "compensation", "poor service", "rude staff", "guest relations"
    ],
    "Reservations": [
        "الحجز", "حجزي", "تعديل الحجز", "تغيير الحجز", "الغاء الحجز", "تأكيد الحجز",
        "رقم الحجز", "reservation", "booking", "modify booking", "cancel booking", "booking confirmation"
    ],
    "Public Areas": [
        "اللوبي", "البهو", "الممرات", "الممر", "المصعد", "الاسانسير", "الحمام العام",
        "دورات المياه العامة", "مدخل الفندق", "مصلى الفندق", "public restroom", "hotel lobby",
        "hallway", "elevator", "public areas"
    ],
    "Other Services": [
        "خدمة غير موجودة بالقائمة", "خدمة غير محددة", "استفسار عام", "طلب عام",
        "service not listed", "general inquiry"
    ],
}

# Medium indicators help when the complaint contains context but no unique anchor.
MEDIUM_WEIGHT = {
    "Food and Beverage": ["وجبة", "مشروب", "قهوة", "عصير", "صحن", "كوب", "طعام", "food", "meal", "drink"],
    "Housekeeping": ["نظافة", "تنظيف", "وسخ", "متسخ", "مناشف", "فوط", "مناديل", "مخدة", "بطانية", "towel", "tissue", "cleaning"],
    "Maintenance": ["خربان", "عطلان", "ما يشتغل", "ما يبرد", "يقطر", "مكسور", "broken", "not working", "repair", "leaking"],
    "Reception": ["موظف", "انتظار", "فاتورة", "دفع", "مبلغ", "مفتاح", "payment", "bill", "waiting"],
    "Room Service": ["توصيل", "طلب الغرفة", "صينية", "ملاعق للغرفة", "delivery", "tray"],
    "Telephone and Central": ["هاتف", "تلفون", "اتصال", "مكالمة", "يرد", "phone", "call", "dial"],
    "Bell Desk": ["شنطة", "شنط", "حقائب", "عفش", "أمتعة", "bags", "suitcase", "luggage"],
    "Security": ["خطر", "أمان", "مفقود", "مضايقة", "دخان", "unsafe", "missing", "safety"],
    "Laundry": ["ملابس", "ثوب", "غسيل", "كوي", "clothes", "washing", "pressing"],
    "Information Technology": ["شبكة", "انترنت", "نت", "كمبيوتر", "لابتوب", "تطبيق", "wifi", "internet", "computer", "app"],
    "Parking": ["سيارة", "موقف", "مواقف", "مفتاح السيارة", "car", "vehicle", "parking"],
    "Guest Relations": ["شكوى", "تعامل", "مو راضي", "غير راضي", "تجربة", "complaint", "experience", "satisfied"],
    "Reservations": ["حجز", "غرفة للحجز", "موعد", "تاريخ", "booking", "reservation", "date"],
    "Public Areas": ["لوبي", "ممر", "مصعد", "مدخل", "حمام عام", "lobby", "corridor", "elevator"],
    "Other Services": ["مساعدة", "استفسار", "خدمة", "help", "inquiry", "service"],
}


def _phrase_in_text(text, phrase):
    phrase = normalize_text(phrase)
    if not phrase:
        return False
    # Word-boundary matching avoids accidental matches inside unrelated words.
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None


def get_department_scores(complaint):
    text = normalize_text(clean_complaint(complaint))
    scores = {department: 0 for department in DEPARTMENTS}
    if not text:
        return scores

    for department in DEPARTMENTS:
        for phrase in HIGH_WEIGHT.get(department, []):
            if _phrase_in_text(text, phrase):
                scores[department] += 10
        for phrase in MEDIUM_WEIGHT.get(department, []):
            if _phrase_in_text(text, phrase):
                scores[department] += 3
        # Existing RULES remain as low-weight supporting evidence.
        for phrase in RULES.get(department, []):
            if _phrase_in_text(text, phrase):
                scores[department] += 1
    return scores


def classify_department(complaint, language="Arabic"):
    text = normalize_text(clean_complaint(complaint))
    if not text or text in {normalize_text(x) for x in VAGUE}:
        return NEEDS_REVIEW

    # Explicit exceptions where the destination changes the responsible team.
    if any(_phrase_in_text(text, p) for p in ["انسرقت شنطتي", "شنطتي انسرقت", "سرقوا شنطتي", "my luggage was stolen"]):
        return "Security"
    if any(_phrase_in_text(text, p) for p in ["ما وصلت شنطي", "ما وصلت الشنط", "شنطي ما وصلت", "شنطتي ما وصلت", "الشنط ما وصلت", "luggage delivery"]):
        return "Bell Desk"
    if any(_phrase_in_text(text, p) for p in ["طلب للغرفة", "خدمة الغرف", "طلبت اكل للغرفة", "room service", "in room dining"]):
        return "Room Service"
    if any(_phrase_in_text(text, p) for p in ["اللوبي", "الممر", "المصعد", "الحمام العام", "public restroom", "hotel lobby"]):
        if any(_phrase_in_text(text, p) for p in ["وسخ", "مو نظيف", "غير نظيف", "dirty", "unclean", "نظاف"]):
            return "Public Areas"

    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best, best_score = ranked[0]
    second_score = ranked[1][1]

    # Require at least one strong indicator or multiple supporting indicators.
    if best_score < 6:
        return NEEDS_REVIEW
    # If the leading department is not clearly ahead, do not guess.
    if second_score and best_score < second_score * 1.35:
        return NEEDS_REVIEW
    return best


def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}


def start_worker(db_path=None):
    # Backward compatibility; this classifier does not require a worker/API.
    return None
