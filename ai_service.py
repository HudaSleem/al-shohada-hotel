# I imported re to handle text patterns such as removing contact details,
# cleaning punctuation, and replacing spelling variations in guest complaints.
import re

# This library helps standardize Unicode text so similar characters
# are represented consistently before the complaint reaches the AI model.
import unicodedata

# lru_cache stores the loaded classifier so the model does not need
# to be initialized again for every complaint, which saves processing time.
from functools import lru_cache

# Hugging Face pipeline provides a convenient interface to use a pretrained
# zero-shot classification model without implementing the model architecture.
from transformers import pipeline


# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Model
# Supports Arabic and English complaints
# =========================================================

# This is the pretrained multilingual model used to compare complaint text
# with department descriptions and predict the most relevant hotel department.
MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

# A shared status for complaints that do not contain enough information
# to be assigned confidently to a specific department.
NEEDS_REVIEW = "Needs Review"

# These are the departments that the application can return as classification
# results. Housekeeping is included separately from Maintenance because
# cleaning and room tidiness are different responsibilities from technical repair.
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

# Department descriptions give the zero-shot model more context than department
# names alone. They explain the services and complaint types handled by each team,
# helping the model distinguish departments with overlapping hotel-related terms.
DEPARTMENT_LABELS = {
    # Maintenance covers faults and physical repairs, such as equipment,
    # electrical, air-conditioning, and plumbing problems.
    # The description also clarifies that routine cleaning and tidiness
    # are not Maintenance responsibilities.
    "Maintenance": (
        "technical faults, broken equipment and repair problems "
        "inside hotel rooms and bathrooms, "
        "air conditioner not cooling or not working, "
        "water leaking from pipes, ceiling or plumbing, "
        "broken or blocked toilet, faulty shower, "
        "broken sink, electrical problems, "
        "lights not working, damaged doors and locks, "
        "equipment replacement and technical repairs. "
        "This department handles faults and physical repairs, "
        "not room cleaning, dust removal, bed making, "
        "changing dirty sheets or general room tidiness"
    ),

    # Housekeeping is described through cleanliness, room arrangement,
    # changing linen, and cleaning guest rooms and bathrooms.
    # The contrast with technical faults helps prevent cleaning complaints
    # from being classified as Maintenance.
    "Housekeeping": (
        "hotel room cleaning, bathroom cleaning, "
        "dirty toilet that needs cleaning, dirty floors, "
        "dust on furniture, dirty mirrors, "
        "dirty sheets and bed linen, making beds, "
        "changing used towels, cleaning the room, "
        "room tidiness, housekeeping cleaning requests "
        "and maintaining room cleanliness. "
        "This department handles cleanliness and tidiness, "
        "not broken air conditioners, plumbing faults, "
        "water leaks, electrical failures or equipment repairs"
    ),

    # Reception includes front desk procedures such as arrival, departure,
    # registration, room keys, bills, and payment-related issues.
    "Reception": (
        "hotel reception and front desk services, "
        "check in, check out, room keys, guest registration, "
        "payment problems, hotel bills and reception procedures"
    ),

    # Parking covers vehicle access, parking availability, and valet services.
    "Parking": (
        "hotel parking services, unavailable parking spaces, "
        "parking access, vehicle entry, valet parking "
        "and problems finding a parking space"
    ),

    # Food and Beverage includes restaurant dining, food quality,
    # buffet service, cleanliness, and restaurant staff service.
    "Food and Beverage": (
        "food quality and dining in the hotel restaurant, "
        "buffet, breakfast, lunch, dinner, spoiled food, "
        "cold food, restaurant cleanliness, food taste "
        "and restaurant staff service"
    ),

    # Room Service covers requests and deliveries made directly to guest rooms,
    # including food orders and room supplies.
    "Room Service": (
        "delivering food orders to the guest room, "
        "room service requests, missing towels, pillows, "
        "blankets, bottled water, room amenities, "
        "room cleaning requests and missing room supplies"
    ),

    # Telephone and Central handles room phone issues, operator services,
    # wake-up calls, and communication through the hotel telephone system.
    "Telephone and Central": (
        "hotel room telephone not working, "
        "operator services, central telephone calls, "
        "unanswered calls, wake up calls "
        "and telephone communication problems"
    ),

    # Bell Desk is responsible for guest luggage handling, storage,
    # collection, delivery, and baggage assistance.
    "Bell Desk": (
        "hotel luggage and baggage handling, "
        "suitcases not delivered to the room, "
        "luggage storage, luggage collection, "
        "bellboy assistance and baggage transportation"
    ),

    # Laundry covers washing, ironing, collection, delivery,
    # and issues involving guest clothing.
    "Laundry": (
        "washing and ironing guest clothes, "
        "laundry collection and delivery, "
        "lost clothes, damaged garments, "
        "clothes not returned and laundry service delays"
    ),

    # Information Technology includes internet, WiFi, computer systems,
    # software, printers, and network-related technical issues.
    "Information Technology": (
        "hotel internet and WiFi connection problems, "
        "computer systems, technical software errors, "
        "printers, hotel digital systems "
        "and network connectivity problems"
    ),

    # Guest Relations focuses on guest experience, staff behavior,
    # dissatisfaction, and requests to contact management.
    "Guest Relations": (
        "complaints about hotel employee behavior, "
        "rude staff, poor customer service, "
        "guest dissatisfaction, unfair treatment, "
        "requests to speak to management, "
        "compensation requests and general guest experience"
    ),

    # Reservations handles booking confirmations, cancellations,
    # date changes, room availability, and reservation errors.
    "Reservations": (
        "hotel room booking and reservations, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, "
        "booking errors and reservation modifications"
    )
}

# This candidate represents complaints that are too vague to identify
# a particular department, giving the model an option for uncertain cases.
UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)

# The model receives all department descriptions plus the unclear option
# as the candidate labels it must compare against the complaint.
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English Text Normalization
# =========================================================

# This function standardizes guest text because Arabic dialects, spelling
# differences, and formatting variations can make similar complaints look different.
def normalize_text(value):

    # Missing input is returned as an empty string so later text operations
    # can continue safely without trying to process None.
    if value is None:
        return ""

    # NFKC standardizes compatible Unicode forms, str() ensures the input
    # is text, lower() unifies English letter case, and strip() removes
    # unnecessary spaces at the edges of the complaint.
    text = unicodedata.normalize(
        "NFKC",
        str(value)
    ).lower().strip()

    # Arabic diacritics are removed because guests may write words with
    # or without pronunciation marks, while the intended word remains the same.
    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    # The tatweel is a decorative extension in Arabic writing,
    # so removing it does not change the complaint's meaning.
    text = text.replace("ـ", "")

    # These mappings standardize Arabic letters that can appear in
    # different written forms, helping reduce spelling variation.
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
        "ی": "ي"
    }

    # Each mapping is applied to the text so the same normalization
    # rules are used consistently for every complaint.
    for old, new in replacements.items():
        text = text.replace(old, new)

    # Arabic and Persian digits are converted to English digits.
    # This makes numbers consistent regardless of the keyboard used.
    text = text.translate(
        str.maketrans(
            "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
            "01234567890123456789"
        )
    )

    # Repeated letters are reduced to two characters to handle informal
    # emphasis, such as elongated words typed by guests.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    # Punctuation and symbols are replaced with spaces while word characters
    # and whitespace are kept, preserving the complaint's useful content.
    text = re.sub(r"[^\w\s]", " ", text)

    # Multiple spaces are reduced to one and surrounding spaces are removed
    # so the final text has a consistent format.
    text = re.sub(r"\s+", " ", text).strip()

    # These common Arabic hotel expressions are mapped to standard forms.
    # The list includes informal words and Arabic spellings of English
    # department terms that guests may use in everyday complaints.
    arabic_replacements = {
        "ابغا": "ابغى",
        "ابي": "ابغى",
        "ابيك": "ابغى",
        "عايز": "ابغى",
        "مويا": "موية",
        "مويه": "موية",
        "مياة": "مياه",
        "وايفاي": "واي فاي",
        "وي فاي": "واي فاي",
        "اسانسير": "مصعد",
        "اوتيل": "فندق",
        "تواليت": "مرحاض",
        "المرحاض": "مرحاض",
        "مراحيض": "مرحاض",
        "الحمامات": "حمام",
        "حمامات": "حمام",
        "ملايات": "شراشف",
        "الملايات": "شراشف",
        "ملاءات": "شراشف",
        "فوط": "مناشف",
        "فوطه": "منشفه",
        "مخدات": "مخده",
        "وسادات": "مخده",
        "بطانيات": "بطانيه",
        "لمبات": "لمبه",
        "افياش": "فيش",
        "مكيفات": "مكيف",
        "حجوزات": "حجز",
        "ثلاجات": "ثلاجه",
        "مغاسل": "مغسله",
        "حنفيات": "حنفيه",
        "بلاعات": "بلاعه",
        "سيفونات": "سيفون",
        "ريسبشن": "استقبال",
        "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping",
        "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance",
        "مانتننس": "maintenance",
        "روم سيرفس": "room service",
        "رومسيرفس": "room service",
        "لاندري": "laundry",
        "لاندرى": "laundry",
        "باركنق": "parking",
        "باركينج": "parking",
        "سيكيورتي": "security",
        "سكورتي": "security",
        "ريزرفيشن": "reservations",
        "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator",
        "اوبريتور": "operator"
    }

    # The dictionary is processed item by item so all listed expressions
    # receive the same replacement treatment.
    for old, new in arabic_replacements.items():

        # Word boundaries are approximated with lookarounds so replacements
        # match separate terms rather than accidentally changing part
        # of a longer word. re.escape protects the source expression.
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    # The standardized text is returned for use by the classifier.
    return text


# This function removes personal contact details before normalizing
# the complaint, keeping the text focused on the issue being reported.
def clean_complaint(text):

    # Empty input does not need further cleaning.
    if not text:
        return ""

    # Convert the input to a string so regular expressions can process it.
    text = str(text)

    # Email addresses are removed because they are personal details
    # and are not needed to identify a hotel department.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    # Phone numbers are removed in several formats, including Saudi
    # country-code formats and Arabic or Persian numerals.
    # Contact numbers do not contribute to the department prediction.
    text = re.sub(
        r"(?<!\w)(?:\\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    # The remaining complaint is normalized to standardize spelling
    # and formatting before it is passed to the AI model.
    return normalize_text(text)


# =========================================================
# Load the Hugging Face Pretrained Model
# =========================================================

# Only one classifier instance is cached because this application
# uses a single pretrained model for all department predictions.
@lru_cache(maxsize=1)

# Model loading is separated into its own function so other parts
# of the program can request the classifier without repeating setup.
def get_classifier():

    # The zero-shot pipeline compares the complaint against candidate labels.
    # MODEL_NAME identifies the pretrained model, and device=-1 specifies CPU
    # execution so the application can run without a GPU.
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
# =========================================================

# This function performs the complete classification flow:
# cleaning the input, getting model predictions, and selecting a department.
def classify_obvious_department(text):
    """
    Precise intent routing for explicit complaints.
    It checks issue + affected service/item, not isolated words.
    Unclear or mixed complaints are left to the Hugging Face model.
    """
    t = normalize_text(text)

    def has_any(*phrases):
        return any(phrase in t for phrase in phrases)

    # Priority rules for complaints where the problem is the staff/service,
    # not the physical location mentioned in the sentence.

    # Threats, attempted physical harm, or safety incidents go to Security.
    if has_any(
        "the employee tried to hit me", "employee tried to hit me",
        "staff tried to hit me", "he tried to hit me", "she tried to hit me",
        " الموظف حاول يضربني", "الموظف حاول يعتدي علي", "موظف حاول يضربني",
        "هددني الموظف", "الموظف هددني", "اعتدى علي الموظف",
        "ضربني الموظف", "حاول يضربني", "تعرضت لاعتداء"
    ):
        return "Security"

    # Rude or unhelpful staff are Guest Relations, even if the location is
    # parking, reception, a restaurant, or another department.
    if has_any(
        "the guy in the parking is so rude", "the guy in parking is rude",
        "parking attendant is rude", "valet is rude", "staff is rude",
        "employee is rude", "the employee was rude", "rude employee",
        "the parking guy was rude", "parking staff was rude",
        "الموظف في المواقف وقح", "عامل المواقف وقح", "موظف المواقف سيء",
        "موظف المواقف ما يحترم", "موظف المواقف قليل ادب",
        "الموظف قليل ادب", "الموظف وقح", "الموظفه وقحه",
        "الموظف تعامل معي بشكل سيء", "الموظف اسلوبه سيء",
        "عامل الفاليت سيء", "الفاليت قليل ادب",
        "staff treated me badly", "staff ignored me", "bad staff attitude",
        "poor customer service", "employee was disrespectful"
    ):
        return "Guest Relations"

    # A room being too small or a guest asking to change rooms is a
    # guest-experience/request issue, not Maintenance.
    if has_any(
        "i need to change the room it is too small",
        "i need to change my room because it is too small",
        "the room is too small", "room is too small", "change my room",
        "i want a different room", "need another room",
        "الغرفه صغيره", "الغرفة صغيرة", "الغرفه مره صغيره",
        "الغرفة مرة صغيرة", "ابغى اغير الغرفه", "ابي اغير الغرفه",
        "ابغى غرفه اكبر", "ابي غرفه اكبر", "احتاج غرفه اكبر",
        "ابغى غرفه ثانيه", "ابي غرفه ثانيه", "غيروا لي الغرفه",
        "i want a bigger room", "please move me to another room"
    ):
        return "Guest Relations"

    # A generic bathroom problem has no clear fault type. Do not guess
    # Maintenance; leave it for the Hugging Face model / review process.
    if has_any(
        "i have a problem in my bathroom", "problem in my bathroom",
        "there is a problem with the bathroom", "bathroom problem",
        "عندي مشكله في الحمام", "عندي مشكلة بالحمام",
        "في مشكله في الحمام", "في مشكلة بالحمام", "مشكله بالحمام",
        "مشكلة في دورة المياه", "عندي مشكله بدوره المياه"
    ):
        return None

    # Arabic colloquial complaint patterns are checked as complete meanings,
    # not isolated words. This improves dialect coverage while leaving English
    # patterns and the Hugging Face fallback intact.

    # Resolve Housekeeping vs Maintenance by identifying the reported action:
    # cleaning/appearance means Housekeeping; failure/damage/leak means Maintenance.
    # These specific patterns run before broader department patterns.

    # Housekeeping: the item is dirty, dusty, or needs cleaning.
    if has_any(
        "الحمام يحتاج تنظيف", "الحمامات تحتاج تنظيف", "دوره المياه تحتاج تنظيف",
        "المرحاض يحتاج تنظيف", "الحمام متسخ", "الحمام وسخ", "الحمام مو نظيف",
        "المغسله تحتاج تنظيف", "البانيو يحتاج تنظيف", "الدش يحتاج تنظيف",
        "المكيف يحتاج تنظيف", "فلتر المكيف يحتاج تنظيف", "المكيف مليان غبار",
        "الباب يحتاج تنظيف", "الباب متسخ", "الباب وسخ", "الباب عليه بقع",
        "الشباك يحتاج تنظيف", "الارض تحتاج تنظيف", "الارضيه تحتاج تنظيف",
        "فيه غبار", "عليه غبار", "عليها غبار", "بقع على", "وسخ على",
        "dirty bathroom", "bathroom needs cleaning", "toilet needs cleaning",
        "shower needs cleaning", "air conditioner needs cleaning",
        "dusty air conditioner", "dirty door", "door needs cleaning",
        "dirty window", "dust on", "stains on"
    ):
        return "Housekeeping"

    # Maintenance: the item is broken, leaking, blocked, or not functioning.
    if has_any(
        "الحمام فيه تسريب", "الحمام يسرب", "المغسله تسرب", "المغسله مسدوده",
        "الحنفيه تسرب", "الحنفيه تنقط", "السيفون خربان", "السيفون ما يسحب",
        "السيفون ما يشتغل", "الدش خربان", "الدش ما يشتغل", "الدش ما يطلع ماء",
        "المكيف خربان", "المكيف ما يشتغل", "المكيف ما يبرد", "المكيف يطلع هواء حار",
        "باب مكسور", "الباب مكسور", "الباب ما يقفل", "القفل خربان",
        "الشباك مكسور", "الشباك ما يقفل", "اللمبه خربانه", "النور ما يشتغل",
        "فيه تسريب ماء", "فيه تهريب ماء", "ماسوره مكسوره",
        "broken bathroom fixture", "bathroom is leaking", "sink is leaking",
        "sink is blocked", "toilet is broken", "toilet won't flush",
        "shower is broken", "air conditioner is broken", "ac is not cooling",
        "broken door", "door will not close", "broken lock",
        "broken window", "light is not working", "water pipe is leaking"
    ):
        return "Maintenance"

    # Arabic housekeeping phrasing: room/bathroom cleanliness and arranging.
    if has_any(
        "الحمام يبغاله تنظيف", "الحمام يبغى تنظيف", "الحمام يحتاج يتنظف",
        "الحمامات تحتاج تنظيف", "الحمامات يبغالها تنظيف", "نظافه الحمام",
        "نظافه دورات المياه", "دوره المياه مو نظيفه", "دوره المياه وسخه",
        "الحمام مو مرتب", "الحمام غير مرتب", "الغرفه يبغالها ترتيب",
        "الغرفه يبغى لها ترتيب", "الغرفه تحتاج ترتب", "رتبوا الغرفه",
        "الغرفه مو نظيفه", "الغرفه وسخه", "الغرفه مليانه غبار",
        "السرير يبغاله ترتيب", "المناشف مو نظيفه", "الفوط مو نظيفه",
        "الشراشف مو نظيفه", "الملايه وسخه", "فيه غبار بالغرفه",
        "الباب متسخ", "الباب وسخ", "الجدار متسخ", "الارض مو نظيفه",
        "الارضيه تحتاج تنظيف", "المكان يحتاج تنظيف", "يبغاله تنظيف",
        "يبغالها تنظيف", "يبغاله ترتيب", "يبغالها ترتيب"
    ):
        return "Housekeeping"

    # Arabic maintenance phrasing: physical faults, damage, leaks and failure.
    if has_any(
        "المكيف ما يشتغل", "المكيف خربان", "المكيف عطلان", "المكيف ما يبرد",
        "المكيف يطلع هواء حار", "التكييف خربان", "التكييف ما يبرد",
        "النور طافي", "اللمبه محروقه", "اللمبه خربانه", "الاضاءه ما تشتغل",
        "فيه تسريب", "المويه تنقط", "الماء ينقط", "الحنفيه تنقط",
        "المويه ما تنزل", "الماء ما ينزل", "المغسله مسدوده", "البالوعة مسدوده",
        "الحمام مسدود", "المرحاض مسدود", "السيفون ما يسحب", "السيفون يهرب",
        "الدش ما يشتغل", "موية الدش بارده", "باب مكسور", "الباب مكسور",
        "الباب ما يقفل", "الباب ما ينفتح", "القفل ما يفتح", "القفل ما يقفل",
        "الشباك مكسور", "النافذه مكسوره", "فيه كسر", "شي مكسور",
        "الجهاز خربان", "الجهاز ما يشتغل", "الثلاجه ما تبرد", "التلفزيون خربان"
    ):
        return "Maintenance"

    # Arabic room-service requests and delayed deliveries.
    if has_any(
        "ابغى يجيبون لي", "ممكن تجيبون", "ارسلوا لي للغرفه", "جيبوا للغرفه",
        "احتاج مناشف اضافيه", "احتاج مخده اضافيه", "احتاج بطانيه اضافيه",
        "طلبت وما جاني", "طلبته وما وصل", "طلبت ولا وصلني", "ما جابوا الطلب",
        "ما وصلني الطلب", "توصيل الطلب متاخر", "ابغى ماء", "ابغى مويا",
        "ابغى ثلج للغرفه", "ابغى ادوات للغرفه", "ناقص اغراض بالغرفه"
    ):
        return "Room Service"

    # Arabic reservations and reception wording.
    if has_any(
        "ابغى اغير الحجز", "ابي اغير الحجز", "ابغى اعدل الحجز",
        "ابي اعدل الحجز", "غيروا لي تاريخ الحجز", "تاريخ حجزي غلط",
        "حجزت وما لقيت الحجز", "ما عندهم حجزي", "ابغى الغي الحجز",
        "ابي الغي الحجز", "الحجز انلغى", "ابغى احجز غرفه", "ابي احجز غرفه"
    ):
        return "Reservations"

    if has_any(
        "الاستقبال سيء", "الاستقبال ما يساعد", "موظف الاستقبال ما يساعد",
        "موظفه الاستقبال ما ساعدتني", "انتظرت عند الاستقبال",
        "ما رضوا يسجلوني", "ما عطوني مفتاح", "ما استلمت مفتاح الغرفه",
        "الكرت ما يفتح الباب", "بطاقه الغرفه ما تفتح", "تسجيل الدخول تاخر",
        "تسجيل الخروج تاخر", "الفاتوره فيها غلط", "حاسبوني زياده",
        "دفعت مرتين", "ما رجعوا التامين"
    ):
        return "Reception"

    # Arabic IT, telephone, parking, luggage, laundry and staff-service wording.
    if has_any(
        "النت يقطع", "الانترنت يفصل", "الواي فاي يفصل", "شبكه الواي فاي ضعيفه",
        "ما اقدر اشبك على النت", "ما يفتح الانترنت", "النت ما يشتغل"
    ):
        return "Information Technology"

    if has_any(
        "تلفون الغرفه خربان", "جوال الغرفه ما يشتغل", "ما فيه حراره بالتلفون",
        "اتصلت على الاوبريتر وما رد", "ما احد يرد على الهاتف", "التلفون يفصل"
    ):
        return "Telephone and Central"

    if has_any(
        "ما حصلت مواقف", "ما فيه مواقف فاضيه", "المواقف زحمه", "المواقف فل",
        "وين اوقف سيارتي", "ما لقيت مكان للسياره", "ما فيه باركنق"
    ):
        return "Parking"

    if has_any(
        "شنطتي ما وصلت", "شنطنا ما وصلت", "وين شنطي", "اغراضي ما وصلت",
        "ما جابوا الشنط", "ابغى احد يشيل الشنط", "الشنط تاخرت"
    ):
        return "Bell Desk"

    if has_any(
        "غسيل ملابسي تاخر", "ملابسي ما رجعت", "رجعوا ملابسي ناقصه",
        "ملابسي انخربت بالغسيل", "ضيعوا ملابسي", "ابي اكوي ملابسي",
        "ابغى اغسل ملابسي"
    ):
        return "Laundry"

    if has_any(
        "الموظف تعامل معايا بشكل سيء", "الموظفه تعاملت معايا بشكل سيء",
        "الموظفين تعاملهم سيء", "خدمتهم سيئه", "ما احترموني",
        "اسلوبهم مو كويس", "موظف ما تعاون", "الموظف تجاهلني",
        "ابغى ارفع شكوى على موظف", "تجربتي مع الموظفين سيئه"
    ):
        return "Guest Relations"

    # Guest Relations: complaints about staff attitude, respect or service conduct.
    if has_any(
        "سوء تعامل", "تعامل سيء", "اسلوب الموظف", "اسلوب موظف",
        "الموظف وقح", "موظف وقح", "مو محترم", "غير محترم",
        "غير متعاون", "تجاهلني", "تجاهلونا", "ما احترمني",
        "ما احترمنا", "خدمه سيئه", "معامله سيئه", "ابغى المدير",
        "ابي اكلم المدير", "شكوى على موظف", "rude staff",
        "staff was rude", "poor customer service", "staff ignored me",
        "bad staff attitude", "speak to the manager"
    ):
        return "Guest Relations"

    # Housekeeping: cleanliness, tidiness and linen condition.
    if has_any(
        "تحتاج تنظيف", "يحتاج تنظيف", "احتاج تنظيف", "غير نظيف",
        "مو نظيف", "مش نظيف", "وسخ", "متسخ", "متسخه",
        "الحمام يحتاج تنظيف", "حمام يحتاج تنظيف", "تنظيف الحمام",
        "الحمام مو نظيف", "الحمام وسخ", "الحمام متسخ",
        "الغرفه تحتاج ترتيب", "الغرفه مو مرتبه", "الغرفه غير مرتبه",
        "الغرفه تحتاج تنظيف", "السرير مو مرتب", "السرير يحتاج ترتيب",
        "شراشف وسخه", "مناشف وسخه", "مناشف متسخه", "غبار بالغرفه",
        "ارضيه وسخه", "مرايه وسخه", "dirty", "not clean",
        "needs cleaning", "bathroom needs cleaning", "dirty bathroom",
        "room needs tidying", "room is messy", "dirty sheets",
        "dirty towels", "dusty room", "bed is not made"
    ):
        return "Housekeeping"

    # Clear cleanliness and room-care complaints always go to Housekeeping.
    if has_any(
        "the bathroom needs cleaning", "bathroom is dirty", "the bathroom is dirty",
        "the bathroom is not clean", "the toilet is dirty", "dirty bathroom",
        "the room needs cleaning", "the room is dirty", "the room is not clean",
        "the room needs tidying", "the room is messy", "dirty towels",
        "dirty sheets", "the bed is not made", "there is dust in my room",
        "الحمام يحتاج تنظيف", "الحمامات تحتاج تنظيف", "الحمام مو نظيف",
        "الحمام غير نظيف", "الحمام وسخ", "الحمام متسخ",
        "دورة المياه تحتاج تنظيف", "دوره المياه مو نظيفه",
        "الغرفه تحتاج تنظيف", "الغرفة تحتاج تنظيف", "الغرفه مو نظيفه",
        "الغرفة غير نظيفة", "الغرفه وسخه", "الغرفة متسخة",
        "الغرفه تحتاج ترتيب", "الغرفة تحتاج ترتيب", "الغرفه مو مرتبه",
        "المناشف مو نظيفه", "الفوط متسخه", "الشراشف وسخه",
        "السرير مو مرتب", "فيه غبار بالغرفه", "الغرفة فيها غبار"
    ):
        return "Housekeeping"

    # Maintenance: only route when a fault, damage, leak or malfunction is stated.
    if has_any(
        "خربان", "خربانه", "عطلان", "متعطل", "ما يشتغل", "ما تشتغل",
        "لا يعمل", "لا تعمل", "ما يبرد", "ما يسخن", "ما فيه تبريد",
        "التبريد ضعيف", "تسريب ماء", "تهريب ماء", "الماء يتسرب",
        "السيفون خربان", "السيفون ما يشتغل", "البلاعه مسدوده",
        "حنفيه خربانه", "الدش خربان", "قفل خربان", "لمبه ما تشتغل",
        "الكهرباء مقطوعه", "فيش خربان", "مصعد عطلان", "ثلاجه خربانه",
        "تلفزيون ما يشتغل", "broken", "not working", "doesn't work",
        "won't turn on", "not cooling", "air conditioner is broken",
        "water is leaking", "leak in", "broken toilet", "blocked drain",
        "faulty shower", "light does not work", "elevator is broken",
        "fridge is broken", "tv is not working", "repair needed"
    ):
        return "Maintenance"

    # Room Service: a guest order/request that should be delivered to the room.
    if has_any(
        "طلب روم سيرفس", "طلب room service", "طلب للغرفه",
        "توصيل للغرفه", "ارسلوا للغرفه", "ابغى مناشف للغرفه",
        "ابغى ماء للغرفه", "ابغى مخده", "ابغى بطانيه",
        "طلبت مناشف", "طلبت ماء", "طلبت مخده", "طلبت بطانيه",
        "الطلب ما وصل", "الطلب لم يصل", "تأخر الطلب",
        "room service", "deliver to my room", "room delivery",
        "ordered towels", "ordered water", "extra pillow",
        "extra blanket", "my order has not arrived", "room order is late"
    ):
        return "Room Service"

    # Laundry: guest clothing washing/ironing or lost/delayed laundry.
    if has_any(
        "غسيل ملابس", "كي الملابس", "غسيل وكوي", "ملابسي ضاعت",
        "ملابس ضاعت", "ملابس ما رجعت", "تأخر الغسيل",
        "المغسله تاخرت", "laundry", "washing my clothes",
        "ironing clothes", "lost laundry", "clothes not returned",
        "laundry is delayed", "dry cleaning"
    ):
        return "Laundry"

    # Reservations: booking changes, cancellations and booking records.
    if has_any(
        "تعديل الحجز", "الغاء الحجز", "تأكيد الحجز", "حجز غير موجود",
        "حجز مكرر", "الحجز مو موجود", "الحجز غير مؤكد",
        "تغيير تاريخ الحجز", "مشكلتي بالحجز", "booking confirmation",
        "change my booking", "cancel my booking", "booking not found",
        "duplicate booking", "reservation date", "booking issue"
    ):
        return "Reservations"

    # Reception: front desk processes, keys, check-in/out and billing.
    if has_any(
        "موظف الاستقبال", "الاستقبال ما", "مشكله بالاستقبال",
        "تسجيل الدخول", "تسجيل الخروج", "تاخر تسجيل الدخول",
        "مفتاح الغرفه ما", "كرت الغرفه ما", "بطاقه الغرفه ما",
        "فاتوره غلط", "الفاتوره", "حساب الغرفه", "الدفع عند الاستقبال",
        "check in", "check-in", "check out", "check-out",
        "front desk", "reception desk", "room key", "key card",
        "hotel bill", "billing issue", "guest registration"
    ):
        return "Reception"

    # Parking: parking availability, access, valet and vehicle handling.
    if has_any(
        "ما فيه موقف", "مافي موقف", "ما حصلت موقف", "المواقف ممتلئه",
        "موقف سياره", "مواقف السيارات", "مواقف الفندق",
        "الفاليت", "صف السياره", "السياره بالمواقف",
        "no parking", "parking space", "parking is full",
        "car park", "valet parking", "parking access"
    ):
        return "Parking"

    # Food and Beverage: restaurant/buffet food or dining service issues.
    if has_any(
        "اكل المطعم", "طعام المطعم", "وجبه المطعم", "البوفيه",
        "الفطور", "الغداء", "العشاء", "الاكل بارد", "الطعام بارد",
        "الاكل سيء", "الطعام سيء", "طعم الاكل", "اكل غير طازج",
        "طلب المطعم", "المطعم متسخ", "المطعم غير نظيف",
        "restaurant food", "food is cold", "food tastes bad",
        "bad food", "buffet", "breakfast", "lunch", "dinner",
        "food quality", "restaurant is dirty", "stale food"
    ):
        return "Food and Beverage"

    # Telephone and Central: room phone, operator or wake-up-call issues.
    if has_any(
        "هاتف الغرفه ما", "تلفون الغرفه ما", "الهاتف ما يشتغل",
        "التلفون ما يشتغل", "ما اقدر اتصل من الغرفه",
        "مكالمة ايقاظ", "طلب ايقاظ", "الاوبريتر ما رد",
        "room phone is not working", "hotel operator", "wake up call",
        "cannot call from my room", "telephone is not working"
    ):
        return "Telephone and Central"

    # IT: internet/Wi-Fi or hotel computer and software systems.
    if has_any(
        "الواي فاي ما", "الواي فاي ضعيف", "ما فيه انترنت",
        "النت ضعيف", "الانترنت ما يشتغل", "شبكه الفندق",
        "النظام معلق", "تطبيق الفندق ما", "wifi not working",
        "wi fi is slow", "no internet", "internet is down",
        "hotel system is down", "software issue", "hotel app error"
    ):
        return "Information Technology"

    # Bell Desk: luggage transport, storage or bell staff.
    if has_any(
        "الشنط ما وصلت", "توصيل الشنط", "حمل الشنط", "تخزين الشنط",
        "الحقائب ما وصلت", "عفشي ما وصل", "عامل الحقائب",
        "luggage not delivered", "baggage storage", "carry my bags",
        "bellboy", "luggage assistance"
    ):
        return "Bell Desk"

    # If the complaint is vague, mixed, or only mentions an item without a problem,
    # do not guess. Let the pretrained model evaluate the full meaning.
    return None


def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)
    if not text or len(text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    # Clear routine complaints are routed directly to the appropriate team.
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

    # Hugging Face zero-shot AI handles less obvious or mixed complaints.
    try:
        model = get_classifier()
        result = model(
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
    except Exception:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}


# =========================================================
# Department Scores
# =========================================================

# This helper returns a score dictionary for all approved departments,
# which can be used by other application features to inspect predictions.
def get_department_scores(complaint):

    # Run the main classification function so the same model logic
    # is used for both final classification and department scores.
    result = analyze_complaint(complaint)

    # Initialize every department with zero so the returned dictionary
    # always contains the full department list.
    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    # Copy the scores from the model's top predictions into the dictionary.
    for prediction in result["top_predictions"]:

        # Get the department name associated with this prediction.
        department = prediction["department"]

        # Only update departments that exist in the approved list.
        if department in scores:

            scores[department] = prediction["confidence"]

    # Return all department scores, including zero values for
    # departments that were not among the model's top predictions.
    return scores


# =========================================================
# Compatibility Function
# =========================================================

# This wrapper keeps a simple function interface for the existing application.
# Other modules can call it when they only need the final department name.
def classify_department(complaint, language="Arabic"):

    # Use the main analysis function rather than duplicating
    # the cleaning and AI prediction process here.
    result = analyze_complaint(
        complaint,
        language
    )

    # Return only the department field for compatibility
    # with application code that expects a single string.
    return result["department"]


# Keep compatibility with the existing application.

# This function remains available because the existing application
# may still call it. No background worker is started in this version.
def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

# The test section runs only when this file is executed directly.
# Importing the module into the hotel application will not run these tests.
if __name__ == "__main__":

    # These examples cover different hotel departments in Arabic and English.
    # They also include unclear complaints to check how the model
    # responds when the guest does not provide a specific issue.
    tests = [
        "المكيف ما يبرد",
        "The air conditioner is not cooling",
        "الحمام يحتاج تنظيف",
        "The bathroom needs cleaning",
        "طلبت عشاء للغرفة وما وصل",
        "I ordered dinner to my room but it never arrived",
        "الواي فاي يفصل",
        "The WiFi keeps disconnecting",
        "ملابسي ضاعت من المغسلة",
        "My clothes were lost by the laundry",
        "ما لقيت موقف لسيارتي",
        "I cannot find a parking space",
        "ابغى اغير تاريخ الحجز",
        "I want to change my reservation date",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The receptionist was rude to me",
        "تلفون الغرفة ما يشتغل",
        "The room telephone is not working",
        "شنطي ما وصلت للغرفة",
        "My luggage was not delivered to my room",
        "عندي مشكلة",
        "I have a problem"
    ]

    # Print a heading so the classification test results
    # are easy to identify in the console.
    print("\\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    # Show a loading message before initializing the pretrained model.
    print("Loading Hugging Face model...")

    # Load the classifier once before running the examples.
    get_classifier()

    # Confirm that the classifier initialization call has completed.
    print("Model loaded successfully!")

    # Process each test complaint with the same classification function.
    for complaint in tests:

        # Store the complete result for the current example.
        result = analyze_complaint(complaint)

        # Display the input complaint and its predicted department.
        print("\\nComplaint:", complaint)
        print("Predicted Department:", result["department"])

        # Show the confidence score of the highest-ranked prediction.
        print("Confidence:", result["confidence"])

        # Print the ranked alternatives for closer inspection.
        print("Top Predictions:")

        # Display each department prediction with its score.
        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    # Print a final separator to mark the end of the test output.
    print("=" * 60)
