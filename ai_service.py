import re
import unicodedata

# Keep stored IDs unchanged so existing Supabase records continue to work.
DEPARTMENTS = [
    "Food and Beverage", "Housekeeping", "Maintenance", "Reception",
    "Room Service", "Telephone and Central", "Bell Desk", "Security",
    "Laundry", "Information Technology", "Parking", "Guest Relations",
    "Reservations", "Public Areas", "Other Services"
]
NEEDS_REVIEW = "Needs Review"

# Display labels for the interface. The manager_app can use this mapping.
DEPARTMENT_DISPLAY_NAMES = {
    "Food and Beverage": "Food and Beverage",
    "Housekeeping": "Housekeeping",
    "Maintenance": "Maintenance",
    "Reception": "Reception",
    "Room Service": "الإشراف الداخلي",
    "Telephone and Central": "Operator",
    "Bell Desk": "Bell Desk",
    "Security": "Security",
    "Laundry": "Laundry",
    "Information Technology": "Information Technology",
    "Parking": "Parking",
    "Guest Relations": "Guest Relations",
    "Reservations": "Reservations",
    "Public Areas": "Public Areas",
    "Other Services": "Other Services",
}
DEPARTMENT_ALIASES = {
    "Operator": "Telephone and Central",
    "Telephone": "Telephone and Central",
    "Central": "Telephone and Central",
}

DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]")

def normalize_text(text):
    if text is None:
        return ""
    text = unicodedata.normalize("NFKC", str(text).lower().strip())
    text = DIACRITICS.sub("", text)
    for old, new in {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه",
        "ک": "ك", "ی": "ي"
    }.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789"
    ))
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()

def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
                  "[EMAIL REMOVED]", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
                  "[PHONE REMOVED]", text)
    text = re.sub(r"(room|رقم الغرفة|الغرفة)\s*[:#-]?\s*[0-9٠-٩۰-۹]+",
                  "[ROOM REMOVED]", text, flags=re.IGNORECASE)
    return text.strip()

# Each section has bilingual seed phrases. Phrase patterns expand coverage
# to more than 100 searchable forms per section without external APIs.
SEEDS = {
"Food and Beverage": [
"restaurant","buffet","breakfast","lunch","dinner","food","meal","dish","menu","drink",
"juice","coffee","tea","water","waiter","chef","food quality","cold food","raw food",
"spoiled food","bad taste","dirty plate","dirty glass","dirty table","food allergy",
"vegetarian food","food portion","wrong order","late meal","empty buffet","restaurant bill",
"المطعم","البوفيه","الفطور","الافطار","الغداء","العشاء","الاكل","الطعام","الوجبة","الوجبات",
"المشروبات","العصير","القهوة","الشاي","الموية","النادل","الشيف","جودة الطعام","الاكل بارد",
"الاكل ني","الاكل فاسد","طعم الاكل","ريحة الاكل","الصحن","الكاسات","الطاولة","حساسية الطعام",
"كمية الاكل","الطلب غلط","تأخر الاكل","البوفيه فاضي","فاتورة المطعم"
],
"Housekeeping": [
"room cleaning","dirty room","unclean room","housekeeping","bathroom cleaning","dirty bathroom",
"dirty toilet","dirty floor","dust","dirty mirror","dirty sink","towels","bath towel","bedsheet",
"pillowcase","blanket","pillow","toiletries","soap","shampoo","toilet paper","tissue","trash bin",
"bad smell","stained sheet","hair on floor","insects in room","cockroach","mosquito","room not cleaned",
"تنظيف الغرفة","نظافة الغرفة","الغرفة وسخة","الغرفة متسخة","الغرفة مو نظيفة","الحمام وسخ",
"دورة المياه وسخة","الارضية وسخة","الغبار","المراية وسخة","المغسلة وسخة","المناشف","الفوط",
"الشراشف","الملايات","المخدة","البطانية","الصابون","الشامبو","ورق الحمام","المناديل",
"سلة الزبالة","ريحة الغرفة","بقع على الشراشف","شعر في الحمام","حشرات في الغرفة","صراصير"
],
"Maintenance": [
"maintenance","repair","broken","not working","malfunction","air conditioning","air conditioner",
"aircon","ac not cooling","weak ac","hot air","heater","electricity","power outage","socket",
"light","lamp","water leak","plumbing","blocked drain","faucet","shower","hot water",
"toilet flush","broken door","door lock","broken window","furniture","refrigerator","television",
"remote control","curtain","المكيف","التكييف","المكيف خربان","المكيف ما يبرد","المكيف ما يشتغل",
"هواء حار","الغرفة حارة","الكهرباء","انقطاع الكهرباء","فيش الكهرباء","اللمبة","النور",
"تسريب ماء","تهريب موية","ماسورة","السباكة","البلاعة","الحنفية","الدش","الشاور","الماء الحار",
"السيفون","المرحاض","الباب ما يقفل","قفل الباب","الشباك","الاثاث مكسور","الثلاجة","التلفزيون",
"الريموت","الستارة","عطل","خربان","مكسور","يحتاج اصلاح"
],
"Reception": [
"reception","front desk","receptionist","check in","check out","early check in","late check out",
"waiting at reception","long queue","room key","key card","billing","invoice","payment","refund",
"deposit","extra charge","wrong charge","receipt","cashier","credit card","registration",
"room assignment","wrong room","room not ready","reception staff","تسجيل الدخول","تسجيل الخروج",
"الاستقبال","موظف الاستقبال","كاونتر الاستقبال","دخول مبكر","خروج متأخر","انتظار الاستقبال",
"الطابور","مفتاح الغرفة","بطاقة الغرفة","الفاتورة","الحساب","الدفع","استرجاع المبلغ","التأمين",
"مبلغ اضافي","خصم مبلغ","الحساب غلط","ايصال الدفع","الكاشير","بطاقة البنك","تسجيل البيانات",
"اعطوني غرفة غلط","الغرفة مو جاهزة","خدمة الاستقبال","تعامل الاستقبال"
],
"Room Service": [
"room service","in room dining","room order","order to room","deliver to room","food delivery",
"room delivery","late room service","missing room order","wrong room order","incomplete order",
"cold room order","water request","ice request","coffee request","tea request","cutlery request",
"plate request","extra bed request","room supplies","delivery staff","order not delivered",
"الإشراف الداخلي","خدمة الغرف","طلب للغرفة","طلبات الغرفة","توصيل للغرفة","توصيل الطلب للغرفة",
"اطلب للغرفة","ابي اطلب للغرفة","ابغى اطلب للغرفة","طلب اكل للغرفة","طلب طعام للغرفة",
"طلب مشروب للغرفة","الطلب ما وصل","الطلب ما وصلني","الطلب ما جاني","الطلب تأخر","الطلب تاخر",
"الطلب ناقص","ناقص من الطلب","الطلب غلط","وصلني طلب غلط","الاكل وصل بارد","توصيل متأخر",
"ابغى موية للغرفة","ابغى ثلج","ابغى قهوة للغرفة","ابغى شاي للغرفة","ابغى صحون","ابغى ملاعق",
"ابغى سرير اضافي","مستلزمات الغرفة","موظف التوصيل","ما نفذوا طلبي"
],
"Telephone and Central": [
"operator","telephone operator","hotel operator","call operator","operator service","telephone",
"room phone","hotel phone","phone line","landline","phone not working","cannot call","no dial tone",
"busy line","call center","switchboard","extension","transfer call","wrong extension","call disconnected",
"dropped call","no answer","operator not answering","wake up call","morning call","incoming call",
"outgoing call","call forwarding","السنترال","الأوبريتر","الاوبريتر","المشغل","موظف السنترال",
"موظفة السنترال","الاتصال","المكالمات","الهاتف","التلفون","هاتف الغرفة","تلفون الغرفة",
"الهاتف لا يعمل","التلفون ما يشتغل","ما اقدر اتصل","ما اقدر اكلم","الخط مشغول","ما فيه نغمة",
"تحويل المكالمة","تحويل الاتصال","تحويلة","المكالمة تفصل","الاتصال ينقطع","ما احد يرد",
"ما يردون على الهاتف","السنترال ما يرد","الأوبريتر ما يرد","الهاتف يرن بدون رد",
"مكالمة ايقاظ","مكالمة صباحية","اتصال دولي","اتصال داخلي","خدمة الهاتف"
],
"Bell Desk": [
"bell desk","bell boy","bellman","porter","luggage","baggage","suitcase","bags","baggage delivery",
"luggage delivery","luggage collection","luggage storage","carry luggage","carry bags","lost luggage",
"missing luggage","damaged luggage","luggage trolley","baggage cart","porter service",
"الحقائب","الشنط","الشنطة","شنط السفر","العفش","الأمتعة","حمل الحقائب","حمل الشنط","نقل الشنط",
"توصيل الشنط","توصيل الحقائب","استلام الشنط","استلام الحقائب","تخزين الحقائب","حفظ الشنط",
"عامل الحقائب","موظف الحقائب","موظف حمل الحقائب","عربة الشنط","عربة الحقائب","شنطتي ضاعت",
"الشنطة مفقودة","الحقائب مفقودة","الشنطة انكسرت","الشنط تأخرت","ما وصلوا الشنط",
"مساعدة في حمل الشنط","خدمة حمل الأمتعة"
],
"Security": [
"security","security guard","theft","stolen","stealing","robbery","missing belongings","harassment",
"threat","threatening","fight","assault","verbal abuse","violence","unsafe","safety concern",
"suspicious person","unauthorized entry","intruder","privacy violation","vandalism","disturbance",
"سرقة","انسرق","مسروق","انسرقت","سرقوا","مفقودات","اغراضي ضاعت","تحرش","مضايقة","مضايقات",
"تهديد","هددني","شجار","مضاربة","اعتداء","ضرب","عنف","إساءة لفظية","شخص غريب","شخص مشبوه",
"دخول بدون اذن","انتهاك الخصوصية","تخريب","ازعاج","مشكلة أمنية","حارس الأمن","رجال الأمن",
"السلامة","غير آمن","مو آمن","خطر","حريق","دخان","حادث أمني","سلامتي"
],
"Laundry": [
"laundry","laundry service","washing clothes","wash clothes","dry cleaning","ironing","pressing clothes",
"clothes cleaning","laundry bag","laundry collection","laundry delivery","laundry delay","late laundry",
"missing clothes","lost clothes","damaged clothes","stained clothes","shrunk clothes","wrong clothes returned",
"clothes not returned","laundry price","laundry bill","المغسلة","المغسله","الغسيل","غسيل الملابس",
"غسيل الثياب","غسيل ملابسي","كي الملابس","كوي الملابس","كوي الثياب","تنظيف الملابس","تنظيف الثياب",
"مغسلة الفندق","كيس الغسيل","استلام الغسيل","توصيل الغسيل","تأخر الغسيل","تاخر الغسيل",
"الملابس تأخرت","ملابسي ضاعت","ملابس ضاعت","الثوب ضاع","الملابس مفقودة","الملابس تالفة",
"ملابسي خربت","الملابس انكمشت","بقع في الملابس","بقعة على الثوب","رجعوا ملابس غلط",
"ملابسي ما رجعت","ما رجعوا الملابس","سعر الغسيل","فاتورة المغسلة","كوي البدلة"
],
"Information Technology": [
"information technology","it support","technical support","wifi","wi-fi","wireless","internet","network",
"connection","connectivity","slow internet","no internet","internet not working","wifi not working",
"wifi password","weak signal","router","modem","computer","laptop","printer","scanner","system error",
"software","application","app","login issue","password reset","email issue","server","database","website",
"الواي فاي","الوايفاي","واي فاي","الإنترنت","الانترنت","النت","الشبكة","الشبكه","الشبكة ضعيفة",
"النت ضعيف","النت بطيء","النت يفصل","النت فاصل","ما فيه انترنت","ما عندي نت","الواي فاي ما يشتغل",
"كلمة مرور الواي فاي","باسورد الواي فاي","الاشارة ضعيفة","الراوتر","المودم","الكمبيوتر","اللابتوب",
"الطابعة","الماسح الضوئي","النظام","مشكلة في النظام","مشكلة تقنية","الدعم الفني","التطبيق",
"تسجيل الدخول للنظام","كلمة المرور","البريد الإلكتروني","السيرفر","قاعدة البيانات","الموقع الإلكتروني"
],
"Parking": [
"parking","car park","parking lot","parking space","parking spot","valet","valet parking","car valet",
"vehicle","car retrieval","car delivery","car key","parking ticket","parking fee","parking charge",
"full parking","no parking","blocked parking","double parked","car damage","vehicle damage","car scratch",
"parking attendant","garage","مواقف","المواقف","مواقف السيارات","موقف السيارة","موقف سيارتي",
"الفاليه","خدمة الفاليه","صف السيارات","ركن السيارة","استلام السيارة","تسليم السيارة","تأخير السيارة",
"مفتاح السيارة","تذكرة المواقف","رسوم المواقف","سعر المواقف","المواقف ممتلئة","المواقف فل",
"ما فيه موقف","ما لقيت موقف","الموقف محجوز","السيارة محجوبة","السيارة انخدشت","خدش السيارة",
"موظف المواقف","عامل المواقف","الكراج","القبو","مواقف الفندق","مواقف النزلاء"
],
"Guest Relations": [
"guest relations","guest experience","customer service","customer care","guest complaint","general complaint",
"bad experience","poor experience","unhappy guest","dissatisfied","dissatisfaction","not satisfied",
"unprofessional","rude staff","staff attitude","staff behavior","poor service","bad service","compensation",
"apology","manager request","speak to manager","complaint escalation","service recovery","guest feedback",
"تجربة سيئة","تجربتي سيئة","تجربه سيئه","غير راضي","غير راضية","مو راضي","مو راضية","ماني راضي",
"ماني راضية","عدم رضا","سوء التعامل","تعامل الموظفين","أسلوب الموظف","اسلوب الموظف",
"الموظف غير محترم","الموظفة غير محترمة","خدمة سيئة","الخدمة سيئة","معاملة سيئة","أبغى المدير",
"ابي المدير","ابغى اكلم المدير","ابي اكلم المدير","تعويض","اعتذار","شكوى عامة","ملاحظة على الفندق",
"ملاحظات النزلاء","اقتراح","تقييم سلبي","غير مبسوط","مو مبسوط","ما انبسطت"
],
"Reservations": [
"reservation","reservations","booking","book a room","room booking","hotel booking","booking confirmation",
"booking reference","booking number","booking date","booking change","change reservation","modify booking",
"cancel booking","booking cancellation","cancellation fee","double booking","duplicate booking","overbooking",
"room availability","availability","sold out","online booking","wrong booking","wrong date","wrong room type",
"wrong guest name","booking price","reservation not found","booking not confirmed",
"حجز","الحجز","حجوزات","حجز غرفة","حجز غرف","حجز فندق","تأكيد الحجز","تاكيد الحجز","رقم الحجز",
"مرجع الحجز","تاريخ الحجز","تعديل الحجز","تغيير الحجز","تغيير موعد الحجز","الغاء الحجز",
"إلغاء الحجز","رسوم الإلغاء","حجز مكرر","حجز مزدوج","حجز زائد","توفر الغرف","الغرف متاحة",
"ما فيه غرف","الحجز اونلاين","الحجز عن طريق الموقع","الحجز عن طريق التطبيق","الحجز غلط","تاريخ غلط",
"نوع الغرفة غلط","الاسم في الحجز غلط","سعر الحجز","قيمة الحجز","الحجز مو موجود","الحجز غير مؤكد",
"ما وصلني تأكيد الحجز","تعديل تاريخ الحجز"
],
"Public Areas": [
"public area","public areas","lobby","hotel lobby","corridor","hallway","elevator","lift","stairs",
"staircase","public bathroom","public toilet","public restroom","waiting area","entrance","hotel entrance",
"common area","shared area","public facilities","public seating","lobby furniture","public carpet",
"public lighting","public cleanliness","prayer area","prayer room","اللوبي","البهو","الردهة","الممر",
"الممرات","المصعد","الاسانسير","السلم","الدرج","دورات المياه العامة","دورة المياه العامة",
"حمامات عامة","دورات المياه","منطقة الانتظار","مدخل الفندق","المدخل","صالة الاستقبال",
"المناطق المشتركة","المرافق العامة","المرافق العامه","الجلسات العامة","كنب اللوبي","أرضية اللوبي",
"سجاد الممر","إضاءة الممر","ريحة اللوبي","نظافة الأماكن العامة","نظافة الممرات","مصلى الفندق",
"مكان الصلاة","منطقة الصلاة","الممر وسخ","المصعد متسخ","اللوبي غير نظيف","الحمام العام وسخ"
],
"Other Services": [
"other service","miscellaneous","general service","unlisted service","service not listed",
"unknown service","other issue","other request","general inquiry","general question",
"خدمات أخرى","خدمات اخرى","خدمة أخرى","خدمة اخرى","خدمة غير موجودة","قسم آخر","قسم اخر",
"طلب عام","استفسار عام","مشكلة عامة","خدمة غير محددة"
]
}

# Expand each department to at least 100 phrase variants from its seed list.
EN_TEMPLATES = [
    "problem with {x}", "issue with {x}", "{x} is not working",
    "{x} does not work", "complaint about {x}", "request for {x}",
    "need help with {x}"
]
AR_TEMPLATES = [
    "مشكلة في {x}", "مشكله في {x}", "عندي مشكلة في {x}",
    "عندي مشكله في {x}", "فيه مشكلة في {x}", "ابغى {x}", "ابي {x}"
]

def build_keyword_library():
    result = {}
    for department, seeds in SEEDS.items():
        phrases = set()
        for seed in seeds:
            base = normalize_text(seed)
            if not base:
                continue
            phrases.add(base)
            # Generate natural-language variants for short seed phrases.
            if len(base.split()) <= 3:
                templates = EN_TEMPLATES if re.search(r"[a-z]", base) else AR_TEMPLATES
                for template in templates:
                    phrases.add(normalize_text(template.format(x=base)))
        result[department] = phrases
    return result

DEPARTMENT_KEYWORDS = build_keyword_library()

# Extra high-confidence phrases receive a larger score.
STRONG_PHRASES = {
    "Food and Beverage": ["food poisoning", "food allergy", "empty buffet",
        "الاكل بارد", "الاكل فاسد", "بوفيه الفندق", "مطعم الفندق"],
    "Housekeeping": ["room not cleaned", "dirty bathroom", "bed sheets",
        "الغرفة مو نظيفة", "الغرفة ما تنظفت", "تنظيف الغرفة", "بق الفراش"],
    "Maintenance": ["air conditioning", "power outage", "water leak",
        "المكيف ما يبرد", "المكيف ما يشتغل", "انقطاع الكهرباء", "تسريب ماء"],
    "Reception": ["front desk", "check in", "check out", "wrong bill",
        "تسجيل الدخول", "تسجيل الخروج", "كاونتر الاستقبال"],
    "Room Service": ["in room dining", "order to room", "room service",
        "الطلب ما وصل", "توصيل الطلب للغرفة", "طلب للغرفة",
        "طلبت عشاء للغرفة", "طلبت غداء للغرفة", "طلبت فطور للغرفة",
        "طلبت اكل للغرفة", "طلبت طعام للغرفة", "طلبت للغرفة وما وصل",
        "طلب للغرفة وما وصل", "الطلب ما وصل للغرفة"],
    "Telephone and Central": ["telephone operator", "hotel operator",
        "switchboard", "call transfer", "موظف السنترال", "الأوبريتر",
        "تحويل المكالمة", "الهاتف لا يعمل"],
    "Bell Desk": ["luggage delivery", "baggage storage", "bell desk",
        "حمل الحقائب", "توصيل الشنط", "تخزين الحقائب",
        "الشنط ما وصلت الغرفة", "الشنط ما وصلت", "الحقائب ما وصلت",
        "ابغى احد يجيب الشنط", "جيبوا الشنط للغرفة"],
    "Security": ["unauthorized entry", "privacy violation", "theft",
        "دخول بدون اذن", "انتهاك الخصوصية", "سرقة", "تحرش"],
    "Laundry": ["dry cleaning", "clothes not returned", "laundry service",
        "غسيل الملابس", "كي الملابس", "الملابس ضاعت"],
    "Information Technology": ["wifi not working", "internet not working",
        "network issue", "الواي فاي ما يشتغل", "ما فيه انترنت", "النت ضعيف"],
    "Parking": ["valet parking", "parking space", "car retrieval",
        "مواقف السيارات", "خدمة الفاليه", "ما لقيت موقف"],
    "Guest Relations": ["speak to manager", "bad experience", "poor service",
        "ابغى اكلم المدير", "تجربة سيئة", "سوء التعامل"],
    "Reservations": ["booking confirmation", "cancel booking", "change reservation",
        "تأكيد الحجز", "الغاء الحجز", "تعديل الحجز"],
    "Public Areas": ["hotel lobby", "public bathroom", "corridor",
        "دورات المياه العامة", "نظافة الممرات", "مدخل الفندق", "اللوبي"],
    "Other Services": []
}

def _contains_phrase(text, phrase):
    phrase = normalize_text(phrase)
    if not phrase:
        return False
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text) is not None

def get_department_scores(complaint):
    text = normalize_text(clean_complaint(complaint))
    scores = {d: 0.0 for d in DEPARTMENTS}
    if not text:
        return scores

    for department in DEPARTMENTS:
        for phrase in DEPARTMENT_KEYWORDS.get(department, set()):
            if _contains_phrase(text, phrase):
                words = len(phrase.split())
                scores[department] += 3.0 if words >= 3 else 2.0 if words == 2 else 0.75
        for phrase in STRONG_PHRASES.get(department, []):
            if _contains_phrase(text, phrase):
                scores[department] += 5.0
    return scores

def classify_department(complaint, language="Arabic"):
    """Rule-based bilingual hotel complaint classifier.

    Specific phrases are evaluated before broad keywords. The classifier is
    deliberately conservative when the wording does not identify a department.
    """
    text = normalize_text(clean_complaint(complaint))
    if not text:
        return NEEDS_REVIEW

    # Exact/high-confidence expressions. Keep these specific to avoid overlap.
    rules = [
        ("Reservations", [
            "ابغى اغير حجزي", "ابي اغير حجزي", "ابغى اعدل حجزي", "ابي اعدل حجزي",
            "تغيير الحجز", "تعديل الحجز", "الغاء الحجز", "الغاء حجزي", "تأكيد الحجز",
            "حجز غرفة", "حجزي غير موجود", "موعد الحجز", "change my booking",
            "change my reservation", "modify my booking", "cancel my booking",
            "booking confirmation", "reservation date", "wrong booking date"
        ]),
        ("Housekeeping", [
            "الغرفة مو نظيفة", "الغرفه مو نظيفه", "الغرفة وسخة", "الغرفه وسخه",
            "الغرفة متسخة", "الحمام مو نظيف", "الحمام وسخ", "دورة المياه وسخة",
            "الغرفة فيها ريحة", "ريحة الغرفة", "الغرفة ريحتها", "الغبار في الغرفة",
            "المناشف ناقصة", "ما فيه مناشف", "ابغى مناشف", "ابغى مخدة", "ابي مخدة",
            "ابغى بطانية", "الشراشف وسخة", "تنظيف الغرفة", "الغرفة ما تنظفت",
            "room is dirty", "room is not clean", "dirty bathroom", "room smells",
            "need a pillow", "need towels", "missing towels", "room was not cleaned"
        ]),
        ("Maintenance", [
            "المكيف حار", "المكيف ما يبرد", "المكيف ما يشتغل", "المكيف خربان",
            "التكييف خربان", "الغرفة حارة", "الغرفة بارده مرة", "الكهرباء مقطوعة",
            "النور ما يشتغل", "اللمبة خربانة", "فيه تسريب موية", "فيه تسريب ماء",
            "الموية ما تنزل", "السيفون خربان", "الباب ما يقفل", "القفل خربان",
            "التلفزيون ما يشتغل", "الريموت ما يشتغل", "الثلاجة ما تبرد",
            "ac is not cooling", "air conditioner is broken", "power is out",
            "water is leaking", "toilet is blocked", "door lock is broken"
        ]),
        ("Food and Beverage", [
            "الاكل بارد", "الأكل بارد", "الطعام بارد", "الاكل فاسد", "الاكل ني",
            "الطعام مو طازج", "طعم الاكل سيء", "ريحة الاكل", "المطعم وسخ",
            "البوفيه فاضي", "البوفيه بارد", "جودة الاكل", "الطلب من المطعم",
            "food is cold", "cold food", "food is spoiled", "raw food",
            "bad taste", "restaurant is dirty", "empty buffet", "food quality"
        ]),
        ("Room Service", [
            "طلب للغرفة", "طلبات الغرفة", "توصيل للغرفة", "توصيل الطلب للغرفة",
            "طلبت اكل للغرفة", "طلبت طعام للغرفة", "طلبت فطور للغرفة",
            "طلبت عشاء للغرفة", "الطلب ما وصل للغرفة", "الطلب ما وصلني للغرفة",
            "ابغى موية للغرفة", "ابي موية للغرفة", "ابغى ثلج للغرفة",
            "ابغى قهوة للغرفة", "ابغى شاي للغرفة", "ابغى صحون للغرفة",
            "room service", "in room dining", "deliver my order to the room",
            "order to my room", "food delivery to room", "need water in my room"
        ]),
        ("Bell Desk", [
            "الشنط ما وصلت", "الشنطة ما وصلت", "الحقائب ما وصلت", "ما وصلت شنطي",
            "وين الشنط", "ابغى احد يجيب الشنط", "جيبوا الشنط للغرفة",
            "نقل الشنط", "حمل الشنط", "توصيل الحقائب", "الشنطة ضاعت",
            "luggage has not arrived", "bags not delivered", "bring my luggage",
            "carry my bags", "lost luggage", "luggage delivery"
        ]),
        ("Information Technology", [
            "النت ضعيف", "الواي فاي ضعيف", "الانترنت ضعيف", "ما فيه انترنت",
            "الواي فاي ما يشتغل", "النت يفصل", "النت بطيء", "كلمة مرور الواي فاي",
            "wifi is slow", "wifi is not working", "no internet", "internet is slow",
            "internet connection", "wifi password"
        ]),
        ("Laundry", [
            "غسيل الملابس", "المغسلة تأخرت", "ملابسي ضاعت", "ملابسي ما رجعت",
            "الملابس ما رجعت", "كوي الملابس", "كي الملابس", "بقع على ملابسي",
            "laundry service", "dry cleaning", "wash my clothes", "clothes not returned",
            "my clothes are missing", "ironing service"
        ]),
        ("Parking", [
            "ما لقيت موقف", "ما فيه موقف", "مواقف السيارات", "خدمة الفاليه",
            "السيارة تأخرت", "استلام السيارة", "مفتاح السيارة", "موقف سيارتي",
            "valet parking", "parking space", "car retrieval", "no parking space"
        ]),
        ("Telephone and Central", [
            "السنترال ما يرد", "الأوبريتر ما يرد", "الهاتف ما يشتغل",
            "تلفون الغرفة ما يشتغل", "ما اقدر اتصل من الغرفة", "تحويل المكالمة",
            "operator is not answering", "room phone is not working", "telephone line",
            "call transfer", "wake up call"
        ]),
        ("Public Areas", [
            "اللوبي وسخ", "اللوبي مو نظيف", "الممر وسخ", "الممرات وسخة",
            "المصعد وسخ", "دورات المياه العامة", "الحمام العام وسخ",
            "مدخل الفندق وسخ", "نظافة المرافق العامة", "public bathroom",
            "hotel lobby is dirty", "corridor is dirty", "elevator is dirty"
        ]),
        ("Security", [
            "تعرضت للسرقة", "انسرقت اغراضي", "اغراضي انسرقت", "انسرقت شنطتي", "شنطتي انسرقت", "سرقوا شنطتي", "فيه شخص غريب بالغرفة",
            "دخول بدون اذن", "تحرش", "تهديد", "اعتداء", "مشكلة امنية",
            "someone stole", "my belongings were stolen", "unauthorized entry",
            "harassment", "threatened", "assault", "security issue"
        ]),
        ("Reception", [
            "موظف الاستقبال", "الاستقبال ما يرد", "انتظار عند الاستقبال",
            "مفتاح الغرفة ما يشتغل", "بطاقة الغرفة ما تشتغل", "تسجيل الدخول",
            "تسجيل الخروج", "الفاتورة غلط", "خصموا مبلغ", "استرجاع المبلغ",
            "check in", "check out", "front desk", "receptionist", "room key",
            "wrong bill", "refund", "payment at reception"
        ]),
        ("Guest Relations", [
            "الخدمة سيئة", "الخدمه سيئه", "سوء التعامل", "تعامل الموظف سيء",
            "الموظف غير محترم", "ابغى اكلم المدير", "ابي اكلم المدير",
            "ابغى المدير", "تجربة سيئة", "غير راضي عن الخدمة", "الاطلالة مو عاجبتني",
            "الاطلاله مو عاجبتني", "الفيو مو عاجبني", "المنظر ما عجبني",
            "bad service", "poor service", "rude staff", "speak to the manager",
            "bad experience", "i do not like the view", "unhappy with the view"
        ]),
    ]

    # Specific phrase wins before broad keyword scoring.
    for department, phrases in rules:
        if any(_contains_phrase(text, phrase) for phrase in phrases):
            return department

    # Broad but distinctive keywords. Generic words such as "service", "room",
    # "food", "staff" and "request" are intentionally excluded.
    scores = {d: 0 for d in DEPARTMENTS}
    for department, phrases in rules:
        for phrase in phrases:
            normalized_phrase = normalize_text(phrase)
            if len(normalized_phrase.split()) >= 2 and _contains_phrase(text, normalized_phrase):
                scores[department] += 2 + len(normalized_phrase.split())

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_department, best_score = ranked[0]
    second_score = ranked[1][1]
    if best_score == 0 or best_score == second_score:
        return NEEDS_REVIEW
    return best_department

def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}

def start_worker(db_path=None):
    # Compatibility with existing imports; no worker or external API is used.
    return None
