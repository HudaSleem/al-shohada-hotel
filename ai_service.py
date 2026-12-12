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
    """
    Context-first rules for common hotel complaints, followed by keyword scoring.
    Explicit phrases take priority over isolated word matches.
    """
    normalized = normalize_text(clean_complaint(complaint))

    # Common short requests and complaints should be classified directly.
    quick_rules = [
        (["ابغى اغير حجزي", "ابي اغير حجزي", "ابغى اعدل حجزي",
          "ابي اعدل حجزي", "تغيير الحجز", "تعديل الحجز",
          "change my booking", "change my reservation", "modify my booking"], "Reservations"),
        (["الغرفة مو نظيفة", "الغرفه مو نظيفه", "الغرفة وسخة",
          "الغرفه وسخه", "تنظيف الغرفة", "room is dirty",
          "room is not clean"], "Housekeeping"),
        (["المكيف حار", "الغرفة حارة", "الغرفه حاره",
          "المكيف ما يبرد", "ac is hot", "ac not cooling"], "Maintenance"),
        (["الاكل بارد", "الأكل بارد", "الطعام بارد",
          "الاكل مو طازج", "food is cold", "cold food"], "Food and Beverage"),
        (["الخدمة سيئة", "الخدمه سيئه", "سوء التعامل",
          "تعامل الموظف سيء", "bad service", "poor service"], "Guest Relations"),
        (["النت ضعيف", "الواي فاي ضعيف", "الانترنت ضعيف",
          "wifi is slow", "internet is slow"], "Information Technology"),
        (["الشنط ما وصلت", "الشنطة ما وصلت", "الحقائب ما وصلت",
          "luggage has not arrived", "bags not delivered"], "Bell Desk"),
        (["المناشف ناقصة", "ما فيه مناشف", "ابغى مناشف",
          "need towels", "missing towels"], "Housekeeping"),
        (["ابغى موية للغرفة", "ابي موية للغرفة",
          "ابغى ثلج للغرفة", "need water in my room",
          "need ice in my room"], "Room Service"),
    ]
    for phrases, department in quick_rules:
        if any(_contains_phrase(normalized, phrase) for phrase in phrases):
            return department

    # Guest dissatisfaction with the room view is a guest-relations issue,
    # unless the complaint explicitly reports a physical fault or obstruction.
    view_dissatisfaction = [
        "اطلاله الغرفه", "اطلالة الغرفة", "اطلالتها مو عاجبتني",
        "اطلاله مو عاجبتني", "الاطلاله مو عاجبتني",
        "المنظر مو عاجبني", "المنظر ما عجبني",
        "الفيو مو عاجبني", "الفيو ما عجبني",
        "الغرفه اطلالتها", "الغرفة اطلالتها",
        "room view", "bad view", "poor view", "view is not good",
        "i do not like the view", "i don't like the view",
        "unhappy with the view"
    ]
    if any(_contains_phrase(normalized, phrase) for phrase in view_dissatisfaction):
        return "Guest Relations"

    if not complaint or not str(complaint).strip():
        return NEEDS_REVIEW

    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_department, best_score = ranked[0]
    second_score = ranked[1][1]

    # A single meaningful match is enough to classify a short complaint.
    # Do not send ordinary complaints to the manager merely because two
    # departments have close keyword scores; choose the strongest match.
    # Only empty / genuinely unrecognizable text should require review.
    if best_score <= 0:
        return NEEDS_REVIEW

    return best_department

def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}

def start_worker(db_path=None):
    # Compatibility with existing imports; no worker or external API is used.
    return None
