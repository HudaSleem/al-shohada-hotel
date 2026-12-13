import streamlit as st
from pathlib import Path
from datetime import datetime, timezone
import uuid
import base64
from supabase import create_client
from ai_service import classify_department, NEEDS_REVIEW


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="Al Shohada Hotel",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
BUCKET_NAME = "complaint-images"


# =====================================================
# 2. SUPABASE CONNECTION
# =====================================================

@st.cache_resource
def get_supabase():
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")

        if not url or not key:
            raise RuntimeError("Supabase settings are missing.")

        return create_client(url, key)

    except Exception:
        st.error(
            "تعذر الاتصال بقاعدة البيانات. "
            "يرجى مراجعة إعدادات Secrets."
        )
        st.stop()


supabase = get_supabase()


# =====================================================
# 3. SESSION STATE
# =====================================================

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

ar = st.session_state.language == "Arabic"

direction = "rtl" if ar else "ltr"
alignment = "right" if ar else "left"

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

logo_path = BASE_DIR / "logo.png"

if logo_path.exists():
    encoded_logo = base64.b64encode(
        logo_path.read_bytes()
    ).decode("utf-8")

    logo = (
        f'<img class="logo" '
        f'src="data:image/png;base64,{encoded_logo}">'
    )
else:
    logo = '<div class="logo-placeholder">SH</div>'


# =====================================================
# 6. PAGE DESIGN
# =====================================================

st.markdown(
    """
    <style>

    #MainMenu,
    footer,
    header {
        display: none;
    }

    .stApp {
        background: #F3EBDD !important;
    }

    .block-container {
        background: transparent !important;
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    .welcome {
        min-height: 78vh;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
        animation: appear 1.5s ease;
    }

    .logo {
        width: 390px;
        height: 300px;
        object-fit: contain;
        margin-bottom: 15px;
        background: transparent;
    }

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

    .hotel-name {
        color: #dfbd78;
        font-family: Georgia, serif;
        font-size: clamp(34px, 5vw, 60px);
        font-weight: bold;
        letter-spacing: 4px;
        margin: 5px 0 0;
    }
/* Luxury Geometric Gold Divider */

.divider {
    width: 320px;
    max-width: 80%;
    height: 42px;
    margin: 0 auto;

    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
}

.divider::before,
.divider::after {
    content: "";
    position: absolute;
    top: 50%;
    width: 35%;
    height: 2px;
    background: linear-gradient(
        to right,
        transparent,
        #C49A3A
    );
}

.divider::before {
    left: 0;
}

.divider::after {
    right: 0;
    background: linear-gradient(
        to left,
        transparent,
        #C49A3A
    );
}

.ornament {
    position: relative;
    width: 48px;
    height: 48px;
    display: flex;
    align-items: center;
    justify-content: center;
}

.ornament::before,
.ornament::after,
.ornament span {
    content: "";
    position: absolute;
    width: 27px;
    height: 27px;
    border: 2px solid #C49A3A;
    transform: rotate(45deg);
}

.ornament::after {
    width: 19px;
    height: 19px;
}

.ornament span {
    width: 12px;
    height: 12px;
    border-width: 1.5px;
}

.ornament i {
    width: 5px;
    height: 5px;
    background: #C49A3A;
    transform: rotate(45deg);
    position: absolute;
}
}@media (max-width: 768px) {
    .divider {
        width: 260px;
        font-size: 38px;
        margin: 20px auto 30px;
    }
}

    .english-title,
    .arabic-title {
        color: #172D46 !important;
        font-family: Georgia, serif !important;
        font-size: 40px !important;
        font-weight: 500 !important;
        text-align: center !important;
        margin-bottom: 15px;
    }

    .english-description {
        font-family: sans-serif;
        font-size: 18px;
        color: #65758A;
        line-height: 2;
        text-align: center;
    }

 .arabic-description {
    font-family: sans-serif;
    font-size: 17px;
    color: #65758A !important;
    line-height: 2;
    text-align: center;
    direction: rtl;
}

    /* Guest feedback hours */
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

    .stButton {
        display: flex;
        justify-content: center;
        margin-top: 15px;
    }

    .stButton button {
        background: #d6b36a;
        color: #17233d;
        border: none;
        border-radius: 5px;
        font-weight: bold;
        padding: 12px 30px;
    }

    .stButton button:hover {
        background: #f0d69d;
        color: #17233d;
    }

    .page-title {
        color: #172D46;
        text-align: center;
        font-size: 34px;
        font-weight: bold;
        margin: 15px 0;
    }

    .page-subtitle {
        color: #8A806F;
        text-align: center;
        font-size: 17px;
        margin-bottom: 10px !important;
    }

    .stTextInput label,
    .stTextArea label,
    .stFileUploader label {
        color: #172D46 !important;
        font-weight: 600 !important;
    }

    .stTextInput input,
    .stTextArea textarea {
        background: #FFFFFF !important;
        color: #172D46 !important;
        -webkit-text-fill-color: #172D46 !important;
        border: 1px solid #D6C5A5 !important;
        border-radius: 8px !important;
    }

    .stTextInput input::placeholder,
    .stTextArea textarea::placeholder {
        color: #8A806F !important;
        opacity: 1 !important;
    }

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

    @media (max-width: 768px) {
        .logo {
            width: 300px;
            height: 230px;
        }

        .english-title,
        .arabic-title {
            font-size: 30px !important;
        }

        .hours-description,
        .hours-arabic {
            font-size: 14px;
            padding-left: 12px;
            padding-right: 12px;
        }
    }
/* Hide Streamlit GitHub and Fork toolbar */

div[data-testid="stToolbar"] {
    display: none !important;
}

div[data-testid="stStatusWidget"] {
    display: none !important;
}

#MainMenu {
    display: none !important;
}
.luxury-divider {
    width: 65px;
    height: 48px;
    display: block;
}

.divider {
    width: 320px;
    max-width: 80%;
    height: 48px;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
}

.divider::before,
.divider::after {
    content: "";
    flex: 1;
    height: 2px;
    background: #C49A3A;
}
    </style>
    """,
    unsafe_allow_html=True
)


# =====================================================
# 7. IMAGE UPLOAD TO SUPABASE STORAGE
# =====================================================

def upload_complaint_image(uploaded_file, complaint_id):

    if uploaded_file is None:
        return None

    allowed_types = {
        "image/png": ".png",
        "image/jpeg": ".jpg"
    }

    content_type = uploaded_file.type

    if content_type not in allowed_types:
        raise ValueError("Unsupported image format.")

    file_bytes = uploaded_file.getvalue()

    if len(file_bytes) > 5 * 1024 * 1024:
        raise ValueError(
            "Image size must not exceed 5 MB."
        )

    extension = allowed_types[content_type]
    image_name = f"{uuid.uuid4().hex}{extension}"

    image_path = (
        f"complaints/{complaint_id}/{image_name}"
    )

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

    return image_path


# =====================================================
# 8. SAVE COMPLAINT TO SUPABASE
# =====================================================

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

        # Upload image if provided
        if uploaded_file is not None:
            image_path = upload_complaint_image(
                uploaded_file,
                complaint_id
            )

        # Classify immediately when the guest submits the complaint.
        # The manager can review and correct the suggested department later.
        department = classify_department(complaint_text, language)
        ai_status = "Completed" if department != NEEDS_REVIEW else "Needs Review"

        record = {
            "complaint_ref": complaint_id,
            "guest_name": guest.get("name", ""),
            "mobile": guest.get("phone", ""),
            "room": guest.get("room", ""),
            "room_number": guest.get("room", ""),
            "language": language,
            "complaint": complaint_text,

            "department": department,
            "ai_status": ai_status,

            "responsible_person": responsible_person,
            "image_path": image_path,

            "status": "New",
            "assigned_to": None,
            "manager_notes": None,

            "created_at": complaint_date,
            "updated_at": complaint_date
        }

        supabase.table(
            "complaints"
        ).insert(
            record,
            returning="minimal"
        ).execute()

        return True

    except Exception:

        # Remove uploaded image if database insert fails
        if image_path:
            try:
                supabase.storage.from_(
                    BUCKET_NAME
                ).remove([image_path])

            except Exception:
                pass

        raise


# =====================================================
# 9. WELCOME PAGE
# =====================================================

if st.session_state.page == "welcome":

    st.markdown(
        f"""
        <div class="welcome">
            {logo}
            <div class="hotel-name">AL SHOHADA HOTEL</div>
<div class="divider">
    <svg viewBox="0 0 100 60"
         xmlns="http://www.w3.org/2000/svg"
         class="luxury-divider">

        <g fill="none"
           stroke="#C49A3A"
           stroke-width="2">

            <path d="M50 3 L78 30 L50 57 L22 30 Z"/>
            <path d="M50 12 L68 30 L50 48 L32 30 Z"/>
            <path d="M50 18 L62 30 L50 42 L38 30 Z"/>

            <path d="M22 30 L50 12 L78 30"/>
            <path d="M22 30 L50 48 L78 30"/>

            <path d="M42 22 L58 38 L42 38 L58 22"/>
        </g>
    </svg>
</div>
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
    Our team will respond to all submissions between <br>
    8:00 AM and 8:00 PM.
</div>
            <div class="hours-arabic">
                يسعدنا تلقي مقترحاتكم او شكواكم، إن وُجدت،
                على مدار اليوم وسيتم الرد من الساعة 8:00 ص حتى 8:00 م.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    _, center, _ = st.columns([1, 2, 1])

    with center:
        if st.button(
            "Share Your Feedback | شاركونا ملاحظاتكم",
            use_container_width=True
        ):
            st.session_state.page = "language"
            st.rerun()


# =====================================================
# 10. LANGUAGE PAGE
# =====================================================

elif st.session_state.page == "language":

    ar_choice = (
        st.session_state.language_choice == "Arabic"
    )

    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-title">'
        f'{"اختر لغتك" if ar_choice else "Choose Your Language"}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-subtitle">'
        f'{"يرجى اختيار اللغة المفضلة لديك" if ar_choice else "Please choose your preferred language"}'
        f'</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:
        if st.button("English", use_container_width=True):
            st.session_state.language_choice = "English"
            st.rerun()

    with col2:
        if st.button("العربية", use_container_width=True):
            st.session_state.language_choice = "Arabic"
            st.rerun()

    language = st.session_state.language_choice
    ar = language == "Arabic"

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

    col_continue, col_back = st.columns(2)

    with col_continue:
        if st.button(
            "متابعة" if ar else "Continue",
            use_container_width=True,
            key="continue_language"
        ):
            st.session_state.language = language
            st.session_state.page = "guest"
            st.rerun()

    with col_back:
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

elif st.session_state.page == "guest":

    ar = st.session_state.language == "Arabic"

    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-title">'
        f'{"معلومات الضيف" if ar else "Guest Information"}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-subtitle">'
        f'{"يرجى إدخال بياناتك للمتابعة" if ar else "Please enter your information to continue"}'
        f'</div>',
        unsafe_allow_html=True
    )

    digit_translation = str.maketrans(
        "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
        "01234567890123456789"
    )

    with st.container(border=True):

        name = st.text_input(
            "الاسم الكامل" if ar else "Full Name",
            key="guest_name"
        )

        phone = st.text_input(
            "رقم الجوال" if ar else "Mobile Number",
            key="guest_phone"
        )

        clean_phone = phone.strip().translate(
            digit_translation
        )

        room = st.text_input(
            "رقم الغرفة" if ar else "Room Number",
            key="guest_room"
        )

        clean_room = room.strip().translate(
            digit_translation
        )

        if st.session_state.guest_form_submitted:

            if not name.strip():
                st.error(
                    "يرجى استكمال هذا الحقل للمتابعة."
                    if ar else
                    "Please complete this field to continue."
                )

            if not clean_phone:
                st.error(
                    "يرجى استكمال رقم الجوال."
                    if ar else
                    "Please enter your mobile number."
                )

            elif (
                not clean_phone.isdigit()
                or len(clean_phone) != 10
            ):
                st.error(
                    "يرجى التأكد من إدخال رقم جوال صحيح."
                    if ar else
                    "Please enter a valid mobile number."
                )

            if not clean_room:
                st.error(
                    "يرجى استكمال رقم الغرفة."
                    if ar else
                    "Please enter your room number."
                )

            elif (
                not clean_room.isdigit()
                or len(clean_room) not in (3, 4)
            ):
                st.error(
                    "يرجى إدخال رقم غرفة صحيح."
                    if ar else
                    "Please enter a valid room number."
                )

    if st.button(
        "متابعة" if ar else "Continue",
        use_container_width=True,
        key="continue_guest"
    ):

        st.session_state.guest_form_submitted = True

        valid_name = bool(name.strip())

        valid_phone = (
            clean_phone.isdigit()
            and len(clean_phone) == 10
        )

        valid_room = (
            clean_room.isdigit()
            and len(clean_room) in (3, 4)
        )

        if valid_name and valid_phone and valid_room:

            st.session_state.guest = {
                "name": name.strip(),
                "phone": clean_phone,
                "room": clean_room
            }

            st.session_state.guest_form_submitted = False
            st.session_state.page = "complaint"

        st.rerun()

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

elif st.session_state.page == "complaint":

    ar = st.session_state.language == "Arabic"
    guest = st.session_state.guest

    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-title">'
        f'{"تقديم شكوى" if ar else "Submit a Complaint"}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-subtitle">'
        f'{"نحن نهتم برأيك ونسعى دائمًا لتحسين تجربتك" if ar else "We value your feedback and always strive to improve your experience"}'
        f'</div>',
        unsafe_allow_html=True
    )

    # Guest information
    with st.container(border=True):

        st.markdown(
            "### معلومات الضيف" if ar else "### Guest Information"
        )

        st.write(
            f"**{'الاسم' if ar else 'Name'}:** "
            f"{guest.get('name', '')}"
        )

        st.write(
            f"**{'رقم الجوال' if ar else 'Phone'}:** "
            f"{guest.get('phone', '')}"
        )

        st.write(
            f"**{'رقم الغرفة' if ar else 'Room'}:** "
            f"{guest.get('room', '')}"
        )

    # Complaint form
    with st.container(border=True):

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

        uploaded_file = st.file_uploader(
            "إرفاق صورة (اختياري)"
            if ar else
            "Attach an Image (Optional)",

            type=["png", "jpg", "jpeg"],
            key="complaint_image"
        )

        if uploaded_file is not None:
            st.caption(
                "الحد الأقصى لحجم الصورة 5 ميجابايت."
                if ar else
                "Maximum image size is 5 MB."
            )

    # Submit complaint
    if st.button(
        "إرسال الشكوى" if ar else "Submit Complaint",
        use_container_width=True,
        key="submit_complaint",
        disabled=st.session_state.submission_in_progress
    ):

        if not description.strip():

            st.error(
                "يرجى كتابة تفاصيل الشكوى"
                if ar else
                "Please describe your complaint"
            )

        else:

            complaint_id = str(uuid.uuid4())[:8].upper()
            full_complaint = description.strip()
            responsible_person = responsible_person.strip()
            language = "Arabic" if ar else "English"

            st.session_state.submission_in_progress = True

            try:

                with st.spinner(
                    "جارٍ إرسال الشكوى..."
                    if ar else
                    "Submitting your complaint..."
                ):

                    save_complaint(
                        guest=guest,
                        complaint_text=full_complaint,
                        language=language,
                        responsible_person=responsible_person,
                        uploaded_file=uploaded_file,
                        complaint_id=complaint_id
                    )

                st.session_state.last_complaint_id = complaint_id
                st.session_state.page = "success"
                st.session_state.submission_in_progress = False

                st.rerun()

            except Exception as error:

                st.session_state.submission_in_progress = False

                st.error(
                    "تعذر إرسال الشكوى."
                    if ar else
                    "Unable to submit your complaint."
                )

                st.error("تفاصيل الخطأ:")
                st.code(str(error))

                st.caption(
                    "أرسل صورة رسالة الخطأ للمساعدة في حل المشكلة."
                    if ar else
                    "Please share a screenshot of the error."
                )


# =====================================================
# 13. SUCCESS PAGE
# =====================================================

elif st.session_state.page == "success":

    ar = st.session_state.language == "Arabic"

    st.markdown(
        f'<div style="text-align:center">{logo}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-title">✓</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-title">'
        f'{"تم استلام شكواك بنجاح!" if ar else "Your Complaint Has Been Received!"}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="page-subtitle">'
        f'{"شكرًا لمشاركتنا ملاحظاتك، فريقنا يقدر رأيك." if ar else "Thank you for your feedback. We truly value your opinion."}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.info(
        f"رقم الشكوى: {st.session_state.last_complaint_id}"
        if ar else
        f"Complaint ID: {st.session_state.last_complaint_id}"
    )

    st.success(
        "تم إرسال شكواك بنجاح، وسيقوم فريق الفندق بمراجعتها والاهتمام بها."
        if ar else
        "Your complaint has been submitted successfully. Our hotel team will review it."
    )

    if st.button(
        "العودة للرئيسية" if ar else "Back to Home",
        use_container_width=True
    ):

        st.session_state.page = "welcome"
        st.session_state.guest = {}
        st.session_state.guest_form_submitted = False
        st.session_state.last_complaint_id = ""
        st.session_state.language_choice = "English"
        st.session_state.language = "English"
        st.session_state.submission_in_progress = False

        for key in [
            "guest_name",
            "guest_phone",
            "guest_room",
            "complaint_description",
            "responsible_person",
            "complaint_image"
        ]:
            st.session_state.pop(key, None)

        st.rerun()
