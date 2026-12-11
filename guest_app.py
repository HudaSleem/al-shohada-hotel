import streamlit as st

from pathlib import Path

import base64

from datetime import datetime

import uuid

import sqlite3

import smtplib

import os

from email.message import EmailMessage

from ai_service import start_worker

st.set_page_config(

    page_title="Al Shohada Hotel",

    layout="wide"

)

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "complaints.db"

UPLOAD_DIR = BASE_DIR / "uploads"

# =====================================================

# 1. DATABASE

# =====================================================

def get_connection():

    conn = sqlite3.connect(str(DB_PATH), timeout=30)

    conn.row_factory = sqlite3.Row

    return conn

def fix_database():

    conn = get_connection()

    conn.execute("""

        CREATE TABLE IF NOT EXISTS complaints (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            created_at TEXT,

            guest_name TEXT,

            mobile TEXT,

            room TEXT,

            room_number TEXT,

            language TEXT,

            complaint TEXT,

            department TEXT,

            priority TEXT,

            sentiment TEXT,

            summary TEXT,

            recommended_action TEXT,

            guest_response TEXT,

            status TEXT DEFAULT 'New',

            assigned_to TEXT,

            manager_notes TEXT,

            updated_at TEXT,

            complaint_ref TEXT,

            image_path TEXT,

            reason TEXT,

            ai_status TEXT DEFAULT 'Pending',

            analysis_error TEXT,

            responsible_person TEXT

        )

    """)

    columns = {

        row["name"]

        for row in conn.execute("PRAGMA table_info(complaints)")

    }

    required = {

        "created_at": "TEXT",

        "guest_name": "TEXT",

        "mobile": "TEXT",

        "room": "TEXT",

        "room_number": "TEXT",

        "language": "TEXT",

        "complaint": "TEXT",

        "department": "TEXT",

        "priority": "TEXT",

        "sentiment": "TEXT",

        "summary": "TEXT",

        "recommended_action": "TEXT",

        "guest_response": "TEXT",

        "status": "TEXT DEFAULT 'New'",

        "assigned_to": "TEXT",

        "manager_notes": "TEXT",

        "updated_at": "TEXT",

        "complaint_ref": "TEXT",

        "image_path": "TEXT",

        "reason": "TEXT",

        "ai_status": "TEXT DEFAULT 'Pending'",

        "analysis_error": "TEXT",

        "responsible_person": "TEXT"

    }

    for column, data_type in required.items():

        if column not in columns:

            conn.execute(

                f"ALTER TABLE complaints ADD COLUMN {column} {data_type}"

            )

    conn.commit()

    conn.close()

fix_database()

start_worker(DB_PATH)

# =====================================================

# 2. MANAGER EMAIL NOTIFICATION

# =====================================================

def send_manager_email(

    guest_name,

    room,

    department,

    complaint,

    complaint_date,

    complaint_id,

    responsible_person=""

):

    def get_setting(name):

        try:

            if name in st.secrets:

                return str(st.secrets[name]).strip()

        except Exception:

            pass

        return os.getenv(name, "").strip()

    smtp_host = get_setting("SMTP_HOST")

    smtp_port = get_setting("SMTP_PORT")

    manager_email = get_setting("MANAGER_EMAIL")

    smtp_user = get_setting("SMTP_USER")

    smtp_password = get_setting("SMTP_PASSWORD")

    if not all([

        smtp_host,

        smtp_port,

        manager_email,

        smtp_user,

        smtp_password

    ]):

        return False

    try:

        message = EmailMessage()

        message["Subject"] = f"New Hotel Complaint - {complaint_id}"

        message["From"] = smtp_user

        message["To"] = manager_email

        message.set_content(

            "A new guest complaint has been received.\n\n"

            f"Complaint ID: {complaint_id}\n"

            f"Date: {complaint_date}\n"

            f"Guest: {guest_name}\n"

            f"Room: {room}\n"

            f"Reported Employee: {responsible_person or 'Not provided'}\n"

            f"Department: {department}\n"

            "AI Analysis: Pending\n\n"

            f"Complaint:\n{complaint}\n"

        )

        with smtplib.SMTP(

            smtp_host,

            int(smtp_port),

            timeout=15

        ) as server:

            server.ehlo()

            server.starttls()

            server.login(smtp_user, smtp_password)

            server.send_message(message)

        return True

    except Exception:

        return False

# =====================================================

# 3. SESSION STATE

# =====================================================

st.session_state.setdefault("page", "welcome")

st.session_state.setdefault("language", "English")

st.session_state.setdefault("guest", {})

st.session_state.setdefault("language_choice", "English")

st.session_state.setdefault("guest_form_submitted", False)

st.session_state.setdefault("last_complaint_id", "")

# =====================================================

# 4. LANGUAGE DIRECTION

# =====================================================

ar = st.session_state.language == "Arabic"

direction = "rtl" if ar else "ltr"

alignment = "right" if ar else "left"

st.markdown(f"""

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

""", unsafe_allow_html=True)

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

st.markdown("""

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

    margin: 10px 0;

}

.divider {

    width: 100px;

    height: 3px;

    background: #d6b36a;

    margin: 20px auto 30px;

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

    color: #8A806F;

    line-height: 2;

    text-align: center;

    direction: rtl;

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

    border: 1px solid #D6C5A5 !important;

    border-radius: 8px !important;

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

</style>

""", unsafe_allow_html=True)

# =====================================================

# 7. GUEST AI RESPONSE

# =====================================================

@st.fragment(run_every="3s")

def show_guest_ai_response(complaint_id, ar):

    conn = get_connection()

    try:

        row = conn.execute(

            """

            SELECT ai_status, guest_response, analysis_error

            FROM complaints

            WHERE complaint_ref = ?

            """,

            (complaint_id,)

        ).fetchone()

    finally:

        conn.close()

    if row is None:

        st.warning(

            "لم نتمكن من العثور على الشكوى."

            if ar else

            "We could not find your complaint."

        )

        return

    if row["ai_status"] == "Completed":

        response = row["guest_response"]

        st.success(

            "تم تحليل شكواك بنجاح!"

            if ar else

            "Your complaint has been analyzed!"

        )

        st.markdown(

            "### ردنا عليك"

            if ar else

            "### Our Response to You"

        )

        if response:

            st.info(response)

        else:

            st.info(

                "تم استلام شكواك وسيتم التواصل معك قريبًا."

                if ar else

                "Your complaint has been received. Our team will contact you soon."

            )

    elif row["ai_status"] == "Failed":

        st.warning(

            "تم استلام شكواك، وسيقوم فريقنا بمراجعتها."

            if ar else

            "Your complaint has been received and our team will review it."

        )

    else:

        st.info(

            "يرجى الانتظار، نقوم بمراجعة شكواك..."

            if ar else

            "Please wait while we review your complaint and prepare a response..."

        )

# =====================================================

# 8. WELCOME PAGE

# =====================================================

if st.session_state.page == "welcome":

    st.markdown(

        f'<div class="welcome">'

        f'{logo}'

        f'<div class="hotel-name">AL SHOHADA HOTEL</div>'

        f'<div class="divider"></div>'

        f'<div class="english-title">Because Your Comfort Matters</div>'

        f'<div class="arabic-title">لأن راحتكم تستحق اهتمامنا</div>'

        f'<div class="english-description">'

        f'We welcome your feedback and are always happy to help.'

        f'</div>'

        f'<div class="arabic-description">'

        f'نسعد بملاحظاتكم، ونسعى دائمًا لتقديم الأفضل لكم.'

        f'</div>'

        f'</div>',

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

# 9. LANGUAGE PAGE

# =====================================================

elif st.session_state.page == "language":

    st.markdown(

        f'<div style="text-align:center">{logo}</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="page-title">Choose Your Language</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="page-subtitle">'

        'يرجى اختيار اللغة المفضلة لديك'

        '</div>',

        unsafe_allow_html=True

    )

    col1, col2 = st.columns(2)

    with col1:

        if st.button(

            "English",

            use_container_width=True

        ):

            st.session_state.language_choice = "English"

            st.rerun()

    with col2:

        if st.button(

            "العربية",

            use_container_width=True

        ):

            st.session_state.language_choice = "Arabic"

            st.rerun()

    language = st.session_state.language_choice

    ar = language == "Arabic"

    st.markdown(

        f'<div style="text-align:center;color:#172D46;'

        f'font-weight:bold;margin:8px;">'

        f'✓ {language}</div>',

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

# 10. GUEST INFORMATION PAGE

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

        clean_phone = phone.strip().translate(digit_translation)

        room = st.text_input(

            "رقم الغرفة" if ar else "Room Number",

            key="guest_room"

        )

        clean_room = room.strip().translate(digit_translation)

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

            elif not clean_phone.isdigit() or len(clean_phone) != 10:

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

            elif not clean_room.isdigit() or len(clean_room) not in (3, 4):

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

# 11. COMPLAINT PAGE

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

    with st.container(border=True):

        st.markdown(

            "### معلومات الضيف"

            if ar else

            "### Guest Information"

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

    with st.container(border=True):

        description = st.text_area(

            "اشرح لنا المشكلة بالتفصيل" if ar else "Describe your problem",

            placeholder="اكتب تفاصيل المشكلة هنا..." if ar else "Please describe your problem...",

            height=180,

            key="complaint_description"

        )

        # Optional employee name supplied by the guest

        responsible_person = st.text_input(

            "اسم الموظف المسؤول (اختياري)" if ar else "Responsible Employee Name (Optional)",

            placeholder="اكتب اسم الموظف إن كنت تعرفه..." if ar else "Enter the employee name if known...",

            key="responsible_person"

        )

        uploaded_file = st.file_uploader(

            "إرفاق صورة (اختياري)" if ar else "Attach an Image (Optional)",

            type=["png", "jpg", "jpeg"],

            key="complaint_image"

        )

    if st.button(

        "إرسال الشكوى" if ar else "Submit Complaint",

        use_container_width=True

    ):

        if not description.strip():

            st.error(

                "يرجى كتابة تفاصيل الشكوى"

                if ar else

                "Please describe your complaint"

            )

        else:

            complaint_id = str(uuid.uuid4())[:8].upper()

            complaint_date = datetime.now().strftime(

                "%Y-%m-%d %H:%M:%S"

            )

            full_complaint = description.strip()

            responsible_person = responsible_person.strip()

            image_path = None

            if uploaded_file is not None:

                UPLOAD_DIR.mkdir(

                    parents=True,

                    exist_ok=True

                )

                extension = Path(

                    uploaded_file.name

                ).suffix.lower()

                allowed_extensions = [

                    ".png",

                    ".jpg",

                    ".jpeg"

                ]

                if extension not in allowed_extensions:

                    st.error(

                        "صيغة الصورة غير مدعومة."

                        if ar else

                        "Unsupported image format."

                    )

                    st.stop()

                image_name = f"{uuid.uuid4().hex}{extension}"

                saved_image = UPLOAD_DIR / image_name

                saved_image.write_bytes(

                    uploaded_file.getvalue()

                )

                image_path = str(saved_image)

            conn = get_connection()

            try:

                conn.execute("""

                    INSERT INTO complaints (

                        created_at,

                        guest_name,

                        mobile,

                        room,

                        room_number,

                        language,

                        complaint,

                        department,

                        priority,

                        sentiment,

                        summary,

                        recommended_action,

                        guest_response,

                        status,

                        assigned_to,

                        manager_notes,

                        updated_at,

                        complaint_ref,

                        image_path,

                        reason,

                        ai_status,

                        analysis_error,

                        responsible_person

                    )

                    VALUES (

                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,

                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?

                    )

                """, (

                    complaint_date,

                    guest.get("name", ""),

                    guest.get("phone", ""),

                    guest.get("room", ""),

                    guest.get("room", ""),

                    "Arabic" if ar else "English",

                    full_complaint,

                    "Pending AI Analysis",

                    "Pending",

                    "Pending",

                    "",

                    "",

                    "",

                    "New",

                    None,

                    None,

                    complaint_date,

                    complaint_id,

                    image_path,

                    "",

                    "Pending",

                    None,

                    responsible_person

                ))

                conn.commit()

            except sqlite3.Error as error:

                conn.rollback()

                st.error(

                    "حدث خطأ أثناء حفظ الشكوى."

                    if ar else

                    "An error occurred while saving your complaint."

                )

                st.caption(str(error))

                st.stop()

            finally:

                conn.close()

            send_manager_email(

                guest_name=guest.get("name", ""),

                room=guest.get("room", ""),

                department="Pending AI Analysis",

                complaint=full_complaint,

                complaint_date=complaint_date,

                complaint_id=complaint_id,

                responsible_person=responsible_person

            )

            st.session_state.last_complaint_id = complaint_id

            st.session_state.page = "success"

            st.rerun()

# =====================================================
# 12. SUCCESS PAGE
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

        st.rerun()