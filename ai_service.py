# Al Shohada Hotel - AI Complaint Classification
# Arabic Translation + Hugging Face Zero-Shot AI

import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"
TRANSLATION_MODEL_NAME = "Helsinki-NLP/opus-mt-ar-en"

NEEDS_REVIEW = "Needs Review"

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

DEPARTMENT_LABELS = {
    "Maintenance": (
        "technical faults, broken equipment and repair problems, air conditioner not cooling, "
        "water leaking, plumbing faults, broken toilet, faulty shower, electrical problems, "
        "lights not working, damaged doors and locks. Not routine cleaning or room tidiness"
    ),
    "Housekeeping": (
        "room cleaning, bathroom cleaning, dirty toilet, dirty floors, dust, dirty mirrors, "
        "dirty sheets and bed linen, making beds, changing used towels, cleaning and tidiness. "
        "Not broken equipment or technical repairs"
    ),
    "Reception": (
        "front desk, check in, check out, room keys, guest registration, payment problems, "
        "hotel bills and reception procedures"
    ),
    "Parking": (
        "parking services, unavailable parking spaces, parking access, vehicle entry, valet "
        "parking and finding a parking space"
    ),
    "Food and Beverage": (
        "food quality, hotel restaurant, buffet, breakfast, lunch, dinner, spoiled or cold food, "
        "restaurant cleanliness and restaurant staff service"
    ),
    "Room Service": (
        "delivering food orders to guest rooms, room service requests, missing towels, pillows, "
        "blankets, bottled water, room amenities and room supplies"
    ),
    "Telephone and Central": (
        "room telephone not working, operator services, central telephone calls, unanswered "
        "calls and wake up calls"
    ),
    "Bell Desk": (
        "hotel luggage and baggage handling, suitcases not delivered, luggage storage, bellboy "
        "assistance and baggage transportation"
    ),
    "Laundry": (
        "washing and ironing guest clothes, laundry collection and delivery, lost clothes, "
        "damaged garments and laundry service delays"
    ),
    "Information Technology": (
        "hotel internet and WiFi problems, computer systems, software errors, printers, "
        "digital systems and network connectivity"
    ),
    "Guest Relations": (
        "complaints about employee behavior, rude staff, poor customer service, guest "
        "dissatisfaction, unfair treatment, management requests and compensation"
    ),
    "Reservations": (
        "room booking, booking confirmation, reservation cancellation, changing booking dates, "
        "room availability, booking errors and reservation modifications"
    )
}

UNCLEAR_LABEL = "an unclear hotel complaint without enough information to identify a department"
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(value):
    if value is None:
        return ""

    text = unicodedata.normalize("NFKC", str(value)).lower().strip()

    # Remove Arabic diacritics and tatweel correctly.
    text = re.sub(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]", "", text)
    text = text.replace("ـ", "")

    replacements = {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ؤ": "و", "ئ": "ي", "ة": "ه",
        "ک": "ك", "ی": "ي"
    }
    for old, new in replacements.items():
        text = text.replace(old, new)

    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789"))
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()

    arabic_replacements = {
        "ابغا": "ابغى", "ابي": "ابغى", "عايز": "ابغى",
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
        "بلاعات": "بلاعه", "سيفونات": "سيفون",
        "ريسبشن": "استقبال", "فرونت ديسك": "استقبال",
        "هاوس كيبنق": "housekeeping", "هاوسكيبنج": "housekeeping",
        "مينتيننس": "maintenance", "مانتننس": "maintenance",
        "روم سيرفس": "room service", "رومسيرفس": "room service",
        "لاندري": "laundry", "لاندرى": "laundry",
        "باركنق": "parking", "باركينج": "parking",
        "ريزرفيشن": "reservations", "رزرفيشن": "reservations",
        "فود اند بفريج": "food and beverage",
        "اوبريتر": "operator", "اوبريتور": "operator"
    }

    for old, new in arabic_replacements.items():
        text = re.sub(r"(?<!\w)" + re.escape(old) + r"(?!\w)", new, text)

    return text


def clean_complaint(text):
    if not text:
        return ""

    text = str(text)
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", " ", text)
    text = re.sub(r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)", " ", text)
    return normalize_text(text)


@lru_cache(maxsize=1)
def get_classifier():
    return pipeline("zero-shot-classification", model=MODEL_NAME, device=-1)


@lru_cache(maxsize=1)
def get_translator():
    return pipeline("translation", model=TRANSLATION_MODEL_NAME, device=-1)


def translate_arabic_to_english(text):
    # Detect Arabic Unicode characters properly.
    if not re.search(r"[\u0600-\u06FF]", text):
        return text

    translated = get_translator()(text, max_length=256, truncation=True)
    translated_text = translated[0]["translation_text"].strip()

    if not translated_text:
        raise ValueError("Translator returned an empty result")

    return translated_text


def classify_obvious_department(text):
    # Normalize both Arabic and English before checking reliable patterns.
    t = normalize_text(text)

    def has_any(*phrases):
        return any(normalize_text(phrase) in t for phrase in phrases)

    # Safety threats and employee behavior.
    if has_any(
        "employee tried to hit me", "staff tried to hit me", "staff threatened me",
        "employee threatened me", "rude staff", "staff is rude", "employee is rude",
        "poor customer service", "staff treated me badly", "staff ignored me",
        "الموظف حاول يضربني", "موظف حاول يضربني", "الموظف حاول يعتدي علي",
        "هددني الموظف", "الموظف هددني", "اعتدى علي الموظف", "ضربني الموظف",
        "حاول يضربني", "تعرضت لاعتداء", "الموظف وقح", "الموظفه وقحه",
        "الموظف قليل ادب", "موظف المواقف وقح", "عامل المواقف وقح",
        "موظف المواقف ما يحترم", "الموظف تعامل معي بشكل سيء",
        "الموظف اسلوبه سيء", "الموظف تجاهلني", "شكوى على موظف",
        "سوء تعامل", "تعامل سيء", "ما احترموني", "خدمة سيئة",
        "ابغى المدير", "ابي اكلم المدير"
    ):
        return "Guest Relations"

    if has_any(
        "the room is too small", "room is too small", "change my room",
        "i want a different room", "need another room", "i want a bigger room",
        "الغرفة صغيرة", "الغرفه صغيره", "الغرفة مرة صغيرة", "ابغى اغير الغرفة",
        "ابغى غرفة اكبر", "ابي غرفة اكبر", "ابغى غرفة ثانية", "غيروا لي الغرفة"
    ):
        return "Guest Relations"

    # Housekeeping - cleaning, dirt, dust and tidiness.
    if has_any(
        "bathroom needs cleaning", "dirty bathroom", "bathroom is dirty",
        "bathroom is not clean", "toilet needs cleaning", "dirty toilet",
        "room needs cleaning", "room is dirty", "room is not clean",
        "room needs tidying", "room is messy", "dirty towels", "dirty sheets",
        "bed is not made", "dusty room", "there is dust in my room",
        "needs cleaning", "not clean", "dirty", "clean the bathroom",
        "الحمام يحتاج تنظيف", "الحمامات تحتاج تنظيف", "الحمام يبغاله تنظيف",
        "الحمام يبغى تنظيف", "الحمامات يبغالها تنظيف", "الحمام متسخ",
        "الحمام وسخ", "الحمام مو نظيف", "دورة المياه تحتاج تنظيف",
        "دورة المياه مو نظيفة", "دورة المياه وسخة", "المرحاض يحتاج تنظيف",
        "المغسلة تحتاج تنظيف", "البانيو يحتاج تنظيف", "الدش يحتاج تنظيف",
        "فيه غبار", "عليه غبار", "عليها غبار", "بقع على",
        "الغرفة تحتاج تنظيف", "الغرفة غير نظيفة", "الغرفة متسخة",
        "الغرفة تحتاج ترتيب", "الغرفة يبغالها ترتيب", "الغرفة تحتاج ترتب",
        "رتبوا الغرفة", "الغرفة مو نظيفة", "الغرفة وسخة",
        "الغرفة مليانة غبار", "السرير يبغاله ترتيب", "المناشف مو نظيفة",
        "الفوط مو نظيفة", "الشراشف مو نظيفة", "الملاية وسخة",
        "فيه غبار بالغرفة", "الأرض مو نظيفة", "الأرضية تحتاج تنظيف",
        "المكان يحتاج تنظيف", "يبغاله تنظيف", "يبغالها تنظيف",
        "يبغاله ترتيب", "يبغالها ترتيب", "المناشف متسخة", "الشراشف وسخة"
    ):
        return "Housekeeping"

    # Maintenance - technical faults and damage only.
    if has_any(
        "air conditioner is not cooling", "ac is not cooling", "air conditioner is broken",
        "bathroom is leaking", "sink is leaking", "sink is blocked", "toilet is broken",
        "toilet won't flush", "shower is broken", "broken door", "door will not close",
        "broken lock", "broken window", "light is not working", "water pipe is leaking",
        "not working", "doesn't work", "won't turn on", "not cooling", "water is leaking",
        "leak in", "blocked drain", "faulty shower", "repair needed",
        "الحمام فيه تسريب", "الحمام يسرب", "المغسلة تسرب", "المغسلة مسدودة",
        "الحنفية تسرب", "الحنفية تنقط", "السيفون خربان", "السيفون ما يسحب",
        "السيفون ما يشتغل", "الدش خربان", "الدش ما يشتغل", "المكيف خربان",
        "المكيف ما يشتغل", "المكيف ما يبرد", "المكيف يطلع هواء حار",
        "الباب مكسور", "الباب ما يقفل", "القفل خربان", "الشباك مكسور",
        "الشباك ما يقفل", "اللمبة خربانة", "النور ما يشتغل", "فيه تسريب ماء",
        "فيه تهريب ماء", "ماسورة مكسورة", "التكييف خربان", "التكييف ما يبرد",
        "النور طافي", "اللمبة محروقة", "الإضاءة ما تشتغل", "فيه تسريب",
        "الموية تنقط", "الماء ينقط", "الموية ما تنزل", "الماء ما ينزل",
        "البالوعة مسدودة", "الحمام مسدود", "المرحاض مسدود", "السيفون يهرب",
        "الباب ما ينفتح", "القفل ما يفتح", "القفل ما يقفل", "النافذة مكسورة",
        "فيه كسر", "شي مكسور", "الجهاز خربان", "الجهاز ما يشتغل",
        "الثلاجة ما تبرد", "التلفزيون خربان", "خربان", "خربانة",
        "عطلان", "متعطل", "ما يشتغل", "ما تشتغل", "لا يعمل", "لا تعمل",
        "ما يسخن", "ما فيه تبريد", "التبريد ضعيف", "تسريب ماء",
        "تهريب ماء", "الماء يتسرب", "البلاعة مسدودة", "حنفية خربانة",
        "قفل خربان", "لمبة ما تشتغل", "الكهرباء مقطوعة", "فيش خربان",
        "مصعد عطلان", "ثلاجة خربانة", "تلفزيون ما يشتغل"
    ):
        return "Maintenance"

    if has_any(
        "room service", "deliver to my room", "room delivery", "extra pillow",
        "extra blanket", "my order has not arrived", "room order is late",
        "please bring towels", "ابغى يجيبون لي", "ممكن تجيبون",
        "ارسلوا لي للغرفة", "جيبوا للغرفة", "احتاج مناشف اضافية",
        "احتاج مخدة اضافية", "احتاج بطانية اضافية", "طلبت وما جاني",
        "طلبته وما وصل", "طلبت ولا وصلني", "ما جابوا الطلب", "ما وصلني الطلب",
        "توصيل الطلب متأخر", "ابغى ماء", "ابغى موية", "ابغى ثلج للغرفة",
        "ابغى ادوات للغرفة", "ناقص اغراض بالغرفة", "طلب روم سيرفس",
        "طلب للغرفة", "توصيل للغرفة", "ارسلوا للغرفة", "ابغى مناشف للغرفة",
        "ابغى ماء للغرفة", "ابغى مخدة", "ابغى بطانية", "طلبت مناشف",
        "طلبت ماء", "طلبت مخدة", "طلبت بطانية", "الطلب ما وصل",
        "الطلب لم يصل", "تأخر الطلب"
    ):
        return "Room Service"

    if has_any(
        "change my booking", "cancel my booking", "booking not found",
        "duplicate booking", "reservation date", "booking issue",
        "booking confirmation", "ابغى اغير الحجز", "ابغى اعدل الحجز",
        "غيروا لي تاريخ الحجز", "تاريخ حجزي غلط", "حجزت وما لقيت الحجز",
        "ما عندهم حجزي", "ابغى الغي الحجز", "الحجز انلغى", "ابغى احجز غرفة",
        "تعديل الحجز", "الغاء الحجز", "تأكيد الحجز", "حجز غير موجود",
        "حجز مكرر", "الحجز مو موجود", "الحجز غير مؤكد", "تغيير تاريخ الحجز",
        "مشكلتي بالحجز"
    ):
        return "Reservations"

    if has_any(
        "check in", "check-in", "check out", "check-out", "front desk",
        "reception desk", "room key", "key card", "hotel bill", "billing issue",
        "guest registration", "موظف الاستقبال", "الاستقبال ما",
        "مشكلة بالاستقبال", "تسجيل الدخول", "تسجيل الخروج",
        "تأخر تسجيل الدخول", "مفتاح الغرفة ما", "كرت الغرفة ما",
        "بطاقة الغرفة ما", "فاتورة غلط", "الفاتورة", "حساب الغرفة",
        "الدفع عند الاستقبال", "الاستقبال سيء", "الاستقبال ما يساعد",
        "انتظرت عند الاستقبال", "ما رضوا يسجلوني", "ما عطوني مفتاح",
        "ما استلمت مفتاح الغرفة", "الكرت ما يفتح الباب",
        "بطاقة الغرفة ما تفتح", "تسجيل الدخول تأخر", "تسجيل الخروج تأخر",
        "الفاتورة فيها غلط", "حاسبوني زيادة", "دفعت مرتين", "ما رجعوا التأمين"
    ):
        return "Reception"

    if has_any(
        "wifi not working", "wi fi is slow", "no internet", "internet is down",
        "hotel system is down", "software issue", "hotel app error",
        "النت يقطع", "الانترنت يفصل", "الواي فاي يفصل",
        "شبكة الواي فاي ضعيفة", "ما اقدر اشبك على النت", "ما يفتح الانترنت",
        "النت ما يشتغل", "الواي فاي ضعيف", "ما فيه انترنت",
        "النت ضعيف", "الانترنت ما يشتغل", "شبكة الفندق", "النظام معلق"
    ):
        return "Information Technology"

    if has_any(
        "room phone is not working", "hotel operator", "wake up call",
        "cannot call from my room", "telephone is not working",
        "تلفون الغرفة خربان", "جوال الغرفة ما يشتغل", "ما احد يرد على الهاتف",
        "التلفون يفصل", "هاتف الغرفة ما", "تلفون الغرفة ما",
        "الهاتف ما يشتغل", "التلفون ما يشتغل", "ما اقدر اتصل من الغرفة",
        "مكالمة ايقاظ", "طلب ايقاظ", "الاوبريتر ما رد"
    ):
        return "Telephone and Central"

    if has_any(
        "no parking", "parking space", "parking is full", "car park",
        "valet parking", "parking access", "ما حصلت مواقف",
        "ما فيه مواقف فاضية", "المواقف زحمة", "المواقف فل",
        "وين اوقف سيارتي", "ما لقيت مكان للسيارة", "ما فيه باركنق",
        "ما فيه موقف", "مافي موقف", "ما حصلت موقف", "المواقف ممتلئة",
        "موقف سيارة", "مواقف السيارات", "مواقف الفندق", "الفاليت",
        "صف السيارة", "السيارة بالمواقف"
    ):
        return "Parking"

    if has_any(
        "luggage not delivered", "baggage storage", "carry my bags", "bellboy",
        "luggage assistance", "شنطتي ما وصلت", "شنطنا ما وصلت", "وين شنطي",
        "اغراضي ما وصلت", "ما جابوا الشنط", "ابغى احد يشيل الشنط",
        "الشنط تأخرت", "الشنط ما وصلت", "توصيل الشنط", "حمل الشنط",
        "تخزين الشنط", "الحقائب ما وصلت", "عفشي ما وصل", "عامل الحقائب"
    ):
        return "Bell Desk"

    if has_any(
        "laundry", "washing my clothes", "ironing clothes", "lost laundry",
        "clothes not returned", "laundry is delayed", "dry cleaning",
        "غسيل ملابسي تأخر", "ملابسي ما رجعت", "رجعوا ملابسي ناقصة",
        "ملابسي انخربت بالغسيل", "ضيعوا ملابسي", "ابي اكوي ملابسي",
        "ابغى اغسل ملابسي", "غسيل ملابس", "كي الملابس", "غسيل وكوي",
        "ملابسي ضاعت", "ملابس ضاعت", "ملابس ما رجعت", "تأخر الغسيل",
        "المغسلة تأخرت"
    ):
        return "Laundry"

    if has_any(
        "restaurant food", "food is cold", "food tastes bad", "bad food",
        "buffet", "breakfast", "lunch", "dinner", "food quality",
        "restaurant is dirty", "stale food", "اكل المطعم", "طعام المطعم",
        "وجبة المطعم", "البوفيه", "الفطور", "الغداء", "العشاء",
        "الاكل بارد", "الطعام بارد", "الاكل سيء", "الطعام سيء",
        "طعم الاكل", "اكل غير طازج", "طلب المطعم", "المطعم متسخ",
        "المطعم غير نظيف"
    ):
        return "Food and Beverage"

    return None


def analyze_complaint(complaint, language="Arabic"):
    original_text = clean_complaint(complaint)

    if not original_text or len(original_text.split()) < 2:
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    # Apply clear complaint rules before relying on translation/model loading.
    obvious_original = classify_obvious_department(original_text)
    if obvious_original:
        return {
            "department": obvious_original,
            "confidence": 0.99,
            "top_predictions": [{
                "department": obvious_original,
                "confidence": 0.99,
                "label": DEPARTMENT_LABELS.get(obvious_original, obvious_original)
            }]
        }

    try:
        text = translate_arabic_to_english(original_text)
        if re.search(r"[\u0600-\u06FF]", text):
            raise ValueError("Arabic text remained after translation")
    except Exception as exc:
        print("Arabic-to-English translation failed:", repr(exc))
        # If translation fails, try clear rules on the original text once more.
        fallback = classify_obvious_department(original_text)
        if fallback:
            return {
                "department": fallback,
                "confidence": 0.95,
                "top_predictions": [{
                    "department": fallback,
                    "confidence": 0.95,
                    "label": DEPARTMENT_LABELS.get(fallback, fallback)
                }]
            }
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}

    obvious_translated = classify_obvious_department(text)
    if obvious_translated:
        return {
            "department": obvious_translated,
            "confidence": 0.99,
            "top_predictions": [{
                "department": obvious_translated,
                "confidence": 0.99,
                "label": DEPARTMENT_LABELS.get(obvious_translated, obvious_translated)
            }]
        }

    try:
        result = get_classifier()(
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

    except Exception as exc:
        print("Hugging Face classification failed:", repr(exc))
        # A model failure should not prevent clear Arabic/English complaints
        # from being routed by the local department rules.
        fallback = classify_obvious_department(original_text)
        if fallback:
            return {
                "department": fallback,
                "confidence": 0.95,
                "top_predictions": [{
                    "department": fallback,
                    "confidence": 0.95,
                    "label": DEPARTMENT_LABELS.get(fallback, fallback)
                }]
            }
        return {"department": NEEDS_REVIEW, "confidence": 0.0, "top_predictions": []}


def get_department_scores(complaint):
    result = analyze_complaint(complaint)
    scores = {department: 0.0 for department in DEPARTMENTS}

    for prediction in result["top_predictions"]:
        department = prediction["department"]
        if department in scores:
            scores[department] = prediction["confidence"]

    return scores


def classify_department(complaint, language="Arabic"):
    return analyze_complaint(complaint, language)["department"]


def start_worker(db_path=None):
    return None


if __name__ == "__main__":
    tests = [
        "الحمام يحتاج تنظيف",
        "الحمامات تحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "الغرفة تحتاج تنظيف",
        "المكيف ما يبرد",
        "طلبت عشاء للغرفة وما وصل",
        "الواي فاي يفصل",
        "موظف الاستقبال تعامل معي بطريقة سيئة",
        "The bathroom needs cleaning",
        "The room needs tidying",
        "The air conditioner is not cooling",
        "I have a problem"
    ]

    print("\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)
    print("Loading Hugging Face models...")
    get_classifier()
    print("Classifier loaded. Translator loads on first Arabic complaint.")

    for complaint in tests:
        result = analyze_complaint(complaint)
        print("\nComplaint:", complaint)
        print("Predicted Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Top Predictions:", result["top_predictions"])

    print("=" * 60)
