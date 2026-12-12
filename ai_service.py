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
"room cleaning","dirty room","unclean room","housekeeping","bathroom","bath room","bathroom cleaning","dirty bathroom","unclean bathroom","guest bathroom","private bathroom","toilet","toilet cleaning","dirty toilet",
"dirty toilet","dirty floor","dust","dirty mirror","dirty sink","towels","bath towel","bedsheet",
"pillowcase","blanket","pillow","toiletries","soap","shampoo","toilet paper","tissue","trash bin",
"bad smell","stained sheet","hair on floor","insects in room","cockroach","mosquito","room not cleaned",
"تنظيف الغرفة","نظافة الغرفة","الغرفة وسخة","الغرفة متسخة","الغرفة مو نظيفة","الحمام","حمام الغرفة","حمام","دورة المياه","دورة المياة","تنظيف الحمام","الحمام يحتاج تنظيف","الحمام مو نظيف","الحمام غير نظيف","الحمام وسخ","التواليت","المرحاض وسخ",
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
"cold room order","ordered dinner to my room","ordered food to my room",
"ordered a meal to my room","dinner to my room","food to my room","meal to my room",
"send dinner to my room","send food to my room","bring food to my room",
"waiting for my room order","room dining order",
"ordered dinner for room","dinner order for my room","meal delivery to my room",
"water request","ice request","coffee request","tea request","cutlery request",
"plate request","extra bed request","room supplies","delivery staff","order not delivered",
"الإشراف الداخلي","خدمة الغرف","طلب للغرفة","طلبات الغرفة","توصيل للغرفة","توصيل الطلب للغرفة",
"اطلب للغرفة","ابي اطلب للغرفة","ابغى اطلب للغرفة","طلب اكل للغرفة","طلب طعام للغرفة",
"طلب مشروب للغرفة","الطلب ما وصل","الطلب ما وصلني","الطلب ما جاني","الطلب ما وصل للغرفة",
"طلبت عشاء للغرفة","أطلب عشاء للغرفة","ابغى عشاء للغرفة","طلبت اكل للغرفة",
"طلبت الأكل لغرفتي","طلبت الطعام للغرفة","توصيل العشاء للغرفة",
"الطلب تأخر","الطلب تاخر","الطلب ناقص","ناقص من الطلب","الطلب غلط",
"وصلني طلب غلط","الاكل وصل بارد","توصيل متأخر",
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


# -------------------------------------------------------------
# Extended bilingual hotel vocabulary (Arabic, Saudi dialect,
# English synonyms, common spelling variants and complaint wording).
# These are deliberately broad phrase lists to reduce manual routing.
# -------------------------------------------------------------
EXTRA_SEEDS = {
"Food and Beverage": [
    "restaurant service","hotel restaurant","dining room","dining area","food service",
    "food and beverage","f and b","f&b","breakfast buffet","lunch buffet","dinner buffet",
    "buffet restaurant","restaurant staff","restaurant waiter","waitress","server",
    "food server","chef service","food preparation","food hygiene","food safety",
    "food contamination","food poisoning","stomach sick after food","undercooked food",
    "overcooked food","burnt food","salty food","bland food","tasteless food","bad food quality",
    "food smells bad","rotten food","expired food","moldy food","foreign object in food",
    "hair in food","insect in food","food portion too small","small portion","not enough food",
    "menu unavailable","menu options","no vegetarian option","vegan option","gluten free food",
    "allergen information","food allergy information","wrong dish","wrong meal at restaurant",
    "restaurant order wrong","restaurant order late","waited for food at restaurant",
    "restaurant table dirty","table not clean","dirty cutlery","dirty fork","dirty spoon",
    "dirty knife","dirty cup","dirty dishes","restaurant smell","restaurant too cold",
    "restaurant too hot","restaurant crowded","restaurant queue","restaurant reservation",
    "restaurant staff rude","waiter rude","slow restaurant service","restaurant bill incorrect",
    "restaurant charged twice","restaurant payment","restaurant opening hours",
    "المطعم سيء","خدمة المطعم","خدمات المطعم","قسم المطعم","قسم الأغذية والمشروبات",
    "قسم الاغذية والمشروبات","الأكل مو كويس","الاكل مو كويس","الأكل مو مستوي","الاكل مو مستوي",
    "الأكل مستوي زيادة","الأكل محروق","الاكل محروق","الأكل مالح","الاكل مالح","الأكل ماله طعم",
    "الأكل ماله نكهة","طعم الأكل سيء","طعم الاكل سيء","ريحة الأكل سيئة","ريحة الاكل سيئة",
    "الأكل ريحته غريبة","الاكل ريحته غريبة","الأكل منتهي","الاكل منتهي","الأكل فاسد",
    "لقيت شعر بالأكل","لقيت حشرة بالأكل","جاني تسمم من الأكل","تسمم غذائي","بطني تعورني من الأكل",
    "الوجبة صغيرة","الكمية قليلة","الكمية ما تكفي","الطلب في المطعم تأخر","طلب المطعم تأخر",
    "طلبت من المطعم","طلبت من البوفيه","البوفيه زحمة","البوفيه فاضي","البوفيه ناقص",
    "ما فيه خيارات نباتية","عندي حساسية من الطعام","حساسية أكل","معلومات الحساسية",
    "الطاولة مو نظيفة","الطاولة وسخة","الملاعق مو نظيفة","الأطباق مو نظيفة","الكاسات مو نظيفة",
    "الفاتورة في المطعم غلط","حاسبوني مرتين","النادل ما يرد","الويتر تأخر","خدمة المطعم بطيئة"
],
"Housekeeping": [
    "housekeeping department","room attendant","room attendant service","make up room",
    "make up my room","make up the room","clean my room","cleaning my room","room needs cleaning",
    "room was not cleaned","room has not been cleaned","room cleaning was missed",
    "daily room cleaning","scheduled room cleaning","deep cleaning","床 cleaning",
    "bed not made","bed making","change bed sheets","change sheets","fresh sheets",
    "fresh towels","replace towels","towel replacement","missing towels","no towels",
    "no bath mat","bath mat missing","dirty bath mat","dirty bedding","stained bedding",
    "dirty pillow","pillow smells","blanket dirty","duvet dirty","mattress dirty",
    "hair on bed","hair in bathroom","hair in shower","hair in sink","dusty furniture",
    "dust on furniture","dust on shelves","dirty wardrobe","dirty closet","dirty drawers",
    "dirty windows","dirty balcony","balcony cleaning","dirty carpet in room","stained carpet",
    "sticky floor","wet floor in room","room smells bad","smoking smell in room",
    "cigarette smell","bad odor in room","mold smell","musty smell","insects in bedroom",
    "bed bugs","bedbug","ants in room","flies in room","mosquitoes in room","cockroaches",
    "spider in room","pest in room","pest control in room","toilet paper missing",
    "tissues missing","soap missing","shampoo missing","conditioner missing","body wash missing",
    "shower gel missing","toiletries missing","amenities missing","water bottles missing",
    "tea bags missing","coffee sachets missing","cups missing","slippers missing",
    "bathrobe missing","hanger missing","extra pillow","extra blanket","extra towels",
    "trash not emptied","garbage not removed","bin not emptied","room service cleaning",
    "تنظيف","النظافة","النظافه","عامل النظافة","عاملة النظافة","عاملات النظافة",
    "موظف التدبير المنزلي","قسم التدبير المنزلي","الغرفة ما تنظفت","الغرفة لم تنظف",
    "ما نظفوا الغرفة","ما حد نظف الغرفة","نسوا ينظفون الغرفة","الغرفة تحتاج تنظيف",
    "ابغى تنظيف الغرفة","ابي تنظيف الغرفة","متى ينظفون الغرفة","تأخر تنظيف الغرفة",
    "ما غيروا الشراشف","الشراشف ما تغيرت","الملايات متسخة","المفرش متسخ","السرير مو مرتب",
    "المخدات وسخة","المخدة ريحتها","البطانية متسخة","المرتبة متسخة","فيه شعر بالسرير",
    "فيه شعر بالحمام","فيه شعر بالمغسلة","الغبار بكل مكان","الأثاث مغبر","الدواليب وسخة",
    "الشبابيك وسخة","البلكونة وسخة","السجاد متسخ","الأرض لزجة","الأرضية مبللة",
    "ريحة الغرفة كريهة","ريحة دخان بالغرفة","ريحة عفن","فيه حشرات بالغرفة","فيه نمل بالغرفة",
    "فيه ذباب بالغرفة","فيه بعوض بالغرفة","فيه صرصور بالغرفة","بق الفراش","حشرات في السرير",
    "مكافحة حشرات","ورق الحمام ناقص","المناديل ناقصة","الصابون ناقص","الشامبو ناقص",
    "الشاور جل ناقص","مستلزمات الحمام ناقصة","مستلزمات الغرفة ناقصة","ما فيه مناشف",
    "ما فيه فوط","المناشف ناقصة","الفوط ناقصة","ابغى مناشف زيادة","ابغى مخدة زيادة",
    "ابغى بطانية زيادة","ابغى شبشب","سلة المهملات مليانة","الزبالة ما انشالت",
    "ما فضوا سلة الزبالة","نظافة دورة المياه","نظافة التواليت","تنظيف دورة المياه"
],
"Maintenance": [
    "engineering","engineering department","technical issue","technical problem","repair request",
    "work order","facility repair","room equipment broken","equipment malfunction",
    "air conditioner broken","air conditioning broken","ac broken","ac not working",
    "air conditioner not working","air conditioning not working","ac is noisy","noisy air conditioner",
    "air conditioner leaking","ac leaking water","ac remote not working","thermostat broken",
    "temperature control broken","room too hot","room too cold","no cooling","no heating",
    "heating not working","fan not working","ventilation problem","poor ventilation",
    "electric problem","electrical fault","electrical issue","no electricity in room",
    "electricity keeps going off","power keeps tripping","breaker tripped","fuse blown",
    "socket not working","plug not working","outlet not working","usb port not working",
    "light not working","lights not working","bulb fused","flickering light","dark room",
    "bathroom light broken","water heater not working","no hot water","no cold water",
    "water pressure low","low water pressure","no water pressure","water not running",
    "tap dripping","faucet leaking","sink leaking","pipe leaking","ceiling leaking",
    "water coming from ceiling","water on floor","flooding in room","drain blocked",
    "sink blocked","shower drain blocked","toilet blocked","toilet clogged","toilet overflowing",
    "flush broken","flush not working","shower broken","shower head broken","shower temperature",
    "bathroom plumbing issue","door broken","door handle broken","door will not close",
    "door wont lock","lock broken","electronic lock not working","key card reader broken",
    "window will not close","window broken","glass cracked","curtain broken","curtain rail broken",
    "wardrobe door broken","drawer broken","desk broken","chair broken","bed broken",
    "bed frame broken","safe not working","room safe broken","mini fridge not working",
    "refrigerator not cooling","fridge noisy","television not working","tv not working",
    "tv has no signal","remote control broken","remote not working","hair dryer broken",
    "kettle not working","iron not working","telephone hardware broken","smoke detector beeping",
    "fire alarm fault","elevator broken","lift not working","escalator broken",
    "عطل فني","مشكلة فنية","قسم الصيانة","فني الصيانة","الصيانة ما جت","ما جاء الفني",
    "ما حد صلح","ما تصلحت المشكلة","ما انصلح العطل","طلب صيانة","بلاغ صيانة",
    "المكيف يطلع صوت","المكيف صوته عالي","المكيف يسرب ماء","المكيف ينقط موية",
    "ريموت المكيف خربان","الثرموستات خربان","درجة الحرارة ما تتغير","التبريد ضعيف",
    "التدفئة ما تشتغل","المروحة ما تشتغل","التهوية سيئة","مشكلة كهرباء","تماس كهربائي",
    "الكهرباء تفصل","الكهرباء تقطع","القاطع يفصل","الفيش ما يشتغل","مقبس الكهرباء خربان",
    "منفذ الشاحن ما يشتغل","اللمبات ما تشتغل","اللمبة تحترق","النور يطفي ويشتغل",
    "إنارة الحمام خربانة","سخان الماء خربان","ما فيه ماء حار","الماء بارد","ضغط الماء ضعيف",
    "الموية ضعيفة","ما فيه موية","الحنفية تنقط","الصنبور يسرب","المغسلة تسرب",
    "ماسورة تسرب","السقف يسرب","موية تنزل من السقف","الأرض غرقانة موية","فيضان بالغرفة",
    "البالوعة مسدودة","المصرف مسدود","المغسلة مسدودة","الدش مسدود","المرحاض مسدود",
    "الحمام يطفح","السيفون ما يشتغل","السيفون خربان","الشطاف خربان","رأس الدش مكسور",
    "باب الغرفة خربان","مقبض الباب مكسور","الباب ما يتسكر","الباب ما يقفل","القفل خربان",
    "قفل إلكتروني ما يشتغل","قارئ البطاقة خربان","الشباك ما يقفل","القزاز مكسور",
    "الستارة خربانة","سكة الستارة مكسورة","الدولاب مكسور","الدرج مكسور","الكرسي مكسور",
    "السرير مكسور","الخزنة ما تشتغل","الثلاجة ما تبرد","الثلاجة تصدر صوت","التلفزيون خربان",
    "التلفزيون ما يشتغل","ما فيه إشارة بالتلفزيون","الريموت خربان","الاستشوار خربان",
    "الغلاية ما تشتغل","كاشف الدخان يصفر","جرس الحريق فيه عطل","المصعد خربان"
],
"Reception": [
    "front office","front office department","guest check in","guest check-out","checkin","checkout",
    "check in process","check out process","arrival process","departure process","room allocation",
    "room assignment issue","room change","change my room","upgrade room","room upgrade",
    "early arrival","late departure","waiting for room","room not prepared","room unavailable",
    "reception queue","front desk queue","long wait at front desk","reception not answering",
    "staff at reception","receptionist attitude","reception staff attitude","rude receptionist",
    "key card not activated","key card does not work","room key not working","lost room key",
    "extra key card","billing at reception","hotel invoice","tax invoice","wrong invoice",
    "incorrect bill","billing dispute","charged incorrectly","charged extra","double charged",
    "payment declined","cash payment","card payment","credit card issue","refund request",
    "deposit refund","deposit not returned","security deposit","tourism tax","vat charge",
    "receipt request","need a receipt","need an invoice","guest registration","id registration",
    "passport registration","forgot id","waiting for manager at reception",
    "الفرونت ديسك","مكتب الاستقبال","كاونتر","كاونتر الفندق","موظفين الاستقبال",
    "موظفي الاستقبال","موظف الاستقبال ما يرد","الاستقبال ما يرد","الاستقبال زحمة",
    "طابور الاستقبال طويل","انتظرت عند الاستقبال","انتظار تسجيل الدخول","تأخر تسجيل الدخول",
    "تأخر تسجيل الخروج","ابغى اغير غرفتي","تغيير الغرفة من الاستقبال","ترقية الغرفة",
    "الغرفة غير جاهزة عند الوصول","ما جهزوا الغرفة","ما عطوني مفتاح","بطاقة الدخول ما تشتغل",
    "كرت الغرفة ما يفتح","مفتاح الغرفة ضاع","ابغى بطاقة إضافية","مشكلة في الفاتورة",
    "الفاتورة فيها خطأ","الفاتورة مو صحيحة","المبلغ المحسوب غلط","خصموا مني زيادة",
    "سحبوا المبلغ مرتين","الدفع ما تم","البطاقة البنكية مرفوضة","دفعت وما وصلني إيصال",
    "ابغى فاتورة ضريبية","ابغى إيصال","استرجاع التأمين","التأمين ما رجع",
    "مبلغ التأمين","ضريبة القيمة المضافة","رسوم إضافية","رسوم غير متوقعة",
    "تسجيل الهوية","تسجيل الجواز","نسيت هويتي","بيانات الحجز عند الاستقبال"
],
"Room Service": [
    "in room service","in-room service","in room order","room dining","dining in room",
    "food delivered to room","deliver food to my room","bring meal to room","send meal to room",
    "order food for room","order dinner for room","order breakfast to room","breakfast in room",
    "lunch in room","dinner in room","late food delivery","room food delivery late",
    "room service did not arrive","room service never came","room service not responding",
    "room service phone order","call room service","room service menu","room service menu missing",
    "room service menu request","room service price","room service charge","wrong room service bill",
    "food order to guest room","beverage to room","drinks to room","bottle of water to room",
    "extra water to room","ice bucket to room","coffee to room","tea to room","milk to room",
    "cutlery to room","fork to room","spoon to room","knife to room","plates to room",
    "napkins to room","cups to room","tray collection","collect food tray","remove food tray",
    "pick up dishes","collect dishes from room","extra bed to room","baby cot to room",
    "extra pillow delivery","extra blanket delivery","amenities delivery to room",
    "toiletries delivery to room","request delivery to room","room delivery request",
    "delivery person did not come","order incomplete","missing item in room order",
    "wrong item delivered to room","food arrived cold to room","food spilled during delivery",
    "طلب خدمة الغرف","خدمة طلبات الغرف","طلبات داخل الغرفة","طلب من خدمة الغرف",
    "ابغى اطلب خدمة غرف","ابي خدمة الغرف","ابغى خدمة الغرف","اتصلت خدمة الغرف",
    "دقيت على خدمة الغرف","خدمة الغرف ما ترد","ما يردون خدمة الغرف","طلبت فطور للغرفة",
    "طلبت غداء للغرفة","طلبت عشاء للغرفة","ابغى فطور بالغرفة","ابي غداء للغرفة",
    "ابغى وجبة للغرفة","وصلوا الأكل للغرفة","توصيل أكل للغرفة","توصيل وجبة للغرفة",
    "الأكل ما وصل للغرفة","العشاء ما وصل","الفطور ما وصل","الغداء ما وصل",
    "طلب الغرفة ما وصل","طلب الغرفة تأخر","خدمة الغرف تأخرت","تأخروا في التوصيل",
    "انتظر طلب الغرفة","انتظر الأكل","نسوا طلبي","ما جابوا طلبي","ما نفذوا طلب الغرفة",
    "الطلب ناقص من خدمة الغرف","ناقص صنف من الطلب","وصل طلب غير طلبي",
    "وصلوا لي طلب غلط","الأكل وصل بارد للغرفة","الطلب انكب","انسكب الأكل بالتوصيل",
    "قائمة خدمة الغرف","منيو خدمة الغرف","أسعار خدمة الغرف","فاتورة خدمة الغرف",
    "رسوم خدمة الغرف","موية للغرفة","ماء للغرفة","ثلج للغرفة","قهوة للغرفة",
    "شاي للغرفة","حليب للغرفة","ملاعق للغرفة","شوك للغرفة","صحون للغرفة",
    "أكواب للغرفة","مناديل للغرفة","استلام صينية الأكل","شيلوا صينية الأكل",
    "شيلوا الصحون من الغرفة","ابغى سرير أطفال للغرفة","ابغى سرير إضافي للغرفة",
    "ابغى مخدة للغرفة","ابغى بطانية للغرفة","توصيل مستلزمات الغرفة"
],
"Telephone and Central": [
    "operator desk","hotel telephone","telephone service","telephone department","call handling",
    "operator extension","dial extension","extension number","call the room","call reception from room",
    "outside call","international call","local call","long distance call","telephone charges",
    "phone charges","wrong phone charges","phone bill","telephone bill","wake-up service",
    "wake up service","scheduled wake up call","missed wake up call","no wake up call",
    "operator transferred wrong call","call transferred to wrong room","cannot reach operator",
    "operator line busy","operator line unavailable","operator disconnected","phone keeps ringing",
    "phone has no sound","phone has static","crackling phone","phone microphone not working",
    "phone speaker not working","phone buttons not working","phone display broken",
    "telephone cord broken","telephone handset broken","wrong number connected",
    "سنترال الفندق","قسم السنترال والاتصالات","قسم الاتصالات","موظف الاتصالات",
    "خدمة الاتصالات","خدمة السنترال","تحويلة الفندق","رقم التحويلة","التحويلة الداخلية",
    "أبغى أحول مكالمة","حولوني على رقم غلط","حولوا المكالمة غلط","ما اقدر اوصل للسنترال",
    "السنترال مشغول","خط السنترال مشغول","الاتصال الخارجي ما يشتغل","الاتصال الدولي ما يشتغل",
    "رسوم المكالمات","رسوم الهاتف","فاتورة الهاتف","فاتورة التلفون","خصموا مكالمات",
    "ابغى مكالمة ايقاظ","طلبت مكالمة ايقاظ","ما جتني مكالمة ايقاظ","ما صحوني",
    "الهاتف بدون صوت","التلفون فيه تشويش","صوت الهاتف مشوش","سماعة الهاتف خربانة",
    "ازرار التلفون ما تشتغل","شاشة الهاتف مكسورة","سلك الهاتف مقطوع","يوصلني رقم غلط"
],
"Bell Desk": [
    "bell service","bell staff","bell attendant","luggage assistance","baggage assistance",
    "porter assistance","porter did not arrive","bell boy did not arrive","luggage pick up",
    "collect my luggage","bring my luggage","bring my bags","send my bags to room",
    "bags not delivered","luggage not delivered","luggage arrived late","baggage arrived late",
    "luggage missing from room","lost suitcase","lost bag","damaged suitcase","broken suitcase",
    "luggage wheel broken","bag handle broken","luggage storage request","store my bags",
    "hold my luggage","keep luggage after checkout","luggage room","baggage room",
    "luggage tag","baggage ticket","luggage trolley request","need a luggage cart",
    "مكتب حمل الحقائب","قسم حمل الأمتعة","خدمة الأمتعة","خدمة الشنط","عامل البيل بوي",
    "البيل ديسك","موظف البيل ديسك","عامل الشنط","حمّال الحقائب","حمال الشنط",
    "ابغى احد يشيل الشنط","ابغى احد يجيب الشنط","جيبوا شنطي للغرفة","ودوا الشنط للغرفة",
    "الشنط ما وصلت","الحقائب ما وصلت","تأخروا في الشنط","تأخر توصيل الشنط",
    "ما استلمت شنطي","شنطي ضاعت","شنطتي ضاعت بالفندق","شنطتي مكسورة",
    "عجلة الشنطة مكسورة","يد الشنطة مكسورة","ابغى احفظ الشنط","تخزين الشنط بعد الخروج",
    "حفظ الأمتعة بعد تسجيل الخروج","غرفة الأمتعة","عربة حمل الشنط","عربة الحقائب"
],
"Security": [
    "hotel security department","security incident","security issue","security concern","security staff",
    "security response","security did not respond","emergency","urgent safety issue","immediate danger",
    "fire emergency","fire in room","smoke in room","smoke in hallway","burning smell","gas smell",
    "gas leak","explosion risk","emergency exit blocked","fire exit blocked","fire extinguisher",
    "fire alarm","alarm sounding","evacuation","evacuate hotel","person trapped","someone injured",
    "medical emergency","ambulance needed","police needed","suspicious activity","suspicious package",
    "unauthorized person","stranger entered room","someone entered my room","room entered without permission",
    "privacy breach","someone watching room","harassment by guest","harassed by staff",
    "threatened by guest","physical fight","physical assault","verbal threat","stolen phone",
    "stolen wallet","stolen passport","stolen money","missing valuables","room break in",
    "door forced open","damage to personal property","noise disturbance at night",
    "حالة طارئة","حالة طوارئ","طارئ","خطر مباشر","فيه خطر","خطر على السلامة",
    "الأمن","قسم الأمن","أمن الفندق","الأمن والسلامة","موظف الأمن","حارس الأمن",
    "احتاج الأمن","ابغى الأمن","اتصلوا بالأمن","الأمن ما استجاب","الأمن ما جاء",
    "حريق","فيه حريق","ريحة حريق","ريحة دخان","دخان بالغرفة","دخان بالممر",
    "ريحة غاز","تسرب غاز","مخرج الطوارئ مسدود","باب الطوارئ مقفل","طفاية الحريق",
    "جرس الإنذار","إنذار الحريق","إخلاء الفندق","إخلاء المبنى","شخص محتجز",
    "شخص مصاب","فيه إصابة","احتاج إسعاف","اتصلوا بالإسعاف","احتاج الشرطة",
    "شخص غريب دخل الغرفة","دخلوا غرفتي بدون إذن","دخول الغرفة بدون إذني",
    "انتهاك خصوصية","أحد يراقب الغرفة","تحرش من نزيل","تحرش من موظف",
    "هددني شخص","تهديد من نزيل","مضاربة في الفندق","اعتداء جسدي","سرقة جوال",
    "سرقة محفظة","سرقة جواز","سرقة فلوس","سرقة أغراض","اقتحام الغرفة",
    "كسروا باب الغرفة","إتلاف أغراضي","ازعاج وتهديد في الليل"
],
"Laundry": [
    "laundry department","guest laundry","hotel laundry","laundry pickup","laundry collection service",
    "laundry return","laundry returned late","laundry not returned","laundry missing","laundry lost",
    "clothes lost by laundry","clothes damaged by laundry","clothes torn","clothes burned",
    "clothes shrunk","clothes discolored","clothes faded","clothes stained after washing",
    "wrong laundry returned","mixed up laundry","missing shirt","missing trousers","missing dress",
    "missing abaya","missing thobe","missing uniform","dry cleaner","dry cleaning service",
    "laundry price list","laundry form","laundry bag missing","express laundry","same day laundry",
    "urgent laundry","ironing service","pressing service","folding clothes","laundry took too long",
    "قسم المغسلة","قسم الغسيل","المغسلة","مغسلة الفندق","خدمة غسيل الملابس",
    "استلام الغسيل","استلام الملابس","توصيل الغسيل","تسليم الملابس","الغسيل ما رجع",
    "ملابسي ما رجعت","ملابسي ضاعت بالمغسلة","ضاع قميصي","ضاعت عبايتي","ضاع ثوبي",
    "ملابسي انكمشت","ملابسي خربت بالغسيل","الملابس انقطعت","الملابس احترقت",
    "الملابس تغير لونها","بقع بعد الغسيل","رجعوا ملابس غلط","خلطوا ملابسي",
    "ناقص قطعة من الغسيل","قطعة ملابس مفقودة","تنظيف جاف","غسيل جاف","كي الملابس",
    "كوي الملابس","كي الثوب","كي العباية","قائمة أسعار المغسلة","فاتورة المغسلة",
    "كيس الغسيل مفقود","غسيل مستعجل","غسيل بنفس اليوم","تأخر الغسيل","المغسلة تأخرت"
],
"Information Technology": [
    "it department","information technology department","technical support","help desk","internet access",
    "wifi connection","wi-fi connection","wireless internet","wifi password","wifi login","wifi sign in",
    "cannot connect to wifi","unable to connect wifi","wifi keeps disconnecting","wifi disconnects",
    "slow wifi","weak wifi signal","no wifi signal","internet outage","internet is down",
    "internet keeps disconnecting","slow internet","no internet access","network is down",
    "network connection","network password","login problem","cannot log in","account locked",
    "website not loading","hotel app not working","mobile app issue","tv casting not working",
    "screen casting","smart tv connection","business center computer","printer not working",
    "printing problem","computer not working","keyboard not working","mouse not working",
    "email not working","email access","digital key not working","online check in problem",
    "payment terminal offline","pos system down","system outage","software error","system error",
    "قسم تقنية المعلومات","تقنية المعلومات","الدعم الفني","دعم تقني","الانترنت","الإنترنت",
    "الواي فاي","الوايفاي","شبكة الواي فاي","شبكة الفندق","كلمة مرور الواي فاي",
    "باسورد الواي فاي","ما اقدر اشبك على الواي فاي","ما يرضى يتصل بالواي فاي",
    "الواي فاي يفصل","الواي فاي بطيء","النت بطيء","الانترنت بطيء","ما فيه نت",
    "النت مقطوع","الشبكة مقطوعة","الشبكة ضعيفة","ما فيه شبكة","مشكلة تسجيل الدخول",
    "ما اقدر اسجل دخول","الحساب مقفل","تطبيق الفندق ما يشتغل","موقع الفندق ما يفتح",
    "ربط الجوال بالتلفزيون","خاصية العرض ما تشتغل","كمبيوتر مركز الأعمال خربان",
    "الطابعة ما تشتغل","مشكلة طباعة","الكمبيوتر ما يشتغل","الكيبورد خربان",
    "الماوس ما يشتغل","البريد الإلكتروني ما يشتغل","المفتاح الرقمي ما يشتغل",
    "جهاز الدفع غير متصل","نظام الفندق متوقف","خطأ في النظام","مشكلة بالنظام"
],
"Parking": [
    "parking department","hotel car park","car park","parking garage","parking lot","parking area",
    "parking attendant","valet service","valet staff","valet ticket","valet claim ticket",
    "car pickup","car collection","retrieve my car","bring my car","car not ready",
    "car retrieval delayed","valet took too long","car keys missing","lost car key",
    "car damaged in parking","scratched car","dent in car","car window damaged",
    "car moved without permission","wrong car returned","parking fee dispute","parking charge",
    "parking ticket lost","no parking available","parking full","blocked parking space",
    "another car blocking mine","car blocked in","parking entrance blocked","parking exit blocked",
    "قسم مواقف السيارات","مواقف الفندق","موقف الفندق","مواقف النزلاء","مواقف السيارات",
    "موقف السيارة","مواقف تحت الأرض","مواقف القبو","الفاليه","خدمة الفاليه",
    "خدمة صف السيارات","موظف الفاليه","عامل الفاليه","تذكرة الفاليه","تذكرة المواقف ضاعت",
    "ابغى سيارتي","جيبوا سيارتي","استلام السيارة","تسليم السيارة","تأخروا في سيارتي",
    "السيارة ما جهزت","السيارة ما وصلت","مفتاح السيارة ضاع","مفتاح سيارتي مفقود",
    "السيارة انخدشت بالمواقف","خدشوا سيارتي","صدموا سيارتي","السيارة انضربت",
    "حركوا سيارتي بدون إذن","رجعوا لي سيارة غلط","رسوم المواقف غلط","حاسبوني على المواقف",
    "ما فيه مواقف","المواقف فل","المواقف ممتلئة","ما لقيت موقف","فيه سيارة حاجزة علي",
    "سيارتي محجوبة","مدخل المواقف مسدود","مخرج المواقف مسدود"
],
"Guest Relations": [
    "guest experience team","guest relations department","customer relations","guest service manager",
    "duty manager","hotel manager","general manager","supervisor request","complaint handling",
    "complaint follow up","follow up on complaint","no one followed up","no response to complaint",
    "complaint unresolved","issue not resolved","same issue again","repeated complaint",
    "poor customer service","disrespectful staff","staff was rude","staff shouted at me",
    "staff ignored me","staff refused to help","staff unhelpful","unprofessional behavior",
    "discrimination","unfair treatment","unpleasant experience","disappointing stay",
    "bad hotel experience","not happy with stay","not satisfied with hotel","request compensation",
    "request apology","formal complaint","escalate complaint","speak with supervisor",
    "speak with hotel manager","complaint department","guest feedback","suggestion",
    "اقتراح للإدارة","ملاحظات على الفندق","ملاحظة عامة","شكوى على الفندق","شكوى للإدارة",
    "العلاقات العامة للنزلاء","علاقات النزلاء","قسم علاقات النزلاء","خدمة العملاء",
    "تجربة الإقامة سيئة","إقامتي سيئة","تجربتي في الفندق سيئة","مو راضي عن الفندق",
    "مو راضية عن الفندق","غير راضي عن الإقامة","غير راضية عن الإقامة","ما انبسطت بالإقامة",
    "الخدمة ما عجبتني","تعامل الموظفين سيء","الموظفين ما يحترمون","الموظف رفع صوته",
    "الموظف صرخ علي","الموظف تجاهلني","رفضوا يساعدوني","ما ساعدوني","تعامل غير لائق",
    "تصرف غير مهني","تمييز في المعاملة","معاملة غير عادلة","تجربة غير مرضية",
    "أبغى أشتكي","ابي ارفع شكوى","أبغى أتكلم مع المسؤول","ابغى اكلم المشرف",
    "ابغى المدير المناوب","ابغى مدير الفندق","ارفعوا الشكوى للإدارة","تابعوا شكواي",
    "ما احد تابع الشكوى","ما ردوا على شكواي","الشكوى ما انحلت","المشكلة ما انحلت",
    "نفس المشكلة تكررت","ابغى تعويض عن التجربة","أطلب اعتذار","شكوى رسمية"
],
"Reservations": [
    "reservation department","booking department","booking team","reservation agent","booking agent",
    "room availability","available rooms","room type availability","booking confirmation email",
    "confirmation not received","booking not showing","booking missing","booking disappeared",
    "booking modification","modify my booking","change booking dates","change arrival date",
    "change departure date","change guest name","add guest to booking","remove guest from booking",
    "cancel my reservation","cancel my booking","refund for cancellation","non refundable booking",
    "booking cancellation policy","late cancellation","no show fee","booking fee","rate mismatch",
    "price changed after booking","wrong room type booked","wrong dates booked","wrong number of nights",
    "duplicate reservation","double reservation","overbooked hotel","booking through website",
    "booking through app","booking through travel agent","third party booking","online travel agency",
    "booking.com reservation","reservation under different name","special request in booking",
    "connecting rooms request","adjacent rooms request","حجوزات الفندق","قسم الحجوزات","موظف الحجوزات",
    "موظفة الحجوزات","تأكيد حجز الفندق","تأكيد الحجز ما وصل","ما وصل تأكيد الحجز",
    "الحجز مو ظاهر","الحجز غير موجود بالنظام","حجزي اختفى","تعديل حجزي","ابغى اعدل الحجز",
    "ابي اغير تاريخ الحجز","تغيير تاريخ الوصول","تغيير تاريخ المغادرة","تغيير اسم الحجز",
    "اضافة شخص للحجز","إضافة نزيل للحجز","حذف شخص من الحجز","الغاء حجزي","أبغى ألغي الحجز",
    "رسوم إلغاء الحجز","سياسة إلغاء الحجز","رسوم عدم الحضور","رسوم الحجز",
    "السعر تغير بعد الحجز","سعر الحجز مختلف","حجزت غرفة غلط","حجزت تاريخ غلط",
    "عدد الليالي غلط","حجز مكرر بالفندق","حجزين بنفس الاسم","الفندق فل رغم الحجز",
    "حجز عن طريق الموقع","حجز عن طريق التطبيق","حجز عن طريق مكتب سياحة",
    "حجز من طرف ثالث","الحجز باسم شخص ثاني","طلب خاص في الحجز","غرف متصلة",
    "غرف جنب بعض","ابغى غرفتين جنب بعض"
],
"Public Areas": [
    "public facilities","public space","common spaces","hotel common areas","hotel entrance area",
    "main entrance","lobby area","reception lobby","waiting lounge","guest lounge","public lounge",
    "public corridor","hotel corridor","hallway cleaning","corridor dirty","elevator cleaning",
    "elevator out of order","lift out of order","elevator smell","elevator dirty","stairs dirty",
    "staircase dirty","public restroom cleaning","public toilet cleaning","public bathroom cleaning",
    "public washroom","public washrooms","prayer room cleaning","mosque area","hotel prayer room",
    "public seating area","lobby sofa","lobby chairs","public carpet cleaning","public floor dirty",
    "public area lighting","entrance lighting","public area air conditioning","lobby too hot",
    "lobby too cold","public area smell","public area noise","waiting area dirty",
    "الاماكن العامة","الأماكن العامة","المناطق العامة","المرافق المشتركة","المرافق العامة للفندق",
    "المدخل الرئيسي","مدخل الفندق متسخ","اللوبي متسخ","البهو متسخ","صالة الانتظار",
    "منطقة الانتظار متسخة","جلسات اللوبي","كنب اللوبي متسخ","كراسي اللوبي متسخة",
    "الممر متسخ","الممرات متسخة","الممر يحتاج تنظيف","المصعد لا يعمل","المصعد متسخ",
    "الاسانسير متسخ","ريحة المصعد","السلالم متسخة","الدرج متسخ","تنظيف دورات المياه العامة",
    "الحمامات العامة تحتاج تنظيف","حمام اللوبي","حمام عام متسخ","دورة مياه عامة متسخة",
    "المصلى متسخ","تنظيف المصلى","مكان الصلاة متسخ","سجاد اللوبي متسخ","أرضية اللوبي متسخة",
    "إنارة المدخل ضعيفة","إضاءة الممر ضعيفة","المناطق العامة حارة","اللوبي حار",
    "اللوبي بارد","ريحة الأماكن العامة","ازعاج في اللوبي","منطقة الانتظار غير نظيفة"
],
"Other Services": [
    "general hotel inquiry","general hotel request","miscellaneous request","unclassified request",
    "service not available in list","not sure which department","unknown department",
    "general assistance","general help","information request","directions inside hotel",
    "hotel information","lost and found general","general feedback","other complaint",
    "استفسار عن الفندق","معلومات عن الفندق","طلب مساعدة عامة","مساعدة عامة","خدمات متنوعة",
    "خدمات مختلفة","طلب غير مصنف","ما اعرف القسم","ما اعرف الجهة","القسم غير موجود بالقائمة",
    "خدمة غير مدرجة","طلب غير موجود بالقائمة","معلومات عامة عن الفندق","استفسار عام عن الخدمات",
    "مساعدة داخل الفندق","اتجاهات داخل الفندق","وين الاقي","كيف اوصل الى","مفقودات عامة",
    "اقتراح عام","ملاحظة عامة غير محددة"
]
}

for _department, _phrases in EXTRA_SEEDS.items():
    SEEDS[_department].extend(_phrases)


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
        "ordered dinner to my room", "ordered food to my room",
        "dinner to my room", "food to my room",
        "الطلب ما وصل", "طلبت عشاء للغرفة", "طلبت اكل للغرفة",
        "توصيل الطلب للغرفة", "طلب للغرفة"],
    "Telephone and Central": ["telephone operator", "hotel operator",
        "switchboard", "call transfer", "موظف السنترال", "الأوبريتر",
        "تحويل المكالمة", "الهاتف لا يعمل"],
    "Bell Desk": ["luggage delivery", "baggage storage", "bell desk",
        "حمل الحقائب", "توصيل الشنط", "تخزين الحقائب"],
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


# Additional high-confidence phrase triggers for common guest requests.
EXTRA_STRONG_PHRASES = {
    "Food and Beverage": [
        "food poisoning", "hair in food", "food allergy", "restaurant bill incorrect",
        "تسمم غذائي", "لقيت شعر بالأكل", "حساسية أكل", "الفاتورة في المطعم غلط"
    ],
    "Housekeeping": [
        "room was not cleaned", "room has not been cleaned", "bed sheets",
        "dirty bathroom", "no towels", "room needs cleaning",
        "الغرفة ما تنظفت", "ما نظفوا الغرفة", "الحمام يحتاج تنظيف", "ما فيه مناشف"
    ],
    "Maintenance": [
        "air conditioner not working", "no hot water", "water leaking from ceiling",
        "power outage", "toilet overflowing", "door will not close",
        "المكيف ما يشتغل", "ما فيه ماء حار", "موية تنزل من السقف",
        "انقطاع الكهرباء", "الحمام يطفح", "الباب ما يقفل"
    ],
    "Reception": [
        "check in process", "wrong invoice", "charged twice", "key card does not work",
        "تسجيل الدخول", "الفاتورة فيها خطأ", "سحبوا المبلغ مرتين", "كرت الغرفة ما يفتح"
    ],
    "Room Service": [
        "ordered dinner to my room", "food delivered to room", "room service did not arrive",
        "طلبت عشاء للغرفة", "طلبت فطور للغرفة", "الأكل ما وصل للغرفة",
        "توصيل أكل للغرفة", "خدمة الغرف تأخرت"
    ],
    "Telephone and Central": [
        "telephone operator", "wake up call", "phone has no sound",
        "موظف السنترال", "مكالمة ايقاظ", "الهاتف بدون صوت"
    ],
    "Bell Desk": [
        "luggage delivery", "bring my luggage", "luggage storage",
        "توصيل الشنط", "جيبوا شنطي للغرفة", "تخزين الشنط"
    ],
    "Security": [
        "fire emergency", "medical emergency", "unauthorized person",
        "someone entered my room", "حالة طوارئ", "فيه حريق", "احتاج إسعاف",
        "دخلوا غرفتي بدون إذن", "سرقة", "تحرش"
    ],
    "Laundry": [
        "clothes not returned", "dry cleaning service", "clothes damaged by laundry",
        "ملابسي ما رجعت", "ملابسي ضاعت بالمغسلة", "تنظيف جاف"
    ],
    "Information Technology": [
        "wifi keeps disconnecting", "no internet access", "printer not working",
        "الواي فاي يفصل", "ما فيه نت", "الطابعة ما تشتغل"
    ],
    "Parking": [
        "valet service", "retrieve my car", "car damaged in parking",
        "خدمة الفاليه", "جيبوا سيارتي", "السيارة انخدشت بالمواقف"
    ],
    "Guest Relations": [
        "speak with hotel manager", "complaint unresolved", "request compensation",
        "ابغى مدير الفندق", "الشكوى ما انحلت", "أبغى تعويض عن التجربة"
    ],
    "Reservations": [
        "booking confirmation email", "cancel my reservation", "change booking dates",
        "تأكيد الحجز ما وصل", "الغاء حجزي", "تغيير تاريخ الحجز"
    ],
    "Public Areas": [
        "hotel lobby", "public restroom cleaning", "elevator dirty",
        "اللوبي متسخ", "تنظيف دورات المياه العامة", "المصعد متسخ"
    ],
}

for _department, _phrases in EXTRA_STRONG_PHRASES.items():
    STRONG_PHRASES.setdefault(_department, []).extend(_phrases)


EXTRA_STRONG_PHRASES["Maintenance"].extend([
    "air conditioner is leaking water", "air conditioning is not cooling",
    "air conditioner is not cooling", "ac is not cooling", "ac is leaking",
    "water leaking from air conditioner", "room is too hot",
    "the room is very hot", "no hot water", "water is leaking",
    "المكيف يسرب موية", "المكيف يسرب ماء", "المكيف ما يبرد",
    "المكيف ما يشتغل", "المكيف يطلع موية", "الغرفة حارة مرة",
    "الغرفة حارة جدا", "الموية تسرب", "فيه تسريب موية"
])
EXTRA_STRONG_PHRASES["Room Service"].extend([
    "ordered breakfast to my room", "ordered lunch to my room",
    "ordered dinner to my room", "breakfast to my room",
    "food to my room", "meal to my room", "room service order",
    "my room service order", "room service has not arrived",
    "room service never arrived", "food order to my room",
    "طلبت فطور للغرفة", "طلبت غداء للغرفة", "طلبت عشاء للغرفة",
    "الأكل ما وصل للغرفة", "طلب الغرفة ما وصل", "خدمة الغرف تأخرت"
])
EXTRA_STRONG_PHRASES["Bell Desk"].extend([
    "my luggage has not been delivered", "luggage has not been delivered",
    "bring my luggage to my room", "bring my bags to my room",
    "send my luggage to my room", "my bags have not arrived",
    "luggage delivery", "baggage delivery",
    "شنطي ما وصلت", "الشنط ما وصلت", "جيبوا شنطي للغرفة",
    "توصيل الشنط للغرفة", "ابغى احد يجيب الشنط"
])
EXTRA_STRONG_PHRASES["Security"].extend([
    "there is smoke in the hallway", "smell gas in the hallway",
    "i smell gas", "smoke in the hallway", "fire in the hotel",
    "there is a fire", "someone entered my room",
    "medical emergency", "immediate danger",
    "فيه دخان بالممر", "ريحة غاز بالممر", "اشم ريحة غاز",
    "فيه حريق", "حالة طارئة", "خطر مباشر"
])
EXTRA_STRONG_PHRASES["Laundry"].extend([
    "clothes were not returned by the laundry", "clothes not returned",
    "my clothes were not returned", "laundry has not returned my clothes",
    "clothes are missing from laundry", "laundry lost my clothes",
    "ملابسي ما رجعت من المغسلة", "المغسلة ما رجعت ملابسي",
    "ملابسي ضاعت بالمغسلة", "الغسيل ما رجع"
])
EXTRA_STRONG_PHRASES["Reception"].extend([
    "the receptionist charged me twice", "reception charged me twice",
    "charged twice at reception", "wrong bill at reception",
    "key card does not work", "cannot check in",
    "موظف الاستقبال خصم مني مرتين", "الاستقبال خصموا مني مرتين",
    "حاسبوني مرتين عند الاستقبال", "الفاتورة غلط عند الاستقبال"
])
EXTRA_STRONG_PHRASES["Public Areas"].extend([
    "the public elevator is dirty", "public elevator dirty",
    "elevator in the lobby is dirty", "public restroom is dirty",
    "the hotel lobby is dirty", "the hallway is dirty",
    "المصعد العام متسخ", "مصعد اللوبي متسخ", "اللوبي متسخ",
    "الممر العام متسخ", "دورة المياه العامة متسخة"
])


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
                scores[department] += 3.0 if words >= 3 else 2.0 if words == 2 else 1.6
        for phrase in STRONG_PHRASES.get(department, []):
            if _contains_phrase(text, phrase):
                scores[department] += 5.0
    return scores

def classify_department(complaint, language="Arabic"):
    # Context-first bathroom routing in both English and Arabic.
    text = normalize_text(clean_complaint(complaint))
    if not text:
        return NEEDS_REVIEW

    # High-confidence routing rules for phrases that overlap departments.
    room_delivery_terms = [
        "ordered breakfast to my room", "ordered lunch to my room",
        "ordered dinner to my room", "breakfast to my room",
        "food to my room", "meal to my room", "food delivered to room",
        "order food for room", "room service order", "room service did not arrive",
        "room service never arrived", "my room service order",
        "طلبت فطور للغرفة", "طلبت غداء للغرفة", "طلبت عشاء للغرفة",
        "طلبت اكل للغرفة", "طلبت الطعام للغرفة", "الأكل ما وصل للغرفة",
        "الطلب ما وصل للغرفة", "طلب الغرفة ما وصل", "خدمة الغرف تأخرت",
        "توصيل الطلب للغرفة", "توصيل أكل للغرفة"
    ]
    if any(_contains_phrase(text, term) for term in room_delivery_terms):
        return "Room Service"

    maintenance_air_terms = [
        "air conditioner is leaking water", "air conditioning is not cooling",
        "air conditioner is not cooling", "ac is not cooling", "ac is leaking",
        "water leaking from air conditioner", "المكيف يسرب موية",
        "المكيف يسرب ماء", "المكيف ما يبرد", "المكيف ما يشتغل",
        "المكيف يطلع موية", "تهريب من المكيف"
    ]
    if any(_contains_phrase(text, term) for term in maintenance_air_terms):
        return "Maintenance"

    urgent_security_terms = [
        "there is smoke in the hallway", "smoke in the hallway",
        "i smell gas", "smell gas in the hallway", "fire in the hotel",
        "there is a fire", "medical emergency", "immediate danger",
        "فيه دخان بالممر", "ريحة غاز بالممر", "اشم ريحة غاز",
        "فيه حريق", "حالة طارئة", "خطر مباشر"
    ]
    if any(_contains_phrase(text, term) for term in urgent_security_terms):
        return "Security"

    public_terms = [
        "public bathroom", "public toilet", "public restroom",
        "حمام عام", "الحمامات العامة", "دورات المياه العامة",
        "دورة المياه العامة", "حمامات عامة"
    ]
    if any(_contains_phrase(text, term) for term in public_terms):
        return "Public Areas"

    repair_terms = [
        "bathroom leak", "water leaking in bathroom", "blocked bathroom drain",
        "blocked toilet", "toilet is blocked", "broken toilet flush",
        "toilet flush not working", "broken shower", "shower not working",
        "bathroom plumbing", "تسريب الحمام", "تهريب في الحمام",
        "انسداد الحمام", "الحمام مسدود", "انسداد المرحاض",
        "السيفون خربان", "السيفون لا يعمل", "الشاور خربان",
        "الدش لا يعمل", "مشكلة سباكة في الحمام", "موية تسرب من الحمام"
    ]
    if any(_contains_phrase(text, term) for term in repair_terms):
        return "Maintenance"

    housekeeping_terms = [
        "bathroom", "bath room", "toilet", "guest bathroom",
        "private bathroom", "dirty bathroom", "unclean bathroom",
        "bathroom cleaning", "حمام", "الحمام", "حمام الغرفة",
        "دورة المياه", "دورة المياة", "التواليت", "المرحاض"
    ]
    if any(_contains_phrase(text, term) for term in housekeeping_terms):
        return "Housekeeping"

    if not complaint or not str(complaint).strip():
        return NEEDS_REVIEW

    scores = get_department_scores(complaint)
    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    best_department, best_score = ranked[0]
    second_score = ranked[1][1]

    if best_score < 1.5:
        return NEEDS_REVIEW

    # Ambiguous complaints go to the manager rather than being guessed.
    if second_score > 0 and (best_score - second_score) < 1.5:
        return NEEDS_REVIEW

    return best_department

def analyze_complaint(complaint, language="Arabic"):
    return {"department": classify_department(complaint, language)}

def start_worker(db_path=None):
    # Compatibility with existing imports; no worker or external API is used.
    return None
