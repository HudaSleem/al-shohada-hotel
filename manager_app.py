import streamlit as st

import pandas as pd

import base64

import time

from pathlib import Path

from io import BytesIO

from datetime import datetime

from zoneinfo import ZoneInfo

from supabase import create_client

from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from openpyxl.worksheet.table import Table, TableStyleInfo

from ai_service import classify_department

# =====================================================

# 1. APP SETTINGS

# =====================================================

st.set_page_config(

    page_title="Al Shohada Hotel | Manager Dashboard",

    layout="wide",

    initial_sidebar_state="expanded"

)

BASE_DIR = Path(__file__).resolve().parent

BUCKET_NAME = "complaint-images"

SAUDI_TIMEZONE = ZoneInfo("Asia/Riyadh")

DEPARTMENT_NAMES = {

    "Food and Beverage": "الأغذية والمشروبات",

    "Housekeeping": "التدبير المنزلي",

    "Maintenance": "الصيانة",

    "Reception": "الاستقبال",

    "Room Service": "الإشراف الداخلي",

    "Telephone and Central": "السنترال والاتصالات",

    "Bell Desk": "حمل الحقائب",

    "Security": "الأمن والسلامة",

    "Laundry": "المغسلة",

    "Information Technology": "تقنية المعلومات",

    "Parking": "مواقف السيارات",

    "Guest Relations": "علاقات النزلاء",

    "Reservations": "الحجوزات",

    "Public Areas": "المرافق العامة",

    "Other Services": "الخدمات الأخرى"

}

DEPARTMENTS = list(DEPARTMENT_NAMES.keys())

# =====================================================

# 2. DESIGN

# =====================================================

st.markdown("""

<style>

@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;600;700;800&display=swap');

/* GENERAL FONT */

html, body, [class*="css"], button, input, textarea {

    font-family: 'Tajawal', sans-serif !important;

}

/* STRONG LIGHT BLUE BACKGROUND */

.stApp {

    background: linear-gradient(

        135deg,

        #CDE8FA 0%,

        #B9DDF5 45%,

        #D8ECFA 100%

    ) !important;

}

/* MAIN CONTENT */

.block-container {

    max-width: 1500px;

    padding-top: 1.2rem !important;

    padding-bottom: 2rem !important;

}

/* HIDE STREAMLIT HEADER / TOOLBAR */

header[data-testid="stHeader"],

div[data-testid="stToolbar"],

div[data-testid="stDecoration"],

div[data-testid="stStatusWidget"],

div[data-testid="stDeployButton"],

#MainMenu,

footer {

    display: none !important;

    visibility: hidden !important;

    height: 0 !important;

}

/* HIDE AVAILABLE FLOATING STREAMLIT CONTROLS */

.viewerBadge_container__1QSob,

div[class*="viewerBadge"],

div[class*="stAppDeployButton"],

div[data-testid="stFeedback"] {

    display: none !important;

    visibility: hidden !important;

}

/* HOTEL TITLE */

.hotel-title {

    text-align: center;

    color: #18324B;

    font-size: 35px;

    font-weight: 800;

    letter-spacing: 2px;

    animation: fadeInUp 0.8s ease both;

}

.hotel-subtitle {

    text-align: center;

    color: #A77D3E;

    font-size: 14px;

    font-weight: 800;

    letter-spacing: 3px;

    margin-bottom: 18px;

    animation: fadeInUp 1s ease both;

}

.page-title {

    text-align: center;

    color: #18324B;

    font-size: 21px;

    font-weight: 800;

    margin-top: 12px;

    animation: fadeInUp 1.1s ease both;

}

.page-title-line {

    width: 45%;

    height: 3px;

    background: linear-gradient(

        90deg,

        transparent,

        #B18B52,

        transparent

    );

    margin: 10px auto 25px auto;

    border-radius: 5px;

}

/* LOGO */

.logo-container {

    display: flex;

    justify-content: center;

    align-items: center;

    width: 100%;

    margin: 35px auto 25px auto;

    padding-top: 15px;

    animation: fadeInUp 0.7s ease both;

}

.logo-container img {

    display: block;

    width: 260px;

    max-width: 80%;

    height: auto;

    object-fit: contain;

    margin: 0 auto;

}

/* SECTION TITLES */

.section-heading {

    color: #18324B;

    font-size: 22px;

    font-weight: 800;

    margin-top: 12px;

    margin-bottom: 22px;

    text-align: center;

}

/* METRIC CARDS */

div[data-testid="stMetric"] {

    background: linear-gradient(

        145deg,

        #FFFFFF 0%,

        #EAF6FF 100%

    ) !important;

    border: 1px solid #9CC6E4 !important;

    border-radius: 19px !important;

    padding: 24px 22px !important;

    min-height: 125px;

    box-shadow: 0 5px 16px rgba(24, 50, 75, 0.09);

}

div[data-testid="stMetricLabel"] {

    color: #A77D3E !important;

    font-size: 18px !important;

    font-weight: 800 !important;

}

div[data-testid="stMetricValue"] {

    color: #18324B !important;

    font-size: 29px !important;

    font-weight: 800 !important;

}

/* BUTTONS */

.stButton button,

.stDownloadButton button {

    background: linear-gradient(

        135deg,

        #18324B,

        #285879

    ) !important;

    color: white !important;

    border-radius: 12px !important;

    border: 1px solid #B18B52 !important;

    font-family: 'Tajawal', sans-serif !important;

    font-size: 15px !important;

    font-weight: 700 !important;

    min-height: 45px;

}

.stButton button:hover,

.stDownloadButton button:hover {

    background: linear-gradient(

        135deg,

        #B18B52,

        #D1B77F

    ) !important;

    color: #18324B !important;

}

/* SIDEBAR */

div[data-testid="stSidebar"] {

    background: linear-gradient(

        180deg,

        #18324B,

        #10283D

    ) !important;

}

div[data-testid="stSidebar"] * {

    color: white !important;

    font-family: 'Tajawal', sans-serif !important;

}

/* INPUT LABELS */

.stTextInput label,

.stSelectbox label,

.stTextArea label {

    color: #18324B !important;

    font-weight: 700 !important;

}

/* INPUT FIELDS */

.stTextInput input,

.stTextArea textarea,

div[data-testid="stSelectbox"] > div > div {

    background-color: #FFFFFF !important;

    border-radius: 10px !important;

    border-color: #A9CDE5 !important;

}

/* EXPANDER */

div[data-testid="stExpander"] {

    border: 1px solid #9CC6E4 !important;

    border-radius: 12px !important;

    background: rgba(255,255,255,0.65) !important;

}

/* DATA TABLE */

div[data-testid="stDataFrame"] {

    border: 1px solid #A9CDE5 !important;

    border-radius: 12px !important;

    overflow: hidden !important;

}

/* DIVIDERS */

hr {

    border-color: #9CC6E4 !important;

}

/* LOGIN PANEL */

.login-panel {

    animation: fadeInUp 1s ease both;

}

/* ANIMATION */

@keyframes fadeInUp {

    from {

        opacity: 0;

        transform: translateY(16px);

    }

    to {

        opacity: 1;

        transform: translateY(0);

    }

}

/* MOBILE */

@media (max-width: 768px) {

    .hotel-title {

        font-size: 26px;

    }

    .hotel-subtitle {

        font-size: 11px;

    }

    .page-title {

        font-size: 18px;

    }

    .section-heading {

        font-size: 18px;

    }

    .logo-container img {

        width: 210px;

    }

    .logo-container {

        margin-top: 25px;

    }

    .block-container {

        padding-top: 0.8rem !important;

    }

}

</style>

""", unsafe_allow_html=True)

# =====================================================

# 3. SUPABASE CONNECTION

# =====================================================

def get_supabase():

    try:

        url = st.secrets["SUPABASE_URL"]

        key = st.secrets["SUPABASE_KEY"]

        return create_client(url, key)

    except Exception as error:

        st.error("تعذر الاتصال بإعدادات Supabase.")

        st.caption(str(error))

        st.stop()

def get_authenticated_client():

    access_token = st.session_state.get("access_token")

    refresh_token = st.session_state.get("refresh_token")

    if not access_token or not refresh_token:

        return None

    client = get_supabase()

    try:

        client.auth.set_session(access_token, refresh_token)

        return client

    except Exception:

        st.session_state.pop("access_token", None)

        st.session_state.pop("refresh_token", None)

        return None

# =====================================================

# 4. LOGO

# =====================================================

def show_logo():

    logo_path = BASE_DIR / "logo.png"

    if not logo_path.exists():

        st.warning("لم يتم العثور على ملف logo.png داخل ملفات المشروع.")

        return

    try:

        with open(logo_path, "rb") as file:

            encoded = base64.b64encode(file.read()).decode("utf-8")

        st.markdown(

            f"""

            <div class="logo-container">

                <img src="data:image/png;base64,{encoded}"

                     alt="Al Shohada Hotel Logo">

            </div>

            """,

            unsafe_allow_html=True

        )

    except Exception:

        st.warning("تعذر عرض شعار الفندق.")

# =====================================================

# 5. DEPARTMENT HELPERS

# =====================================================

def normalize_department(value):

    if not value:

        return "Other Services"

    text = str(value).strip().lower()

    aliases = {

        "food and beverage": "Food and Beverage",

        "food & beverage": "Food and Beverage",

        "f&b": "Food and Beverage",

        "housekeeping": "Housekeeping",

        "maintenance": "Maintenance",

        "reception": "Reception",

        "room service": "Room Service",

        "telephone and central": "Telephone and Central",

        "operator": "Telephone and Central",

        "telephone": "Telephone and Central",

        "central": "Telephone and Central",

        "bell desk": "Bell Desk",

        "security": "Security",

        "laundry": "Laundry",

        "information technology": "Information Technology",

        "it": "Information Technology",

        "parking": "Parking",

        "guest relations": "Guest Relations",

        "reservations": "Reservations",

        "public areas": "Public Areas",

        "other services": "Other Services",

        "other": "Other Services",

        "الأغذية والمشروبات": "Food and Beverage",

        "الاغذية والمشروبات": "Food and Beverage",

        "التدبير المنزلي": "Housekeeping",

        "الصيانة": "Maintenance",

        "الاستقبال": "Reception",

        "الإشراف الداخلي": "Room Service",

        "الاشراف الداخلي": "Room Service",

        "السنترال والاتصالات": "Telephone and Central",

        "السنترال": "Telephone and Central",

        "حمل الحقائب": "Bell Desk",

        "الأمن والسلامة": "Security",

        "الامن والسلامة": "Security",

        "المغسلة": "Laundry",

        "تقنية المعلومات": "Information Technology",

        "مواقف السيارات": "Parking",

        "علاقات النزلاء": "Guest Relations",

        "الحجوزات": "Reservations",

        "المرافق العامة": "Public Areas",

        "الخدمات الأخرى": "Other Services",

        "الخدمات الاخرى": "Other Services"

    }

    return aliases.get(text, "Other Services")

def department_arabic(value):

    department = normalize_department(value)

    return DEPARTMENT_NAMES.get(department, "الخدمات الأخرى")

def department_bilingual(value):

    department = normalize_department(value)

    return f"{department} | {department_arabic(department)}"

def get_value(record, *keys, default=""):

    for key in keys:

        value = record.get(key)

        if value is not None and str(value).strip():

            return value

    return default

# =====================================================

# 6. COMPLAINT NUMBERING

# =====================================================

def assign_display_numbers(complaints):

    chronological = sorted(

        complaints,

        key=lambda item: int(item.get("id") or 0)

    )

    for number, complaint in enumerate(chronological, start=1):

        complaint["_display_number"] = number

    chronological.reverse()

    return chronological

# =====================================================

# 7. LOGIN PAGE

# =====================================================

def login_page():

    st.markdown('<div style="height:10px;"></div>', unsafe_allow_html=True)

    show_logo()

    st.markdown(

        '<div class="hotel-title">AL SHOHADA HOTEL</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="hotel-subtitle">BY PALM RICH | MAKKAH</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="page-title">Manager Login | تسجيل دخول المدير</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="page-title-line"></div>',

        unsafe_allow_html=True

    )

    _, center, _ = st.columns([1, 2.4, 1])

    with center:

        email = st.text_input(

            "Email | البريد الإلكتروني",

            placeholder="Enter manager email"

        )

        password = st.text_input(

            "Password | كلمة المرور",

            type="password",

            placeholder="Enter password"

        )

        if st.button("LOGIN | تسجيل الدخول", use_container_width=True):

            if not email.strip() or not password:

                st.warning("فضلاً أدخلي البريد الإلكتروني وكلمة المرور.")

                return

            try:

                client = get_supabase()

                response = client.auth.sign_in_with_password({

                    "email": email.strip(),

                    "password": password

                })

                session = response.session

                if not session:

                    st.error("تعذر إنشاء جلسة تسجيل الدخول.")

                    return

                st.session_state["access_token"] = session.access_token

                st.session_state["refresh_token"] = session.refresh_token

                st.session_state["auto_attempted_ids"] = set()

                st.success("تم تسجيل الدخول بنجاح.")

                st.rerun()

            except Exception as error:

                st.error(

                    "تعذر تسجيل الدخول. تأكدي من البريد الإلكتروني وكلمة المرور."

                )

                st.caption(str(error))

# =====================================================

# 8. LOAD COMPLAINTS

# =====================================================

def load_complaints(client):

    response = (

        client.table("complaints")

        .select("*")

        .order("id", desc=True)

        .execute()

    )

    return response.data or []

# =====================================================

# 9. AI STATUS

# =====================================================

def is_pending_ai(complaint):

    department = str(

        complaint.get("department") or ""

    ).strip().lower()

    ai_status = str(

        complaint.get("ai_status") or "Pending"

    ).strip().lower()

    return (

        department in (

            "",

            "pending ai analysis",

            "بانتظار التحليل"

        )

        or ai_status in ("pending", "failed", "processing")

    )

# =====================================================

# 10. AUTOMATIC AI CLASSIFICATION

# =====================================================

def analyze_pending_complaints(client, complaints):

    if "auto_attempted_ids" not in st.session_state:

        st.session_state["auto_attempted_ids"] = set()

    attempted_ids = st.session_state["auto_attempted_ids"]

    pending = []

    for complaint in complaints:

        database_id = complaint.get("id")

        if not database_id:

            continue

        if not is_pending_ai(complaint):

            continue

        if database_id in attempted_ids:

            continue

        pending.append(complaint)

    if not pending:

        return complaints

    st.markdown("""

        <div class="section-heading">

            Automatic AI Classification |

            التحليل التلقائي للشكاوى

        </div>

    """, unsafe_allow_html=True)

    st.info(

        f"تم العثور على {len(pending)} شكوى بانتظار تحديد القسم. "

        "جاري التحليل تلقائيًا..."

    )

    progress = st.progress(0)

    message = st.empty()

    completed = 0

    failed = 0

    for index, complaint in enumerate(pending):

        database_id = complaint.get("id")

        display_number = complaint.get("_display_number", database_id)

        message.info(

            f"جاري تحديد قسم الشكوى رقم {display_number}..."

        )

        try:

            client.table("complaints").update({

                "ai_status": "Processing",

                "analysis_error": None

            }).eq("id", database_id).execute()

            department = None

            last_error = None

            for attempt in range(3):

                try:

                    department = classify_department(

                        complaint.get("complaint") or "",

                        complaint.get("language") or "Arabic"

                    )

                    break

                except Exception as error:

                    last_error = error

                    if attempt < 2:

                        time.sleep(2 * (attempt + 1))

            if not department:

                raise RuntimeError(

                    str(last_error or "AI classification failed")

                )

            department = normalize_department(department)

            client.table("complaints").update({

                "department": department,

                "ai_status": "Completed",

                "analysis_error": None

            }).eq("id", database_id).execute()

            completed += 1

        except Exception as error:

            failed += 1

            try:

                client.table("complaints").update({

                    "ai_status": "Failed",

                    "analysis_error": str(error)[:500]

                }).eq("id", database_id).execute()

            except Exception:

                pass

        finally:

            attempted_ids.add(database_id)

        progress.progress((index + 1) / len(pending))

    message.empty()

    progress.empty()

    if completed:

        st.success(f"تم تحديد القسم بنجاح لـ {completed} شكوى.")

    if failed:

        st.warning(

            f"تعذر تحليل {failed} شكوى. "

            "يمكن إعادة المحاولة عند تحديث لوحة المدير."

        )

    try:

        refreshed = load_complaints(client)

        return assign_display_numbers(refreshed)

    except Exception:

        return complaints

# =====================================================

# 11. DATE FORMAT

# =====================================================

def format_datetime(value):

    if not value:

        return "غير متوفر"

    try:

        dt = datetime.fromisoformat(

            str(value).replace("Z", "+00:00")

        )

        if dt.tzinfo is None:

            dt = dt.replace(tzinfo=ZoneInfo("UTC"))

        dt = dt.astimezone(SAUDI_TIMEZONE)

        return dt.strftime("%d/%m/%Y - %I:%M %p")

    except Exception:

        return str(value)

# =====================================================

# 12. IMAGE LOADING FROM PRIVATE STORAGE

# =====================================================

def clean_image_path(image_path):

    path = str(image_path or "").strip()

    if not path:

        return ""

    prefix = BUCKET_NAME + "/"

    if path.startswith(prefix):

        path = path[len(prefix):]

    return path.lstrip("/")

def get_complaint_image(client, image_path):

    if not image_path:

        return None

    image_path = str(image_path).strip()

    if image_path.startswith("https://") or image_path.startswith("http://"):

        return image_path

    storage_path = clean_image_path(image_path)

    if not storage_path:

        return None

    try:

        image_data = client.storage.from_(BUCKET_NAME).download(storage_path)

        if isinstance(image_data, bytes):

            return image_data

        if hasattr(image_data, "read"):

            return image_data.read()

        return None

    except Exception:

        return None

# =====================================================

# 13. EXCEL EXPORT

# =====================================================

def create_excel_report(complaints):

    export_rows = []

    for complaint in complaints:

        if is_pending_ai(complaint):

            department_export = "بانتظار التحليل"

        else:

            normalized = normalize_department(

                complaint.get("department")

            )

            if complaint.get("language") in ("Arabic", "العربية"):

                department_export = department_arabic(normalized)

            else:

                department_export = normalized

        export_rows.append({

            "رقم الشكوى / Complaint ID": complaint.get("_display_number"),

            "اسم النزيل / Guest Name": get_value(complaint, "guest_name"),

            "رقم الغرفة / Room": get_value(complaint, "room_number", "room"),

            "رقم الهاتف / Mobile": get_value(complaint, "mobile"),

            "التاريخ والوقت / Date & Time": format_datetime(complaint.get("created_at")),

            "الشكوى / Complaint": get_value(complaint, "complaint"),

            "القسم / Department": department_export,

            "الموظف المذكور / Reported Employee": get_value(complaint, "responsible_person"),

            "ملاحظات المدير / Manager Notes": get_value(complaint, "manager_notes"),

            "حالة تحليل القسم / AI Status": get_value(complaint, "ai_status", default="Pending"),

            "المرفق / Attachment": "نعم" if complaint.get("image_path") else "لا",

            "سبب فشل التحليل / Analysis Error": get_value(complaint, "analysis_error")

        })

    df = pd.DataFrame(export_rows)

    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:

        df.to_excel(writer, index=False, sheet_name="Complaints")

        ws = writer.sheets["Complaints"]

        white = "FFFFFF"

        navy = "18324B"

        gold = "C5A46D"

        blue = "DCEFFC"

        if ws.max_row >= 2:

            table = Table(

                displayName="ComplaintsTable",

                ref=ws.dimensions

            )

            table.tableStyleInfo = TableStyleInfo(

                name="TableStyleMedium2",

                showFirstColumn=False,

                showLastColumn=False,

                showRowStripes=True,

                showColumnStripes=False

            )

            ws.add_table(table)

        for cell in ws[1]:

            cell.font = Font(

                name="Arial",

                size=12,

                bold=True,

                color=white

            )

            cell.fill = PatternFill(

                fill_type="solid",

                fgColor=navy

            )

            cell.alignment = Alignment(

                horizontal="center",

                vertical="center",

                wrap_text=True

            )

            cell.border = Border(

                bottom=Side(style="medium", color=gold)

            )

        for row in ws.iter_rows(min_row=2):

            for cell in row:

                cell.font = Font(

                    name="Arial",

                    size=11,

                    color=navy

                )

                cell.alignment = Alignment(

                    horizontal="center",

                    vertical="center",

                    wrap_text=True

                )

                if cell.row % 2 == 0:

                    cell.fill = PatternFill(

                        fill_type="solid",

                        fgColor=blue

                    )

            ws.row_dimensions[row[0].row].height = 55

        widths = {

            "A": 20,

            "B": 25,

            "C": 15,

            "D": 20,

            "E": 25,

            "F": 55,

            "G": 30,

            "H": 28,

            "I": 45,

            "J": 22,

            "K": 18,

            "L": 45

        }

        for column, width in widths.items():

            ws.column_dimensions[column].width = width

        ws.sheet_view.rightToLeft = True

        ws.freeze_panes = "A2"

        ws.sheet_view.showGridLines = False

        ws.row_dimensions[1].height = 45

        ws.sheet_properties.pageSetUpPr.fitToPage = True

        ws.page_setup.fitToWidth = 1

        ws.page_setup.fitToHeight = 0

        ws.page_setup.orientation = "landscape"

    buffer.seek(0)

    return buffer.getvalue()

# =====================================================

# 14. DASHBOARD

# =====================================================

def dashboard(client):

    # HEADER + LOGO

    show_logo()

    st.markdown(

        '<div class="hotel-title">AL SHOHADA HOTEL</div>',

        unsafe_allow_html=True

    )

    st.markdown(

        '<div class="hotel-subtitle">BY PALM RICH | MAKKAH</div>',

        unsafe_allow_html=True

    )

    st.markdown("""

        <div class="page-title">

            Manager Dashboard | لوحة تحكم المدير

        </div>

        <div class="page-title-line"></div>

    """, unsafe_allow_html=True)

    # SIDEBAR

    st.sidebar.title("AL SHOHADA HOTEL")

    st.sidebar.subheader("Manager Dashboard | لوحة المدير")

    st.sidebar.divider()

    if st.sidebar.button(

        "Refresh Data | تحديث البيانات",

        use_container_width=True

    ):

        st.session_state["auto_attempted_ids"] = set()

        st.rerun()

    if st.sidebar.button(

        "Logout | تسجيل الخروج",

        use_container_width=True

    ):

        try:

            client.auth.sign_out()

        except Exception:

            pass

        st.session_state.pop("access_token", None)

        st.session_state.pop("refresh_token", None)

        st.session_state.pop("auto_attempted_ids", None)

        st.rerun()

    # LOAD DATA

    try:

        complaints = load_complaints(client)

        complaints = assign_display_numbers(complaints)

    except Exception as error:

        st.error("تعذر تحميل الشكاوى من Supabase.")

        st.caption(str(error))

        st.stop()

    # AUTOMATIC AI ANALYSIS

    complaints = analyze_pending_complaints(client, complaints)

    pending_count = sum(

        1 for complaint in complaints

        if is_pending_ai(complaint)

    )

    failed_complaints = [

        complaint for complaint in complaints

        if str(complaint.get("ai_status") or "").lower() == "failed"

    ]

    if failed_complaints:

        with st.expander("Analysis Errors | تفاصيل أخطاء التحليل"):

            for complaint in failed_complaints:

                st.write(

                    f"Complaint #{complaint.get('_display_number')}"

                )

                st.error(

                    get_value(

                        complaint,

                        "analysis_error",

                        default="لم يتم تسجيل تفاصيل الخطأ."

                    )

                )

    # OVERVIEW

    st.markdown("""

        <div class="section-heading">

            Complaints Overview | نظرة عامة على الشكاوى

        </div>

    """, unsafe_allow_html=True)

    total = len(complaints)

    department_counts = {

        department: 0 for department in DEPARTMENTS

    }

    for complaint in complaints:

        if is_pending_ai(complaint):

            continue

        department = normalize_department(

            complaint.get("department")

        )

        department_counts[department] += 1

    classified_counts = {

        department: count

        for department, count in department_counts.items()

        if count > 0

    }

    classified_total = sum(classified_counts.values())

    if classified_counts:

        top_department, top_count = max(

            classified_counts.items(),

            key=lambda item: item[1]

        )

        top_name = department_arabic(top_department)

        top_percentage = (

            top_count / classified_total * 100

            if classified_total else 0

        )

    else:

        top_name = "لا توجد بيانات"

        top_percentage = 0

    first, second = st.columns(2)

    with first:

        st.metric(

            "Total Complaints | إجمالي الشكاوى",

            total

        )

    with second:

        st.metric(

            "Pending AI | بانتظار تحديد القسم",

            pending_count

        )

    third, fourth = st.columns(2)

    with third:

        st.metric(

            "Top Department | القسم الأكثر استقبالاً",

            top_name

        )

    with fourth:

        st.metric(

            "Percentage | النسبة المئوية",

            f"{top_percentage:.1f}%"

        )

    st.divider()

    # DEPARTMENT STATISTICS

    st.markdown("""

        <div class="section-heading">

            Department Statistics | إحصائيات الأقسام

        </div>

    """, unsafe_allow_html=True)

    if classified_counts:

        stats_data = []

        for department, count in sorted(

            classified_counts.items(),

            key=lambda item: item[1],

            reverse=True

        ):

            percentage = (

                count / classified_total * 100

                if classified_total else 0

            )

            stats_data.append({

                "Department | القسم": department_bilingual(department),

                "Complaints | عدد الشكاوى": count,

                "Percentage | النسبة": f"{percentage:.1f}%"

            })

        st.dataframe(

            pd.DataFrame(stats_data),

            use_container_width=True,

            hide_index=True

        )

    else:

        st.info("لا توجد شكاوى مصنفة حتى الآن.")

    st.divider()

    # COMPLAINT RECORDS

    st.markdown("""

        <div class="section-heading">

            Complaints Records | سجل الشكاوى

        </div>

    """, unsafe_allow_html=True)

    search = st.text_input(

        "Search | البحث",

        placeholder="Guest name, room number, mobile or complaint..."

    )

    available_departments = sorted({

        normalize_department(complaint.get("department"))

        for complaint in complaints

        if not is_pending_ai(complaint)

    })

    selected_department = st.selectbox(

        "Filter by Department | تصفية حسب القسم",

        ["All"] + available_departments,

        format_func=lambda value: (

            "All | الكل"

            if value == "All"

            else department_bilingual(value)

        )

    )

    filtered = []

    for complaint in complaints:

        current_department = (

            "Pending AI Analysis"

            if is_pending_ai(complaint)

            else normalize_department(complaint.get("department"))

        )

        if selected_department != "All":

            if current_department != selected_department:

                continue

        if search.strip():

            search_text = " ".join([

                str(complaint.get("_display_number", "")),

                str(complaint.get("id", "")),

                str(get_value(complaint, "complaint_ref")),

                str(get_value(complaint, "guest_name")),

                str(get_value(complaint, "room_number", "room")),

                str(get_value(complaint, "mobile")),

                str(get_value(complaint, "complaint")),

                str(get_value(complaint, "responsible_person")),

                str(current_department),

                str(department_arabic(current_department))

            ]).lower()

            if search.strip().lower() not in search_text:

                continue

        filtered.append(complaint)

    st.caption(f"Showing {len(filtered)} of {total} complaints")

    # COMPLAINT TABLE

    if filtered:

        table_data = []

        for complaint in filtered:

            if is_pending_ai(complaint):

                department_display = (

                    "بانتظار التحليل"

                    if complaint.get("language") in ("Arabic", "العربية")

                    else "Pending AI Analysis"

                )

            else:

                department = normalize_department(

                    complaint.get("department")

                )

                department_display = (

                    department_arabic(department)

                    if complaint.get("language") in ("Arabic", "العربية")

                    else department

                )

            has_image = bool(

                str(complaint.get("image_path") or "").strip()

            )

            table_data.append({

                "Complaint ID | رقم الشكوى": complaint.get("_display_number"),

                "Guest Name | اسم النزيل": get_value(complaint, "guest_name"),

                "Room | رقم الغرفة": get_value(complaint, "room_number", "room"),

                "Mobile | رقم الهاتف": get_value(complaint, "mobile"),

                "Date & Time | التاريخ": format_datetime(complaint.get("created_at")),

                "Complaint | الشكوى": get_value(complaint, "complaint"),

                "Department | القسم": department_display,

                "AI Status | حالة التحليل": get_value(complaint, "ai_status", default="Pending"),

                "Attachment | المرفق": "📷 مرفق" if has_image else "لا يوجد",

                "Reported Employee | الموظف المذكور": get_value(complaint, "responsible_person")

            })

        st.dataframe(

            pd.DataFrame(table_data),

            use_container_width=True,

            hide_index=True,

            height=500

        )

        # ONE COMPLAINT SELECTION LIST

        st.markdown(

            "### Complaint Details | تفاصيل الشكاوى"

        )

        complaint_options = {

            (

                f"Complaint #{item.get('_display_number')} — "

                f"{get_value(item, 'guest_name', default='Guest')}"

            ): item

            for item in filtered

        }

        selected_complaint_label = st.selectbox(

            "Select Complaint | اختاري رقم الشكوى",

            list(complaint_options.keys()),

            index=0,

            key="selected_complaint_details"

        )

        complaint = complaint_options[selected_complaint_label]

        display_number = complaint.get(

            "_display_number",

            complaint.get("id")

        )

        guest_name = get_value(

            complaint,

            "guest_name",

            default="Guest"

        )

        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:

            st.write("**Guest Name | اسم النزيل:**")

            st.write(guest_name)

            st.write("**Room | رقم الغرفة:**")

            st.write(

                get_value(complaint, "room_number", "room")

            )

            st.write("**Mobile | رقم الهاتف:**")

            st.write(get_value(complaint, "mobile"))

            st.write("**Reported Employee | الموظف المذكور:**")

            st.write(

                get_value(

                    complaint,

                    "responsible_person",

                    default="غير محدد"

                )

            )

        with col2:

            st.write("**Complaint ID | رقم الشكوى:**")

            st.write(display_number)

            st.write("**Date | التاريخ:**")

            st.write(

                format_datetime(complaint.get("created_at"))

            )

            st.write("**AI Status | حالة التحليل:**")

            st.write(

                get_value(

                    complaint,

                    "ai_status",

                    default="Pending"

                )

            )

            st.write("**Department | القسم:**")

            if is_pending_ai(complaint):

                st.warning("بانتظار تحديد القسم")

            else:

                st.success(

                    department_bilingual(

                        complaint.get("department")

                    )

                )

        st.divider()

        st.write("**Complaint | نص الشكوى:**")

        st.write(

            get_value(

                complaint,

                "complaint",

                default="لا يوجد نص"

            )

        )

        st.write("**Manager Notes | ملاحظات المدير:**")

        st.write(

            get_value(

                complaint,

                "manager_notes",

                default="لا توجد ملاحظات"

            )

        )

        # IMAGE ATTACHMENT

        st.divider()

        st.write("**Attachment | المرفق:**")

        image_path = complaint.get("image_path")

        if image_path:

            image_data = get_complaint_image(

                client,

                image_path

            )

            if image_data is not None:

                st.image(

                    image_data,

                    caption="Complaint Attachment | صورة الشكوى",

                    use_container_width=True

                )

            else:

                st.error(

                    "تعذر تحميل الصورة من التخزين. "

                    "تحققي من مسار الصورة وصلاحيات Storage."

                )

                st.caption(

                    f"Image path: {clean_image_path(image_path)}"

                )

        else:

            st.info("لا توجد صورة مرفقة لهذه الشكوى.")

    else:

        st.info("No complaints found | لا توجد شكاوى.")

    st.divider()

    # EXPORT

    st.markdown("""

        <div class="section-heading">

            Export Reports | تصدير التقارير

        </div>

    """, unsafe_allow_html=True)

    if complaints:

        excel_data = create_excel_report(complaints)

        st.download_button(

            label="DOWNLOAD EXCEL REPORT | تحميل تقرير Excel",

            data=excel_data,

            file_name="Al_Shohada_Complaints.xlsx",

            mime=(

                "application/vnd.openxmlformats-officedocument."

                "spreadsheetml.sheet"

            ),

            use_container_width=True

        )

    else:

        st.info("No records to export | لا توجد بيانات للتصدير.")

# =====================================================

# 15. RUN APPLICATION

# =====================================================

if (

    not st.session_state.get("access_token")

    or not st.session_state.get("refresh_token")

):

    login_page()

else:

    authenticated_client = get_authenticated_client()

    if authenticated_client is None:

        login_page()

    else:

        dashboard(authenticated_client)
