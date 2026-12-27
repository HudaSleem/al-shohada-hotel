import re
import unicodedata
import logging
import threading

import torch
from gliclass import GLiClassModel, ZeroShotClassificationPipeline
from transformers import AutoTokenizer

# =========================================================
# Al Shohada Hotel Complaint Classification
# Arabic + English | GLiClass Multilingual AI
# =========================================================

MODEL_NAME = "knowledgator/gliclass-multilang-mini"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DEVICE = "cuda:0" if torch.cuda.is_available() else "cpu"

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

# =========================================================
# Department descriptions
# =========================================================

DEPARTMENT_DESCRIPTIONS = {
    "Housekeeping": (
        "Housekeeping: room cleaning, bathroom cleaning, "
        "dirty rooms, untidy rooms, bedsheets, towels, "
        "room hygiene, room amenities, insects in rooms. "
        "التدبير المنزلي: تنظيف الحمامات والغرف، ترتيب الغرفة، "
        "الشراشف والمناشف، النظافة، مستلزمات الغرفة، الحشرات."
    ),

    "Maintenance": (
        "Maintenance: broken equipment, air conditioning, "
        "AC not cooling, hot room due to AC failure, water leaks, "
        "plumbing, electrical faults, broken shower or furniture. "
        "الصيانة: أعطال المكيف، المكيف لا يبرد، تسرب المياه، "
        "السباكة، الكهرباء، الدش أو الأثاث المكسور."
    ),

    "Reception": (
        "Reception: front desk, check in, check out, "
        "room assignment, reception staff behavior, "
        "rude receptionist, registration problems. "
        "الاستقبال: تسجيل الدخول والخروج، موظف الاستقبال، "
        "سوء التعامل، تخصيص الغرف، مشاكل التسجيل."
    ),

    "Parking": (
        "Parking: parking spaces, car parking, valet service. "
        "المواقف: مواقف السيارات، صف السيارات، مشاكل المواقف."
    ),

    "Food and Beverage": (
        "Food and Beverage: restaurant service, restaurant food, "
        "food quality, dining, restaurant cleanliness. "
        "الأغذية والمشروبات: المطعم، جودة الطعام، "
        "نظافة المطعم، خدمة تناول الطعام."
    ),

    "Room Service": (
        "Room Service: food or drink delivery to guest room, "
        "late room food orders, missing or incorrect room orders. "
        "خدمة الغرف: طلب الطعام للغرفة، تأخر الطلب، "
        "الطلب الناقص أو الخطأ داخل الغرفة."
    ),

    "Telephone and Central": (
        "Telephone and Central: room phone, hotel telephone, "
        "operator, telephone connection problems. "
        "الهاتف والسنترال: هاتف الغرفة، الاتصالات، موظف السنترال."
    ),

    "Bell Desk": (
        "Bell Desk: luggage, baggage, suitcases, porter, "
        "luggage transportation and assistance. "
        "حمل الأمتعة: الحقائب، نقل الشنط، خدمة عامل الأمتعة."
    ),

    "Laundry": (
        "Laundry: guest clothes washing, ironing, dry cleaning, "
        "delayed or missing laundry. "
        "المغسلة: غسل الملابس، الكي، التنظيف الجاف، "
        "تأخر الملابس أو فقدانها."
    ),

    "Information Technology": (
        "Information Technology: WiFi, internet, computer systems, "
        "TV signal, network and technical problems. "
        "تقنية المعلومات: الواي فاي، الإنترنت، التلفزيون، "
        "مشاكل الأنظمة والشبكة."
    ),

    "Guest Relations": (
        "Guest Relations: guest satisfaction, general complaints, "
        "customer care, guest communication and follow-up. "
        "علاقات النزلاء: رضا النزيل، الشكاوى العامة، "
        "التواصل مع النزلاء ومتابعة الملاحظات."
    ),

    "Reservations": (
        "Reservations: room booking, reservation confirmation, "
        "booking changes, cancellation and booking errors. "
        "الحجوزات: حجز الغرف، تأكيد الحجز، تعديل الحجز، الإلغاء."
    ),

    "Security": (
        "Security: safety, security incidents, suspicious activity, "
        "threats and guest safety. "
        "الأمن: السلامة، الحوادث الأمنية، التصرفات المشبوهة."
    ),

    "Public Areas": (
        "Public Areas: lobby, corridors, elevators, shared spaces, "
        "public toilets and cleanliness outside guest rooms. "
        "المناطق العامة: اللوبي، الممرات، المصاعد، "
        "دورات المياه العامة والأماكن المشتركة."
    ),

    "Other Services": (
        "Other Services: hotel complaint that does not belong "
        "to any of the defined hotel departments. "
        "الخدمات الأخرى: شكوى لا تتبع أي قسم محدد."
    ),
}

# =========================================================
# Arabic and English examples for in-context AI learning
# =========================================================

EXAMPLES = [
    # Housekeeping
    {"text": "الحمامات تحتاج تنظيف", "labels": ["Housekeeping"]},
    {"text": "الحمام مو نظيف", "labels": ["Housekeeping"]},
    {"text": "الغرفة تحتاج ترتيب", "labels": ["Housekeeping"]},
    {"text": "أبغى تغيير الشراشف والمناشف", "labels": ["Housekeeping"]},
    {"text": "فيه حشرات داخل الغرفة", "labels": ["Housekeeping"]},
    {"text": "The bathroom needs cleaning", "labels": ["Housekeeping"]},
    {"text": "The room needs tidying up", "labels": ["Housekeeping"]},
    {"text": "The towels and bedsheets are dirty", "labels": ["Housekeeping"]},
    {"text": "My room is not clean", "labels": ["Housekeeping"]},

    # Maintenance
    {"text": "المكيف ما يبرد", "labels": ["Maintenance"]},
    {"text": "الغرفة حارة والمكيف خربان", "labels": ["Maintenance"]},
    {"text": "الدش مكسور", "labels": ["Maintenance"]},
    {"text": "فيه تسريب مياه من السقف", "labels": ["Maintenance"]},
    {"text": "The air conditioner is not working", "labels": ["Maintenance"]},
    {"text": "The shower is broken", "labels": ["Maintenance"]},
    {"text": "Water is leaking from the ceiling", "labels": ["Maintenance"]},

    # Reception
    {"text": "موظف الاستقبال كان سيئ التعامل", "labels": ["Reception"]},
    {"text": "تأخر تسجيل الدخول", "labels": ["Reception"]},
    {"text": "The receptionist was rude", "labels": ["Reception"]},
    {"text": "I have a problem checking in", "labels": ["Reception"]},

    # Parking
    {"text": "ما حصلت موقف للسيارة", "labels": ["Parking"]},
    {"text": "There is no parking space available", "labels": ["Parking"]},

    # Food and Beverage
    {"text": "الأكل في المطعم بارد", "labels": ["Food and Beverage"]},
    {"text": "المطعم غير نظيف", "labels": ["Food and Beverage"]},
    {"text": "The restaurant food was cold", "labels": ["Food and Beverage"]},
    {"text": "The restaurant is dirty", "labels": ["Food and Beverage"]},

    # Room Service
    {"text": "طلب الأكل للغرفة تأخر", "labels": ["Room Service"]},
    {"text": "طلب خدمة الغرف ما وصل", "labels": ["Room Service"]},
    {"text": "My room service order is late", "labels": ["Room Service"]},
    {"text": "The food I ordered to my room never arrived", "labels": ["Room Service"]},

    # Telephone and Central
    {"text": "هاتف الغرفة لا يعمل", "labels": ["Telephone and Central"]},
    {"text": "The room phone is not working", "labels": ["Telephone and Central"]},

    # Bell Desk
    {"text": "أحتاج مساعدة في حمل الشنط", "labels": ["Bell Desk"]},
    {"text": "I need help with my luggage", "labels": ["Bell Desk"]},

    # Laundry
    {"text": "ملابسي تأخرت من المغسلة", "labels": ["Laundry"]},
    {"text": "My laundry has not been returned", "labels": ["Laundry"]},

    # IT
    {"text": "الواي فاي لا يعمل", "labels": ["Information Technology"]},
    {"text": "The hotel internet is not working", "labels": ["Information Technology"]},

    # Guest Relations
    {"text": "أبغى أقدم شكوى عامة عن الفندق", "labels": ["Guest Relations"]},
    {"text": "I want to report a general problem with my stay", "labels": ["Guest Relations"]},

    # Reservations
    {"text": "أبغى أعدل تاريخ الحجز", "labels": ["Reservations"]},
    {"text": "I need to change my room reservation", "labels": ["Reservations"]},

    # Security
    {"text": "أشعر أن هناك مشكلة أمنية", "labels": ["Security"]},
    {"text": "I have a safety concern", "labels": ["Security"]},

    # Public Areas
    {"text": "الممرات في الفندق غير نظيفة", "labels": ["Public Areas"]},
    {"text": "The hotel lobby is dirty", "labels": ["Public Areas"]},

    # Other Services
    {"text": "عندي طلب لا يخص أي قسم من الأقسام", "labels": ["Other Services"]},
    {"text": "I have a hotel request that does not fit other departments", "labels": ["Other Services"]},
]

# =========================================================
# Model loading
# =========================================================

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

        logger.info("Loading GLiClass multilingual AI model")

        _model = GLiClassModel.from_pretrained(MODEL_NAME)
        _tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

        _classifier = ZeroShotClassificationPipeline(
            _model,
            _tokenizer,
            classification_type="single-label",
            device=DEVICE,
        )

        logger.info("AI model loaded successfully")

    return _classifier


# =========================================================
# Text processing
# =========================================================

def normalize_text(text):
    if text is None:
        return ""

    text = str(text)
    text = unicodedata.normalize("NFKC", text)

    text = re.sub(r"[إأآا]", "ا", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"ؤ", "و", text)
    text = re.sub(r"ئ", "ي", text)

    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)
    text = re.sub(r"(.)\1{3,}", r"\1\1", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_complaint(text):
    return normalize_text(text)


# =========================================================
# AI classification
# =========================================================

def get_department_scores(complaint):
    complaint = clean_complaint(complaint)

    if not complaint:
        return {}

    classifier = load_model()

    labels = list(DEPARTMENTS)

    prompt = """
    You are classifying hotel guest complaints into exactly one hotel department.

    Understand Arabic, Saudi Arabic dialect, and English.
    Select the department that is responsible for solving the actual problem.

    Room cleaning, bathroom cleaning, room tidying, dirty towels,
    dirty sheets, and room hygiene belong to Housekeeping.

    Broken air conditioning, plumbing, electrical faults, water leaks,
    and broken equipment belong to Maintenance.

    Food ordered to the guest room belongs to Room Service.
    Restaurant dining problems belong to Food and Beverage.

    Front desk and check-in problems belong to Reception.

    Do not confuse cleaning with repair.
    Do not confuse room service with restaurant service.
    """

    results = classifier(
        complaint,
        labels,
        threshold=0.0,
        prompt=prompt,
        examples=EXAMPLES,
    )[0]

    scores = {}

    for result in results:
        label = result.get("label")
        score = result.get("score", 0.0)

        if label in DEPARTMENTS:
            scores[label] = float(score)

    return scores


def classify_department(complaint):
    try:
        scores = get_department_scores(complaint)

        if not scores:
            return NEEDS_REVIEW

        return max(scores, key=scores.get)

    except Exception as error:
        logger.exception("Classification error: %s", error)
        return NEEDS_REVIEW


# =========================================================
# Complaint analysis
# =========================================================

def analyze_complaint(complaint):
    try:
        scores = get_department_scores(complaint)

        if not scores:
            return {
                "department": NEEDS_REVIEW,
                "scores": {},
                "confidence": 0.0,
            }

        department = max(scores, key=scores.get)

        return {
            "department": department,
            "scores": scores,
            "confidence": scores[department],
        }

    except Exception as error:
        logger.exception("Complaint analysis error: %s", error)

        return {
            "department": NEEDS_REVIEW,
            "scores": {},
            "confidence": 0.0,
        }


# =========================================================
# Background worker
# =========================================================

def start_worker():
    try:
        load_model()
        logger.info("AI classification worker started")

    except Exception as error:
        logger.exception("AI worker failed: %s", error)
