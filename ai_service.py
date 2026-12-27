import re
import unicodedata
from functools import lru_cache

import torch
from transformers import pipeline


# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Classification
# No keyword-based rules
# =========================================================

MODEL_NAME = "Horizon-Labs/multilingualzeroshot-small"

NEEDS_REVIEW = "Needs Review"

# Initial thresholds. They should be calibrated using real
# corrected hotel complaints, not treated as probabilities.
MIN_CONFIDENCE = 0.30
MIN_SCORE_GAP = 0.05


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
# Detailed Department Descriptions
# The model compares the meaning of the complaint
# against these descriptions.
# =========================================================

DEPARTMENT_DESCRIPTIONS = {
    "Maintenance": (
        "Maintenance and engineering department. "
        "Physical faults, damaged or broken equipment, "
        "air conditioning not cooling, AC leaking, electrical "
        "problems, plumbing faults, broken shower, water leaks, "
        "refrigerator not working, lights not working, "
        "technical repairs, room equipment malfunction. "
        "This department repairs things that are broken or faulty."
    ),

    "Housekeeping": (
        "Hotel housekeeping and guest room cleaning department. "
        "Dirty or unclean guest rooms, dirty bathrooms, dirty toilets, "
        "dirty beds, changing bed sheets, replacing used towels, "
        "providing clean towels, room cleaning, dust, insects or bugs "
        "inside a guest room, missing room amenities, replenishing "
        "water or toiletries, cleaning requests, and room cleanliness. "
        "This department cleans rooms and replenishes guest room supplies. "
        "It does not repair broken equipment."
    ),

    "Reception": (
        "Front desk and reception department. "
        "Problems with receptionists or front desk staff, "
        "rude or unhelpful receptionist, check-in, check-out, "
        "waiting at the front desk, reception service, "
        "guest registration, room key cards, and front desk procedures. "
        "This department handles front desk service and guest arrival "
        "or departure."
    ),

    "Parking": (
        "Hotel parking department. "
        "Parking availability, parking spaces, car parking access, "
        "valet parking, parking attendants, vehicle retrieval, "
        "parking area problems, and difficulties parking a guest car."
    ),

    "Food and Beverage": (
        "Hotel restaurant, buffet, breakfast, dining and food department. "
        "Food quality, cold or spoiled food, bad taste, breakfast problems, "
        "restaurant service, buffet service, dining area, food variety, "
        "restaurant staff, and food or drink quality."
    ),

    "Room Service": (
        "In-room dining and guest-request delivery service. "
        "Ordering food or drinks to the room, room service orders, "
        "food delivery to the guest room, delayed or missing room service "
        "orders, and problems with in-room dining delivery. "
        "Do not classify requests for towels, room cleaning, or room water "
        "replenishment as room service."
    ),

    "Telephone and Central": (
        "Hotel telephone and central operator department. "
        "Room telephone not working, phone line problems, "
        "difficulty calling the hotel operator, telephone connection, "
        "and problems with hotel internal phone communication."
    ),

    "Bell Desk": (
        "Bell desk and luggage assistance department. "
        "Luggage handling, baggage delivery to the room, "
        "help carrying bags, luggage storage, bell staff service, "
        "and delayed or missing luggage assistance."
    ),

    "Laundry": (
        "Hotel laundry and guest clothing washing department. "
        "Guest clothes washing, ironing, laundry pickup, "
        "laundry delivery, lost or damaged laundry, delayed laundry, "
        "and problems with laundry service."
    ),

    "Information Technology": (
        "Hotel IT and technology support department. "
        "Wi-Fi or internet connection problems, weak internet, "
        "guest network access, technical computer systems, "
        "digital services, and technology-related faults "
        "that are not physical room maintenance problems."
    ),

    "Guest Relations": (
        "Guest relations, guest satisfaction, and service recovery. "
        "General dissatisfaction with hotel service, serious service "
        "complaints, requests to speak to management, staff behavior "
        "outside the specific front desk, restaurant, or service department, "
        "complaint follow-up, and resolving guest dissatisfaction."
    ),

    "Reservations": (
        "Hotel reservations and booking department. "
        "Making or changing reservations, booking dates, "
        "cancellation, booking confirmation, reservation details, "
        "availability before arrival, and errors in booking information."
    ),

    "Security": (
        "Hotel security and safety department. "
        "Safety concerns, suspicious activity, theft, lost valuables "
        "requiring security assistance, unsafe situations, "
        "security staff, and guest or hotel safety incidents."
    ),

    "Public Areas": (
        "Cleaning and maintenance of shared hotel spaces outside guest rooms. "
        "Dirty lobby, dirty public toilets, elevators, corridors, "
        "shared lounges, public area cleanliness, and problems "
        "in common spaces used by hotel guests."
    ),

    "Other Services": (
        "Hotel services and guest requests that do not clearly belong "
        "to any of the listed departments. Use only when the complaint "
        "cannot reasonably be assigned to a specific hotel department."
    ),
}


# =========================================================
# Text Cleaning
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
# AI Classification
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
# Get Best Department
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

        return ranked[0][0]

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

        second_score = (
            ranked[1][1]
            if len(ranked) > 1
            else 0.0
        )

        score_gap = best_score - second_score

        needs_review = (
            best_score < MIN_CONFIDENCE
            or score_gap < MIN_SCORE_GAP
        )

        final_department = (
            NEEDS_REVIEW
            if needs_review
            else best_department
        )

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
