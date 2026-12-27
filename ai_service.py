import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Hugging Face multilingual zero-shot classification model
MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

# Complaints that cannot be classified clearly
NEEDS_REVIEW = "Needs Review"

# Hotel departments
DEPARTMENTS = [
    "Housekeeping",
    "Maintenance",
    "Reception",
    "Parking",
    "Food and Beverage",
    "Room Service",
    "Telephone and Central",
    "Bell Desk",
    "Laundry",
    "Information Technology",
    "Guest Relations",
    "Reservations",
]

# Detailed bilingual department descriptions.
# The AI compares the complaint meaning with these descriptions.
# These descriptions do not train the model.
# Classification is performed by the pretrained AI model.

DEPARTMENT_LABELS = {

    "Housekeeping": """
    Housekeeping department responsible for cleaning guest rooms,
    bathrooms, toilets, floors, furniture, beds and hotel rooms.
    Room cleanliness, bathroom hygiene, room arrangement,
    dirty rooms, dusty furniture, dirty floors,
    floor cleaning, dirty carpets, unpleasant room smells,
    bad bathroom odors, insects inside guest rooms,
    cockroaches, ants, flies, mosquitoes, bugs,
    pest problems inside rooms, dirty bed covers,
    changing bed covers, dirty blankets, bed sheets,
    pillow covers, bed linen, bedding cleanliness,
    room cleaning requests, bathroom cleaning requests,
    unclean toilets, dirty shower areas, dirty sinks,
    housekeeping service, room tidiness,
    cleaning guest rooms, cleaning after guests,
    room needs cleaning, room needs arranging,
    dirty towels, missing towels, dusty room,
    unpleasant smell in the room, dirty bedding.

    قسم التدبير الفندقي المسؤول عن تنظيف الغرف والحمامات
    ودورات المياه والأرضيات والأثاث والأسرة.
    تنظيف الغرف، تنظيف الحمامات، نظافة الغرفة،
    الحمام غير نظيف، المرحاض متسخ،
    الأرضيات غير نظيفة، تنظيف الأرضيات،
    الغرفة تحتاج تنظيف، الغرفة تحتاج ترتيب،
    الغرفة غير مرتبة، الأثاث مغبر،
    السجاد متسخ، رائحة كريهة في الغرفة،
    روائح مزعجة في الحمام، رائحة الحمام سيئة،
    وجود حشرات في الغرفة، حشرات في الحمام،
    صراصير، نمل، ذباب، بعوض، بق،
    مشكلة حشرات داخل الغرفة،
    غطاء السرير متسخ، غطاء السرير يحتاج تغيير،
    البطانية متسخة، الشراشف غير نظيفة،
    مفارش السرير متسخة، تغيير أغطية السرير،
    تنظيف المفروشات، تنظيف السرير،
    المناشف متسخة، المناشف تحتاج تغيير،
    طلب تنظيف الغرفة، طلب تنظيف الحمام،
    المرحاض يحتاج تنظيف، المغسلة متسخة،
    منطقة الاستحمام غير نظيفة،
    الغرفة فيها غبار، نظافة الغرفة سيئة.
    """,

    "Maintenance": """
    Maintenance department responsible for repairing
    hotel facilities, room equipment, air conditioning,
    electrical systems, plumbing, water leaks,
    broken toilets, blocked drains, broken showers,
    damaged sinks, broken furniture, faulty appliances,
    room technical problems, lights not working,
    television not working, refrigerator not working,
    air conditioner not working, AC not cooling,
    AC leaking water, heating problems,
    electrical faults, power problems,
    water pressure problems, plumbing faults,
    broken door locks, damaged room doors,
    elevator breakdowns, technical building repairs,
    equipment malfunction and facility defects.

    قسم الصيانة المسؤول عن إصلاح مرافق الفندق
    وأجهزة الغرف والتكييف والكهرباء والسباكة.
    المكيف لا يعمل، المكيف لا يبرد،
    عطل في التكييف، تسرب ماء من المكيف،
    مشكلة في درجة حرارة الغرفة،
    الأنوار لا تعمل، الكهرباء لا تعمل،
    التلفزيون لا يعمل، الثلاجة لا تعمل،
    مشكلة في الأجهزة الكهربائية،
    تسرب الماء من الأنابيب،
    ضعف ضغط الماء، مشكلة في السباكة،
    المرحاض مسدود، انسداد تصريف المياه،
    الدش لا يعمل، تسرب الماء في الحمام،
    باب الغرفة لا يقفل، قفل الباب معطل،
    الأثاث مكسور، عطل في تجهيزات الغرفة،
    المصعد معطل، مشكلة فنية في المبنى،
    إصلاح مرافق الفندق، خلل في الأجهزة.
    """,

    "Reception": """
    Reception department responsible for front desk services,
    guest check-in, check-out, guest registration,
    room keys, reception staff, arrival procedures,
    departure procedures, front desk communication,
    reception waiting times, guest identification,
    reception service quality, registration problems,
    room key card problems and front desk assistance.

    قسم الاستقبال المسؤول عن خدمة مكتب الاستقبال
    وتسجيل الدخول والخروج واستقبال النزلاء.
    مشكلة في تسجيل الدخول، مشكلة في تسجيل الخروج،
    التأخير في الاستقبال، انتظار طويل عند الاستقبال،
    موظف الاستقبال لا يتعاون،
    سوء تعامل موظف الاستقبال،
    مشكلة في بطاقة الغرفة،
    بطاقة الغرفة لا تعمل،
    مشكلة في إجراءات الوصول،
    مشكلة في تسجيل النزيل،
    خدمة الاستقبال سيئة،
    موظف الاستقبال لا يرد،
    مشكلة في التواصل مع الاستقبال،
    تأخير تسليم الغرفة عند الوصول،
    مشكلة في إجراءات المغادرة.
    """,

    "Parking": """
    Parking department responsible for hotel parking,
    parking spaces, vehicle access, parking capacity,
    narrow parking spaces, parking availability,
    car parking assistance, parking security,
    parking area organization, parking entry and exit,
    parking space size, vehicle maneuvering problems,
    insufficient parking spaces and parking congestion.

    قسم المواقف المسؤول عن مواقف السيارات
    ومساحتها وتوفرها وتنظيمها ودخول السيارات وخروجها.
    الموقف صغير، الموقف ضيق،
    موقف السيارة لا يتسع للسيارة،
    مساحة موقف السيارة غير كافية،
    صعوبة الوقوف في الموقف،
    المواقف مزدحمة، لا يوجد موقف متاح،
    عدد المواقف غير كاف،
    مشكلة في دخول السيارة،
    مشكلة في الخروج من المواقف،
    المواقف تحتاج تنظيم،
    صعوبة تحريك السيارة في الموقف،
    موقف السيارة ضيق جدًا.
    """,

    "Food and Beverage": """
    Food and Beverage department responsible for restaurant
    services, food quality, food taste, meal preparation,
    breakfast, lunch, dinner, buffet services,
    restaurant cleanliness, food temperature,
    spoiled food, food safety, dining areas,
    restaurant staff, restaurant waiting times,
    missing food items, poor meal quality,
    dining experience and restaurant service.

    قسم الأغذية والمشروبات المسؤول عن المطاعم
    وجودة الطعام والوجبات وخدمة تناول الطعام.
    الطعام سيئ، الأكل بارد، الطعام غير طازج،
    جودة الطعام منخفضة، طعم الأكل غير جيد،
    الفطور سيئ، بوفيه الإفطار سيئ،
    الوجبة ناقصة، الطعام غير ناضج،
    الطعام فاسد، المطعم غير نظيف،
    تأخر الطعام في المطعم،
    سوء خدمة المطعم، مشكلة في الوجبات،
    مشكلة في بوفيه الإفطار،
    نقص أصناف الطعام،
    منطقة تناول الطعام غير نظيفة.
    """,

    "Room Service": """
    Room Service department responsible for delivering
    food, drinks and requested items directly to guest rooms.
    In-room dining, room food orders, drink orders,
    delayed room service, missing room service items,
    incorrect room orders, room service staff,
    food delivery to rooms, guest room requests,
    delayed delivery of meals and room service availability.

    قسم خدمة الغرف المسؤول عن توصيل الطعام
    والمشروبات والطلبات إلى غرف النزلاء.
    طلب الطعام إلى الغرفة، طلب مشروبات للغرفة،
    خدمة الغرف متأخرة، الطعام لم يصل إلى الغرفة،
    الطلب ناقص، الطلب وصل خطأ،
    طلب وجبة داخل الغرفة،
    تأخر توصيل الطعام إلى الغرفة،
    خدمة الغرف لا تستجيب،
    طلب أدوات أو مستلزمات للغرفة،
    طلب خدمة غرف، تأخر تنفيذ طلب الغرفة.
    """,

    "Telephone and Central": """
    Telephone and Central department responsible for
    hotel telephone systems, room telephones,
    central switchboard, internal calls,
    external calls, call transfers, phone lines,
    telephone connection problems, call reception,
    room telephone malfunction and central communication.

    قسم الهاتف والسنترال المسؤول عن هواتف الفندق
    والاتصالات الداخلية والخارجية والسنترال.
    هاتف الغرفة لا يعمل، الهاتف معطل،
    لا أستطيع الاتصال بالاستقبال من الغرفة،
    مشكلة في خط الهاتف، السنترال لا يرد،
    الاتصال لا يصل، الهاتف لا يستقبل المكالمات،
    مشكلة في تحويل المكالمات،
    مشكلة في الاتصال الداخلي،
    الهاتف يفصل أثناء المكالمة،
    مشكلة في خدمة الهاتف.
    """,

    "Bell Desk": """
    Bell Desk department responsible for luggage handling,
    baggage assistance, carrying guest bags,
    luggage delivery to rooms, luggage storage,
    guest arrival and departure luggage assistance,
    baggage collection, baggage transportation,
    porter service and luggage handling requests.

    قسم حمل الأمتعة المسؤول عن نقل الحقائب
    ومساعدة النزلاء في الأمتعة عند الوصول والمغادرة.
    الحقائب لم تصل إلى الغرفة،
    أحتاج مساعدة في حمل الحقائب،
    تأخر نقل الأمتعة، عامل الحقائب لا يساعد،
    الأمتعة لم يتم توصيلها،
    طلب نقل الشنط، خدمة حمل الحقائب سيئة،
    أحتاج عامل أمتعة، الحقائب ثقيلة،
    مشكلة في استلام الأمتعة،
    تأخر توصيل الحقائب إلى الغرفة.
    """,

    "Laundry": """
    Laundry department responsible for washing,
    drying, ironing and cleaning guest clothes,
    guest laundry service, missing laundry,
    damaged clothes, delayed laundry delivery,
    laundry collection, garment care,
    clothes washing, clothes ironing,
    laundry pricing, laundry service quality,
    stained clothes after washing and laundry requests.

    قسم المغسلة المسؤول عن غسل وكي وتجفيف الملابس
    وخدمة غسيل ملابس النزلاء.
    غسيل الملابس متأخر، الملابس لم تصل،
    الملابس غير نظيفة بعد الغسيل،
    الملابس تضررت في المغسلة،
    طلب غسيل ملابس، تأخر كي الملابس،
    الملابس مفقودة، خدمة المغسلة سيئة،
    الملابس تحتاج تنظيف أو كي،
    الملابس فيها بقع بعد الغسيل،
    تأخر استلام الملابس،
    مشكلة في خدمة غسيل الملابس.
    """,

    "Information Technology": """
    Information Technology department responsible for
    hotel internet, WiFi, network connectivity,
    computer systems, software, digital services,
    electronic systems, IT equipment,
    network access, wireless connection,
    internet speed, technical system failures,
    computer malfunctions, login problems,
    hotel digital infrastructure and IT support.

    قسم تقنية المعلومات المسؤول عن الإنترنت والشبكات
    والأنظمة والأجهزة التقنية.
    الإنترنت لا يعمل، الواي فاي ضعيف،
    لا أستطيع الاتصال بشبكة الفندق،
    مشكلة في الشبكة، الكمبيوتر لا يعمل،
    النظام الإلكتروني معطل،
    مشكلة تقنية في النظام،
    الإنترنت بطيء، كلمة مرور الواي فاي لا تعمل،
    مشكلة في تسجيل الدخول إلى النظام،
    جهاز الكمبيوتر معطل،
    مشكلة في الاتصال بالإنترنت،
    خدمة الإنترنت غير متوفرة.
    """,

    "Guest Relations": """
    Guest Relations department responsible for guest
    satisfaction, complaint handling, guest care,
    employee behavior complaints, rude employees,
    disrespectful staff, staff aggression,
    employee misconduct, guest safety concerns,
    poor customer service, complaint follow-up,
    guest experience, service recovery,
    unresolved complaints and staff professionalism.

    قسم علاقات النزلاء المسؤول عن رضا النزلاء
    ومتابعة الشكاوى وسلوك الموظفين وجودة الخدمة.
    سوء تعامل الموظفين، موظف غير محترم،
    موظف تعامل معي بطريقة سيئة،
    الموظف حاول يضربني، موظف هددني،
    موظف يصرخ على النزيل،
    سوء سلوك موظف، شكوى على أحد الموظفين،
    عدم احترام النزيل، مشكلة مع موظف الفندق،
    أريد تقديم شكوى، لم يتم حل شكواي،
    الإدارة لم تتعامل مع المشكلة،
    سوء خدمة العملاء، النزيل غير راض عن الخدمة،
    شكوى تتعلق بسلامة النزيل،
    تصرف غير مهني من الموظف.
    """,

    "Reservations": """
    Reservations department responsible for room bookings,
    booking confirmation, reservation changes,
    room allocation, reservation errors,
    room type requests, booking dates,
    booking cancellations, booking details,
    room size requests, changing booked rooms,
    reservation availability, incorrect room assignments,
    reservation policies and booking modifications.

    قسم الحجوزات المسؤول عن حجز الغرف وتأكيد الحجز
    وتغيير تفاصيل الحجز وتخصيص الغرف.
    مشكلة في الحجز، الحجز غير مؤكد،
    أريد تغيير الحجز، حجز غرفة غير مناسبة،
    حجز غرفة صغيرة، أريد غرفة أكبر،
    خطأ في تاريخ الحجز، إلغاء الحجز،
    مشكلة في نوع الغرفة المحجوزة،
    تم تخصيص غرفة غير الغرفة المطلوبة،
    طلب تغيير الغرفة بسبب ضيقها،
    طلب غرفة مختلفة عن الحجز،
    مشكلة في توفر الغرفة،
    تغيير تفاصيل الحجز،
    مشكلة في تأكيد الحجز.
    """,
}

# Additional label for unclear or unrelated complaints
UNCLEAR_LABEL = """
An unclear hotel complaint, a complaint with insufficient information,
a complaint that does not clearly belong to any hotel department,
an unrelated complaint, an uncertain department,
شكوى غير واضحة، شكوى لا تخص أي قسم من أقسام الفندق،
شكوى عامة، معلومات غير كافية لتحديد القسم،
شكوى لا يمكن تحديد القسم المسؤول عنها.
"""

# Labels sent to the AI model
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(text):
    """
    Normalize Arabic and English text.
    This function cleans text without assigning a department.
    """

    if not text:
        return ""

    text = str(text).strip().lower()

    text = unicodedata.normalize("NFKC", text)

    # Remove Arabic diacritics
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)

    # Normalize Arabic letter variations
    text = text.replace("أ", "ا")
    text = text.replace("إ", "ا")
    text = text.replace("آ", "ا")
    text = text.replace("ى", "ي")
    text = text.replace("ة", "ه")

    # Remove repeated spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_complaint(complaint):
    """
    Clean complaint text before sending it to the AI model.
    """

    if not complaint:
        return ""

    complaint = str(complaint).strip()

    # Remove email addresses
    complaint = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        complaint
    )

    # Remove phone numbers
    complaint = re.sub(
        r"\b(?:\+?\d[\d\s\-]{7,}\d)\b",
        " ",
        complaint
    )

    return normalize_text(complaint)


@lru_cache(maxsize=1)
def get_classifier():
    """
    Load the pretrained Hugging Face zero-shot model.
    Cache the model to avoid loading it repeatedly.
    """

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME
    )


def get_department_from_label(label):
    """
    Convert the AI predicted label into a department name.
    """

    for department_name, description in DEPARTMENT_LABELS.items():

        if label == description:
            return department_name

    if label == UNCLEAR_LABEL:
        return NEEDS_REVIEW

    return NEEDS_REVIEW


def analyze_complaint(complaint, language=None):
    """
    Analyze a complaint using multilingual zero-shot AI.
    The AI compares the complaint with department descriptions.
    """

    cleaned_complaint = clean_complaint(complaint)

    if not cleaned_complaint:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "status": NEEDS_REVIEW,
        }

    try:

        classifier = get_classifier()

        result = classifier(
            cleaned_complaint,
            candidate_labels=MODEL_LABELS,
            hypothesis_template="This hotel complaint concerns {}.",
            multi_label=False,
        )

        predicted_label = result["labels"][0]

        confidence = float(result["scores"][0])

        department = get_department_from_label(predicted_label)

        # Send unclear or low-confidence complaints for review
        if confidence < 0.35:
            department = NEEDS_REVIEW

        top_predictions = []

        for label, score in zip(
            result["labels"][:3],
            result["scores"][:3]
        ):

            predicted_department = get_department_from_label(label)

            top_predictions.append({
                "department": predicted_department,
                "confidence": float(score),
            })

        return {
            "department": department,
            "confidence": confidence,
            "top_predictions": top_predictions,
            "status": (
                "Completed"
                if department != NEEDS_REVIEW
                else NEEDS_REVIEW
            ),
        }

    except Exception as e:

        print("AI classification error:", str(e))

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "status": NEEDS_REVIEW,
        }


def get_department_scores(complaint):
    """
    Return AI confidence scores for each department.
    """

    cleaned_complaint = clean_complaint(complaint)

    if not cleaned_complaint:
        return {}

    try:

        classifier = get_classifier()

        result = classifier(
            cleaned_complaint,
            candidate_labels=MODEL_LABELS,
            hypothesis_template="This hotel complaint concerns {}.",
            multi_label=False,
        )

        scores = {}

        for label, score in zip(
            result["labels"],
            result["scores"]
        ):

            department = get_department_from_label(label)

            scores[department] = float(score)

        return scores

    except Exception as e:

        print("AI scoring error:", str(e))

        return {}


def classify_department(complaint, language=None):
    """
    Return the predicted department name.
    """

    result = analyze_complaint(
        complaint,
        language=language
    )

    return result["department"]


def start_worker(db_path=None):
    """
    Compatibility function for applications that call start_worker.
    Classification runs when analyze_complaint is called.
    """

    return None


if __name__ == "__main__":

    test_complaints = [

        "الحمام يحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "فيه حشرات في الغرفة",
        "فيه ريحة كريهة في الغرفة",
        "الأرضية متسخة",
        "غطاء السرير متسخ",
        "أبغى تغيير غطاء السرير",
        "المكيف لا يعمل",
        "الموقف صغير جدا",
        "الموظف حاول يضربني",
        "أبغى أغير الغرفة لأنها صغيرة",

        "The bathroom is not clean",
        "There are insects in my room",
        "There is a bad smell in my room",
        "The floor is dirty",
        "The bed cover is dirty",
        "I need a clean bed cover",
        "The AC in my room is not working",
        "The parking section is too small for my car",
        "The employee tried to hit me",
        "I need to change my room because it is too small",
    ]

    for complaint in test_complaints:

        result = analyze_complaint(complaint)

        print("\nComplaint:", complaint)
        print("Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Status:", result["status"])
        print("Top predictions:", result["top_predictions"])
