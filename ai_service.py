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


# Expanded Saudi-Arabic, MSA, and English expressions. These are deliberately
# task-specific phrases (not isolated generic words) to reduce false matches.
EXTRA_PHRASES = {
"Food and Beverage": [
"الاكل مو حلو", "الاكل مو كويس", "الاكل ما عجبني", "الطعام ما عجبني", "الاكل مالح", "الاكل حالي زيادة", "الاكل حار", "الاكل بارد", "الاكل مو مستوي", "الدجاج ني", "اللحم ني", "اللحم قاسي", "الاكل ناشف", "الاكل بايت", "الاكل قديم", "الاكل له ريحة", "ريحة المطعم", "ريحة البوفيه", "الصحن وسخ", "الصحن مو نظيف", "الكاس وسخ", "الكوب وسخ", "الملاعق وسخة", "الشوك وسخة", "الطاولة وسخة", "الطاولة مو نظيفة", "البوفيه ناقص", "خلص الاكل", "ما فيه اكل بالبوفيه", "مافي اكل", "مافي خيارات", "الاصناف قليلة", "تنوع الاكل قليل", "الاكل تأخر بالمطعم", "الويتر ما جاب الطلب", "الجرسون ما يرد", "طلب المطعم غلط", "طلبت وجبة وجابوا غيرها", "الفطور سيء", "الغداء سيء", "العشاء سيء", "القهوة سيئة", "العصير خربان", "المشروب دافي", "الموية مو باردة", "حساسية من الاكل", "تسمم غذائي", "food tastes bad", "food is salty", "food is undercooked", "food is overcooked", "food is stale", "food smells bad", "dirty dishes", "dirty cutlery", "dirty restaurant table", "buffet is empty", "food ran out", "limited food options", "wrong restaurant order", "waiter did not bring", "bad breakfast", "bad dinner", "food took too long", "food allergy", "food poisoning"],
"Housekeeping": [
"احتاج احد يجي ينظف الحمام", "احتاج احد ينظف الحمام", "ابغى احد ينظف الحمام", "ابي احد ينظف الحمام", "ممكن احد ينظف الحمام", "الحمام يحتاج تنظيف", "احتاج تنظيف الحمام", "ابغى تنظيف الحمام", "المناديل مافي في الغرفه", "المناديل مافي بالغرفه", "المناديل مو موجودة في الغرفة", "مافي مناديل بالغرفة", "ما فيه مناديل بالغرفة", "احتاج مناشف جديدة للغرفة", "احتاج مناشف جديده للغرفه", "ابغى مناشف للغرفة", "ابي مناشف للغرفة", "مناشف جديدة للغرفة", "الغرفة ما فيها مناشف", "الغرفه مافيها مناشف", "احتاج فوط للحمام", "ابغى فوط للحمام", "Housekeeping please clean the bathroom", "please send someone to clean the bathroom", "I need fresh towels in my room", "there are no tissues in my room", "no towels in the room", "الغرفة مو مرتبة", "الغرفة غير مرتبة", "الغرفة ما تنظفت", "ما نظفوا الغرفة", "ما مروا ينظفون", "ما جوا ينظفون", "التنظيف ما صار", "ابي تنظيف الغرفة", "ابغى تنظيف الغرفة", "احتاج تنظيف", "الغرفة مليانة غبار", "فيه غبار بالغرفة", "السرير مو نظيف", "السرير وسخ", "المفرش وسخ", "الملاية وسخة", "الشراشف مو نظيفة", "البطانية وسخة", "المخدة مو نظيفة", "المناشف مو نظيفة", "الفوطة وسخة", "الفوط ناقصة", "مافي فوط", "احتاج فوط", "ابغى فوط", "مافي ورق حمام", "ورق الحمام مخلص", "مافي صابون", "الصابون ناقص", "مافي شامبو", "الشامبو مخلص", "مافي لوشن", "ناقص مستلزمات الحمام", "مستلزمات النظافة ناقصة", "سلة الزبالة مليانة", "الزبالة ما انشالت", "ما غيروا الشراشف", "ما غيروا المناشف", "ريحة كريهة بالغرفة", "ريحة دخان بالغرفة", "ريحة مجاري بالغرفة", "فيه حشرات بالغرفة", "فيه نمل بالغرفة", "فيه صراصير بالغرفة", "فيه بق بالفراش", "شعر في السرير", "شعر في الحمام", "الحمام يحتاج تنظيف", "المغسلة وسخة", "البانيو وسخ", "الدش مو نظيف", "الارض وسخة بالغرفة", "need room cleaning", "room was not serviced", "housekeeping did not come", "bed is dirty", "sheets are dirty", "blanket is dirty", "pillow is dirty", "towels are dirty", "no toilet paper", "no soap", "no shampoo", "toiletries are missing", "trash was not removed", "room has insects", "ants in room", "cockroaches in room", "bed bugs", "hair in the bed", "bathroom needs cleaning", "dirty bathtub", "dirty shower"],
"Maintenance": [
"المكيف ما يشتغل", "المكيف خربان", "المكيف ما يبرد", "المكيف يطلع هواء حار", "المكيف يقطر", "المكيف يسرب موية", "المكيف صوته عالي", "المكيف مزعج", "الجو حار بالغرفة", "التدفئة ما تشتغل", "مافي كهرباء بالغرفة", "الكهرباء تفصل", "الكهرباء تقطع", "القاطع يفصل", "فيش خربان", "الافياش ما تشتغل", "اللمبة محروقة", "النور يطفي", "الانارة ضعيفة", "الحمام يغرق", "الموية تسرب", "الحنفية تخرب", "الحنفية تنقط", "الموية ما تطلع", "الموية ضعيفة", "مافي موية حارة", "الموية باردة", "السخان ما يشتغل", "البلاعة مسدودة", "المغسلة مسدودة", "المروش خربان", "الشطاف خربان", "السيفون ما يسحب", "السيفون ما يشتغل", "الباب يعلق", "الباب مكسور", "الباب ما يتسكر", "القفل ما يفتح", "قفل الغرفة عطلان", "الشباك ما يقفل", "القزاز مكسور", "التلفزيون خربان", "الشاشة ما تشتغل", "الريموت خربان", "الثلاجة خربانة", "الثلاجة تسرب", "الستارة مكسورة", "الدرج مكسور", "الاثاث مكسور", "كرسي مكسور", "لمبة الحمام ما تشتغل", "there is no hot water", "water pressure is low", "tap is leaking", "faucet is dripping", "drain is clogged", "shower is broken", "flush is not working", "toilet is leaking", "air conditioner is noisy", "ac is leaking", "lights keep turning off", "power keeps tripping", "socket is broken", "window will not close", "door is stuck", "tv is broken", "remote is not working", "fridge is broken", "curtain is broken"],
"Reception": [
"موظف الاستقبال سيء", "موظفة الاستقبال سيئة", "الاستقبال ما يرد", "ما احد في الاستقبال", "مافي احد بالاستقبال", "انتظرت عند الاستقبال", "الانتظار طويل عند الاستقبال", "الطابور طويل", "تأخر تسجيل الدخول", "تأخر تسجيل الخروج", "ما خلوني ادخل الغرفة", "الغرفة مو جاهزة عند الوصول", "ما سلموني مفتاح", "ضاعت بطاقة الغرفة", "بطاقة الغرفة خربانة", "مفتاح الغرفة ضاع", "المفتاح ما يفتح", "اعطوني غرفة ثانية بالغلط", "رقم الغرفة غلط", "حجزت ووصلت ما حصلت غرفتي", "الفاتورة فيها خطأ", "حسبوا علي مبلغ زيادة", "خصموا مرتين", "سحبوا من البطاقة", "الدفع ما تم", "جهاز الشبكة ما يشتغل عند الكاشير", "ابغى فاتورة", "ما عطوني ايصال", "ابغى استرجاع مبلغ", "التأمين ما رجع", "موظف الكاونتر", "front desk staff was rude", "long check in queue", "check in took too long", "room was not ready at check in", "key card does not work", "lost my room key", "wrong room assigned", "charged me twice", "charged extra", "incorrect invoice", "need a receipt", "deposit not refunded", "refund at front desk"],
"Room Service": [
"خدمة الغرف تأخرت", "طلب الغرفة تأخر", "طلبت من خدمة الغرف", "طلبت اكل وما وصل", "طلبت عشاء وما وصل", "طلبت فطور وما وصل", "طلبت غداء وما وصل", "طلبت موية وما وصلت", "طلبت ثلج وما وصل", "طلبت قهوة وما وصلت", "طلبت شاي وما وصل", "طلبت مناديل للغرفة وما وصلت", "طلبت اغراض للغرفة", "ابغى اطلب من الغرفة", "ابي اطلب من الغرفة", "ارسلوا الطلب للغرفة", "ما وصل الطلب للغرفة", "ما جابوا طلبي للغرفة", "الطلب ناقص من خدمة الغرف", "وصل الطلب ناقص للغرفة", "وصلني طلب غير طلبي للغرفة", "الطلب بارد عند التوصيل", "موظف خدمة الغرف ما يرد", "خدمة الغرف ما ترد", "ما يردون على طلب الغرفة", "طلبت سرير اضافي للغرفة", "احتاج صينية للغرفة", "ابغى صحون للغرفة", "ابغى ملاعق للغرفة", "room service is late", "my room order never arrived", "I ordered food to my room", "missing items from room order", "wrong room service order", "cold room service food", "room service is not answering", "send the order to my room", "extra bed to my room"],
"Telephone and Central": [
"تلفون الغرفة خربان", "تلفون الغرفة عطلان", "هاتف الغرفة خربان", "ما اقدر اتصل من التلفون", "ما اقدر اتصل على الاستقبال", "ما اقدر اكلم السنترال", "الخط ما يشتغل", "الخط يفصل", "التلفون ما فيه صوت", "ما اسمع الطرف الثاني", "الطرف الثاني ما يسمعني", "الصوت بالتلفون مو واضح", "ما يردون على تحويلة", "التحويلة غلط", "حولوني على رقم غلط", "المكالمة تنقطع", "المكالمة تفصل", "السنترال مشغول", "السنترال ما يرد", "الاوبريتر ما يرد", "طلبت مكالمة ايقاظ", "ما اتصلوا يصحوني", "مكالمة الصباح ما جت", "wake up call did not come", "cannot call reception from room", "room telephone has no sound", "phone line keeps disconnecting", "operator does not answer", "extension is not working", "call keeps dropping", "cannot hear on phone"],
"Bell Desk": [
"ابغى احد يشيل الشنط", "ابغى احد يطلع الشنط", "احتاج عامل شنط", "احتاج عربة شنط", "وين عامل الشنط", "وين عربة الشنط", "ساعدوني في الشنط", "ساعدوني احمل العفش", "نقلوا شنطي", "وصلوا شنطي للغرفة", "جيبوا عفشي", "شنطي عند الاستقبال", "شنطي تحت", "شنطي ما وصلت الغرفة", "الشنط متأخرة", "تأخروا في توصيل الشنط", "نسيت شنطة عند الباب", "شنطتي مفقودة", "شنطتي انكسرت أثناء النقل", "ابغى تخزين الشنط", "احتاج احفظ شنطي", "استلام العفش", "حمل الامتعة", "خدمة العفش", "عامل حمل الحقائب", "need someone to carry bags", "need luggage trolley", "bring my bags upstairs", "deliver bags to my room", "store my luggage", "luggage is delayed", "porter did not arrive", "my suitcase was damaged during handling"],
"Security": [
"انسرقت اغراضي", "اغراضي انسرقت", "سرقوا اغراضي", "انسرقت شنطتي", "شنطتي انسرقت", "سرقوا شنطتي", "فلوسي انسرقت", "جوالي انسرق", "ساعتي انسرقت", "مجوهراتي انسرقت", "فيه احد دخل غرفتي", "دخلوا غرفتي بدون اذني", "احد دخل الغرفة", "الباب انفتح بدون اذن", "شخص غريب يلاحقني", "شخص يضايقني", "تعرضت للتحرش", "احد تحرش فيني", "احد هددني", "فيه تهديد", "صار شجار", "فيه مضاربة", "احد اعتدى علي", "احد ضربني", "اشعر اني مو بأمان", "ما احس بالامان", "فيه شخص مشبوه", "ازعاج وتهديد من نزيل", "تصرف غير آمن", "حريق في الفندق", "فيه دخان", "جرس الانذار", "باب الطوارئ مفتوح", "مشكلة امن وسلامة", "someone entered my room", "someone came into my room without permission", "my money was stolen", "my phone was stolen", "I was harassed", "someone threatened me", "there was a fight", "I feel unsafe", "suspicious person", "fire alarm", "smoke in the hotel", "security guard needed"],
"Laundry": [
"ابغى اغسل ملابسي", "احتاج غسيل ملابس", "استلموا ملابسي للغسيل", "متى يرجع الغسيل", "الغسيل ما رجع", "ملابسي ما رجعت من المغسلة", "ملابسي ضاعت بالمغسلة", "ضيعوا ملابسي", "رجعوا ملابس شخص ثاني", "رجعوا ملابسي غلط", "ملابسي رجعت متسخة", "ملابسي انكمشت", "ملابسي انحرقت بالكوي", "حرقوا الثوب", "خربوا ملابسي", "بقع بعد الغسيل", "بقع على الثوب بعد الغسيل", "الكوي مو مضبوط", "الثوب مو مكوي", "ابغى كوي", "احتاج تنظيف جاف", "تأخروا في الغسيل", "سعر المغسلة غالي", "فاتورة الغسيل غلط", "كيس الغسيل ما وصل", "laundry has not returned my clothes", "clothes were lost by laundry", "returned the wrong clothes", "clothes came back dirty", "clothes shrunk", "clothes were damaged by ironing", "stain after washing", "ironing was poor", "laundry is delayed", "dry cleaning service"],
"Information Technology": [
"الواي فاي ما يشتغل", "الواي فاي يفصل", "الواي فاي بطيء", "النت ما يشتغل", "النت ما يفتح المواقع", "ما اقدر اتصل بالواي فاي", "ما اقدر اشبك على الشبكة", "كلمة سر الواي فاي غلط", "باسورد النت ما يشتغل", "الشبكة تفصل", "الاشارة ضعيفة", "مافي تغطية واي فاي", "الانترنت مقطوع", "الانترنت يفصل كل شوي", "النت يعلق", "النت بطيء مرة", "الكمبيوتر ما يشتغل", "اللابتوب ما يتصل بالشبكة", "الطابعة ما تطبع", "الطابعة عطلانة", "النظام معلق", "برنامج الفندق ما يفتح", "التطبيق ما يشتغل", "ما اقدر اسجل دخول للنظام", "نسيت كلمة المرور للنظام", "الايميل ما يرسل", "البريد ما يفتح", "الشاشة ما تعرض", "مشكلة في الكمبيوتر", "مشكلة في الشبكة", "wifi keeps disconnecting", "cannot connect to wifi", "wifi signal is weak", "internet keeps dropping", "internet is down", "cannot browse websites", "printer is not printing", "hotel system is down", "app keeps crashing", "cannot log into system", "email is not working", "computer is not working"],
"Parking": [
"ما حصلت موقف", "ما لقيت مكان للسيارة", "المواقف فل", "المواقف مليانة", "مافي مواقف", "ما فيه مواقف فاضية", "وين اوقف سيارتي", "وين المواقف", "الموقف بعيد", "الموقف محجوز", "سيارتي محجوزة", "سيارتي محبوسة بالموقف", "الفاليه تأخر", "تأخروا يجيبون السيارة", "ما جابوا سيارتي", "وين سيارتي", "مفتاح سيارتي ضاع عند الفاليه", "خدشوا سيارتي", "السيارة انصدمت بالمواقف", "صار ضرر للسيارة", "رسوم المواقف", "مواقف النزلاء", "عامل الفاليه ما يرد", "خدمة صف السيارات", "no available parking", "parking is full", "where can I park", "valet is taking too long", "my car has not been brought", "valet lost my key", "my car was scratched in parking", "parking attendant is not responding"],
"Guest Relations": [
"الخدمة سيئة", "الخدمه سيئه", "ما عجبني التعامل", "التعامل مو كويس", "تعاملهم سيء", "الموظفين تعاملهم سيء", "الموظف اسلوبه سيء", "الموظفة اسلوبها سيء", "موظف قليل ادب", "موظفة قليلة ادب", "ما احترموني", "ما اهتموا فيني", "ما احد ساعدني", "تجربتي في الفندق سيئة", "تجربة الاقامة سيئة", "مو راضي عن الفندق", "مو راضية عن الفندق", "انا غير راضي", "انا غير راضية", "ابغى اقدم شكوى", "ابغى اشتكي", "ابي ارفع شكوى", "ابغى اكلم المسؤول", "ابغى اكلم المدير", "ابي المدير", "ابغى تعويض", "احتاج اعتذار", "ما التزموا بوعدهم", "ما نفذوا اللي وعدوني فيه", "ما عجبني مستوى الخدمة", "الاطلالة مو عاجبتني", "الاطلالة سيئة", "الفيو مو حلو", "الغرفة ما تطل على المنظر المطلوب", "تجربة غير مرضية", "سياسة الفندق ما ناسبتني", "customer service was poor", "staff treated me badly", "staff were rude", "I want to make a complaint", "I want to speak to the manager", "I want compensation", "the hotel experience was disappointing", "not satisfied with my stay", "the view is disappointing", "guest experience issue"],
"Reservations": [
"ابغى احجز غرفة", "ابي احجز غرفة", "ابغى اسوي حجز", "ابي اسوي حجز", "ابغى اغير الحجز", "ابي اغير الحجز", "ابغى اعدل الحجز", "ابي اعدل الحجز", "ابغى الغي الحجز", "ابي الغي حجزي", "ابغى امدد الحجز", "ابي امدد الاقامة", "ابغى اقصر مدة الحجز", "تغيير تاريخ الحجز", "تعديل موعد الحجز", "تغيير اسم الحجز", "عدد النزلاء في الحجز", "اضافة شخص للحجز", "حذف شخص من الحجز", "نوع الغرفة في الحجز", "حجزت عن طريق الموقع", "حجزت اونلاين", "ما وصل تأكيد الحجز", "ما جاني رقم الحجز", "الحجز مو ظاهر", "الحجز غير مؤكد", "ما لقيت حجزي", "حجز مكرر", "حجزت مرتين", "حجزت تاريخ غلط", "حجزت غرفة غلط", "السعر في الحجز مختلف", "ابغى اتأكد من الحجز", "هل الحجز مؤكد", "توفر غرفة للحجز", "ابي اعرف الاسعار للحجز", "modify my reservation", "change booking dates", "extend my stay", "shorten my reservation", "add a guest to booking", "change guest name on booking", "booking confirmation missing", "reservation not showing", "duplicate reservation", "booked the wrong date", "wrong room type booked", "check my reservation", "room availability for booking"],
"Public Areas": [
"اللوبي وسخ", "اللوبي مو نظيف", "البهو وسخ", "الممر وسخ", "الممرات مو نظيفة", "المصعد وسخ", "الاسانسير مو نظيف", "الدرج وسخ", "السلم مو نظيف", "مدخل الفندق وسخ", "المدخل مو نظيف", "الحمام العام وسخ", "دورة المياه العامة وسخة", "دورات المياه العامة مو نظيفة", "حمام اللوبي وسخ", "ريحة في اللوبي", "ريحة في الممر", "سجاد اللوبي متسخ", "السجاد في الممر وسخ", "الكنب في اللوبي متسخ", "الجلسات العامة وسخة", "الانارة في الممر ضعيفة", "لمبات اللوبي ما تشتغل", "المصعد خربان في المناطق العامة", "المصعد متعطل", "المصلى مو نظيف", "مكان الصلاة وسخ", "منطقة الانتظار مو نظيفة", "اللوبي زحمة", "الممر مزدحم", "public areas are dirty", "lobby is not clean", "hotel entrance is dirty", "public restroom is dirty", "elevator is not clean", "stairs are dirty", "hallway smells bad", "lobby carpet is dirty", "public seating is dirty", "prayer room is dirty", "waiting area is dirty"],
"Other Services": [
"خدمة غير موجودة بالقائمة", "ما لقيت القسم المناسب", "طلب مختلف", "عندي طلب ثاني", "خدمة ثانية", "استفسار عن خدمات الفندق", "احتاج مساعدة عامة", "ابغى مساعدة بموضوع ثاني", "مشكلة ما تخص الاقسام", "طلب غير مصنف", "other hotel service", "service not listed", "general hotel inquiry", "miscellaneous request"]
}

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
    """Classify hotel complaints using broad bilingual phrase coverage.

    Specific phrases score more than short phrases. If two departments have
    comparable evidence, return Needs Review rather than guessing.
    """
    text = normalize_text(clean_complaint(complaint))
    if not text:
        return NEEDS_REVIEW

    # High-confidence colloquial forms that commonly appear in guest reports.
    priority_rules = {
        "Housekeeping": ["المناديل مافي في الغرفة", "المناديل ما فيه في الغرفة", "مافي مناديل في الغرفة", "ما فيه مناديل في الغرفة", "احتاج مناشف جديد", "احتاج مناشف جديدة", "ابغى مناشف جديدة", "ابي مناشف جديدة", "مناشف الغرفة ناقصة", "مناديل الغرفة ناقصة"],
        "Bell Desk": ["ما وصلت شنطي", "ما وصلت الشنط", "شنطي ما وصلت", "شنطتي ما وصلت", "الشنط ما وصلت", "الحقائب ما وصلت"],
        "Reservations": ["ابغى اغير حجزي", "ابي اغير حجزي", "ابغا اغير حجزي", "ابغى اعدل حجزي", "ابي اعدل حجزي", "ابغى اغير الحجز", "ابي اغير الحجز"],
        "Guest Relations": ["ابغى ارفع شكوى", "ابي ارفع شكوى", "ابغا ارفع شكوى", "ابغى اقدم شكوى", "ابي اقدم شكوى", "ابغى اشتكي", "ابي اشتكي"],
        "Food and Beverage": ["الطعام بارد", "الاكل بارد", "الوجبة باردة", "الغداء بارد", "العشاء بارد", "الفطور بارد"]
    }
    for department, phrases in priority_rules.items():
        if any(_contains_phrase(text, phrase) for phrase in phrases):
            return department

    scores = {d: 0.0 for d in DEPARTMENTS}
    matched = {d: [] for d in DEPARTMENTS}

    for department in DEPARTMENTS:
        phrases = set(DEPARTMENT_KEYWORDS.get(department, set()))
        phrases.update(normalize_text(x) for x in EXTRA_PHRASES.get(department, []))
        phrases.update(normalize_text(x) for x in STRONG_PHRASES.get(department, []))
        for phrase in phrases:
            if not phrase or not _contains_phrase(text, phrase):
                continue
            words = len(phrase.split())
            # Prefer a complete, specific phrase over a short keyword.
            weight = 1.0 + min(words, 6) * 0.8
            if phrase in {normalize_text(x) for x in STRONG_PHRASES.get(department, [])}:
                weight += 2.0
            scores[department] += weight
            matched[department].append(phrase)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_department, best_score = ranked[0]
    second_score = ranked[1][1]
    if best_score == 0:
        return NEEDS_REVIEW

    # One clear multiword phrase is enough; short isolated words are not.
    best_matches = matched[best_department]
    if not best_matches or max(len(x.split()) for x in best_matches) < 2:
        return NEEDS_REVIEW

    # Avoid guessing when two departments have similarly strong evidence.
    if second_score and best_score < second_score * 1.25:
        return NEEDS_REVIEW

    # Food delivered to a guest room belongs to Room Service, while dining
    # in the restaurant/buffet belongs to Food and Beverage.
    if any(_contains_phrase(text, x) for x in ["طلب للغرفة", "خدمة الغرف", "room service", "order to my room", "food delivery to room"]):
        if scores["Room Service"] >= scores["Food and Beverage"]:
            return "Room Service"

    # Cleaning of hotel-wide shared spaces is Public Areas, not housekeeping.
    if any(_contains_phrase(text, x) for x in ["اللوبي", "الممر", "المصعد", "الحمام العام", "public restroom", "hotel lobby", "hallway"]):
        if scores["Public Areas"] >= scores["Housekeeping"]:
            return "Public Areas"

    # A guest's missing luggage is Bell Desk; stolen luggage is Security.
    if any(_contains_phrase(text, x) for x in ["انسرقت شنطتي", "شنطتي انسرقت", "سرقوا شنطتي", "my luggage was stolen"]):
        return "Security"
    if any(_contains_phrase(text, x) for x in ["شنطي ما وصلت", "ما وصلت شنطي", "توصيل الشنط", "luggage delivery"]):
        return "Bell Desk"

    return best_department

def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}

def start_worker(db_path=None):
    # Compatibility with existing imports; no worker or external API is used.
    return None
