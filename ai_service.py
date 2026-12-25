import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Al Shohada Hotel - Hybrid Arabic/English complaint classification
# Rule-based routing for clear complaints + Hugging Face zero-shot for ambiguous cases.
# No Gemini. Public functions and return structure are kept compatible.

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"
NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations"
]

# Short, distinct descriptions for the zero-shot model.
DEPARTMENT_LABELS = {
    "Maintenance": "Maintenance / الصيانة: repair or malfunction of air conditioning, lights, plumbing, doors, bathroom fixtures, and room equipment / أعطال المكيفات والإنارة والسباكة والأبواب وتجهيزات الغرف",
    "Reception": "Reception / الاستقبال: check-in, check-out, room keys, guest registration, reception billing and payment / إجراءات الدخول والخروج ومفاتيح الغرف والتسجيل وفواتير الاستقبال",
    "Parking": "Parking / مواقف السيارات: parking spaces, vehicle access and valet parking / المواقف ودخول السيارات وخدمة صف السيارات",
    "Food and Beverage": "Food and Beverage / الأغذية والمشروبات: restaurant, buffet, breakfast, food quality, food temperature and restaurant cleanliness / المطعم والبوفيه والفطور وجودة الطعام وحرارته ونظافة المطعم",
    "Room Service": "Room Service / خدمة الغرف: food delivery to rooms, towels, pillows, blankets, water, room amenities and room cleaning requests / توصيل الطعام للغرف وطلبات المناشف والمخدات والبطانيات والمياه وتنظيف الغرف",
    "Telephone and Central": "Telephone and Central / الهاتف والسنترال: room telephone, hotel operator, central calls and wake-up calls / هاتف الغرفة والسنترال ومكالمات الفندق وطلبات الإيقاظ",
    "Bell Desk": "Bell Desk / مكتب حمل الأمتعة: luggage delivery, luggage storage and help carrying bags / توصيل الأمتعة وحفظها والمساعدة في حمل الحقائب",
    "Laundry": "Laundry / المغسلة: washing, ironing, collection, delivery, lost or damaged guest clothes / غسل وكي واستلام وتسليم ملابس النزلاء وفقدانها أو تلفها",
    "Information Technology": "Information Technology / تقنية المعلومات: hotel WiFi, internet, computer, printer, software and network problems / الواي فاي والإنترنت والحواسيب والطابعات والبرامج ومشاكل الشبكة",
    "Guest Relations": "Guest Relations / علاقات النزلاء: guest dissatisfaction, rude staff, poor treatment, service complaints and escalation to management / عدم رضا النزلاء وسوء تعامل الموظفين والشكاوى من الخدمة وطلب المدير",
    "Reservations": "Reservations / الحجوزات: room booking, confirmation, cancellation, availability and changing booking dates / حجز الغرف وتأكيد الحجز وإلغاؤه وتوفر الغرف وتغيير تواريخ الحجز"
}

# Strong phrase rules are checked before the AI model. Phrases are normalized first.
# Keep patterns specific so a mere mention of a department does not override complaint meaning.
RULES = [
    ("Maintenance", [
        r"\bair condition(?:er|ing)?\b.*\b(?:not working|broken|not cooling|doesn.t work)\b",
        r"\b(?:ac|a c)\b.*\b(?:not working|broken|not cooling)\b",
        r"\b(?:المكيف|مكيف|التكييف|التكييفات)\b.*\b(?:ما يشتغل|ما يبرد|خربان|عطلان|متعطل|ما يشتغل)\b",
        r"\b(?:تسريب|تسرب|تهريب)\b.*\b(?:موية|ماء|الماء)\b",
        r"\b(?:لمبه|لمبة|light|lights)\b.*\b(?:خربانه|خربان|broken|not working)\b",
        r"\b(?:الحمام|مرحاض|toilet|shower|حنفيه|سيفون|بلاعه)\b.*\b(?:خربان|مسدود|تسريب|broken|blocked|leaking|not working)\b",
        r"\bmaintenance\b"
    ]),
    ("Guest Relations", [
        r"\b(?:rude|unprofessional|bad attitude|treated me badly|poor treatment|disrespectful)\b",
        r"\b(?:موظف|الموظف|موظفه|الموظفه|عامل|العمال)\b.*\b(?:وقح|سيء التعامل|تعامل|ما احترم|غير محترم)\b",
        r"\b(?:كان|كانت)\b.*\b(?:وقح|وقحه|سيء|سيئه)\b",
        r"\b(?:ابغى|اريد)\b.*\b(?:اكلم|اتكلم مع)\b.*\b(?:المدير|مدير)\b",
        r"\bguest relations\b"
    ]),
    ("Reception", [
        r"\b(?:reception|front desk)\b.*\b(?:check in|check out|key|card|bill|payment|booking)\b",
        r"\b(?:room key|key card)\b.*\b(?:not working|does not work|broken)\b",
        r"\b(?:مفتاح|كرت|بطاقه)\b.*\b(?:الغرفه|الغرفة)\b.*\b(?:ما يفتح|ما تفتح|ما يشتغل|عطلان)\b",
        r"\b(?:تسجيل الدخول|تسجيل الخروج|الاستقبال)\b.*\b(?:تأخر|مشكل|خطأ)\b"
    ]),
    ("Reservations", [
        r"\b(?:change|modify|cancel|confirm)\b.*\b(?:reservation|booking|booking date|room booking)\b",
        r"\b(?:reservation|booking)\b.*\b(?:cancelled|canceled|confirmation|wrong date|change)\b",
        r"\b(?:تغيير|تغير|تعديل|الغاء|إلغاء|تأكيد)\b.*\b(?:الحجز|حجزي|موعد الحجز)\b",
        r"\b(?:حجزي|الحجز)\b.*\b(?:انلغى|ملغي|ما تأكد|خطأ|تاريخ غلط)\b"
    ]),
    ("Parking", [
        r"\b(?:parking|car park|parking lot)\b.*\b(?:full|space|spot|no space|cannot find|problem)\b",
        r"\b(?:موقف|المواقف|مواقف السيارات|باركنق|باركينج)\b.*\b(?:ما فيه|ممتلئ|ممتلئه|ما لقيت|مشكله)\b"
    ]),
    ("Food and Beverage", [
        r"\b(?:restaurant|buffet|breakfast|lunch|dinner)\b.*\b(?:cold|bad|poor|dirty|unclean|spoiled|wrong|late)\b",
        r"\b(?:food|meal|meal in restaurant)\b.*\b(?:cold|bad|poor|spoiled|wrong)\b",
        r"\b(?:المطعم|البوفيه|الفطور|الغداء|العشاء|الاكل|الأكل)\b.*\b(?:بارد|سيء|مو كويس|مو نظيف|وسخ|خربان|تأخر)\b"
    ]),
    ("Room Service", [
        r"\b(?:room service)\b.*\b(?:late|missing|not arrived|wrong|request)\b",
        r"\b(?:ordered|order)\b.*\b(?:to my room|room service)\b.*\b(?:not arrived|late|missing)\b",
        r"\b(?:مناشف|منشفه|مخده|مخدات|بطانيه|موية|ماء)\b.*\b(?:ابغى|احتاج|ناقص|ما وصل|ما جابوا)\b",
        r"\b(?:الغرفه|الغرفة)\b.*\b(?:تحتاج تنظيف|مو نظيفه|وسخه|ما تنظفت)\b"
    ]),
    ("Telephone and Central", [
        r"\b(?:room telephone|room phone|hotel phone|operator|central)\b.*\b(?:not working|does not work|no answer|broken)\b",
        r"\b(?:تلفون الغرفه|هاتف الغرفه|السنترال|الاوبريتر)\b.*\b(?:ما يشتغل|ما يرد|ما يجاوب|عطلان)\b"
    ]),
    ("Bell Desk", [
        r"\b(?:luggage|baggage|bags)\b.*\b(?:not delivered|missing|lost|carry|help)\b",
        r"\b(?:شنط|شنطتي|العفش|الحقائب)\b.*\b(?:ما وصلت|ما وصل|ضاعت|نقل|مساعده)\b"
    ]),
    ("Laundry", [
        r"\b(?:laundry)\b.*\b(?:lost|damaged|late|missing|not returned)\b",
        r"\b(?:clothes|clothing|shirt|dress)\b.*\b(?:laundry|washing|ironing)\b.*\b(?:lost|damaged|missing)\b",
        r"\b(?:ملابس|ملابسي|الغسيل|المغسله)\b.*\b(?:ضاعت|تضررت|تلفت|ما رجعت|تأخر)\b"
    ]),
    ("Information Technology", [
        r"\b(?:wifi|wi fi|internet|network)\b.*\b(?:not working|disconnect|slow|cannot connect|no connection)\b",
        r"\b(?:الواي فاي|واي فاي|الانترنت|الشبكه)\b.*\b(?:يفصل|ما يشتغل|بطيء|ما يتصل|ضعيف)\b"
    ])
]

def normalize_text(value):
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).lower().strip()
    text = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = text.replace("ـ", "")
    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي",
        "ؤ": "و", "ئ": "ي", "ة": "ه", "ک": "ك", "ی": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    text = text.translate(str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"
    ))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    replacements_words = {
        "ابغا": "ابغى", "ابي": "ابغى", "ابيك": "ابغى", "عايز": "ابغى",
        "مويا": "موية", "مويه": "موية", "مياة": "مياه",
        "وايفاي": "واي فاي", "وي فاي": "واي فاي",
        "اسانسير": "مصعد", "اوتيل": "فندق",
        "تواليت": "مرحاض", "المرحاض": "مرحاض", "مراحيض": "مرحاض",
        "الحمامات": "حمام", "حمامات": "حمام",
        "ملايات": "شراشف", "الملايات": "شراشف", "ملاءات": "شراشف",
        "فوط": "مناشف", "فوطه": "منشفه", "مخدات": "مخده",
        "وسادات": "مخده", "بطانيات": "بطانيه", "لمبات": "لمبه",
        "افياش": "فيش", "مكيفات": "مكيف", "حجوزات": "حجز",
        "ثلاجات": "ثلاجه", "مغاسل": "مغسله", "حنفيات": "حنفيه",
        "بلاعات": "بلاعه", "سيفونات": "سيفون", "ريسبشن": "استقبال",
        "فرونت ديسك": "استقبال", "هاوس كيبنق": "housekeeping",
        "هاوسكيبنج": "housekeeping", "مينتيننس": "maintenance",
        "مانتننس": "maintenance", "روم سيرفس": "room service",
        "رومسيرفس": "room service", "لاندري": "laundry",
        "لاندرى": "laundry", "باركنق": "parking", "باركينج": "parking",
        "سيكيورتي": "security", "سكورتي": "security",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator", "اوبريتور": "operator",
        "الاستقبال": "استقبال", "الغرفة": "الغرفه", "الغرف": "الغرفه",
        "سيئ": "سيء", "سيئه": "سيء", "وقح": "وقح"
    }
    for old, new in replacements_words.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)
    return text

def clean_complaint(text):
    if not text:
        return ""
    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    return normalize_text(text)

def _rule_classify(text):
    for department, patterns in RULES:
        for pattern in patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return department
    # Short, unmistakable single-topic complaints
    exact_terms = {
        "Maintenance": ["المكيف ما يبرد", "air condition not working", "air conditioning not working"],
        "Information Technology": ["wifi", "واي فاي", "internet"],
        "Parking": ["parking", "موقف سيارتي"],
        "Reservations": ["تغيير الحجز", "change reservation", "change booking"],
        "Laundry": ["laundry", "المغسله"],
        "Bell Desk": ["luggage", "baggage", "شنطتي"],
        "Telephone and Central": ["room phone", "room telephone", "تلفون الغرفه"],
    }
    for department, terms in exact_terms.items():
        if any(term in text for term in terms):
            return department
    return None

@lru_cache(maxsize=1)
def get_classifier():
    return pipeline("zero-shot-classification", model=MODEL_NAME, device=-1)

def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)
    if not text or len(text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    rule_department = _rule_classify(text)
    if rule_department:
        return {
            "department": rule_department,
            "confidence": 0.98,
            "top_predictions": [{"department": rule_department, "confidence": 0.98, "source": "rules"}]
        }

    try:
        result = get_classifier()(
            text,
            candidate_labels=list(DEPARTMENT_LABELS.values()),
            hypothesis_template="This hotel complaint is mainly about {}.",
            multi_label=False
        )
    except Exception as exc:
        print(f"Hugging Face model error: {exc}")
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": [], "error": str(exc)}

    reverse_labels = {description: name for name, description in DEPARTMENT_LABELS.items()}
    predictions = [
        {"department": reverse_labels.get(label, NEEDS_REVIEW), "confidence": round(float(score), 4), "label": label}
        for label, score in zip(result["labels"], result["scores"])
    ]
    if not predictions:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    best = predictions[0]
    # Avoid confident-looking guesses when the model scores are close or low.
    second_score = predictions[1]["confidence"] if len(predictions) > 1 else 0.0
    if best["confidence"] < 0.35 or (best["confidence"] - second_score) < 0.04:
        return {"department": NEEDS_REVIEW, "confidence": best["confidence"], "top_predictions": predictions[:5]}

    return {"department": best["department"], "confidence": best["confidence"], "top_predictions": predictions[:5]}

def get_department_scores(complaint):
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}
    for prediction in result.get("top_predictions", []):
        department = prediction.get("department")
        if department in scores:
            scores[department] = prediction.get("confidence", 0.0)
    return scores

def classify_department(complaint, language="Arabic"):
    return analyze_complaint(complaint, language)["department"]

def start_worker(db_path=None):
    return None
