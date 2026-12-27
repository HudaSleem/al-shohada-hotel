import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Hugging Face multilingual zero-shot classification model
MODEL_NAME = "Horizon-Labs/multilingualzeroshot-small"

# Complaints that cannot be classified confidently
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

# Bilingual descriptions and complaint examples for each department.
# The model uses these descriptions to compare the complaint meaning
# with the responsibilities of each hotel department.

DEPARTMENT_LABELS = {

    "Housekeeping": """
    Housekeeping department responsible for room cleaning,
    bathroom cleaning, toilet cleaning, room arrangement,
    cleanliness, hygiene, dirty rooms, dirty bathrooms,
    dirty floors, dirty towels, cleaning guest rooms,
    housekeeping service and room tidiness.

    قسم التدبير الفندقي المسؤول عن تنظيف الغرف والحمامات
    ودورات المياه وترتيب الغرف والنظافة العامة.
    الحمام غير نظيف، المرحاض يحتاج تنظيف، دورة المياه متسخة،
    الغرفة تحتاج تنظيف، الغرفة تحتاج ترتيب،
    الأرضيات غير نظيفة، المناشف متسخة،
    رائحة كريهة في الحمام، النظافة سيئة،
    تنظيف غرفة النزيل، ترتيب الأثاث،
    تنظيف الحمام، الغرفة غير مرتبة.
    """,

    "Maintenance": """
    Maintenance department responsible for repairing
    broken equipment, air conditioning, electrical systems,
    plumbing, water leaks, blocked drains, broken toilets,
    broken showers, room repairs, technical faults,
    lights not working, AC not cooling and facility defects.

    قسم الصيانة المسؤول عن إصلاح الأعطال والمعدات
    والتكييف والكهرباء والسباكة.
    المكيف لا يعمل، المكيف لا يبرد، عطل في التكييف،
    تسرب الماء، انسداد المرحاض، الدش لا يعمل،
    المغسلة معطلة، الأنوار لا تعمل،
    مشكلة في الكهرباء، جهاز الغرفة لا يعمل،
    عطل في التلفزيون، إصلاح الغرفة،
    مشكلة تقنية في تجهيزات الغرفة.
    """,

    "Reception": """
    Reception department responsible for front desk,
    check in, check out, reception service,
    front desk staff, waiting at reception,
    guest registration, room key problems,
    reception communication and arrival service.

    قسم الاستقبال المسؤول عن تسجيل الدخول والخروج
    وخدمة مكتب الاستقبال واستقبال النزلاء.
    مشكلة في تسجيل الدخول، مشكلة في تسجيل الخروج،
    التأخير في الاستقبال، موظف الاستقبال لا يتعاون،
    مشكلة في بطاقة الغرفة، انتظار طويل عند الاستقبال،
    سوء خدمة الاستقبال، مشكلة في إجراءات الوصول،
    موظف الاستقبال لا يرد، مشكلة في تسجيل النزيل.
    """,

    "Parking": """
    Parking department responsible for car parking,
    parking spaces, parking capacity, vehicle access,
    narrow parking spaces, parking availability,
    parking security and parking area problems.

    قسم المواقف المسؤول عن مواقف السيارات ومساحتها
    وتوفرها وسهولة دخول السيارات وخروجها.
    الموقف صغير، الموقف ضيق، السيارة لا تتسع في الموقف،
    مساحة موقف السيارة غير كافية،
    صعوبة الوقوف، لا يوجد موقف متاح،
    المواقف مزدحمة، مشكلة في دخول السيارة،
    مشكلة في الخروج من المواقف.
    """,

    "Food and Beverage": """
    Food and Beverage department responsible for restaurant,
    food quality, food taste, meals, breakfast,
    dining service, restaurant cleanliness,
    food temperature, spoiled food and restaurant staff.

    قسم الأغذية والمشروبات المسؤول عن المطعم
    وجودة الطعام والوجبات وخدمة تناول الطعام.
    الطعام سيئ، الأكل بارد، الطعام غير طازج،
    الفطور سيئ، جودة الطعام منخفضة،
    المطعم غير نظيف، الوجبة ناقصة،
    طعم الأكل غير جيد، تأخر الطعام في المطعم،
    مشكلة في بوفيه الإفطار، سوء خدمة المطعم.
    """,

    "Room Service": """
    Room Service department responsible for food and drinks
    delivered to guest rooms, in-room dining,
    room orders, delayed room service,
    missing room service items and service requests
    delivered directly to the guest room.

    قسم خدمة الغرف المسؤول عن طلبات الطعام والشراب
    التي تصل إلى غرفة النزيل.
    طلب الطعام إلى الغرفة، خدمة الغرف متأخرة،
    طلب مشروبات للغرفة، الطعام لم يصل إلى الغرفة،
    الطلب ناقص، طلب خدمة غرف،
    تأخر توصيل الطعام، طلب وجبة داخل الغرفة،
    خدمة الغرف لا تستجيب.
    """,

    "Telephone and Central": """
    Telephone and Central department responsible for hotel
    phone systems, room telephone, central switchboard,
    telephone calls, call transfers, phone line faults
    and communication through hotel telephone services.

    قسم الهاتف والسنترال المسؤول عن هواتف الفندق
    والاتصالات الداخلية والخارجية والسنترال.
    هاتف الغرفة لا يعمل، الهاتف معطل،
    لا أستطيع الاتصال بالاستقبال من الغرفة،
    مشكلة في خط الهاتف، السنترال لا يرد،
    الاتصال لا يصل، الهاتف لا يستقبل المكالمات،
    مشكلة في تحويل المكالمات.
    """,

    "Bell Desk": """
    Bell Desk department responsible for luggage handling,
    baggage assistance, carrying bags,
    luggage delivery, luggage storage,
    guest arrival and departure luggage support.

    قسم حمل الأمتعة المسؤول عن نقل الحقائب
    ومساعدة النزلاء في الأمتعة عند الوصول والمغادرة.
    الحقائب لم تصل إلى الغرفة، أحتاج مساعدة في حمل الحقائب،
    تأخر نقل الأمتعة، عامل الحقائب لا يساعد،
    الأمتعة لم يتم توصيلها، طلب نقل الشنط،
    خدمة حمل الحقائب سيئة، أحتاج عامل أمتعة.
    """,

    "Laundry": """
    Laundry department responsible for washing,
    drying, ironing and cleaning clothes,
    guest laundry service, missing laundry,
    damaged clothes, delayed laundry delivery
    and laundry collection.

    قسم المغسلة المسؤول عن غسل وكي وتجفيف الملابس
    وخدمة غسيل ملابس النزلاء.
    غسيل الملابس متأخر، الملابس لم تصل،
    الملابس غير نظيفة بعد الغسيل،
    الملابس تضررت في المغسلة،
    طلب غسيل ملابس، تأخر كي الملابس،
    الملابس مفقودة، خدمة المغسلة سيئة،
    الملابس تحتاج تنظيف أو كي.
    """,

    "Information Technology": """
    Information Technology department responsible for
    hotel internet, WiFi, network connectivity,
    computer systems, software, digital services,
    technical network problems and IT equipment.

    قسم تقنية المعلومات المسؤول عن الإنترنت والشبكات
    والأنظمة والأجهزة التقنية.
    الإنترنت لا يعمل، الواي فاي ضعيف،
    لا أستطيع الاتصال بشبكة الفندق،
    مشكلة في الشبكة، الكمبيوتر لا يعمل،
    النظام الإلكتروني معطل، مشكلة تقنية في النظام،
    الإنترنت بطيء، كلمة مرور الواي فاي لا تعمل.
    """,

    "Guest Relations": """
    Guest Relations department responsible for guest
    satisfaction, handling complaints, staff behavior,
    guest care, service quality, disrespectful employees,
    rude staff, employee misconduct,
    guest safety concerns and complaint follow-up.

    قسم علاقات النزلاء المسؤول عن رضا النزلاء
    ومتابعة الشكاوى وسلوك الموظفين وجودة الخدمة.
    سوء تعامل الموظفين، موظف غير محترم،
    موظف تعامل معي بطريقة سيئة،
    الموظف حاول يضربني، موظف هددني،
    موظف يصرخ على النزيل، سوء سلوك موظف،
    شكوى على أحد الموظفين، عدم احترام النزيل،
    أريد تقديم شكوى، لم يتم حل شكواي،
    الإدارة لم تتعامل مع المشكلة.
    """,

    "Reservations": """
    Reservations department responsible for room bookings,
    reservation changes, booking confirmation,
    room allocation, reservation errors,
    room type requests, booking dates,
    booking cancellations and reservation details.

    قسم الحجوزات المسؤول عن حجز الغرف وتأكيد الحجز
    وتغيير تفاصيل الحجز وتخصيص الغرف.
    مشكلة في الحجز، الحجز غير مؤكد،
    أريد تغيير الحجز، حجز غرفة غير مناسبة،
    حجز غرفة صغيرة، أريد غرفة أكبر،
    خطأ في تاريخ الحجز، إلغاء الحجز،
    مشكلة في نوع الغرفة المحجوزة،
    تم تخصيص غرفة غير الغرفة المطلوبة.
    """,
}

# Additional label for unclear or unrelated complaints
UNCLEAR_LABEL = """
Unclear hotel complaint, unrelated complaint,
general complaint that does not belong to any hotel department,
uncertain department, complaint with insufficient information,
شكوى غير واضحة، شكوى لا تخص أي قسم من أقسام الفندق،
شكوى عامة، معلومات غير كافية لتحديد القسم،
شكوى لا يمكن تحديد القسم المسؤول عنها.
"""

# Model candidate labels
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(text):
    """
    Normalize Arabic and English complaint text.
    This function cleans text but does not determine the department.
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
    The model is cached to avoid loading it repeatedly.
    """

    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME
    )


def analyze_complaint(complaint, language=None):
    """
    Analyze a hotel complaint using multilingual zero-shot AI.
    The model compares the complaint with department descriptions.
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

        # Match the predicted description with its department
        department = NEEDS_REVIEW

        for department_name, description in DEPARTMENT_LABELS.items():
            if predicted_label == description:
                department = department_name
                break

        # Keep unclear complaints for human review
        if predicted_label == UNCLEAR_LABEL:
            department = NEEDS_REVIEW

        # Confidence threshold for uncertain predictions
        if confidence < 0.35:
            department = NEEDS_REVIEW

        top_predictions = []

        for label, score in zip(
            result["labels"][:3],
            result["scores"][:3]
        ):
            predicted_department = NEEDS_REVIEW

            for department_name, description in DEPARTMENT_LABELS.items():
                if label == description:
                    predicted_department = department_name
                    break

            if label == UNCLEAR_LABEL:
                predicted_department = NEEDS_REVIEW

            top_predictions.append({
                "department": predicted_department,
                "confidence": float(score),
            })

        return {
            "department": department,
            "confidence": confidence,
            "top_predictions": top_predictions,
            "status": "Completed" if department != NEEDS_REVIEW else NEEDS_REVIEW,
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
            for department_name, description in DEPARTMENT_LABELS.items():
                if label == description:
                    scores[department_name] = float(score)
                    break

            if label == UNCLEAR_LABEL:
                scores[NEEDS_REVIEW] = float(score)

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
    Classification is performed when analyze_complaint is called.
    """

    return None


if __name__ == "__main__":

    test_complaints = [
        "الحمام يحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "المكيف لا يعمل",
        "الموقف صغير جدا",
        "الموظف حاول يضربني",
        "I have issues in my bathroom, it is not clean",
        "The AC in my room is not working",
        "The parking section is too small for my car",
        "The employee tried to hit me",
        "I need to change the room because it is too small",
    ]

    for complaint in test_complaints:

        result = analyze_complaint(complaint)

        print("\nComplaint:", complaint)
        print("Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Status:", result["status"])
        print("Top predictions:", result["top_predictions"])
