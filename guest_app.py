import streamlit as st
from pathlib import Path
from datetime import datetime, timezone
import uuid
import base64
import textwrap
import html
import threading
from supabase import create_client
from ai_service import analyze_complaint, classify_department, NEEDS_REVIEW

# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

# I use Streamlit to build the guest complaint application.
# Here I set the application name and make the page wide.
st.set_page_config(
    page_title="Al Shohada Hotel",
    layout="wide"
)

# Get the folder where this Python file is saved.
BASE_DIR = Path(__file__).resolve().parent

# This is the name of the Supabase storage folder for complaint images.
BUCKET_NAME = "complaint-images"


# =====================================================
# 2. SUPABASE CONNECTION
# =====================================================

# I use this function to connect my application to Supabase.
# The connection is cached so it does not need to be created every time.
@st.cache_resource
def get_supabase():
    try:
        # Get the Supabase URL and key from Streamlit Secrets.
        # I keep these values private instead of writing them in the code.
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")

        # Check that both connection details are available.
        if not url or not key:
            raise RuntimeError("Supabase settings are missing.")

        # Create the connection to Supabase.
        return create_client(url, key)

    except Exception:
        # Show an error if the application cannot connect to Supabase.
        st.error(
            "تعذر الاتصال بقاعدة البيانات. "
            "يرجى مراجعة إعدادات Secrets."
        )
        st.stop()


# Connect to Supabase so I can save complaints and upload images.
supabase = get_supabase()
# =====================================================
# BACKGROUND ZERO-SHOT CLASSIFICATION
# =====================================================

def classify_complaint_background(complaint_id, complaint_text):
    try:
        # Analyze the complaint using the zero-shot AI model.
        result = analyze_complaint(complaint_text)

        # Get the department predicted by the model.
        department = result.get("department", NEEDS_REVIEW)

        # Get the classification status.
        ai_status = result.get("status", NEEDS_REVIEW)

        # Save the classification result in Supabase.
        supabase.table("complaints").update({
            "department": department,
            "ai_status": ai_status,
            "analysis_error": result.get("error"),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }).eq("complaint_ref", complaint_id).execute()

        print(
            f"Zero-Shot Classification: "
            f"{complaint_id} -> {department}"
        )

    except Exception as error:
        print("Background Classification Error:", repr(error))

        try:
            # Save the review status if classification fails.
            supabase.table("complaints").update({
                "department": NEEDS_REVIEW,
                "ai_status": NEEDS_REVIEW,
                "analysis_error": str(error),
                "updated_at": datetime.now(timezone.utc).isoformat()
            }).eq("complaint_ref", complaint_id).execute()

        except Exception as database_error:
            print(
                "Failed to update classification:",
                repr(database_error)
            )

# =====================================================
# 3. SESSION STATE
# =====================================================

# I use Session State to remember information while the guest
# moves between the different pages of the application.

st.session_state.setdefault("page", "welcome")
st.session_state.setdefault("language", "English")
st.session_state.setdefault("guest", {})
st.session_state.setdefault("language_choice", "English")
st.session_state.setdefault("guest_form_submitted", False)
st.session_state.setdefault("last_complaint_id", "")
st.session_state.setdefault("submission_in_progress", False)


# =====================================================
# 4. LANGUAGE DIRECTION
# =====================================================

# Check which language the guest selected.
# Arabic uses right-to-left direction, while English uses left-to-right.
ar = st.session_state.language == "Arabic"

direction = "rtl" if ar else "ltr"
alignment = "right" if ar else "left"

# I use CSS to change the text direction and alignment
# depending on the selected language.
st.markdown(
    f"""
    <style>
    .stApp {{
        direction: {direction} !important;
    }}

    .stMarkdown,
    .stMarkdown p,
    .stMarkdown h1,
    .stMarkdown h2,
    .stMarkdown h3,
    label,
    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox,
    .stSelectbox div {{
        direction: {direction} !important;
        text-align: {alignment} !important;
    }}
    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 5. LOGO
# =====================================================

# Find the hotel logo inside the project folder.
logo_path = BASE_DIR / "logo.png"

if logo_path.exists():

    # Read the logo and convert it to Base64
    # so I can display it directly inside the HTML page.
    encoded_logo = base64.b64encode(
        logo_path.read_bytes()
    ).decode("utf-8")

    # Add the logo to the page using an HTML image tag.
    logo = (
        f'<img class="logo" '
        f'src="data:image/png;base64,{encoded_logo}">'
    )

else:
    # Show a simple placeholder if the logo file is not found.
    logo = '<div class="logo-placeholder">SH</div>'


# =====================================================
# 6. PAGE DESIGN
# =====================================================

# I use CSS to design the application and make it match
# the hotel's colors, fonts, buttons, and overall appearance.

st.markdown(
    """
    <style>

    #MainMenu,
    footer,
    header {
        display: none !important;
    }

    div[data-testid="stToolbar"],
    div[data-testid="stStatusWidget"] {
        display: none !important;
    }

    /* Set the main background color of the application. */
    .stApp {
        background: #F3EBDD !important;
    }

    /* Set the page width and spacing. */
    .block-container {
        background: transparent !important;
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* Center the welcome page content. */
    .welcome {
        min-height: 78vh;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        animation: appear 1.5s ease;
    }

    /* Set the size of the hotel logo. */
    .logo {
        width: 390px;
        height: 300px;
        object-fit: contain;
        margin-bottom: 15px;
        background: transparent;
    }

    /* Style the logo placeholder if the image is missing. */
    .logo-placeholder {
        width: 180px;
        height: 180px;
        border: 2px solid #d6b36a;
        border-radius: 50%;
        color: #d6b36a;
        font-size: 55px;
        display: flex;
        justify-content: center;
        align-items: center;
        margin-bottom: 25px;
    }

    /* Style the hotel name using the gold brand color. */
    .hotel-name {
        color: #dfbd78;
        font-family: Georgia, serif;
        font-size: clamp(34px, 5vw, 60px);
        font-weight: bold;
        letter-spacing: 4px;
        margin: 5px 0 0;
    }

    /* Add a decorative gold line below the hotel name. */
    .divider {
        width: 85%;
        max-width: 420px;
        height: 5px;
        margin: 12px auto 25px;
        background: linear-gradient(
            to right,
            transparent 0%,
            #D8C69F 15%,
            #C49A3A 50%,
            #D8C69F 85%,
            transparent 100%
        );
        filter: blur(1.5px);
        border-radius: 50%;
        flex: 0 0 auto;
    }

    /* Style the English and Arabic welcome titles. */
    .english-title,
    .arabic-title {
        color: #172D46 !important;
        font-family: Georgia, serif !important;
        font-size: 40px !important;
        font-weight: 500 !important;
        text-align: center !important;
        margin-bottom: 15px;
    }

    /* Style the English welcome message. */
    .english-description {
        font-family: sans-serif;
        font-size: 18px;
        color: #65758A;
        line-height: 2;
        text-align: center;
    }

    /* Style the Arabic welcome message. */
    .arabic-description {
        font-family: sans-serif;
        font-size: 17px;
        color: #172D46 !important;
        line-height: 2;
        text-align: center;
        direction: rtl;
    }

    /* Style the English service hours. */
    .hours-description {
        font-family: sans-serif;
        font-size: 15px;
        color: #9A8D79;
        line-height: 1.9;
        text-align: center;
        margin-top: 18px;
        direction: ltr;
        max-width: 850px;
    }

    /* Style the Arabic service hours. */
    .hours-arabic {
        font-family: sans-serif;
        font-size: 15px;
        color: #9A8D79;
        line-height: 1.9;
        text-align: center;
        margin-top: 5px;
        direction: rtl;
        max-width: 850px;
    }

    /* Center the buttons on the page. */
    .stButton {
        display: flex;
        justify-content: center;
        margin-top: 15px;
    }

    /* Use gold for the buttons and navy for the text. */
    .stButton button {
        background: #d6b36a !important;
        color: #17233d !important;
        border: none !important;
        border-radius: 5px;
        font-weight: bold;
        padding: 12px 30px;
    }

    /* Change the button color when the user moves over it. */
    .stButton button:hover {
        background: #f0d69d !important;
        color: #17233d !important;
    }

    /* Style the titles of the application pages. */
    .page-title {
        color: #172D46 !important;
        text-align: center;
        font-size: 34px;
        font-weight: bold;
        margin: 15px 0;
    }

    /* Style the subtitles below the page titles. */
    .page-subtitle {
        color: #8A806F !important;
        text-align: center;
        font-size: 17px;
        margin-bottom: 10px !important;
    }

    /* Set the color and weight of form labels. */
    .stTextInput label,
    .stTextArea label,
    .stFileUploader label {
        color: #172D46 !important;
        font-weight: 600 !important;
    }

    /* Style the text input fields. */
    .stTextInput input,
    .stTextArea textarea {
        background: #FFFFFF !important;
        color: #172D46 !important;
        -webkit-text-fill-color: #172D46 !important;
        border: 1px solid #D6C5A5 !important;
        border-radius: 8px !important;
        caret-color: #172D46 !important;
    }

    /* Set the color of the placeholder text. */
    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #8A806F !important;
        -webkit-text-fill-color: #8A806F !important;
        opacity: 1 !important;
    }

    /* Add a simple animation when the welcome page appears. */
    @keyframes appear {
        from {
            opacity: 0;
            transform: translateY(20px);
        }

        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    /* Adjust the design for smaller mobile screens. */
    @media (max-width: 768px) {
        .logo {
            width: 300px;
            height: 230px;
        }

        .english-title,
        .arabic-title {
            font-size: 30px !important;
        }

        .divider {
            width: 85%;
            max-width: 340px;
            margin: 10px auto 22px;
        }

        .hours-description,
        .hours-arabic {
            font-size: 14px;
            padding-left: 12px;
            padding-right: 12px;
        }
    }

    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 6-B. FORCE NAVY TEXT IN LIGHT AND DARK PHONE MODES
# =====================================================

# I added these CSS rules because I want the form text
# to stay navy even when the guest uses dark mode on their phone.

st.markdown(
    """
    <style>
    /* Keep all form controls readable regardless of the device theme. */
    .stApp div[data-baseweb="input"],
    .stApp div[data-baseweb="textarea"],
    .stApp div[data-baseweb="select"] > div,
    .stApp div[data-testid="stTextInput"] input,
    .stApp div[data-testid="stTextArea"] textarea,
    .stApp input,
    .stApp textarea,
    .stApp select {
        background-color: #FFFFFF !important;
        color: #172D46 !important;
        -webkit-text-fill-color: #172D46 !important;
        caret-color: #172D46 !important;
        border-color: #D6C5A5 !important;
        opacity: 1 !important;
    }

    /* Keep placeholder text visible in both light and dark modes. */
    .stApp input::placeholder,
    .stApp textarea::placeholder {
        color: #8A806F !important;
        -webkit-text-fill-color: #8A806F !important;
        opacity: 1 !important;
    }

    /* Fix the text color when the browser fills in saved information. */
    .stApp input:-webkit-autofill,
    .stApp input:-webkit-autofill:hover,
    .stApp input:-webkit-autofill:focus {
        -webkit-text-fill-color: #172D46 !important;
        box-shadow: 0 0 0 1000px #FFFFFF inset !important;
        caret-color: #172D46 !important;
    }

    /* Set the background and text colors of dropdown menus. */
    div[data-baseweb="popover"],
    div[data-baseweb="menu"],
    div[data-baseweb="popover"] ul,
    div[data-baseweb="popover"] li,
    div[role="listbox"],
    div[role="option"] {
        background-color: #FFFFFF !important;
        color: #172D46 !important;
    }

    /* Make all dropdown options navy. */
    div[role="option"] *,
    div[role="listbox"] * {
        color: #172D46 !important;
        -webkit-text-fill-color: #172D46 !important;
    }

    /* Keep the guest information text navy in both phone themes. */
    .guest-info-content,
    .guest-info-content *,
    .guest-info-content p,
    .guest-info-content strong,
    .guest-info-content h3 {
        color: #172D46 !important;
        -webkit-text-fill-color: #172D46 !important;
        opacity: 1 !important;
    }

    /* Set the text direction and spacing of guest information. */
    .guest-info-content {
        direction: inherit;
        text-align: inherit;
        line-height: 2;
        font-size: 16px;
    }

    /* Keep the form labels navy. */
    .stTextInput label,
    .stTextArea label,
    .stFileUploader label,
    .stTextInput [data-testid="stWidgetLabel"],
    .stTextArea [data-testid="stWidgetLabel"],
    .stFileUploader [data-testid="stWidgetLabel"] {
        color: #172D46 !important;
    }

    /* Keep uploaded file names and instructions easy to read. */
    .stFileUploader,
    .stFileUploader *,
    [data-testid="stFileUploaderDropzone"],
    [data-testid="stFileUploaderDropzone"] * {
        color: #172D46 !important;
    }

    /* Set the file upload box background and border. */
    [data-testid="stFileUploaderDropzone"] {
        background-color: #FFFFFF !important;
        border-color: #D6C5A5 !important;
    }

    /* Keep button text in the hotel's navy color. */
    .stButton button,
    .stButton button * {
        color: #17233D !important;
        -webkit-text-fill-color: #17233D !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 7. IMAGE UPLOAD TO SUPABASE STORAGE
# =====================================================

# This function uploads the guest's image to Supabase Storage.
def upload_complaint_image(uploaded_file, complaint_id):

    # If no image was attached, return None.
    if uploaded_file is None:
        return None

    # These are the image formats allowed in my application.
    allowed_types = {
        "image/png": ".png",
        "image/jpeg": ".jpg"
    }

    # Get the type of the uploaded image.
    content_type = uploaded_file.type

    # Make sure the image format is supported.
    if content_type not in allowed_types:
        raise ValueError("Unsupported image format.")

    # Read the image as bytes so it can be uploaded.
    file_bytes = uploaded_file.getvalue()

    # I set a maximum image size of 5 MB.
    if len(file_bytes) > 5 * 1024 * 1024:
        raise ValueError(
            "Image size must not exceed 5 MB."
        )

    # Get the correct file extension.
    extension = allowed_types[content_type]

    # Create a unique name for each image using UUID.
    image_name = f"{uuid.uuid4().hex}{extension}"

    # Save each image inside a folder with its complaint ID.
    image_path = (
        f"complaints/{complaint_id}/{image_name}"
    )

    # Upload the image to my Supabase Storage bucket.
    supabase.storage.from_(
        BUCKET_NAME
    ).upload(
        image_path,
        file_bytes,
        file_options={
            "content-type": content_type,
            "upsert": "false"
        }
    )

    # Return the image path so I can save it with the complaint.
    return image_path


# =====================================================
# 8. SAVE COMPLAINT TO SUPABASE
# =====================================================

# This function handles the complaint before saving it to the database.
# Save the complaint first without waiting for AI classification.
def save_complaint(
    guest,
    complaint_text,
    language,
    responsible_person,
    uploaded_file,
    complaint_id
):

    image_path = None

    complaint_date = datetime.now(
        timezone.utc
    ).isoformat()

    try:

        # Upload the guest image if one was attached.
        if uploaded_file is not None:
            image_path = upload_complaint_image(
                uploaded_file,
                complaint_id
            )

        # Save the complaint immediately with a pending AI status.
        record = {
            "complaint_ref": complaint_id,
            "guest_name": guest.get("name", ""),
            "mobile": guest.get("phone", ""),
            "room": guest.get("room", ""),
            "room_number": guest.get("room", ""),
            "language": language,
            "complaint": complaint_text,

            # AI classification will be completed by the background worker.
            "department": NEEDS_REVIEW,
            "ai_status": "Pending AI Analysis",
            "analysis_error": None,

            "responsible_person": responsible_person,
            "image_path": image_path,

            "status": "New",
            "assigned_to": None,
            "manager_notes": None,

            "created_at": complaint_date,
            "updated_at": complaint_date
        }

        # Insert the complaint before running the AI model.
        response = supabase.table(
            "complaints"
        ).insert(record).execute()
        # Start AI classification in a background thread.
        worker = threading.Thread(
           target=classify_complaint_background,
           args=(complaint_id, complaint_text),
           daemon=True
)

        worker.start()

        # Return immediately without waiting for AI classification.
        return True

        # Return success as soon as the complaint is saved.
        return True

    except Exception:

        # Remove the uploaded image if database saving fails.
        if image_path:
            try:
                supabase.storage.from_(
                    BUCKET_NAME
                ).remove([image_path])

            except Exception:
                pass

        raise

        # Set the AI classification status.
        ai_status = (
            "Completed"
            if department != NEEDS_REVIEW
            else "Needs Review"
        )
        # Check if the AI identified a department or needs manual review.
        ai_status = "Completed" if department != NEEDS_REVIEW else "Needs Review"

        # Prepare all complaint information before saving it.
        record = {
            "complaint_ref": complaint_id,
            "guest_name": guest.get("name", ""),
            "mobile": guest.get("phone", ""),
            "room": guest.get("room", ""),
            "room_number": guest.get("room", ""),
            "language": language,
            "complaint": complaint_text,

            # Save the department selected by the AI and its result.
            "department": department,
            "ai_status": ai_status,

            # Save the employee name and attached image path.
            "responsible_person": responsible_person,
            "image_path": image_path,

            # Every new complaint starts with the New status.
            "status": "New",
            "assigned_to": None,
            "manager_notes": None,

            # Save the complaint creation and update dates.
            "created_at": complaint_date,
            "updated_at": complaint_date
        }

        # Insert the complaint information into the complaints table.
        response = supabase.table("complaints").insert(record).execute()

        st.write("Supabase insert response:", response)

        # Return True when the complaint is saved successfully.
        return True

    except Exception:

        # If saving the complaint fails after uploading an image,
        # try to delete that image from Supabase Storage.
        if image_path:
            try:
                supabase.storage.from_(
                    BUCKET_NAME
                ).remove([image_path])

            except Exception:
                pass

        # Send the error back so I can display it on the page.
        raise


# =====================================================
# 9. WELCOME PAGE
# =====================================================

# This is the first page guests see when they open the application.
if st.session_state.page == "welcome":

    # Use HTML to display the hotel logo and welcome messages.
    # textwrap helps organize the HTML code without extra indentation.
    st.html(
        textwrap.dedent(f"""
        <div class="welcome">
            {logo}

            <div class="hotel-name">AL SHOHADA HOTEL</div>

            <div class="divider"></div>

            <div class="english-title">
                Because Your Comfort Matters
            </div>

            <div class="arabic-title">
                لأن راحتكم تستحق اهتمامنا
            </div>

            <div class="english-description">
                We welcome your feedback and are always happy to help.
            </div>

            <div class="arabic-description">
                نسعد بملاحظاتكم ونسعى دائمًا لتقديم الأفضل لكم.
            </div>

            <div class="hours-description">
                We welcome your suggestions and complaints 24 hours a day.
                Our team will respond to all submissions between
                <br>
                8:00 AM and 8:00 PM.
            </div>

            <div class="hours-arabic">
                يسعدنا تلقي مقترحاتكم أو شكواكم إن وُجدت،
                على مدار اليوم وسيتم الرد من الساعة 8:00 ص حتى 8:00 م.
            </div>
        </div>
        """)
    )

    # Use three columns to keep the main button in the center.
    _, center, _ = st.columns([1, 2, 1])

    with center:

        # Move to the language page when the guest clicks this button.
        if st.button(
            "Share Your Feedback | شاركونا ملاحظاتكم",
            use_container_width=True
        ):
            st.session_state.page = "language"
            st.rerun()


# =====================================================
# 10. LANGUAGE PAGE
# =====================================================

# This page allows guests to choose between Arabic and English.
elif st.session_state.page == "language":

    # Check if Arabic is currently selected.
    ar_choice = (
        st.session_state.language_choice == "Arabic"
    )

    # Display the hotel logo.
    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    # Show the page title in the selected language.
    st.markdown(
        f'<div class="page-title">'
        f'{"اختر لغتك" if ar_choice else "Choose Your Language"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Show the instructions in the selected language.
    st.markdown(
        f'<div class="page-subtitle">'
        f'{"يرجى اختيار اللغة المفضلة لديك" if ar_choice else "Please choose your preferred language"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Create two columns for the language buttons.
    col1, col2 = st.columns(2)

    with col1:

        # Select English when this button is clicked.
        if st.button("English", use_container_width=True):
            st.session_state.language_choice = "English"
            st.rerun()

    with col2:

        # Select Arabic when this button is clicked.
        if st.button("العربية", use_container_width=True):
            st.session_state.language_choice = "Arabic"
            st.rerun()

    # Get the language selected by the guest.
    language = st.session_state.language_choice
    ar = language == "Arabic"

    # Show the selected language below the buttons.
    selected_language = "العربية" if ar else "English"

    st.markdown(
        f"""
        <div style="
            text-align:center;
            color:#172D46;
            font-weight:bold;
            margin:8px;
        ">
            ✓ {selected_language}
        </div>
        """,
        unsafe_allow_html=True
    )

    # Create buttons for continuing or going back.
    col_continue, col_back = st.columns(2)

    with col_continue:

        # Save the selected language and open the guest information page.
        if st.button(
            "متابعة" if ar else "Continue",
            use_container_width=True,
            key="continue_language"
        ):
            st.session_state.language = language
            st.session_state.page = "guest"
            st.rerun()

    with col_back:

        # Return to the welcome page.
        if st.button(
            "رجوع" if ar else "Back",
            use_container_width=True,
            key="back_language"
        ):
            st.session_state.page = "welcome"
            st.rerun()


# =====================================================
# 11. GUEST INFORMATION PAGE
# =====================================================

# This page collects the guest's basic information.
elif st.session_state.page == "guest":

    # Check which language the guest selected.
    ar = st.session_state.language == "Arabic"

    # Display the hotel logo.
    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    # Display the guest information page title.
    st.markdown(
        f'<div class="page-title">'
        f'{"معلومات الضيف" if ar else "Guest Information"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Ask the guest to enter their information.
    st.markdown(
        f'<div class="page-subtitle">'
        f'{"يرجى إدخال بياناتك للمتابعة" if ar else "Please enter your information to continue"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Convert Arabic and Persian numbers into English numbers.
    # This helps the application validate phone and room numbers.
    digit_translation = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789"
    )

    # Put all guest information fields inside one container.
    with st.container(border=True):

        # Get the guest's full name.
        name = st.text_input(
            "الاسم الكامل" if ar else "Full Name",
            key="guest_name"
        )

        # Get the guest's mobile number.
        phone = st.text_input(
            "رقم الجوال" if ar else "Mobile Number",
            key="guest_phone"
        )

        # Remove spaces and convert the digits into English numbers.
        clean_phone = phone.strip().translate(
            digit_translation
        )

        # Get the guest's room number.
        room = st.text_input(
            "رقم الغرفة" if ar else "Room Number",
            key="guest_room"
        )

        # Clean the room number before checking it.
        clean_room = room.strip().translate(
            digit_translation
        )

        # Show error messages if the guest has already tried to continue.
        if st.session_state.guest_form_submitted:

            # Check that the guest entered their name.
            if not name.strip():
                st.error(
                    "يرجى استكمال هذا الحقل للمتابعة."
                    if ar else
                    "Please complete this field to continue."
                )

            # Check that the mobile number is not empty.
            if not clean_phone:
                st.error(
                    "يرجى استكمال رقم الجوال."
                    if ar else
                    "Please enter your mobile number."
                )

            # Check that the mobile number contains exactly 10 digits.
            elif (
                not clean_phone.isdigit()
                or len(clean_phone) != 10
            ):
                st.error(
                    "يرجى التأكد من إدخال رقم جوال صحيح."
                    if ar else
                    "Please enter a valid mobile number."
                )

            # Check that the guest entered a room number.
            if not clean_room:
                st.error(
                    "يرجى استكمال رقم الغرفة."
                    if ar else
                    "Please enter your room number."
                )

            # Accept room numbers containing either 3 or 4 digits.
            elif (
                not clean_room.isdigit()
                or len(clean_room) not in (3, 4)
            ):
                st.error(
                    "يرجى إدخال رقم غرفة صحيح."
                    if ar else
                    "Please enter a valid room number."
                )

    # Check the guest information when the Continue button is clicked.
    if st.button(
        "متابعة" if ar else "Continue",
        use_container_width=True,
        key="continue_guest"
    ):

        # Turn on the validation messages.
        st.session_state.guest_form_submitted = True

        # Check that the name is not empty.
        valid_name = bool(name.strip())

        # Check that the mobile number has 10 digits.
        valid_phone = (
            clean_phone.isdigit()
            and len(clean_phone) == 10
        )

        # Check that the room number has 3 or 4 digits.
        valid_room = (
            clean_room.isdigit()
            and len(clean_room) in (3, 4)
        )

        # Continue only if all guest information is correct.
        if valid_name and valid_phone and valid_room:

            # Save the guest information so I can use it on the next page.
            st.session_state.guest = {
                "name": name.strip(),
                "phone": clean_phone,
                "room": clean_room
            }

            # Reset the form validation and move to the complaint page.
            st.session_state.guest_form_submitted = False
            st.session_state.page = "complaint"

        # Refresh the page to show the latest changes.
        st.rerun()

    # Allow the guest to return to the language selection page.
    if st.button(
        "رجوع" if ar else "Back",
        use_container_width=True,
        key="back_guest"
    ):
        st.session_state.guest_form_submitted = False
        st.session_state.page = "language"
        st.rerun()


# =====================================================
# 12. COMPLAINT PAGE
# =====================================================

# This page allows the guest to write and submit a complaint.
elif st.session_state.page == "complaint":

    # Get the selected language and guest information.
    ar = st.session_state.language == "Arabic"
    guest = st.session_state.guest

    # Display the hotel logo.
    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    # Display the complaint page title.
    st.markdown(
        f'<div class="page-title">'
        f'{"تقديم شكوى" if ar else "Submit a Complaint"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Display a message explaining that guest feedback is important.
    st.markdown(
        f'<div class="page-subtitle">'
        f'{"نحن نهتم برأيك ونسعى دائمًا لتحسين تجربتك" if ar else "We value your feedback and always strive to improve your experience"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Display the guest information entered on the previous page.
    with st.container(border=True):

        # Use html.escape to display guest information safely.
        # This prevents special HTML characters from being treated as code.
        guest_name_display = html.escape(str(guest.get("name", "")))
        guest_phone_display = html.escape(str(guest.get("phone", "")))
        guest_room_display = html.escape(str(guest.get("room", "")))

        # Show the guest's name, phone number, and room number.
        st.markdown(
            f"""
            <div class="guest-info-content">
                <h3 style="margin-top:0; margin-bottom:12px;">
                    {"معلومات الضيف" if ar else "Guest Information"}
                </h3>
                <p><strong>{"الاسم" if ar else "Name"}:</strong>
                   {guest_name_display}</p>
                <p><strong>{"رقم الجوال" if ar else "Phone"}:</strong>
                   {guest_phone_display}</p>
                <p><strong>{"رقم الغرفة" if ar else "Room"}:</strong>
                   {guest_room_display}</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    # Put the complaint form fields inside a bordered container.
    with st.container(border=True):

        # Let the guest describe the problem in detail.
        description = st.text_area(
            "اشرح لنا المشكلة بالتفصيل"
            if ar else
            "Describe your problem",

            placeholder=(
                "اكتب تفاصيل المشكلة هنا..."
                if ar else
                "Please describe your problem..."
            ),

            height=180,
            key="complaint_description"
        )

        # Allow the guest to enter the responsible employee's name.
        # This field is optional.
        responsible_person = st.text_input(
            "اسم الموظف المسؤول (اختياري)"
            if ar else
            "Responsible Employee Name (Optional)",

            placeholder=(
                "اكتب اسم الموظف إن كنت تعرفه..."
                if ar else
                "Enter the employee name if known..."
            ),

            key="responsible_person"
        )

        # Allow the guest to attach an image if needed.
        # The accepted formats are PNG, JPG, and JPEG.
        uploaded_file = st.file_uploader(
            "إرفاق صورة (اختياري)"
            if ar else
            "Attach an Image (Optional)",

            type=["png", "jpg", "jpeg"],
            key="complaint_image"
        )

        # Show the image size limit when an image is selected.
        if uploaded_file is not None:
            st.caption(
                "الحد الأقصى لحجم الصورة 5 ميجابايت."
                if ar else
                "Maximum image size is 5 MB."
            )

    # Create the button used to submit the complaint.
    # It becomes disabled while a complaint is being processed.
    if st.button(
        "إرسال الشكوى" if ar else "Submit Complaint",
        use_container_width=True,
        key="submit_complaint",
        disabled=st.session_state.submission_in_progress
    ):

        # Make sure the guest has written a complaint.
        if not description.strip():

            st.error(
                "يرجى كتابة تفاصيل الشكوى"
                if ar else
                "Please describe your complaint"
            )

        else:

            # Generate a short unique reference for the complaint.
            complaint_id = str(uuid.uuid4())[:8].upper()

            # Remove extra spaces from the complaint and employee name.
            full_complaint = description.strip()
            responsible_person = responsible_person.strip()

            # Get the language used by the guest.
            language = "Arabic" if ar else "English"

            # Prevent the guest from submitting the same form again
            # while the current complaint is being processed.
            st.session_state.submission_in_progress = True

            try:

                # Show a loading message while saving the complaint.
                with st.spinner(
                    "جارٍ إرسال الشكوى..."
                    if ar else
                    "Submitting your complaint..."
                ):

                    # Save the complaint information in Supabase.
                    # The function also handles AI classification
                    # and image uploading when an image is attached.
                    save_complaint(
                        guest=guest,
                        complaint_text=full_complaint,
                        language=language,
                        responsible_person=responsible_person,
                        uploaded_file=uploaded_file,
                        complaint_id=complaint_id
                    )

                # Save the complaint number to show it on the next page.
                st.session_state.last_complaint_id = complaint_id

                # Move to the confirmation page.
                st.session_state.page = "success"
                st.session_state.submission_in_progress = False

                # Refresh the application to display the confirmation.
                st.rerun()

            except Exception as error:

                # Allow the guest to try again if something goes wrong.
                st.session_state.submission_in_progress = False

                # Show a message if the complaint could not be submitted.
                st.error(
                    "تعذر إرسال الشكوى."
                    if ar else
                    "Unable to submit your complaint."
                )

                # Display the error details to help me find the problem.
                st.error("تفاصيل الخطأ:")
                st.code(str(error))

                # Ask the guest to share a screenshot if they need help.
                st.caption(
                    "أرسل صورة رسالة الخطأ للمساعدة في حل المشكلة."
                    if ar else
                    "Please share a screenshot of the error."
                )


# =====================================================
# 13. SUCCESS PAGE
# =====================================================

# This is the final page shown after a successful complaint submission.
elif st.session_state.page == "success":

    # Check the selected language.
    ar = st.session_state.language == "Arabic"

    # Display the hotel logo.
    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    # Show a checkmark to indicate successful submission.
    st.markdown(
        '<div class="page-title">✓</div>',
        unsafe_allow_html=True
    )

    # Display the success message in the selected language.
    st.markdown(
        f'<div class="page-title">'
        f'{"تم استلام شكواك بنجاح!" if ar else "Your Complaint Has Been Received!"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Thank the guest for sharing their feedback.
    st.markdown(
        f'<div class="page-subtitle">'
        f'{"شكرًا لمشاركتنا ملاحظاتك، فريقنا يقدر رأيك." if ar else "Thank you for your feedback. We truly value your opinion."}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Show the unique complaint reference number.
    st.info(
        f"رقم الشكوى: {st.session_state.last_complaint_id}"
        if ar else
        f"Complaint ID: {st.session_state.last_complaint_id}"
    )

    # Confirm that the complaint was submitted successfully.
    st.success(
        "تم إرسال شكواك بنجاح، وسيقوم فريق الفندق بمراجعتها والاهتمام بها."
        if ar else
        "Your complaint has been submitted successfully. Our hotel team will review it."
    )

    # Add a button to return to the welcome page.
    if st.button(
        "العودة للرئيسية" if ar else "Back to Home",
        use_container_width=True
    ):

        # Reset the application information before starting a new session.
        st.session_state.page = "welcome"
        st.session_state.guest = {}
        st.session_state.guest_form_submitted = False
        st.session_state.last_complaint_id = ""
        st.session_state.language_choice = "English"
        st.session_state.language = "English"
        st.session_state.submission_in_progress = False

        # Clear the previous guest form information.
        for key in [
            "guest_name",
            "guest_phone",
            "guest_room",
            "complaint_description",
            "responsible_person",
            "complaint_image"
        ]:
            st.session_state.pop(key, None)

        # Refresh the application and return to the welcome page.
        st.rerun()
