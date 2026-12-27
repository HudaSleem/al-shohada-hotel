import re
import unicodedata
from functools import lru_cache
from transformers import pipeline

# Pretrained multilingual zero-shot classification model
MODEL_NAME = "Horizon-Labs/multilingualzeroshot-base"

# Complaints that cannot be clearly classified
NEEDS_REVIEW = "Needs Review"

# Hotel departments
DEPARTMENTS = [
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
    "Housekeeping"
]

# Department descriptions in English and Arabic
# The model compares the complaint meaning with these descriptions
DEPARTMENT_LABELS = {
    "Maintenance": (
        "Maintenance and repair problems such as broken air conditioning, "
        "plumbing leaks, electrical faults, and damaged equipment. "
        "مشاكل الصيانة والإصلاح مثل تعطل المكيفات وتسربات المياه "
        "والأعطال الكهربائية وتلف المعدات."
    ),

    "Reception": (
        "Front desk problems such as check in, check out, room keys, "
        "registration, and reception service. "
        "مشاكل الاستقبال مثل تسجيل الدخول والخروج ومفاتيح الغرف "
        "وخدمات الاستقبال."
    ),

    "Parking": (
        "Parking problems such as unavailable parking spaces, parking access, "
        "and vehicle parking services. "
        "مشاكل مواقف السيارات مثل عدم توفر مواقف وصعوبة الدخول للمواقف "
        "وخدمات إيقاف السيارات."
    ),

    "Food and Beverage": (
        "Restaurant and food problems such as food quality, meals, breakfast, "
        "and dining service. "
        "مشاكل المطاعم والأطعمة مثل جودة الطعام والوجبات والإفطار "
        "وخدمات المطاعم."
    ),

    "Room Service": (
        "Room service problems such as delayed food orders, missing items, "
        "and delivery to guest rooms. "
        "مشاكل خدمة الغرف مثل تأخر طلبات الطعام ونقص الطلبات "
        "وتوصيلها إلى الغرف."
    ),

    "Telephone and Central": (
        "Telephone and communication problems such as room phone faults, "
        "unanswered calls, and difficulty contacting hotel services. "
        "مشاكل الهاتف والاتصالات مثل تعطل هاتف الغرفة وعدم الرد "
        "على المكالمات وصعوبة التواصل مع خدمات الفندق."
    ),

    "Bell Desk": (
        "Luggage handling problems such as baggage delivery, luggage storage, "
        "and bell desk assistance. "
        "مشاكل حمل ونقل الأمتعة مثل توصيل الحقائب وتخزينها "
        "وخدمات موظفي حمل الأمتعة."
    ),

    "Laundry": (
        "Laundry problems such as washing clothes, ironing, missing laundry "
        "items, and delayed laundry service. "
        "مشاكل المغسلة مثل غسل الملابس وكيها وفقدان قطع الملابس "
        "وتأخر خدمة الغسيل."
    ),

    "Information Technology": (
        "Technology problems such as internet connection, WiFi, television, "
        "electronic systems, and technical devices. "
        "مشاكل التقنية مثل الإنترنت والواي فاي والتلفزيون "
        "والأنظمة الإلكترونية والأجهزة التقنية."
    ),

    "Guest Relations": (
        "Guest satisfaction problems, general complaints about hotel service, "
        "staff behavior, guest assistance, and customer care. "
        "مشاكل رضا النزلاء والشكاوى العامة عن خدمات الفندق "
        "وسلوك الموظفين ومساعدة النزلاء وخدمة العملاء."
    ),

    "Reservations": (
        "Booking problems such as reservations, room availability, booking "
        "changes, cancellations, and reservation confirmation. "
        "مشاكل الحجوزات مثل الحجز وتوفر الغرف وتعديل الحجوزات "
        "وإلغائها وتأكيدها."
    ),

    "Housekeeping": (
        "Room cleaning and housekeeping problems such as dirty bathrooms, "
        "unclean toilets, dirty bedsheets, room cleaning, arranging the room, "
        "replacing towels, and room cleanliness. "
        "مشاكل النظافة والترتيب مثل اتساخ الحمامات ودورات المياه "
        "والمفارش وتنظيف الغرف وترتيبها وتغيير المناشف ونظافة الغرفة."
    )
}

# Description for complaints that do not clearly belong to a department
UNCLEAR_LABEL = (
    "A complaint that does not clearly belong to any hotel department. "
    "شكوى لا يمكن تحديد القسم المسؤول عنها بوضوح."
)

# Candidate labels used by the zero-shot classification model
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


def normalize_text(text):
    # Normalize Unicode characters
    if not text:
        return ""

    text = unicodedata.normalize("NFKC", str(text))

    # Convert English letters to lowercase
    text = text.lower().strip()

    # Remove Arabic diacritics
    text = re.sub(r"[\u064B-\u065F\u0670]", "", text)

    # Remove Arabic elongation character
    text = text.replace("ـ", "")

    # Remove extra spaces
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_complaint(text):
    # Normalize complaint text before classification
    text = normalize_text(text)

    # Remove email addresses
    text = re.sub(
        r"\b[\w\.-]+@[\w\.-]+\.\w+\b",
        "",
        text
    )

    # Remove long phone numbers
    text = re.sub(
        r"\b\d{8,15}\b",
        "",
        text
    )

    return text.strip()


@lru_cache(maxsize=1)
def get_classifier():
    # Load the pretrained zero-shot classification model once
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


def get_department_from_label(label):
    # Match the selected model description with its department
    for department, description in DEPARTMENT_LABELS.items():
        if label == description:
            return department

    return NEEDS_REVIEW


def analyze_complaint(complaint_text):
    # Clean the complaint text
    text = clean_complaint(complaint_text)

    # Handle empty complaints
    if not text:
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "status": NEEDS_REVIEW,
            "top_predictions": []
        }

    try:
        # Get the zero-shot classification model
        classifier = get_classifier()

        # Compare the complaint with all department descriptions
        result = classifier(
            text,
            candidate_labels=MODEL_LABELS,
            hypothesis_template="This hotel complaint is related to {}.",
            multi_label=False
        )

        # Get the highest scoring description
        best_label = result["labels"][0]
        best_score = float(result["scores"][0])

        # Convert the selected description into a department name
        department = get_department_from_label(best_label)

        # Send unclear complaints for manual review
        if best_label == UNCLEAR_LABEL or best_score < 0.30:
            department = NEEDS_REVIEW
            status = NEEDS_REVIEW
        else:
            status = "Completed"

        # Collect the three highest scoring predictions
        top_predictions = []

        for label, score in zip(
            result["labels"][:3],
            result["scores"][:3]
        ):
            top_predictions.append({
                "department": get_department_from_label(label),
                "confidence": float(score)
            })

        # Return classification results
        return {
            "department": department,
            "confidence": best_score,
            "status": status,
            "top_predictions": top_predictions
        }

    except Exception as error:
        # Log classification errors
        print("Zero-Shot Classification Error:", repr(error))

        # Return review status if classification fails
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "status": NEEDS_REVIEW,
            "top_predictions": [],
            "error": str(error)
        }


def classify_department(complaint_text):
    # Return the department only
    result = analyze_complaint(complaint_text)
    return result["department"]


def get_department_scores(complaint_text):
    # Return the highest scoring department predictions
    result = analyze_complaint(complaint_text)
    return result["top_predictions"]


def start_worker(complaint_text):
    # Run zero-shot classification
    return analyze_complaint(complaint_text)


if __name__ == "__main__":
    # Test complaints in Arabic and English
    test_complaints = [
        "الحمامات تحتاج تنظيف",
        "الغرفة تحتاج ترتيب",
        "المكيف خربان",
        "The bathroom is dirty",
        "The air conditioner is broken",
        "I need to change my reservation"
    ]

    # Run classification tests
    for complaint in test_complaints:
        result = analyze_complaint(complaint)

        print("Complaint:", complaint)
        print("Department:", result["department"])
        print("Confidence:", result["confidence"])
        print("Status:", result["status"])
        print("-" * 40)
