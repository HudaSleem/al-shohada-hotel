import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Hugging Face multilingual zero-shot classification model
MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

# Complaints that cannot be clearly assigned to a department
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

# Detailed department descriptions in English.
# Arabic and English complaints are analyzed by the multilingual model.
# These descriptions help the pretrained model compare complaint meanings.
# They do not train a new model or force a department based on keywords.

DEPARTMENT_LABELS = {

    "Housekeeping": """
    Hotel housekeeping and room cleanliness services.
    Cleaning guest rooms, cleaning bathrooms, cleaning toilets,
    dirty bathrooms, dirty toilets, dirty floors,
    floor cleaning, dirty carpets, dusty furniture,
    dirty rooms, messy rooms, room arrangement,
    room tidiness, room cleaning requests,
    bathroom cleaning requests, dirty towels,
    changing towels, dirty bed covers, dirty blankets,
    dirty bed sheets, dirty bedding, changing bed covers,
    changing bed sheets, bed linen cleanliness,
    cleaning beds, unpleasant smells in guest rooms,
    bad smells in bathrooms, unpleasant odors,
    bad bathroom odors, insects inside guest rooms,
    insects in bathrooms, cockroaches, ants, flies,
    mosquitoes, bugs, pest problems inside rooms,
    room hygiene, bathroom hygiene, cleaning after guests,
    room needs cleaning, room needs arranging,
    unclean shower areas, dirty sinks, room dust,
    poor housekeeping service.

    تنظيف الغرف والحمامات ودورات المياه،
    الحمام غير نظيف، المرحاض متسخ،
    الأرضيات غير نظيفة، تنظيف الأرضيات،
    الغرفة تحتاج تنظيف، الغرفة تحتاج ترتيب،
    الغرفة غير مرتبة، الأثاث مغبر،
    السجاد متسخ، المناشف متسخة،
    المناشف تحتاج تغيير، غطاء السرير متسخ،
    غطاء السرير يحتاج تغيير، البطانية متسخة،
    الشراشف غير نظيفة، مفارش السرير متسخة،
    تغيير أغطية السرير، تنظيف المفروشات،
    رائحة كريهة في الغرفة، روائح مزعجة،
    رائحة الحمام سيئة، وجود حشرات في الغرفة،
    حشرات في الحمام، صراصير، نمل، ذباب،
    بعوض، بق، مشكلة حشرات داخل الغرفة،
    الغرفة تحتاج تنظيف، الحمام يحتاج تنظيف،
    المرحاض يحتاج تنظيف، المغسلة متسخة،
    منطقة الاستحمام غير نظيفة، الغرفة فيها غبار،
    النظافة سيئة، تنظيف غرفة النزيل،
    ترتيب الغرفة، تنظيف السرير.
    """,

    "Maintenance": """
    Hotel maintenance and repair services.
    Broken air conditioners, AC not working,
    AC not cooling, air conditioning malfunction,
    room temperature problems, water leaks,
    plumbing problems, blocked drains,
    blocked toilets, broken showers,
    broken sinks, damaged bathroom equipment,
    electrical faults, lights not working,
    broken television, broken refrigerator,
    faulty room equipment, broken furniture,
    room repair, technical faults,
    water pressure problems, leaking pipes,
    broken door locks, damaged doors,
    elevator breakdowns, building facility defects,
    equipment malfunction, repair requests.

    الصيانة وإصلاح الأعطال،
    المكيف لا يعمل، المكيف لا يبرد،
    عطل في التكييف، مشكلة في درجة حرارة الغرفة،
    تسرب الماء، مشكلة في السباكة،
    انسداد تصريف المياه، المرحاض مسدود،
    الدش لا يعمل، المغسلة معطلة،
    مشكلة في الكهرباء، الأنوار لا تعمل،
    التلفزيون لا يعمل، الثلاجة لا تعمل،
    عطل في أجهزة الغرفة، الأثاث مكسور،
    إصلاح الغرفة، عطل فني،
    ضعف ضغط الماء، تسرب الأنابيب،
    قفل الباب معطل، باب الغرفة مكسور،
    المصعد معطل، مشكلة في تجهيزات المبنى،
    إصلاح الأجهزة، صيانة مرافق الفندق.
    """,

    "Reception": """
    Hotel reception and front desk services.
    Guest check-in, check-out, guest registration,
    reception waiting times, front desk service,
    room key cards, reception staff assistance,
    arrival procedures, departure procedures,
    registration problems, reception communication,
    reception service quality, guest identification,
    room key problems, front desk complaints,
    reception staff behavior and reception delays.

    الاستقبال وخدمة مكتب الاستقبال،
    تسجيل الدخول، تسجيل الخروج،
    مشكلة في تسجيل النزيل، التأخير في الاستقبال،
    انتظار طويل عند الاستقبال،
    بطاقة الغرفة لا تعمل، مشكلة في مفتاح الغرفة،
    إجراءات الوصول، إجراءات المغادرة،
    خدمة الاستقبال سيئة،
    موظف الاستقبال لا يتعاون،
    مشكلة في التواصل مع الاستقبال،
    تأخير تسليم الغرفة عند الوصول،
    مشكلة في تسجيل البيانات،
    شكوى على خدمة الاستقبال،
    تأخير إجراءات المغادرة.
    """,

    "Parking": """
    Hotel parking and vehicle parking services.
    Narrow parking spaces, parking space too small,
    insufficient parking space, cars not fitting,
    parking availability, parking congestion,
    vehicle access, parking entrance problems,
    parking exit problems, parking organization,
    difficulty maneuvering cars, parking capacity,
    parking area size and parking assistance.

    مواقف السيارات، الموقف صغير،
    الموقف ضيق، السيارة لا تتسع في الموقف،
    مساحة موقف السيارة غير كافية،
    لا يوجد موقف متاح، المواقف مزدحمة،
    صعوبة الوقوف، صعوبة تحريك السيارة،
    مشكلة في دخول السيارة،
    مشكلة في الخروج من المواقف،
    المواقف تحتاج تنظيم،
    عدد المواقف غير كاف،
    ضيق مساحة موقف السيارة،
    صعوبة ركن السيارة.
    """,

    "Food and Beverage": """
    Hotel restaurant and food services.
    Food quality, food taste, cold food,
    spoiled food, undercooked food, breakfast,
    buffet service, restaurant cleanliness,
    missing meals, restaurant waiting times,
    dining service, food temperature,
    restaurant staff service, meal quality,
    poor food presentation, food safety,
    dirty dining area, food variety problems.

    الأغذية والمشروبات وخدمات المطعم،
    الطعام سيئ، الأكل بارد،
    الطعام غير طازج، الطعام فاسد،
    الطعام غير ناضج، الفطور سيئ،
    بوفيه الإفطار سيئ، المطعم غير نظيف،
    الوجبة ناقصة، تأخر الطعام في المطعم،
    جودة الطعام منخفضة، طعم الأكل غير جيد،
    سوء خدمة المطعم، مشكلة في الوجبات،
    نقص أصناف الطعام، منطقة تناول الطعام متسخة،
    مشكلة في بوفيه الإفطار، الطعام غير آمن.
    """,

    "Room Service": """
    Hotel room service delivering food, drinks
    and requested items directly to guest rooms.
    In-room dining, food delivery to rooms,
    delayed room service, missing room orders,
    incorrect room service orders,
    room food requests, drink delivery,
    room service staff, delayed meal delivery,
    guest room supply requests,
    room service availability and response time.

    خدمة الغرف وتوصيل الطعام والمشروبات،
    طلب الطعام إلى الغرفة، طلب مشروبات للغرفة،
    خدمة الغرف متأخرة، الطعام لم يصل إلى الغرفة،
    الطلب ناقص، الطلب وصل خطأ،
    تأخر توصيل الطعام، طلب وجبة داخل الغرفة،
    خدمة الغرف لا تستجيب،
    طلب أدوات للغرفة، طلب مستلزمات للغرفة،
    تأخر تنفيذ طلب الغرفة،
    مشكلة في توصيل الطلبات للنزلاء.
    """,

    "Telephone and Central": """
    Hotel telephone systems and central switchboard.
    Broken room phones, telephone line problems,
    internal calls, external calls, call transfers,
    central switchboard problems, phone connection,
    room telephone malfunction, phone not working,
    inability to contact reception by phone,
    phone calls not connecting, telephone service faults.

    الهاتف والسنترال والاتصالات الفندقية،
    هاتف الغرفة لا يعمل، الهاتف معطل،
    مشكلة في خط الهاتف، مشكلة في الاتصال،
    لا أستطيع الاتصال بالاستقبال من الغرفة،
    السنترال لا يرد، الاتصال لا يصل،
    الهاتف لا يستقبل المكالمات،
    مشكلة في تحويل المكالمات،
    مشكلة في الاتصال الداخلي،
    الهاتف يفصل أثناء المكالمة،
    مشكلة في خدمة الهاتف.
    """,

    "Bell Desk": """
    Hotel bell desk and luggage assistance services.
    Carrying guest bags, luggage transportation,
    luggage delivery to guest rooms, missing luggage,
    delayed luggage delivery, baggage collection,
    luggage storage, porter assistance,
    guest arrival luggage support,
    guest departure luggage support,
    luggage handling requests and baggage service.

    حمل الأمتعة ونقل الحقائب،
    مساعدة النزلاء في حمل الحقائب،
    الحقائب لم تصل إلى الغرفة،
    تأخر نقل الأمتعة، عامل الحقائب لا يساعد،
    الأمتعة لم يتم توصيلها،
    طلب نقل الشنط، خدمة حمل الحقائب سيئة،
    أحتاج عامل أمتعة، الحقائب ثقيلة،
    مشكلة في استلام الأمتعة،
    تأخر توصيل الحقائب إلى الغرفة،
    تخزين الحقائب، نقل الأمتعة عند المغادرة.
    """,

    "Laundry": """
    Hotel laundry and guest clothing services.
    Washing clothes, drying clothes, ironing,
    delayed laundry, missing clothes,
    damaged clothes after washing,
    dirty clothes after laundry,
    laundry collection, laundry delivery,
    garment care, laundry stains,
    guest laundry service and laundry requests.

    المغسلة وخدمات غسل ملابس النزلاء،
    غسيل الملابس، تجفيف الملابس، كي الملابس،
    غسيل الملابس متأخر، الملابس لم تصل،
    الملابس غير نظيفة بعد الغسيل،
    الملابس تضررت في المغسلة،
    الملابس مفقودة، خدمة المغسلة سيئة،
    الملابس تحتاج تنظيف أو كي،
    الملابس فيها بقع بعد الغسيل،
    تأخر استلام الملابس،
    مشكلة في خدمة غسيل الملابس.
    """,

    "Information Technology": """
    Hotel information technology and digital systems.
    Internet problems, WiFi connection problems,
    slow internet, network access problems,
    computer systems, software problems,
    electronic system failures, IT equipment,
    login issues, digital services,
    computer malfunction, network connectivity,
    hotel internet access and technical support.

    تقنية المعلومات والأنظمة الإلكترونية،
    الإنترنت لا يعمل، الواي فاي ضعيف،
    لا أستطيع الاتصال بشبكة الفندق،
    مشكلة في الشبكة، الكمبيوتر لا يعمل،
    النظام الإلكتروني معطل، مشكلة تقنية في النظام،
    الإنترنت بطيء، كلمة مرور الواي فاي لا تعمل،
    مشكلة في تسجيل الدخول إلى النظام،
    جهاز الكمبيوتر معطل،
    مشكلة في الاتصال بالإنترنت،
    خدمة الإنترنت غير متوفرة.
    """,

    "Guest Relations": """
    Guest relations, guest satisfaction and complaint handling.
    Rude employees, disrespectful staff,
    employee misconduct, staff aggression,
    employee threatening a guest,
    employee trying to hit a guest,
    poor staff behavior, guest safety concerns,
    unresolved complaints, poor customer service,
    guest care, service recovery,
    complaint follow-up, guest experience,
    unprofessional employee behavior,
    guest dissatisfaction with hotel services.

    علاقات النزلاء ورضا النزلاء ومتابعة الشكاوى،
    سوء تعامل الموظفين، موظف غير محترم،
    موظف تعامل معي بطريقة سيئة،
    الموظف حاول يضربني، موظف هددني،
    موظف يصرخ على النزيل، سوء سلوك موظف،
    شكوى على أحد الموظفين، عدم احترام النزيل،
    مشكلة مع موظف الفندق، أريد تقديم شكوى،
    لم يتم حل شكواي، الإدارة لم تتعامل مع المشكلة،
    سوء خدمة العملاء، النزيل غير راض عن الخدمة،
    شكوى تتعلق بسلامة النزيل،
    تصرف غير مهني من الموظف.
    """,

    "Reservations": """
    Hotel reservations and room booking services.
    Room booking problems, booking confirmation,
    reservation changes, room allocation,
    booking errors, room type requests,
    booking dates, booking cancellations,
    changing booked rooms, room size requests,
    room availability, incorrect room assignment,
    reservation modifications, room booking details.

    الحجوزات وحجز الغرف وتأكيد الحجوزات،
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
    """
}

# A separate label for unclear or unrelated complaints
UNCLEAR_LABEL = """
An unclear hotel complaint, a complaint with insufficient information,
a complaint that does not clearly belong to any hotel department,
an unrelated complaint or a complaint with an uncertain department.
"""

# Candidate labels used by the AI model
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(text):
    """
    Normalize Arabic and English complaint text.
    This function cleans text without assigning a department.
    """

    if not text:
        return ""

    text = str(text).strip().lower()

    # Normalize Unicode characters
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
    Match the model's predicted description to a department.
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
    The model compares the complaint meaning with department descriptions.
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
            hypothesis_template="This hotel complaint is about {}.",
            multi_label=False,
        )

        predicted_label = result["labels"][0]

        confidence = float(result["scores"][0])

        department = get_department_from_label(predicted_label)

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

        print("AI classification error:", repr(e))

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "status": NEEDS_REVIEW,
        }


def get_department_scores(complaint):
    """
    Return AI confidence scores for all departments.
    """

    cleaned_complaint = clean_complaint(complaint)

    if not cleaned_complaint:
        return {}

    try:

        classifier = get_classifier()

        result = classifier(
            cleaned_complaint,
            candidate_labels=MODEL_LABELS,
            hypothesis_template="This hotel complaint is about {}.",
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

        print("AI scoring error:", repr(e))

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
        "The parking space is too small for my car",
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
