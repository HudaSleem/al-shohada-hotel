import re
import unicodedata
import threading
import logging

import torch
from gliclass import GLiClassModel, ZeroShotClassificationPipeline
from transformers import AutoTokenizer

# =========================================================
# Al Shohada Hotel - Arabic & English AI Complaint Classifier
# Model: GLiClass Multilang Mini
# =========================================================

MODEL_NAME = "knowledgator/gliclass-multilang-mini"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

# ---------------------------------------------------------
# Hotel Departments
# ---------------------------------------------------------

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
    "Security",
    "Public Areas",
    "Other Services",
]

NEEDS_REVIEW = "Needs Review"

# ---------------------------------------------------------
# Department descriptions and examples
# Arabic and English descriptions are used together
# to help the multilingual model understand each department.
# ---------------------------------------------------------

DEPARTMENT_DESCRIPTIONS = {
    "Housekeeping": (
        "Housekeeping department. Room cleaning, dirty rooms, "
        "unclean bathrooms, dirty toilets, bad smells in the room, "
        "dirty bedsheets, changing sheets, dirty towels, missing towels, "
        "room amenities replenishment, insects inside guest rooms, "
        "cleaning and hygiene problems. "
        "قسم التدبير المنزلي. تنظيف الغرف والحمامات ودورات المياه، "
        "الغرفة غير النظيفة، الروائح السيئة، الشراشف والمناشف المتسخة، "
        "تغيير المفارش، نقص مستلزمات الغرفة، الحشرات داخل الغرفة."
    ),

    "Maintenance": (
        "Maintenance department. Broken air conditioner, AC not cooling, "
        "hot room because of faulty AC, water leakage, broken shower, "
        "plumbing problems, electrical problems, broken furniture, "
        "damaged equipment, technical faults and repairs. "
        "قسم الصيانة. المكيف لا يبرد، الغرفة حارة بسبب عطل المكيف، "
        "تسرب المياه، الدش أو السباكة المعطلة، الأعطال الكهربائية، "
        "الأثاث أو الأجهزة المكسورة، الأعطال التي تحتاج إصلاح."
    ),

    "Reception": (
        "Reception and front desk. Check-in, check-out, room assignment, "
        "reception staff behavior, rude receptionist, waiting at reception, "
        "registration and front desk service problems. "
        "قسم الاستقبال. تسجيل الدخول والخروج، تخصيص الغرف، "
        "سوء تعامل موظفي الاستقبال، التأخير عند الاستقبال، "
        "مشاكل التسجيل وخدمة مكتب الاستقبال."
    ),

    "Parking": (
        "Parking department. Parking spaces, car parking availability, "
        "valet parking and parking service problems. "
        "قسم المواقف. مواقف السيارات، عدم توفر موقف، "
        "خدمة صف السيارات ومشاكل المواقف."
    ),

    "Food and Beverage": (
        "Food and Beverage department. Hotel restaurant, dining service, "
        "restaurant food quality, cold food served in restaurant, "
        "restaurant cleanliness, restaurant staff and dining experience. "
        "قسم الأغذية والمشروبات. المطعم، جودة الطعام، "
        "نظافة المطعم، الطعام البارد في المطعم، خدمة موظفي المطعم."
    ),

    "Room Service": (
        "Room Service department. Food and drink orders delivered to guest "
        "rooms, late room food delivery, missing room order, incorrect "
        "food order delivered to the room and in-room dining service. "
        "قسم خدمة الغرف. طلبات الطعام والشراب داخل الغرفة، "
        "تأخر توصيل الطلب، الطلب الناقص أو الخطأ، خدمة الطعام للغرفة."
    ),

    "Telephone and Central": (
        "Telephone and Central department. Hotel telephone, room phone, "
        "operator, telephone calls, central switchboard and phone problems. "
        "قسم الهاتف والسنترال. هاتف الغرفة، الاتصالات، "
        "موظف السنترال ومشاكل الهاتف."
    ),

    "Bell Desk": (
        "Bell Desk department. Luggage, baggage, bags, suitcase handling, "
        "porter service, luggage delivery and luggage assistance. "
        "قسم حمل الأمتعة. الحقائب، نقل الشنط، "
        "خدمة عامل حمل الأمتعة والمساعدة في الأمتعة."
    ),

    "Laundry": (
        "Laundry department. Washing guest clothes, dry cleaning, "
        "ironing, missing laundry, delayed laundry and clothing service. "
        "قسم المغسلة. غسل ملابس النزلاء، الكي، التنظيف الجاف، "
        "تأخر أو فقدان الملابس."
    ),

    "Information Technology": (
        "Information Technology department. WiFi, internet connection, "
        "computer systems, television signal, technical network problems "
        "and hotel technology support. "
        "قسم تقنية المعلومات. الواي فاي، الإنترنت، "
        "مشاكل الشبكة والتلفزيون والأنظمة التقنية."
    ),

    "Guest Relations": (
        "Guest Relations department. Guest satisfaction, general guest "
        "complaints, guest communication, customer care and follow-up "
        "on guest concerns not directly related to another department. "
        "قسم علاقات النزلاء. رضا النزلاء، الشكاوى العامة، "
        "التواصل مع النزيل وخدمة العملاء ومتابعة الملاحظات العامة."
    ),

    "Reservations": (
        "Reservations department. Room booking, reservation confirmation, "
        "booking changes, cancellation, booking dates, reservation errors "
        "and room availability before arrival. "
        "قسم الحجوزات. حجز الغرف، تأكيد الحجز، تعديل الحجز، "
        "الإلغاء، تواريخ الحجز وأخطاء الحجز."
    ),

    "Security": (
        "Security department. Safety, security incidents, suspicious "
        "activity, lost property security concerns, threats and "
        "personal safety problems. "
        "قسم الأمن. السلامة، الحوادث الأمنية، "
        "التصرفات المشبوهة ومشاكل أمن النزلاء."
    ),

    "Public Areas": (
        "Public Areas department. Hotel lobby, corridors, elevators, "
        "public toilets, shared spaces and cleanliness of common areas "
        "outside guest rooms. "
        "قسم المناطق العامة. اللوبي، الممرات، المصاعد، "
        "دورات المياه العامة ونظافة الأماكن المشتركة خارج الغرف."
    ),

    "Other Services": (
        "Other Services department. Hotel complaints that do not clearly "
        "belong to housekeeping, maintenance, reception, food service "
        "or another defined hotel department. "
        "الخدمات الأخرى. الشكاوى التي لا تتبع بوضوح "
        "أي قسم من أقسام الفندق المحددة."
    ),
}

# ---------------------------------------------------------
# Model initialization
# ---------------------------------------------------------

_model = None
_tokenizer = None
_classifier = None

_model_lock = threading.Lock()


def load_model():
    global _model, _tokenizer, _classifier

    if _classifier is not None:
        return _classifier

    with _model_lock:
        if _classifier is not None:
            return _classifier

        logger.info("Loading multilingual hotel complaint AI model...")

        _model = GLiClassModel.from_pretrained(MODEL_NAME)

        _tokenizer = AutoTokenizer.from_pretrained(
            MODEL_NAME
        )

        _classifier = ZeroShotClassificationPipeline(
            _model,
            _tokenizer,
            classification_type="multi-label",
            device=DEVICE,
        )

        logger.info("AI model loaded successfully.")

    return _classifier


# ---------------------------------------------------------
# Text normalization
# ---------------------------------------------------------

def normalize_text(text):
    if text is None:
        return ""

    text = str(text)

    text = unicodedata.normalize(
        "NFKC",
        text
    )

    # Normalize Arabic character variations
    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ؤ", "و", text)
    text = re.sub(r"ئ", "ي", text)

    # Remove Arabic diacritics
    text = re.sub(
        r"[\u064B-\u065F\u0670]",
        "",
        text
    )

    # Remove repeated characters
    text = re.sub(
        r"(.)\1{3,}",
        r"\1\1",
        text
    )

    # Remove extra spaces
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


def clean_complaint(text):
    text = normalize_text(text)

    text = re.sub(
        r"[^\w\s\u0600-\u06FF]",
        " ",
        text
    )

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return text.strip()


# ---------------------------------------------------------
# AI Classification
# ---------------------------------------------------------

def get_department_scores(complaint):
    complaint = clean_complaint(complaint)

    if not complaint:
        return {}

    classifier = load_model()

    labels = [
        DEPARTMENT_DESCRIPTIONS[department]
        for department in DEPARTMENTS
    ]

    results = classifier(
        complaint,
        labels,
        threshold=0.0
    )[0]

    scores = {}

    for result in results:
        label_description = result["label"]

        for department, description in DEPARTMENT_DESCRIPTIONS.items():
            if description == label_description:
                scores[department] = float(
                    result["score"]
                )
                break

    return scores


def classify_department(complaint):
    scores = get_department_scores(complaint)

    if not scores:
        return NEEDS_REVIEW

    best_department = max(
        scores,
        key=scores.get
    )

    return best_department


# ---------------------------------------------------------
# Complaint analysis
# ---------------------------------------------------------

def analyze_complaint(complaint):
    complaint = clean_complaint(complaint)

    if not complaint:
        return {
            "department": NEEDS_REVIEW,
            "scores": {},
            "confidence": 0.0,
        }

    scores = get_department_scores(complaint)

    if not scores:
        return {
            "department": NEEDS_REVIEW,
            "scores": {},
            "confidence": 0.0,
        }

    sorted_scores = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    best_department, best_score = sorted_scores[0]

    second_score = (
        sorted_scores[1][1]
        if len(sorted_scores) > 1
        else 0.0
    )

    # Low confidence or close department scores require review.
    if best_score < 0.35 or (
        best_score - second_score < 0.05
    ):
        department = NEEDS_REVIEW
    else:
        department = best_department

    return {
        "department": department,
        "scores": scores,
        "confidence": best_score,
    }


# ---------------------------------------------------------
# Background worker
# ---------------------------------------------------------

def start_worker():
    try:
        load_model()
        logger.info("AI worker started successfully.")

    except Exception as error:
        logger.exception(
            "AI worker failed to start: %s",
            error
        )
