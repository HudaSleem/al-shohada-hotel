import re
import unicodedata
from functools import lru_cache

import torch
from transformers import pipeline


# =========================================================
# Al Shohada Hotel - Improved AI Complaint Classification
# Hugging Face Zero-Shot + Two-Stage Classification
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-small"

NEEDS_REVIEW = "Needs Review"

MIN_CONFIDENCE = 0.30
MIN_SCORE_GAP = 0.05
SECOND_STAGE_GAP = 0.15


# =========================================================
# Active Hotel Departments
# =========================================================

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
    "Reservations",
    "Security",
    "Public Areas",
    "Other Services",
]


# =========================================================
# Department Descriptions
# =========================================================

DEPARTMENT_DESCRIPTIONS = {
    "Maintenance": (
        "Maintenance and engineering. Repairing broken or faulty "
        "equipment in guest rooms. Air conditioner not cooling, "
        "AC leaking, broken shower, plumbing problems, water leaks, "
        "electrical faults, broken lights, refrigerator malfunction, "
        "damaged furniture, technical faults, and equipment repairs."
    ),

    "Housekeeping": (
        "Housekeeping and guest room cleaning. Dirty room, dirty bathroom, "
        "unclean toilet, dirty bed, changing bed sheets, clean towels, "
        "missing towels, room cleaning, dust, insects in the room, "
        "replacing used toiletries, replenishing bottled water, "
        "missing room amenities, and guest room cleanliness."
    ),

    "Reception": (
        "Front desk and reception. Check in, check out, room registration, "
        "room key cards, waiting at reception, receptionist behavior, "
        "rude receptionist, front desk service, guest arrival and departure."
    ),

    "Parking": (
        "Hotel parking and valet. Parking availability, parking spaces, "
        "car access, valet service, parking attendants, vehicle retrieval, "
        "and parking area problems."
    ),

    "Food and Beverage": (
        "Hotel restaurant and food service. Restaurant, buffet, breakfast, "
        "food quality, cold food, spoiled food, bad taste, food variety, "
        "restaurant staff, dining experience, and restaurant service."
    ),

    "Room Service": (
        "In-room dining service. Ordering meals, food or drinks delivered "
        "to the guest room, delayed food orders, missing meal orders, "
        "and problems with restaurant food delivery to the room. "
        "Not room cleaning, towels, or replenishing room supplies."
    ),

    "Telephone and Central": (
        "Hotel telephone and central operator. Room phone not working, "
        "telephone line problems, calling the hotel operator, "
        "internal phone communication, and telephone connection issues."
    ),

    "Bell Desk": (
        "Bell desk and luggage assistance. Carrying bags, luggage delivery, "
        "baggage handling, luggage storage, bell staff, and delayed luggage."
    ),

    "Laundry": (
        "Laundry service for guest clothing. Washing clothes, ironing, "
        "laundry pickup, laundry delivery, lost clothes, damaged laundry, "
        "and delayed laundry service."
    ),

    "Information Technology": (
        "Hotel IT and technology support. Wi-Fi not working, weak internet, "
        "internet connection problems, guest network access, computer "
        "systems, and digital technology issues."
    ),

    "Guest Relations": (
        "Guest relations and service recovery. General dissatisfaction, "
        "serious complaints, request to speak to management, "
        "complaint follow-up, resolving guest dissatisfaction, "
        "and general hotel service complaints."
    ),

    "Reservations": (
        "Hotel booking and reservations. Making a reservation, changing "
        "booking dates, cancellations, booking confirmation, "
        "reservation availability, and booking information errors."
    ),

    "Security": (
        "Hotel security and safety. Theft, suspicious activity, "
        "lost valuables requiring security, unsafe situations, "
        "security staff, and guest safety incidents."
    ),

    "Public Areas": (
        "Cleaning of shared hotel areas outside guest rooms. "
        "Dirty lobby, public toilets, elevators, corridors, "
        "shared lounges, and common area cleanliness."
    ),

    "Other Services": (
        "Other hotel services and guest requests that do not clearly "
        "belong to any specific listed department."
    ),
}


# =========================================================
# Text Normalization
# =========================================================

def normalize_text(text):
    if not text:
        return ""

    text = str(text).strip().lower()
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def clean_complaint(text):
    return normalize_text(text)


# =========================================================
# Load AI Model
# =========================================================

@lru_cache(maxsize=1)
def get_classifier():

    device = 0 if torch.cuda.is_available() else -1

    return pipeline(
        task="zero-shot-classification",
        model=MODEL_NAME,
        device=device
    )


# =========================================================
# Stage 1 - Classify Across All Departments
# =========================================================

def get_department_scores(complaint, language=None):

    text = clean_complaint(complaint)

    if not text:
        return {}

    classifier = get_classifier()

    candidate_labels = [
        DEPARTMENT_DESCRIPTIONS[department]
        for department in DEPARTMENTS
    ]

    result = classifier(
        text,
        candidate_labels=candidate_labels,
        multi_label=False,
        hypothesis_template=(
            "This hotel complaint is mainly about {}."
        ),
    )

    scores = {}

    for description, score in zip(
        result["labels"],
        result["scores"]
    ):

        for department, department_description in (
            DEPARTMENT_DESCRIPTIONS.items()
        ):

            if description == department_description:
                scores[department] = float(score)
                break

    return scores


# =========================================================
# Stage 2 - Compare the Most Confusing Departments
# =========================================================

def second_stage_classification(
    complaint,
    first_department,
    second_department
):

    classifier = get_classifier()

    text = clean_complaint(complaint)

    descriptions = [
        DEPARTMENT_DESCRIPTIONS[first_department],
        DEPARTMENT_DESCRIPTIONS[second_department],
    ]

    result = classifier(
        text,
        candidate_labels=descriptions,
        multi_label=False,
        hypothesis_template=(
            "This hotel complaint is mainly about {}."
        ),
    )

    label_to_department = {
        DEPARTMENT_DESCRIPTIONS[first_department]:
            first_department,

        DEPARTMENT_DESCRIPTIONS[second_department]:
            second_department,
    }

    scores = {}

    for description, score in zip(
        result["labels"],
        result["scores"]
    ):

        department = label_to_department.get(description)

        if department:
            scores[department] = float(score)

    if not scores:
        return NEEDS_REVIEW

    return max(scores, key=scores.get)


# =========================================================
# Improved Department Classification
# =========================================================

def classify_department(complaint, language=None):

    try:

        scores = get_department_scores(
            complaint,
            language
        )

        if not scores:
            return NEEDS_REVIEW

        ranked = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        best_department = ranked[0][0]
        best_score = ranked[0][1]

        second_department = (
            ranked[1][0]
            if len(ranked) > 1
            else None
        )

        second_score = (
            ranked[1][1]
            if len(ranked) > 1
            else 0.0
        )

        score_gap = best_score - second_score

        # Recheck confusing department pairs
        if (
            second_department
            and score_gap < SECOND_STAGE_GAP
        ):

            final_department = second_stage_classification(
                complaint,
                best_department,
                second_department
            )

            return final_department

        return best_department

    except Exception:

        return NEEDS_REVIEW


# =========================================================
# Full Complaint Analysis
# =========================================================

def analyze_complaint(complaint, language=None):

    try:

        scores = get_department_scores(
            complaint,
            language
        )

        if not scores:

            return {
                "department": NEEDS_REVIEW,
                "confidence": 0.0,
                "score_gap": 0.0,
                "needs_review": True,
                "top_predictions": [],
            }

        ranked = sorted(
            scores.items(),
            key=lambda item: item[1],
            reverse=True
        )

        best_department = ranked[0][0]
        best_score = ranked[0][1]

        second_department = (
            ranked[1][0]
            if len(ranked) > 1
            else None
        )

        second_score = (
            ranked[1][1]
            if len(ranked) > 1
            else 0.0
        )

        score_gap = best_score - second_score

        final_department = best_department

        # Second-stage reclassification
        if (
            second_department
            and score_gap < SECOND_STAGE_GAP
        ):

            final_department = second_stage_classification(
                complaint,
                best_department,
                second_department
            )

        needs_review = (
            best_score < MIN_CONFIDENCE
            or score_gap < MIN_SCORE_GAP
        )

        if needs_review:
            final_department = NEEDS_REVIEW

        top_predictions = [
            {
                "department": department,
                "score": round(score, 4)
            }
            for department, score in ranked[:3]
        ]

        return {
            "department": final_department,
            "confidence": round(best_score, 4),
            "score_gap": round(score_gap, 4),
            "needs_review": needs_review,
            "top_predictions": top_predictions,
        }

    except Exception as error:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "score_gap": 0.0,
            "needs_review": True,
            "top_predictions": [],
            "error": str(error),
        }


# =========================================================
# Compatibility Function
# =========================================================

def start_worker(db_path=None):
    return None
