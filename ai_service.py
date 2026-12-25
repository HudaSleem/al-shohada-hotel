import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Al Shohada Hotel - Arabic/English complaint classification
# Specific phrase rules are applied first. Zero-shot AI handles unclear complaints.
# Public functions and return structure are kept compatible.

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-small"
NEEDS_REVIEW = "Needs Review"

DEPARTMENTS = [
    "Maintenance", "Reception", "Parking", "Food and Beverage",
    "Room Service", "Telephone and Central", "Bell Desk", "Laundry",
    "Information Technology", "Guest Relations", "Reservations"
]

DEPARTMENT_LABELS = {
    "Maintenance": "Maintenance / الصيانة: broken or malfunctioning room equipment, air conditioning, electricity, plumbing, bathroom fixtures, doors, leaks, repairs and technical faults / أعطال الغرف والمكيفات والكهرباء والسباكة والحمام والأبواب والتسريبات والإصلاحات",
    "Reception": "Reception / الاستقبال: check-in, check-out, guest registration, room keys, reception desk procedures, invoices and payment at reception / تسجيل الدخول والخروج وتسجيل النزلاء ومفاتيح الغرف وإجراءات الاستقبال والفواتير والدفع",
    "Parking": "Parking / مواقف السيارات: parking spaces, full parking, car access, valet parking and vehicle parking problems / مواقف السيارات وامتلاء المواقف ودخول السيارات وخدمة صف السيارات",
    "Food and Beverage": "Food and Beverage / الأغذية والمشروبات: restaurant, buffet, breakfast, meals, food quality, cold or spoiled food, restaurant cleanliness and dining service / المطعم والبوفيه والفطور والوجبات وجودة الطعام والطعام البارد أو الفاسد ونظافة المطعم وخدمة الطعام",
    "Room Service": "Room Service / خدمة الغرف: requests delivered to the guest room such as towels, pillows, blankets, water, room amenities, room cleaning requests and food delivery to the room / طلبات الغرفة مثل المناشف والمخدات والبطانيات والمياه ومستلزمات الغرفة والتنظيف وتوصيل الطعام للغرفة",
    "Telephone and Central": "Telephone and Central / الهاتف والسنترال: room telephone, hotel operator, central calls, unanswered calls and wake-up calls / هاتف الغرفة والسنترال ومكالمات الفندق وعدم الرد وطلبات الإيقاظ",
    "Bell Desk": "Bell Desk / مكتب حمل الأمتعة: luggage and baggage delivery, luggage storage, carrying bags and porter assistance / توصيل الأمتعة وحفظ الحقائب وحمل الشنط ومساعدة عامل الأمتعة",
    "Laundry": "Laundry / المغسلة: washing and ironing guest clothes, laundry collection or delivery, missing, late, damaged or lost clothes / غسل وكي ملابس النزلاء واستلام وتسليم الغسيل وتأخر الملابس أو فقدانها أو تلفها",
    "Information Technology": "Information Technology / تقنية المعلومات: hotel Wi-Fi, internet connection, network, computer, printer, software and technical system problems / الواي فاي والإنترنت والشبكة والحواسيب والطابعات والبرامج ومشاكل الأنظمة التقنية",
    "Guest Relations": "Guest Relations / علاقات النزلاء: guest dissatisfaction, rude or disrespectful employees, poor treatment, service quality complaints, repeated unresolved complaints and requests to speak to a manager / عدم رضا النزلاء ووقاحة الموظفين وسوء التعامل وجودة الخدمة والشكاوى المتكررة وطلب التحدث إلى المدير",
    "Reservations": "Reservations / الحجوزات: making, confirming, changing or cancelling a room booking, booking dates, availability and reservation errors / إنشاء الحجز وتأكيده وتعديله وإلغاؤه وتواريخ الحجز وتوفر الغرف وأخطاء الحجز"
}

# Arabic and English examples help the zero-shot model distinguish departments.
DEPARTMENT_EXAMPLES = {
    "Maintenance": [
        "المكيف لا يعمل ولا يبرد",
        "The air conditioner is broken",
        "يوجد تسريب ماء في الحمام",
        "The bathroom toilet is blocked"
    ],
    "Reception": [
        "تأخر تسجيل الدخول عند الاستقبال",
        "My room key card does not work",
        "There is a mistake in my check-out bill"
    ],
    "Parking": [
        "لم أجد موقفًا لسيارتي",
        "The hotel parking is full",
        "The valet did not bring my car"
    ],
    "Food and Beverage": [
        "الأكل في المطعم بارد",
        "The breakfast buffet was dirty",
        "The food quality in the restaurant was poor"
    ],
    "Room Service": [
        "طلبت مناشف إضافية ولم تصل",
        "Please bring water and pillows to my room",
        "My room has not been cleaned"
    ],
    "Telephone and Central": [
        "هاتف الغرفة لا يعمل",
        "The hotel operator never answers",
        "I requested a wake-up call but did not receive it"
    ],
    "Bell Desk": [
        "الحقائب لم تصل إلى الغرفة",
        "I need help carrying my luggage",
        "The hotel lost my suitcase"
    ],
    "Laundry": [
        "ملابسي لم ترجع من المغسلة",
        "My shirt was damaged by laundry",
        "Laundry delivery is late"
    ],
    "Information Technology": [
        "الواي فاي لا يعمل في الغرفة",
        "The hotel internet keeps disconnecting",
        "The computer system is not working"
    ],
    "Guest Relations": [
        "موظف الاستقبال كان وقحًا معي",
        "The receptionist was very rude",
        "أريد تقديم شكوى على سوء تعامل الموظف",
        "I want to speak to the hotel manager about poor service"
    ],
    "Reservations": [
        "أريد تغيير تاريخ الحجز",
        "Please cancel my room reservation",
        "My booking confirmation has the wrong date"
    ]
}

# Rules use normalized text and specific problem/action phrases.
# Avoid department names alone: mentioning a department does not identify the complaint.
RULES = [
    ("Guest Relations", [
        r"(?:موظف|الموظف|موظفه|الموظفه|عامل|العمال|الاستقبال|موظفين).{0,45}(?:وقح|وقحه|سيء التعامل|سوء التعامل|ما احترم|غير محترم|تعامل سيء|اسلوب سيء)",
        r"(?:وقح|وقحه|سيء التعامل|سوء التعامل|ما احترم|غير محترم|تعامل سيء|اسلوب سيء).{0,45}(?:موظف|الموظف|موظفه|الموظفه|عامل|الاستقبال)",
        r"(?:ابغى|اريد|ابي).{0,35}(?:اكلم|اتكلم مع|اشوف).{0,25}(?:المدير|مدير)",
        r"(?:شكوى|اشتكي).{0,35}(?:موظف|الموظف|سوء التعامل|الخدمه|الخدمة)",
        r"(?:rude|unprofessional|bad attitude|poor treatment|disrespectful|treated me badly|complain about staff|speak to the manager)"
    ]),
    ("Maintenance", [
        r"(?:مكيف|التكييف|المكيف).{0,45}(?:ما يشتغل|ما يبرد|خربان|عطلان|متعطل|ضعيف|لا يعمل)",
        r"(?:ما يشتغل|ما يبرد|خربان|عطلان|متعطل|لا يعمل).{0,45}(?:مكيف|التكييف|المكيف)",
        r"(?:تسريب|تسرب|تهريب).{0,35}(?:موية|موية|ماء|الماء)",
        r"(?:لمبه|لمبة|نور|اناره|انارة|light|lights).{0,35}(?:خربان|خربانه|ما تشتغل|لا تعمل|broken|not working)",
        r"(?:مرحاض|حمام|toilet|shower|حنفيه|سيفون|بلاعه).{0,35}(?:خربان|مسدود|تسريب|broken|blocked|leaking|not working)",
        r"(?:باب|قفل|نافذه|نافذة|door|lock|window).{0,35}(?:خربان|ما يقفل|ما تفتح|عطلان|broken|stuck|not working)",
        r"(?:broken|not working|does not work|not cooling|leaking|blocked).{0,40}(?:air conditioner|air conditioning|toilet|shower|light|door|plumbing)",
        r"(?:air conditioner|air conditioning|toilet|shower|light|door|plumbing).{0,40}(?:broken|not working|does not work|not cooling|leaking|blocked)"
    ]),
    ("Reservations", [
        r"(?:تغيير|تعديل|الغاء|إلغاء|تأكيد).{0,35}(?:الحجز|حجزي|موعد الحجز)",
        r"(?:الحجز|حجزي).{0,35}(?:انلغى|ملغي|ما تأكد|خطأ|تاريخ غلط|تعديل|تغيير)",
        r"(?:change|modify|cancel|confirm).{0,35}(?:reservation|booking)",
        r"(?:reservation|booking).{0,35}(?:cancelled|canceled|confirmation|wrong date|change)"
    ]),
    ("Reception", [
        r"(?:تسجيل الدخول|تسجيل الخروج|الاستقبال).{0,40}(?:تأخر|مشكل|خطأ|فاتوره|فاتورة|دفع)",
        r"(?:مفتاح|كرت|بطاقه|بطاقة).{0,30}(?:الغرفه|الغرفة).{0,30}(?:ما يفتح|ما تفتح|ما يشتغل|عطلان)",
        r"(?:check in|check out|front desk|reception).{0,35}(?:delay|problem|error|bill|payment|key)",
        r"(?:room key|key card).{0,35}(?:not working|does not work|broken)"
    ]),
    ("Parking", [
        r"(?:موقف|المواقف|مواقف السيارات|باركنق|باركينج).{0,35}(?:ما فيه|ممتلئ|ما لقيت|مشكله|مشكلة)",
        r"(?:parking|car park|parking lot|valet).{0,35}(?:full|space|spot|no space|problem|did not bring)"
    ]),
    ("Food and Beverage", [
        r"(?:المطعم|البوفيه|الفطور|الغداء|العشاء|الاكل|الأكل|الوجبه|الوجبة).{0,40}(?:بارد|سيء|مو كويس|مو نظيف|وسخ|خربان|تأخر|فاسد)",
        r"(?:بارد|سيء|مو كويس|مو نظيف|وسخ|فاسد).{0,40}(?:المطعم|البوفيه|الفطور|الغداء|العشاء|الاكل|الأكل)",
        r"(?:restaurant|buffet|breakfast|lunch|dinner|food|meal).{0,40}(?:cold|bad|poor|dirty|unclean|spoiled|wrong|late)"
    ]),
    ("Room Service", [
        r"(?:مناشف|منشفه|مخده|بطانيه|موية|ماء|مستلزمات الغرفه).{0,35}(?:ابغى|احتاج|ناقص|ما وصل|ما جابوا|يرجى)",
        r"(?:ابغى|احتاج|طلبت).{0,35}(?:مناشف|منشفه|مخده|بطانيه|موية|ماء).{0,35}(?:ما وصل|ما جابوا|متاخر|متأخر)",
        r"(?:الغرفه|الغرفة).{0,35}(?:تحتاج تنظيف|مو نظيفه|وسخه|ما تنظفت)",
        r"(?:room service|to my room|room cleaning).{0,35}(?:late|missing|not arrived|wrong|not cleaned)",
        r"(?:towels|pillows|blanket|water).{0,35}(?:bring|deliver|missing|not arrived|request)"
    ]),
    ("Telephone and Central", [
        r"(?:تلفون الغرفه|هاتف الغرفه|السنترال|الاوبريتر).{0,35}(?:ما يشتغل|ما يرد|ما يجاوب|عطلان)",
        r"(?:room telephone|room phone|hotel phone|operator|central).{0,35}(?:not working|does not work|no answer|broken)"
    ]),
    ("Bell Desk", [
        r"(?:شنط|شنطتي|العفش|الحقائب|الامتعه|الأمتعة).{0,35}(?:ما وصلت|ما وصل|ضاعت|نقل|مساعده|مساعدة)",
        r"(?:luggage|baggage|bags|suitcase).{0,35}(?:not delivered|missing|lost|carry|help|late)"
    ]),
    ("Laundry", [
        r"(?:ملابس|ملابسي|الغسيل|المغسله).{0,35}(?:ضاعت|تضررت|تلفت|ما رجعت|تأخر|متأخر)",
        r"(?:laundry|clothes|clothing|shirt|dress).{0,40}(?:lost|damaged|late|missing|not returned)"
    ]),
    ("Information Technology", [
        r"(?:الواي فاي|واي فاي|الانترنت|الشبكه).{0,35}(?:يفصل|ما يشتغل|بطيء|ما يتصل|ضعيف|لا يعمل)",
        r"(?:wifi|wi fi|internet|network).{0,35}(?:not working|disconnect|slow|cannot connect|no connection|weak)",
        r"(?:computer|printer|software|system).{0,35}(?:not working|error|broken)"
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
    # Only return a department when a specific problem phrase matches.
    for department, patterns in RULES:
        for pattern in patterns:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return department
    return None

@lru_cache(maxsize=1)
def get_classifier():
    return pipeline("zero-shot-classification", model=MODEL_NAME, device=-1)

def _build_candidate_labels():
    labels = []
    for department, description in DEPARTMENT_LABELS.items():
        examples = " Examples: " + "; ".join(DEPARTMENT_EXAMPLES[department])
        labels.append(description + examples)
    return labels

def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)
    if not text or len(text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    rule_department = _rule_classify(text)
    if rule_department:
        return {
            "department": rule_department,
            "confidence": 0.98,
            "top_predictions": [{
                "department": rule_department,
                "confidence": 0.98,
                "source": "specific phrase rules"
            }]
        }

    try:
        result = get_classifier()(
            text,
            candidate_labels=_build_candidate_labels(),
            hypothesis_template="This hotel guest complaint is mainly about {}.",
            multi_label=False
        )
    except Exception as exc:
        print(f"Hugging Face model error: {exc}")
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": [],
            "error": str(exc)
        }

    reverse_labels = {
        description + " Examples: " + "; ".join(DEPARTMENT_EXAMPLES[name]): name
        for name, description in DEPARTMENT_LABELS.items()
    }
    predictions = [
        {
            "department": reverse_labels.get(label, NEEDS_REVIEW),
            "confidence": round(float(score), 4),
            "label": label
        }
        for label, score in zip(result["labels"], result["scores"])
    ]

    if not predictions:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    best = predictions[0]
    second_score = predictions[1]["confidence"] if len(predictions) > 1 else 0.0

    # Conservative threshold: send uncertain or close predictions for review.
    if best["confidence"] < 0.38 or (best["confidence"] - second_score) < 0.05:
        return {
            "department": NEEDS_REVIEW,
            "confidence": best["confidence"],
            "top_predictions": predictions[:5]
        }

    return {
        "department": best["department"],
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }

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
