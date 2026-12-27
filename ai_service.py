# I imported re to handle text patterns such as removing contact details,
# cleaning punctuation, and replacing spelling variations in guest complaints.
import re

# This library helps standardize Unicode text so similar characters
# are represented consistently before the complaint reaches the AI model.
import unicodedata

# lru_cache stores the loaded classifier so the model does not need
# to be initialized again for every complaint, which saves processing time.
from functools import lru_cache

# Hugging Face pipeline provides a convenient interface to use a pretrained
# zero-shot classification model without implementing the model architecture.
from transformers import pipeline


# =========================================================
# Al Shohada Hotel - AI Complaint Classification
# Hugging Face Multilingual Zero-Shot Model
# Supports Arabic and English complaints
# =========================================================

# This is the pretrained multilingual model used to compare complaint text
# with department descriptions and predict the most relevant hotel department.
MODEL_NAME = "Horizon-Labs/multilingual-zeroshot-base"

# A shared status for complaints that do not contain enough information
# to be assigned confidently to a specific department.
NEEDS_REVIEW = "Needs Review"

# These are the departments that the application can return as classification
# results. Housekeeping is included separately from Maintenance because
# cleaning and room tidiness are different responsibilities from technical repair.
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

# Department descriptions give the zero-shot model more context than department
# names alone. They explain the services and complaint types handled by each team,
# helping the model distinguish departments with overlapping hotel-related terms.
DEPARTMENT_LABELS = {
    # Maintenance covers faults and physical repairs, such as equipment,
    # electrical, air-conditioning, and plumbing problems.
    # The description also clarifies that routine cleaning and tidiness
    # are not Maintenance responsibilities.
    "Maintenance": (
        "technical faults, broken equipment and repair problems "
        "inside hotel rooms and bathrooms, "
        "air conditioner not cooling or not working, "
        "water leaking from pipes, ceiling or plumbing, "
        "broken or blocked toilet, faulty shower, "
        "broken sink, electrical problems, "
        "lights not working, damaged doors and locks, "
        "equipment replacement and technical repairs. "
        "This department handles faults and physical repairs, "
        "not room cleaning, dust removal, bed making, "
        "changing dirty sheets or general room tidiness"
    ),

    # Housekeeping is described through cleanliness, room arrangement,
    # changing linen, and cleaning guest rooms and bathrooms.
    # The contrast with technical faults helps prevent cleaning complaints
    # from being classified as Maintenance.
    "Housekeeping": (
        "hotel room cleaning, bathroom cleaning, "
        "dirty toilet that needs cleaning, dirty floors, "
        "dust on furniture, dirty mirrors, "
        "dirty sheets and bed linen, making beds, "
        "changing used towels, cleaning the room, "
        "room tidiness, housekeeping cleaning requests "
        "and maintaining room cleanliness. "
        "This department handles cleanliness and tidiness, "
        "not broken air conditioners, plumbing faults, "
        "water leaks, electrical failures or equipment repairs"
    ),

    # Reception includes front desk procedures such as arrival, departure,
    # registration, room keys, bills, and payment-related issues.
    "Reception": (
        "hotel reception and front desk services, "
        "check in, check out, room keys, guest registration, "
        "payment problems, hotel bills and reception procedures"
    ),

    # Parking covers vehicle access, parking availability, and valet services.
    "Parking": (
        "hotel parking services, unavailable parking spaces, "
        "parking access, vehicle entry, valet parking "
        "and problems finding a parking space"
    ),

    # Food and Beverage includes restaurant dining, food quality,
    # buffet service, cleanliness, and restaurant staff service.
    "Food and Beverage": (
        "food quality and dining in the hotel restaurant, "
        "buffet, breakfast, lunch, dinner, spoiled food, "
        "cold food, restaurant cleanliness, food taste "
        "and restaurant staff service"
    ),

    # Room Service covers requests and deliveries made directly to guest rooms,
    # including food orders and room supplies.
    "Room Service": (
        "delivering food orders to the guest room, "
        "room service requests, missing towels, pillows, "
        "blankets, bottled water, room amenities, "
        "room cleaning requests and missing room supplies"
    ),

    # Telephone and Central handles room phone issues, operator services,
    # wake-up calls, and communication through the hotel telephone system.
    "Telephone and Central": (
        "hotel room telephone not working, "
        "operator services, central telephone calls, "
        "unanswered calls, wake up calls "
        "and telephone communication problems"
    ),

    # Bell Desk is responsible for guest luggage handling, storage,
    # collection, delivery, and baggage assistance.
    "Bell Desk": (
        "hotel luggage and baggage handling, "
        "suitcases not delivered to the room, "
        "luggage storage, luggage collection, "
        "bellboy assistance and baggage transportation"
    ),

    # Laundry covers washing, ironing, collection, delivery,
    # and issues involving guest clothing.
    "Laundry": (
        "washing and ironing guest clothes, "
        "laundry collection and delivery, "
        "lost clothes, damaged garments, "
        "clothes not returned and laundry service delays"
    ),

    # Information Technology includes internet, WiFi, computer systems,
    # software, printers, and network-related technical issues.
    "Information Technology": (
        "hotel internet and WiFi connection problems, "
        "computer systems, technical software errors, "
        "printers, hotel digital systems "
        "and network connectivity problems"
    ),

    # Guest Relations focuses on guest experience, staff behavior,
    # dissatisfaction, and requests to contact management.
    "Guest Relations": (
        "complaints about hotel employee behavior, "
        "rude staff, poor customer service, "
        "guest dissatisfaction, unfair treatment, "
        "requests to speak to management, "
        "compensation requests and general guest experience"
    ),

    # Reservations handles booking confirmations, cancellations,
    # date changes, room availability, and reservation errors.
    "Reservations": (
        "hotel room booking and reservations, "
        "booking confirmation, reservation cancellation, "
        "changing booking dates, room availability, "
        "booking errors and reservation modifications"
    )
}

# This candidate represents complaints that are too vague to identify
# a particular department, giving the model an option for uncertain cases.
UNCLEAR_LABEL = (
    "an unclear complaint without enough information "
    "to identify a specific hotel department or service"
)

# The model receives all department descriptions plus the unclear option
# as the candidate labels it must compare against the complaint.
MODEL_LABELS = list(DEPARTMENT_LABELS.values()) + [UNCLEAR_LABEL]


# =========================================================
# Arabic and English Text Normalization
# =========================================================

# This function standardizes guest text because Arabic dialects, spelling
# differences, and formatting variations can make similar complaints look different.
def normalize_text(value):

    # Missing input is returned as an empty string so later text operations
    # can continue safely without trying to process None.
    if value is None:
        return ""

    # NFKC standardizes compatible Unicode forms, str() ensures the input
    # is text, lower() unifies English letter case, and strip() removes
    # unnecessary spaces at the edges of the complaint.
    text = unicodedata.normalize(
        "NFKC",
        str(value)
    ).lower().strip()

    # Arabic diacritics are removed because guests may write words with
    # or without pronunciation marks, while the intended word remains the same.
    text = re.sub(
        r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED]",
        "",
        text
    )

    # The tatweel is a decorative extension in Arabic writing,
    # so removing it does not change the complaint's meaning.
    text = text.replace("Ù", "")

    # These mappings standardize Arabic letters that can appear in
    # different written forms, helping reduce spelling variation.
    replacements = {
        "Ø£": "Ø§",
        "Ø¥": "Ø§",
        "Ø¢": "Ø§",
        "Ù±": "Ø§",
        "Ù": "Ù",
        "Ø¤": "Ù",
        "Ø¦": "Ù",
        "Ø©": "Ù",
        "Ú©": "Ù",
        "Û": "Ù"
    }

    # Each mapping is applied to the text so the same normalization
    # rules are used consistently for every complaint.
    for old, new in replacements.items():
        text = text.replace(old, new)

    # Arabic and Persian digits are converted to English digits.
    # This makes numbers consistent regardless of the keyboard used.
    text = text.translate(
        str.maketrans(
            "Ù Ù¡Ù¢Ù£Ù¤Ù¥Ù¦Ù§Ù¨Ù©Û°Û±Û²Û³Û´ÛµÛ¶Û·Û¸Û¹",
            "01234567890123456789"
        )
    )

    # Repeated letters are reduced to two characters to handle informal
    # emphasis, such as elongated words typed by guests.
    text = re.sub(r"(.)\1{2,}", r"\1\1", text)

    # Punctuation and symbols are replaced with spaces while word characters
    # and whitespace are kept, preserving the complaint's useful content.
    text = re.sub(r"[^\w\s]", " ", text)

    # Multiple spaces are reduced to one and surrounding spaces are removed
    # so the final text has a consistent format.
    text = re.sub(r"\s+", " ", text).strip()

    # These common Arabic hotel expressions are mapped to standard forms.
    # The list includes informal words and Arabic spellings of English
    # department terms that guests may use in everyday complaints.
    arabic_replacements = {
        "Ø§Ø¨ØºØ§": "Ø§Ø¨ØºÙ",
        "Ø§Ø¨Ù": "Ø§Ø¨ØºÙ",
        "Ø§Ø¨ÙÙ": "Ø§Ø¨ØºÙ",
        "Ø¹Ø§ÙØ²": "Ø§Ø¨ØºÙ",
        "ÙÙÙØ§": "ÙÙÙØ©",
        "ÙÙÙÙ": "ÙÙÙØ©",
        "ÙÙØ§Ø©": "ÙÙØ§Ù",
        "ÙØ§ÙÙØ§Ù": "ÙØ§Ù ÙØ§Ù",
        "ÙÙ ÙØ§Ù": "ÙØ§Ù ÙØ§Ù",
        "Ø§Ø³Ø§ÙØ³ÙØ±": "ÙØµØ¹Ø¯",
        "Ø§ÙØªÙÙ": "ÙÙØ¯Ù",
        "ØªÙØ§ÙÙØª": "ÙØ±Ø­Ø§Ø¶",
        "Ø§ÙÙØ±Ø­Ø§Ø¶": "ÙØ±Ø­Ø§Ø¶",
        "ÙØ±Ø§Ø­ÙØ¶": "ÙØ±Ø­Ø§Ø¶",
        "Ø§ÙØ­ÙØ§ÙØ§Øª": "Ø­ÙØ§Ù",
        "Ø­ÙØ§ÙØ§Øª": "Ø­ÙØ§Ù",
        "ÙÙØ§ÙØ§Øª": "Ø´Ø±Ø§Ø´Ù",
        "Ø§ÙÙÙØ§ÙØ§Øª": "Ø´Ø±Ø§Ø´Ù",
        "ÙÙØ§Ø¡Ø§Øª": "Ø´Ø±Ø§Ø´Ù",
        "ÙÙØ·": "ÙÙØ§Ø´Ù",
        "ÙÙØ·Ù": "ÙÙØ´ÙÙ",
        "ÙØ®Ø¯Ø§Øª": "ÙØ®Ø¯Ù",
        "ÙØ³Ø§Ø¯Ø§Øª": "ÙØ®Ø¯Ù",
        "Ø¨Ø·Ø§ÙÙØ§Øª": "Ø¨Ø·Ø§ÙÙÙ",
        "ÙÙØ¨Ø§Øª": "ÙÙØ¨Ù",
        "Ø§ÙÙØ§Ø´": "ÙÙØ´",
        "ÙÙÙÙØ§Øª": "ÙÙÙÙ",
        "Ø­Ø¬ÙØ²Ø§Øª": "Ø­Ø¬Ø²",
        "Ø«ÙØ§Ø¬Ø§Øª": "Ø«ÙØ§Ø¬Ù",
        "ÙØºØ§Ø³Ù": "ÙØºØ³ÙÙ",
        "Ø­ÙÙÙØ§Øª": "Ø­ÙÙÙÙ",
        "Ø¨ÙØ§Ø¹Ø§Øª": "Ø¨ÙØ§Ø¹Ù",
        "Ø³ÙÙÙÙØ§Øª": "Ø³ÙÙÙÙ",
        "Ø±ÙØ³Ø¨Ø´Ù": "Ø§Ø³ØªÙØ¨Ø§Ù",
        "ÙØ±ÙÙØª Ø¯ÙØ³Ù": "Ø§Ø³ØªÙØ¨Ø§Ù",
        "ÙØ§ÙØ³ ÙÙØ¨ÙÙ": "housekeeping",
        "ÙØ§ÙØ³ÙÙØ¨ÙØ¬": "housekeeping",
        "ÙÙÙØªÙÙÙØ³": "maintenance",
        "ÙØ§ÙØªÙÙØ³": "maintenance",
        "Ø±ÙÙ Ø³ÙØ±ÙØ³": "room service",
        "Ø±ÙÙØ³ÙØ±ÙØ³": "room service",
        "ÙØ§ÙØ¯Ø±Ù": "laundry",
        "ÙØ§ÙØ¯Ø±Ù": "laundry",
        "Ø¨Ø§Ø±ÙÙÙ": "parking",
        "Ø¨Ø§Ø±ÙÙÙØ¬": "parking",
        "Ø³ÙÙÙÙØ±ØªÙ": "security",
        "Ø³ÙÙØ±ØªÙ": "security",
        "Ø±ÙØ²Ø±ÙÙØ´Ù": "reservations",
        "Ø±Ø²Ø±ÙÙØ´Ù": "reservations",
        "ÙÙØ¯ Ø§ÙØ¯ Ø¨ÙØ±ÙØ¬": "food and beverage",
        "Ø§ÙØ¨Ø±ÙØªØ±": "operator",
        "Ø§ÙØ¨Ø±ÙØªÙØ±": "operator"
    }

    # The dictionary is processed item by item so all listed expressions
    # receive the same replacement treatment.
    for old, new in arabic_replacements.items():

        # Word boundaries are approximated with lookarounds so replacements
        # match separate terms rather than accidentally changing part
        # of a longer word. re.escape protects the source expression.
        text = re.sub(
            r"(?<!\w)" + re.escape(old) + r"(?!\w)",
            new,
            text
        )

    # The standardized text is returned for use by the classifier.
    return text


# This function removes personal contact details before normalizing
# the complaint, keeping the text focused on the issue being reported.
def clean_complaint(text):

    # Empty input does not need further cleaning.
    if not text:
        return ""

    # Convert the input to a string so regular expressions can process it.
    text = str(text)

    # Email addresses are removed because they are personal details
    # and are not needed to identify a hotel department.
    text = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        " ",
        text
    )

    # Phone numbers are removed in several formats, including Saudi
    # country-code formats and Arabic or Persian numerals.
    # Contact numbers do not contribute to the department prediction.
    text = re.sub(
        r"(?<!\w)(?:\\+?966|0)?[0-9Ù -Ù©Û°-Û¹]{8,12}(?!\w)",
        " ",
        text
    )

    # The remaining complaint is normalized to standardize spelling
    # and formatting before it is passed to the AI model.
    return normalize_text(text)


# =========================================================
# Load the Hugging Face Pretrained Model
# =========================================================

# Only one classifier instance is cached because this application
# uses a single pretrained model for all department predictions.
@lru_cache(maxsize=1)

# Model loading is separated into its own function so other parts
# of the program can request the classifier without repeating setup.
def get_classifier():

    # The zero-shot pipeline compares the complaint against candidate labels.
    # MODEL_NAME identifies the pretrained model, and device=-1 specifies CPU
    # execution so the application can run without a GPU.
    return pipeline(
        "zero-shot-classification",
        model=MODEL_NAME,
        device=-1
    )


# =========================================================
# AI Complaint Classification
# =========================================================

# This function performs the complete classification flow:
# cleaning the input, getting model predictions, and selecting a department.
def analyze_complaint(complaint, language="Arabic"):

    # Clean and normalize the complaint so the model receives
    # a consistent text input without contact information.
    text = clean_complaint(complaint)

    # Empty or extremely short complaints may not provide enough context.
    # They are sent for review rather than receiving an unreliable department.
    if not text or len(text.split()) < 2:

        # Return a consistent result format with no predictions
        # and a zero confidence value because the model was not used.
        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # Retrieve the classifier; the cached function avoids reloading
    # the pretrained model for every complaint.
    model = get_classifier()

    # The model compares the complaint with all department descriptions.
    # English candidate descriptions are kept consistent even when the
    # original complaint is Arabic. The hypothesis template frames each
    # candidate as a possible subject of the hotel complaint.
    # multi_label=False makes the candidates compete for the main prediction.
    result = model(
        text,
        candidate_labels=MODEL_LABELS,
        hypothesis_template="This hotel complaint concerns {}.",
        multi_label=False
    )

    # This list will store department names, confidence scores,
    # and the original labels returned by the model.
    predictions = []

    # Each model label is paired with its score so both can be
    # converted into the application's result format.
    for label, score in zip(
        result["labels"],
        result["scores"]
    ):

        # Needs Review is the default until a department description matches.
        department = NEEDS_REVIEW

        # Find the department name connected to the model's descriptive label.
        for name, description in DEPARTMENT_LABELS.items():

            # When the label matches a department description,
            # keep its official department name and stop the search.
            if label == description:
                department = name
                break

        # The unclear candidate is always mapped to Needs Review
        # instead of being treated as a hotel department.
        if label == UNCLEAR_LABEL:
            department = NEEDS_REVIEW

        # Store the prediction in a structured format.
        # The score is rounded for readable display, while the original
        # label is retained for inspection of the model's result.
        predictions.append({
            "department": department,
            "confidence": round(float(score), 4),
            "label": label
        })

    # If no predictions are returned, use the review status
    # and an empty list to keep the output structure predictable.
    if not predictions:

        return {
            "department": NEEDS_REVIEW,
            "confidence": 0.0,
            "top_predictions": []
        }

    # The model ranks labels by relevance, so the first prediction
    # is used as the highest-ranked candidate.
    best = predictions[0]

    # If the best candidate is unclear, the complaint needs manual review.
    if best["department"] == NEEDS_REVIEW:

        department = NEEDS_REVIEW

    # Otherwise, use the department associated with the top prediction.
    else:

        department = best["department"]

    # Return the final department and its score, together with up to
    # five ranked alternatives that can help inspect the model's decision.
    return {
        "department": department,
        "confidence": best["confidence"],
        "top_predictions": predictions[:5]
    }


# =========================================================
# Department Scores
# =========================================================

# This helper returns a score dictionary for all approved departments,
# which can be used by other application features to inspect predictions.
def get_department_scores(complaint):

    # Run the main classification function so the same model logic
    # is used for both final classification and department scores.
    result = analyze_complaint(complaint)

    # Initialize every department with zero so the returned dictionary
    # always contains the full department list.
    scores = {
        department: 0.0
        for department in DEPARTMENTS
    }

    # Copy the scores from the model's top predictions into the dictionary.
    for prediction in result["top_predictions"]:

        # Get the department name associated with this prediction.
        department = prediction["department"]

        # Only update departments that exist in the approved list.
        if department in scores:

            scores[department] = prediction["confidence"]

    # Return all department scores, including zero values for
    # departments that were not among the model's top predictions.
    return scores


# =========================================================
# Compatibility Function
# =========================================================

# This wrapper keeps a simple function interface for the existing application.
# Other modules can call it when they only need the final department name.
def classify_department(complaint, language="Arabic"):

    # Use the main analysis function rather than duplicating
    # the cleaning and AI prediction process here.
    result = analyze_complaint(
        complaint,
        language
    )

    # Return only the department field for compatibility
    # with application code that expects a single string.
    return result["department"]


# Keep compatibility with the existing application.

# This function remains available because the existing application
# may still call it. No background worker is started in this version.
def start_worker(db_path=None):
    return None


# =========================================================
# Classification Tests
# =========================================================

# The test section runs only when this file is executed directly.
# Importing the module into the hotel application will not run these tests.
if __name__ == "__main__":

    # These examples cover different hotel departments in Arabic and English.
    # They also include unclear complaints to check how the model
    # responds when the guest does not provide a specific issue.
    tests = [
        "Ø§ÙÙÙÙÙ ÙØ§ ÙØ¨Ø±Ø¯",
        "The air conditioner is not cooling",
        "Ø§ÙØ­ÙØ§Ù ÙØ­ØªØ§Ø¬ ØªÙØ¸ÙÙ",
        "The bathroom needs cleaning",
        "Ø·ÙØ¨Øª Ø¹Ø´Ø§Ø¡ ÙÙØºØ±ÙØ© ÙÙØ§ ÙØµÙ",
        "I ordered dinner to my room but it never arrived",
        "Ø§ÙÙØ§Ù ÙØ§Ù ÙÙØµÙ",
        "The WiFi keeps disconnecting",
        "ÙÙØ§Ø¨Ø³Ù Ø¶Ø§Ø¹Øª ÙÙ Ø§ÙÙØºØ³ÙØ©",
        "My clothes were lost by the laundry",
        "ÙØ§ ÙÙÙØª ÙÙÙÙ ÙØ³ÙØ§Ø±ØªÙ",
        "I cannot find a parking space",
        "Ø§Ø¨ØºÙ Ø§ØºÙØ± ØªØ§Ø±ÙØ® Ø§ÙØ­Ø¬Ø²",
        "I want to change my reservation date",
        "ÙÙØ¸Ù Ø§ÙØ§Ø³ØªÙØ¨Ø§Ù ØªØ¹Ø§ÙÙ ÙØ¹Ù Ø¨Ø·Ø±ÙÙØ© Ø³ÙØ¦Ø©",
        "The receptionist was rude to me",
        "ØªÙÙÙÙ Ø§ÙØºØ±ÙØ© ÙØ§ ÙØ´ØªØºÙ",
        "The room telephone is not working",
        "Ø´ÙØ·Ù ÙØ§ ÙØµÙØª ÙÙØºØ±ÙØ©",
        "My luggage was not delivered to my room",
        "Ø¹ÙØ¯Ù ÙØ´ÙÙØ©",
        "I have a problem"
    ]

    # Print a heading so the classification test results
    # are easy to identify in the console.
    print("\\nAL SHOHADA HOTEL AI CLASSIFICATION TEST")
    print("=" * 60)

    # Show a loading message before initializing the pretrained model.
    print("Loading Hugging Face model...")

    # Load the classifier once before running the examples.
    get_classifier()

    # Confirm that the classifier initialization call has completed.
    print("Model loaded successfully!")

    # Process each test complaint with the same classification function.
    for complaint in tests:

        # Store the complete result for the current example.
        result = analyze_complaint(complaint)

        # Display the input complaint and its predicted department.
        print("\\nComplaint:", complaint)
        print("Predicted Department:", result["department"])

        # Show the confidence score of the highest-ranked prediction.
        print("Confidence:", result["confidence"])

        # Print the ranked alternatives for closer inspection.
        print("Top Predictions:")

        # Display each department prediction with its score.
        for prediction in result["top_predictions"]:

            print(
                prediction["department"],
                prediction["confidence"]
            )

    # Print a final separator to mark the end of the test output.
    print("=" * 60)
