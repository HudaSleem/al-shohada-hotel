import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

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
        "Hotel maintenance department, technical repair problems, broken equipment, "
        "air conditioner not cooling, AC not working, weak cooling, hot room, "
        "heating problems, water leaking, leaking pipes, water dripping, plumbing faults, "
        "blocked drains, clogged sinks, broken toilet, toilet flush not working, "
        "broken shower, no hot water, weak water pressure, electrical problems, "
        "power outage, broken lights, lights not working, faulty electrical sockets, "
        "broken door, door not closing, damaged lock, broken window, broken furniture, "
        "damaged equipment, broken television, refrigerator not cooling, elevator breakdown, "
        "technical noise, equipment malfunction, repair request, room facilities not working. "
        "Problems requiring repair and technical maintenance rather than cleaning. "
        "قسم الصيانة، أعطال المكيف، المكيف لا يبرد، التكييف خربان، الغرفة حارة، "
        "تسريب المياه، المواسير تسرب، السيفون لا يعمل، المرحاض معطل، انسداد الصرف، "
        "المغسلة مسدودة، الدش خربان، الماء الساخن لا يعمل، ضعف ضغط الماء، "
        "الكهرباء لا تعمل، اللمبات خربانة، الأفياش لا تعمل، الباب مكسور، القفل خربان، "
        "الشباك مكسور، التلفزيون لا يعمل، الثلاجة لا تبرد، المصعد معطل، الأجهزة خربانة، "
        "مشاكل تحتاج إصلاح فني وصيانة وليست تنظيف"
    ),

    "Housekeeping": (
        "Hotel housekeeping department, room cleaning, bathroom cleaning, dirty room, "
        "messy room, room needs tidying, room needs arranging, room not clean, "
        "dirty bathroom, bathroom needs cleaning, toilet cleaning, dirty toilet, "
        "dirty sink, dirty bathtub, dirty shower, dirty floor, dusty room, dust on furniture, "
        "dirty mirrors, dirty windows, stains on furniture, dirty bed, unmade bed, "
        "dirty sheets, used bed linen, changing sheets, changing towels, dirty towels, "
        "used towels, room preparation, cleaning after previous guests, trash not removed, "
        "bad smell caused by lack of cleaning, room cleanliness, bathroom hygiene, "
        "cleaning request, housekeeping service, room organization and tidiness. "
        "Cleanliness and room arrangement problems, not technical equipment repair. "
        "قسم التدبير المنزلي، تنظيف الغرف، الغرفة تحتاج تنظيف، الغرفة تحتاج ترتيب، "
        "الغرفة غير نظيفة، الحمام يحتاج تنظيف، الحمام متسخ، المرحاض وسخ، "
        "المغسلة متسخة، البانيو متسخ، الدش يحتاج تنظيف، الأرضية متسخة، الغبار، "
        "المرايا متسخة، الأثاث متسخ، السرير غير مرتب، الشراشف متسخة، "
        "تغيير الشراشف، تغيير المناشف، المناشف مستعملة، تجهيز الغرفة، "
        "تنظيف الغرفة بعد النزيل السابق، عدم إزالة النفايات، الروائح الناتجة عن عدم النظافة، "
        "النظافة والترتيب ومشاكل تنظيف الغرف والحمامات وليست الأعطال الفنية"
    ),

    "Reception": (
        "Hotel reception and front desk department, check in, check out, guest registration, "
        "room assignment at arrival, room key collection, key card issuance, reception delays, "
        "waiting at the front desk, reception staff assistance, guest registration problems, "
        "incorrect guest information, room access card not issued, payment at reception, "
        "hotel bills, incorrect hotel charges, deposit handling at reception, "
        "payment processing, billing disputes, front desk procedures, arrival service, "
        "departure service, check in problems, check out problems and reception operations. "
        "Problems with front desk service and hotel registration, not room booking before arrival. "
        "قسم الاستقبال، تسجيل الدخول، تسجيل الخروج، تسجيل النزلاء، توزيع الغرف عند الوصول، "
        "استلام مفتاح الغرفة، إصدار بطاقة الدخول، تأخير الاستقبال، الانتظار عند الاستقبال، "
        "مساعدة موظف الاستقبال، مشاكل تسجيل البيانات، بيانات النزيل خاطئة، "
        "عدم إصدار بطاقة الغرفة، الدفع عند الاستقبال، الفواتير، المبالغ المحسوبة بالخطأ، "
        "التأمين عند الاستقبال، إجراءات الدخول والخروج ومشاكل خدمات مكتب الاستقبال"
    ),

    "Parking": (
        "Hotel parking department, parking facilities, no available parking spaces, "
        "parking area full, difficulty finding a parking spot, parking entrance problems, "
        "parking exit problems, vehicle access, parking tickets, parking instructions, "
        "valet parking, car retrieval, car movement, parking attendants, parking staff behavior "
        "related to parking service, car waiting, vehicle location, parking space reservation, "
        "parking congestion, guest vehicle assistance and parking service complaints. "
        "قسم المواقف، مواقف الفندق، عدم توفر مواقف، المواقف ممتلئة، صعوبة إيجاد موقف، "
        "مشاكل مدخل المواقف، مشاكل الخروج بالسيارة، دخول السيارات، تذاكر المواقف، "
        "الإرشاد للمواقف، خدمة الفاليت، استلام السيارة، تحريك السيارات، "
        "موظفو المواقف، ازدحام المواقف، مساعدة النزيل في السيارة وشكاوى خدمة المواقف"
    ),

    "Food and Beverage": (
        "Hotel Food and Beverage department, hotel restaurant, buffet, breakfast, lunch, "
        "dinner, restaurant food, food quality, food taste, cold food, hot food, spoiled food, "
        "undercooked food, overcooked food, stale food, bad food, food variety, missing buffet "
        "items, incorrect restaurant order, restaurant order mistakes, restaurant service, "
        "restaurant staff, dining tables, dirty restaurant, restaurant cleanliness, "
        "restaurant hygiene, food presentation, restaurant prices, restaurant opening hours, "
        "dining experience, food allergies communicated to restaurant, restaurant complaints. "
        "Food served in the restaurant or buffet, not delivery to guest rooms. "
        "قسم الأغذية والمشروبات، المطعم، البوفيه، الفطور، الغداء، العشاء، "
        "جودة الطعام، طعم الأكل، الطعام بارد، الطعام فاسد، الطعام غير ناضج، "
        "الطعام مطبوخ زيادة، الأكل سيء، تنوع الطعام، نقص أصناف البوفيه، "
        "طلب المطعم خاطئ، خدمة المطعم، موظفو المطعم، طاولات الطعام، "
        "المطعم متسخ، نظافة المطعم، جودة تقديم الطعام، أسعار المطعم، "
        "مواعيد المطعم وتجربة تناول الطعام داخل المطعم أو البوفيه وليس توصيل الغرف"
    ),

    "Room Service": (
        "Hotel room service department, food delivery to guest rooms, beverage delivery "
        "to rooms, room service orders, guest requests for items brought to the room, "
        "room order not delivered, delayed room service, missing room order, wrong room order, "
        "cold food delivered to room, extra towels requested for room, extra pillows, "
        "extra blankets, bottled water, ice, toiletries, soap, shampoo, room supplies, "
        "room amenities, additional hangers, additional bedding, requests to bring items "
        "to the room, room service menu, room delivery staff, room service response delays, "
        "room service requests and delivery complaints. "
        "Requests for delivery and supplies inside the guest room, not restaurant dining. "
        "قسم خدمة الغرف، توصيل الطعام للغرفة، توصيل المشروبات، طلبات الغرف، "
        "طلب لم يصل، طلب متأخر، الطلب ناقص، الطلب وصل غلط، الطعام بارد عند التوصيل، "
        "مناشف إضافية، مخدات إضافية، بطانيات، ماء، ثلج، أدوات النظافة، صابون، شامبو، "
        "مستلزمات الغرفة، علاقات الملابس، أغطية إضافية، طلب إحضار أغراض للغرفة، "
        "قائمة خدمة الغرف، تأخر موظف خدمة الغرف، طلبات التوصيل ومشاكل توفير مستلزمات الغرفة"
    ),

    "Telephone and Central": (
        "Hotel telephone and central switchboard department, room telephone not working, "
        "broken room phone, telephone line disconnected, phone cannot make calls, "
        "phone cannot receive calls, internal hotel calls, hotel operator, central operator, "
        "unanswered calls to hotel departments, call transfer problems, wake up call requests, "
        "wake up call not received, telephone communication problems, room phone service, "
        "hotel switchboard, guest unable to contact reception by phone, telephone service delays. "
        "قسم الهاتف والسنترال، تلفون الغرفة لا يعمل، هاتف الغرفة خربان، "
        "انقطاع خط الهاتف، الهاتف لا يتصل، الهاتف لا يستقبل مكالمات، المكالمات الداخلية، "
        "الأوبريتر، السنترال، عدم الرد على اتصالات أقسام الفندق، تحويل المكالمات، "
        "طلب الإيقاظ، عدم وصول مكالمة الإيقاظ، مشاكل التواصل عبر الهاتف، "
        "عدم قدرة النزيل على الاتصال بالاستقبال من هاتف الغرفة"
    ),

    "Bell Desk": (
        "Hotel bell desk and luggage services, luggage handling, baggage transportation, "
        "suitcases, luggage delivery to guest rooms, bags not delivered, delayed baggage, "
        "lost luggage, luggage collection, luggage storage, carrying bags, helping guests "
        "with suitcases, bellboy assistance, baggage trolley, luggage transfer, baggage "
        "handling at arrival, baggage handling at departure, luggage service delays, "
        "guest belongings transportation and bell desk assistance. "
        "قسم حمل الحقائب، خدمة الشنط، نقل الأمتعة، توصيل الشنط للغرف، "
        "الشنط لم تصل، تأخر الحقائب، ضياع الأمتعة، جمع الحقائب، تخزين الشنط، "
        "حمل الشنط، مساعدة النزلاء في الحقائب، عامل الحقائب، عربة الأمتعة، "
        "نقل الحقائب عند الوصول والمغادرة، تأخر خدمة الأمتعة ومساعدة قسم حمل الحقائب"
    ),

    "Laundry": (
        "Hotel guest laundry department, washing guest clothes, ironing guest clothes, "
        "dry cleaning, laundry collection, laundry delivery, clothes not returned, "
        "lost clothing, missing clothing items, damaged clothes during washing, "
        "clothes returned dirty, laundry delay, laundry service not completed, "
        "ironing requests, garment cleaning, laundry prices, laundry service quality, "
        "laundry stains, damaged fabric, laundry bags, clothing collection from guest rooms, "
        "laundry delivery to guest rooms and guest clothing care. "
        "قسم مغسلة ملابس النزلاء، غسل الملابس، كي الملابس، التنظيف الجاف، "
        "استلام الغسيل، توصيل الملابس، الملابس لم ترجع، ضياع الملابس، نقص الملابس، "
        "تلف الملابس أثناء الغسيل، الملابس رجعت متسخة، تأخر الغسيل، "
        "عدم اكتمال خدمة الغسيل، طلبات الكي، تنظيف الملابس، أسعار المغسلة، "
        "جودة الغسيل، بقع الملابس، تلف القماش، أكياس الغسيل، استلام الملابس من الغرفة "
        "وتوصيلها والعناية بملابس النزلاء"
    ),

    "Information Technology": (
        "Hotel Information Technology department, hotel WiFi, wireless internet, "
        "internet connection problems, slow internet, no internet access, WiFi password, "
        "network disconnection, computer systems, hotel software, digital systems, "
        "system errors, application errors, printer problems, computers not working, "
        "network outage, electronic check in systems, hotel management system, "
        "technical problems with hotel computers, digital service failures, "
        "network connectivity and information systems. "
        "قسم تقنية المعلومات، واي فاي الفندق، الإنترنت، ضعف الإنترنت، انقطاع الإنترنت، "
        "كلمة مرور الواي فاي، انقطاع الشبكة، أنظمة الكمبيوتر، برامج الفندق، "
        "الأنظمة الرقمية، أخطاء النظام، أخطاء التطبيقات، مشاكل الطابعات، "
        "الكمبيوتر لا يعمل، تعطل الشبكة، أنظمة التسجيل الإلكتروني، "
        "نظام إدارة الفندق، مشاكل أجهزة الكمبيوتر، فشل الخدمات الرقمية ومشاكل الشبكة"
    ),

    "Guest Relations": (
        "Hotel Guest Relations department, guest dissatisfaction, general hotel complaints, "
        "rude employee, disrespectful staff, bad employee behavior, staff treated guest badly, "
        "poor customer service, employee ignored guest, staff not helpful, unfair treatment, "
        "guest experience complaint, complaint about hotel service, request to speak to manager, "
        "request to contact hotel management, request for compensation, refund request due to "
        "poor service, repeated unresolved complaint, special guest concern, room dissatisfaction, "
        "guest unhappy with room size, request to change room for satisfaction reasons, "
        "complaint about service quality, complaint escalation, guest recovery and general "
        "complaints that do not belong to a specific operational department. "
        "قسم علاقات النزلاء، عدم رضا النزيل، شكوى عامة عن الفندق، موظف وقح، "
        "موظف غير محترم، سوء تعامل الموظفين، الموظف تعامل معي بشكل سيء، "
        "خدمة عملاء سيئة، الموظف تجاهل النزيل، الموظف لا يساعد، معاملة غير عادلة، "
        "شكوى عن تجربة الإقامة، شكوى عن خدمة الفندق، طلب التحدث مع المدير، "
        "طلب التواصل مع الإدارة، طلب تعويض، طلب استرجاع مبلغ بسبب سوء الخدمة، "
        "شكوى متكررة لم تحل، مشكلة خاصة بالنزيل، عدم الرضا عن الغرفة، "
        "الغرفة صغيرة والنزيل يريد تغييرها، شكوى عن جودة الخدمة وتصعيد الشكاوى"
    ),

    "Reservations": (
        "Hotel reservations department, room booking, hotel reservation, booking request, "
        "booking confirmation, reservation not confirmed, booking not found, reservation "
        "record missing, booking dates, changing reservation dates, booking modification, "
        "reservation cancellation, cancellation confirmation, duplicate booking, incorrect "
        "booking details, room unavailable despite reservation, booking website problems, "
        "reservation payment before arrival, booking price, room availability before arrival, "
        "reservation errors, booking information changes, booking made for wrong dates, "
        "reservation not registered and problems with booking before guest check in. "
        "قسم الحجوزات، حجز غرفة، حجز الفندق، طلب حجز، تأكيد الحجز، الحجز غير مؤكد، "
        "الحجز غير موجود، بيانات الحجز مفقودة، تواريخ الحجز، تغيير تاريخ الحجز، "
        "تعديل الحجز، إلغاء الحجز، تأكيد الإلغاء، حجز مكرر، معلومات الحجز خاطئة، "
        "الغرفة غير متوفرة رغم الحجز، مشاكل موقع الحجز، دفع الحجز قبل الوصول، "
        "سعر الحجز، توفر الغرف قبل الوصول، أخطاء الحجوزات، تغيير معلومات الحجز، "
        "الحجز بتاريخ خاطئ ومشاكل الحجز قبل تسجيل دخول النزيل"
    )
}

UNCLEAR_LABEL = (
    "An unclear, incomplete, vague or ambiguous hotel complaint that does not provide "
    "enough information to identify the responsible department, a general statement "
    "without a specific problem, or a complaint whose meaning cannot be determined. "
    "شكوى غير واضحة أو ناقصة أو مبهمة لا تحتوي على معلومات كافية لتحديد القسم المسؤول، "
    "أو كلام عام بدون مشكلة محددة أو شكوى لا يمكن فهم معناها"
)

MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(text):
    if text is None:
        return ""

    text = unicodedata.normalize("NFKC", str(text)).lower().strip()

    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    text = text.replace("ـ", "")

    replacements = {
        "أ": "ا",
        "إ": "ا",
        "آ": "ا",
        "ٱ": "ا",
        "ى": "ي",
        "ة": "ه"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_complaint(text):
    if not text:
        return ""

    text = str(text)

    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    text = re.sub(
        r"(?<!\w)(?:\+?966|0)?[0-9٠-٩۰-۹]{8,12}(?!\w)",
        " ",
        text
    )

    return normalize_text(text)


@lru_cache(maxsize=1)
def get_classifier():
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


def analyze_complaint(complaint, language="Arabic"):
    text = clean_complaint(complaint)

    if not text or len(text.split()) < 2:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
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
            return {
                "department": NEEDS_REVIEW,
                "confidence": 0.0,
                "top_predictions": []
            }

        best = predictions[0]

        return {
            "department": best["department"],
            "confidence": best["confidence"],
            "top_predictions": predictions[:5]
        }

    except Exception as exc:
        print("Hugging Face classification failed:", str(exc))

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }


def get_department_scores(complaint):
    result = analyze_complaint(complaint)

    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    for prediction in result["top_predictions"]:
        department = prediction["department"]

        if department in scores:
            scores[department] = prediction["confidence"]

    return scores


def classify_department(complaint, language="Arabic"):
    return analyze_complaint(
        complaint,
        language
    )["department"]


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

    print("Al Shohada Hotel Complaint Classification")

    get_classifier()

    for complaint in tests:
        result = analyze_complaint(complaint)

        print("Complaint:", complaint)
        print("Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Top Predictions:", result["top_predictions"])
