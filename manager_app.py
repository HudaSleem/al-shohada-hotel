import streamlit as st
import pandas as pd
import base64
import uuid

from pathlib import Path
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo

from supabase import create_client
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo


# =====================================================
# 1. APP SETTINGS
# =====================================================

st.set_page_config(
    page_title="فندق الشهداء | لوحة تحكم المدير",
    layout="wide",
    initial_sidebar_state="expanded"
)

BASE_DIR = Path(__file__).resolve().parent
BUCKET_NAME = "complaint-images"
SAUDI_TIMEZONE = ZoneInfo("Asia/Riyadh")

NEEDS_REVIEW = "Needs Review"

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

DEPARTMENT_ENGLISH_NAMES = {
    "Food and Beverage": "Food and Beverage",
    "Housekeeping": "Housekeeping",
    "Maintenance": "Maintenance",
    "Reception": "Reception",
    "Room Service": "Room Service",
    "Telephone and Central": "Operator",
    "Bell Desk": "Bell Desk",
    "Security": "Security",
    "Laundry": "Laundry",
    "Information Technology": "Information Technology",
    "Parking": "Parking",
    "Guest Relations": "Guest Relations",
    "Reservations": "Reservations",
    "Public Areas": "Public Areas",
    "Other Services": "Other Services"
}

DEPARTMENTS = list(DEPARTMENT_NAMES.keys())


# =====================================================
# 2. DESIGN
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Tajawal', sans-serif !important;
}

.stApp {
    background: linear-gradient(
        135deg,
        #F0F0F0 0%,
        #E5E5E5 50%,
        #F5F5F5 100%
    ) !important;
}

.block-container {
    max-width: 1500px;
    padding-top: 1rem !important;
    padding-bottom: 2rem;
}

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
    color: #B18B52;
    font-size: 14px;
    font-weight: 700;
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
    width: 400px;
    max-width: 95%;
    height: auto;
    object-fit: contain;
    margin: 0 auto;
}

.section-heading {
    color: #18324B;
    font-size: 22px;
    font-weight: 800;
    margin-top: 12px;
    margin-bottom: 22px;
    text-align: center;
}

div[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #FFFFFF 0%,
        #F2F8FD 100%
    ) !important;
    border: 1px solid #B8D0E2 !important;
    border-radius: 19px !important;
    padding: 24px 22px !important;
    min-height: 125px;
    box-shadow: 0 5px 16px rgba(24, 50, 75, 0.08);
}

div[data-testid="stMetricLabel"] {
    color: #B18B52 !important;
    font-size: 18px !important;
    font-weight: 800 !important;
}

div[data-testid="stMetricValue"] {
    color: #18324B !important;
    font-size: 29px !important;
    font-weight: 800 !important;
}

.stButton button,
.stDownloadButton button {
    background: linear-gradient(
        135deg,
        #18324B,
        #254B68
    );
    color: white;
    border-radius: 12px;
    border: 1px solid #B18B52;
    font-family: 'Tajawal', sans-serif;
    font-size: 15px;
    font-weight: 700;
    min-height: 45px;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: linear-gradient(
        135deg,
        #B18B52,
        #D1B77F
    );
    color: #18324B;
}

div[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #18324B,
        #10283D
    );
}

div[data-testid="stSidebar"] * {
    color: white;
    font-family: 'Tajawal', sans-serif !important;
}

.stTextInput label,
.stSelectbox label,
.stTextArea label {
    color: #18324B !important;
    font-weight: 700 !important;
}

div[data-testid="stExpander"] {
    border: 1px solid #B8D0E2;
    border-radius: 12px;
    background: rgba(255,255,255,0.55);
}

div[data-testid="stSelectbox"] > div > div {
    background-color: rgba(255,255,255,0.85);
    border-radius: 10px;
}

hr {
    border-color: #B8D0E2 !important;
}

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
        width: 340px;
    }

    .logo-container {
        margin-top: 25px;
    }
}

header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
#MainMenu,
footer,
[data-testid="stStatusWidget"],
.viewerBadge_container__1QSob,
.stDeployButton {
    display: none !important;
}
/* =====================================
   FULL ARABIC RIGHT-TO-LEFT LAYOUT
===================================== */

html, body, .stApp,
[data-testid="stAppViewContainer"],
[data-testid="stMain"],
[data-testid="stMainBlockContainer"],
.block-container {
    direction: rtl !important;
    text-align: right !important;
}

/* All text */
h1, h2, h3, h4, h5, h6,
p, label, span, li,
.stMarkdown, .stText,
[data-testid="stCaptionContainer"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Input fields */
input, textarea,
[data-baseweb="input"],
[data-baseweb="textarea"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Select boxes */
[data-testid="stSelectbox"],
[data-testid="stMultiSelect"] {
    direction: rtl !important;
    text-align: right !important;
}

[data-baseweb="select"] > div {
    direction: rtl !important;
    text-align: right !important;
}

/* Data tables */
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    direction: rtl !important;
    text-align: right !important;
}

[data-testid="stSidebar"] * {
    text-align: right;
}

/* Expanders */
[data-testid="stExpander"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Metrics */
[data-testid="stMetric"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Buttons */
.stButton,
.stDownloadButton {
    direction: rtl !important;
}

/* Alerts */
[data-testid="stAlert"] {
    direction: rtl !important;
    text-align: right !important;
}

/* Keep English values readable */
.hotel-title,
.hotel-subtitle {
    direction: ltr !important;
    text-align: center !important;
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
        client.auth.set_session(
            access_token,
            refresh_token
        )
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
        st.warning(
            "لم يتم العثور على ملف logo.png داخل ملفات المشروع."
        )
        return

    try:
        with open(logo_path, "rb") as file:
            encoded = base64.b64encode(
                file.read()
            ).decode("utf-8")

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

    if value is None or not str(value).strip():
        return NEEDS_REVIEW

    text = str(value).strip().lower()

    if text in (
        "needs review",
        "need review",
        "review required",
        "pending ai analysis",
        "بانتظار التحليل",
        "بحاجة للمراجعة"
    ):
        return NEEDS_REVIEW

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

    return aliases.get(text, NEEDS_REVIEW)


def department_arabic(value):

    department = normalize_department(value)

    if department == NEEDS_REVIEW:
        return "بانتظار تحديد القسم"

    return DEPARTMENT_NAMES.get(
        department,
        "الخدمات الأخرى"
    )


def department_english(value):

    department = normalize_department(value)

    if department == NEEDS_REVIEW:
        return "بانتظار تحديد القسم"

    return DEPARTMENT_ENGLISH_NAMES.get(
        department,
        "Other Services"
    )


def department_bilingual(value):

    department = normalize_department(value)

    if department == NEEDS_REVIEW:
        return "بانتظار تحديد القسم"

    return department_arabic(department)


def department_for_language(value, language):

    if normalize_department(value) == NEEDS_REVIEW:
        return (
            "بانتظار تحديد القسم"
            if language in ("Arabic", "العربية")
            else "Needs Review"
        )

    if language in ("Arabic", "العربية"):
        return department_arabic(value)

    return department_english(value)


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

    for number, complaint in enumerate(
        chronological,
        start=1
    ):
        complaint["_display_number"] = number

    chronological.reverse()

    return chronological


# =====================================================
# 7. MANAGER AUTHENTICATION
# =====================================================

def login_page():

    try:
        email = st.secrets["MANAGER_EMAIL"]
        password = st.secrets["MANAGER_PASSWORD"]

    except Exception:
        st.error(
            "يلزم إضافة MANAGER_EMAIL و MANAGER_PASSWORD "
            "في Secrets الخاصة بتطبيق المدير."
        )
        st.stop()

    try:
        client = get_supabase()

        response = client.auth.sign_in_with_password({
            "email": email,
            "password": password
        })

        session = response.session

        if not session:
            st.error(
                "تعذر إنشاء جلسة المدير. "
                "تحقق من بيانات المدير في Secrets."
            )
            st.stop()

        st.session_state["access_token"] = session.access_token
        st.session_state["refresh_token"] = session.refresh_token

        return client

    except Exception as error:
        st.error(
            "تعذر الدخول التلقائي إلى لوحة المدير. "
            "تحقق من MANAGER_EMAIL و MANAGER_PASSWORD."
        )
        st.caption(str(error))
        st.stop()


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
# 9. DEPARTMENT REVIEW
# =====================================================

def needs_manager_review(complaint):

    return (
        normalize_department(
            complaint.get("department")
        ) == NEEDS_REVIEW
    )


# =====================================================
# 10. SAVE MANAGER CHANGES
# =====================================================

def save_department_correction(
    client,
    complaint_id,
    selected_department
):

    if selected_department not in DEPARTMENTS:
        raise ValueError(
            "يرجى اختيار قسم صحيح من القائمة."
        )

    response = (
        client.table("complaints")
        .update({
            "department": selected_department,
            "ai_status": "Manual",
            "analysis_error": None
        })
        .eq("id", complaint_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "لم يتم تأكيد حفظ القسم."
        )

    return True


def save_assigned_employee(
    client,
    complaint_id,
    employee_name
):

    employee_name = str(
        employee_name or ""
    ).strip()

    response = (
        client.table("complaints")
        .update({
            "assigned_employee": employee_name or None
        })
        .eq("id", complaint_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "لم يتم تأكيد حفظ اسم الموظف. "
            "تأكدي من وجود عمود assigned_employee في Supabase."
        )

    return True


def save_manager_notes(
    client,
    complaint_id,
    notes
):

    notes = str(notes or "").strip()

    response = (
        client.table("complaints")
        .update({
            "manager_notes": notes or None
        })
        .eq("id", complaint_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "لم يتم تأكيد حفظ ملاحظات المدير. "
            "تأكدي من وجود عمود manager_notes في Supabase."
        )

    return True


# =====================================================
# 11. ARCHIVE OLD MONTH / START NEW MONTH
# =====================================================

def archive_all_complaints(client):

    source_response = (
        client.table("complaints")
        .select("*")
        .order("id", desc=True)
        .execute()
    )

    records = source_response.data or []

    if not records:
        return 0

    archive_batch_id = str(uuid.uuid4())

    archived_at = datetime.now(
        ZoneInfo("UTC")
    ).isoformat()

    archive_rows = []

    for record in records:

        archive_record = {
            key: value
            for key, value in record.items()
            if not key.startswith("_")
        }

        archive_record["archive_batch_id"] = archive_batch_id
        archive_record["archived_at"] = archived_at

        archive_rows.append(archive_record)

    batch_size = 200
    inserted_count = 0

    for start in range(
        0,
        len(archive_rows),
        batch_size
    ):

        batch = archive_rows[
            start:start + batch_size
        ]

        response = (
            client.table("complaints_archive")
            .insert(batch)
            .execute()
        )

        if response.data is not None:
            inserted_count += len(response.data)
        else:
            inserted_count += len(batch)

    if inserted_count != len(records):
        raise RuntimeError(
            f"تمت أرشفة {inserted_count} من أصل "
            f"{len(records)} شكوى. "
            "لم يتم حذف السجلات من الجدول الحالي."
        )

    delete_response = (
        client.table("complaints")
        .delete()
        .neq("id", -1)
        .execute()
    )

    remaining = (
        client.table("complaints")
        .select("id")
        .limit(1)
        .execute()
    ).data or []

    if remaining:
        raise RuntimeError(
            "تعذر إفراغ جدول الشكاوى بعد الأرشفة."
        )

    return len(records)


# =====================================================
# 12. DATE FORMAT
# =====================================================

def format_datetime(value):

    if not value:
        return "غير متوفر"

    try:
        dt = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if dt.tzinfo is None:
            dt = dt.replace(
                tzinfo=ZoneInfo("UTC")
            )

        dt = dt.astimezone(SAUDI_TIMEZONE)

        return dt.strftime(
            "%d/%m/%Y - %I:%M %p"
        )

    except Exception:
        return str(value)


# =====================================================
# 13. IMAGE LOADING
# =====================================================

def clean_image_path(image_path):

    path = str(
        image_path or ""
    ).strip()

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

    if image_path.startswith(
        ("https://", "http://")
    ):
        return image_path

    storage_path = clean_image_path(
        image_path
    )

    if not storage_path:
        return None

    try:
        image_data = (
            client.storage
            .from_(BUCKET_NAME)
            .download(storage_path)
        )

        if isinstance(image_data, bytes):
            return image_data

        if hasattr(image_data, "read"):
            return image_data.read()

        return None

    except Exception:
        return None


# =====================================================
# 14. EXCEL EXPORT
# =====================================================

def create_excel_report(complaints):

    export_rows = []

    for complaint in complaints:

        current_department = (
            NEEDS_REVIEW
            if needs_manager_review(complaint)
            else normalize_department(
                complaint.get("department")
            )
        )

        has_image = bool(
            str(
                complaint.get("image_path") or ""
            ).strip()
        )

        export_rows.append({

            "رقم الشكوى":
                complaint.get("_display_number"),

            "اسم النزيل":
                get_value(complaint, "guest_name"),

            "رقم الغرفة":
                get_value(
                    complaint,
                    "room_number",
                    "room"
                ),

            "رقم الهاتف":
                get_value(complaint, "mobile"),

            "التاريخ والوقت":
                format_datetime(
                    complaint.get("created_at")
                ),

            "الشكوى":
                get_value(complaint, "complaint"),

            "القسم":
                department_arabic(
                    current_department
                ),

            "حالة التصنيف":
                get_value(
                    complaint,
                    "ai_status",
                    default="Manual"
                ),

            "المرفق":
                "مرفق" if has_image else "لا يوجد",

            "الموظف المذكور":
                get_value(
                    complaint,
                    "responsible_person"
                ),

            "الموظف المسؤول":
                get_value(
                    complaint,
                    "assigned_employee"
                ),

            "ملاحظات المدير":
                get_value(
                    complaint,
                    "manager_notes"
                )
        })

    df = pd.DataFrame(export_rows)

    buffer = BytesIO()

    with pd.ExcelWriter(
        buffer,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="الشكاوى"
        )

        ws = writer.sheets["الشكاوى"]

        white = "FFFFFF"
        navy = "18324B"
        gold = "C5A46D"
        light_blue = "DCEFFC"

        if ws.max_row >= 2 and ws.max_column >= 1:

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
                bottom=Side(
                    style="medium",
                    color=gold
                )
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
                        fgColor=light_blue
                    )

            ws.row_dimensions[
                row[0].row
            ].height = 55

        widths = {
            "A": 15,
            "B": 25,
            "C": 15,
            "D": 20,
            "E": 25,
            "F": 55,
            "G": 25,
            "H": 20,
            "I": 18,
            "J": 25,
            "K": 28,
            "L": 45
        }

        for column, width in widths.items():
            ws.column_dimensions[
                column
            ].width = width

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
# 15. DASHBOARD
# =====================================================

def dashboard(client):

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
        <div class="page-title">لوحة تحكم المدير</div>
        <div class="page-title-line"></div>
    """, unsafe_allow_html=True)

    # -------------------------------------------------
    # SIDEBAR
    # -------------------------------------------------

    st.sidebar.title("فندق الشهداء")
    st.sidebar.subheader("لوحة المدير")
    st.sidebar.divider()

    if st.sidebar.button(
        "تحديث البيانات",
        use_container_width=True
    ):
        st.rerun()

    # -------------------------------------------------
    # LOAD DATA
    # -------------------------------------------------

    try:
        complaints = assign_display_numbers(
            load_complaints(client)
        )

    except Exception as error:

        st.error(
            "تعذر تحميل الشكاوى من Supabase."
        )

        st.caption(str(error))
        st.stop()

    # -------------------------------------------------
    # OVERVIEW
    # -------------------------------------------------

    st.markdown(
        '<div class="section-heading">نظرة عامة على الشكاوى</div>',
        unsafe_allow_html=True
    )

    total = len(complaints)

    pending_count = sum(
        1
        for complaint in complaints
        if needs_manager_review(complaint)
    )

    department_counts = {
        department: 0
        for department in DEPARTMENTS
    }

    for complaint in complaints:

        if needs_manager_review(complaint):
            continue

        department = normalize_department(
            complaint.get("department")
        )

        if department in department_counts:
            department_counts[department] += 1

    classified_counts = {
        department: count
        for department, count in department_counts.items()
        if count > 0
    }

    classified_total = sum(
        classified_counts.values()
    )

    if classified_counts:

        top_department, top_count = max(
            classified_counts.items(),
            key=lambda item: item[1]
        )

        top_name = department_arabic(
            top_department
        )

        top_percentage = (
            top_count / classified_total * 100
            if classified_total
            else 0
        )

    else:

        top_name = "لا توجد بيانات"
        top_percentage = 0

    first, second = st.columns(2)

    with first:
        st.metric(
            "إجمالي الشكاوى",
            total
        )

    with second:
        st.metric(
            "بانتظار تحديد القسم",
            pending_count
        )

    third, fourth = st.columns(2)

    with third:
        st.metric(
            "القسم الأكثر استقبالًا",
            top_name
        )

    with fourth:
        st.metric(
            "النسبة المئوية",
            f"{top_percentage:.1f}%"
        )

    st.divider()

    # -------------------------------------------------
    # DEPARTMENT STATISTICS
    # -------------------------------------------------

    st.markdown(
        '<div class="section-heading">إحصائيات الأقسام</div>',
        unsafe_allow_html=True
    )

    if classified_counts:

        stats_data = []

        for department, count in sorted(
            classified_counts.items(),
            key=lambda item: item[1],
            reverse=True
        ):

            percentage = (
                count / classified_total * 100
                if classified_total
                else 0
            )

            stats_data.append({

                "القسم":
                    department_arabic(department),

                "عدد الشكاوى":
                    count,

                "النسبة":
                    f"{percentage:.1f}%"
            })

        st.dataframe(
            pd.DataFrame(stats_data),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "لا توجد شكاوى مصنفة حتى الآن."
        )

    st.divider()

    # -------------------------------------------------
    # COMPLAINT RECORDS
    # -------------------------------------------------

    st.markdown(
        '<div class="section-heading">سجل الشكاوى</div>',
        unsafe_allow_html=True
    )

    search = st.text_input(
        "البحث",
        placeholder=(
            "اسم النزيل أو رقم الغرفة أو الهاتف أو نص الشكوى..."
        )
    )

    available_departments = sorted({

        normalize_department(
            complaint.get("department")
        )

        for complaint in complaints

        if not needs_manager_review(complaint)

    })

    selected_department = st.selectbox(
        "تصفية حسب القسم",
        ["All"] + available_departments,

        format_func=lambda value: (
            "الكل"
            if value == "All"
            else department_bilingual(value)
        )
    )

    # -------------------------------------------------
    # FILTER COMPLAINTS
    # -------------------------------------------------

    filtered = []

    for complaint in complaints:

        current_department = (
            NEEDS_REVIEW
            if needs_manager_review(complaint)
            else normalize_department(
                complaint.get("department")
            )
        )

        if (
            selected_department != "All"
            and current_department != selected_department
        ):
            continue

        if search.strip():

            search_text = " ".join([

                str(
                    complaint.get("_display_number", "")
                ),

                str(
                    complaint.get("id", "")
                ),

                str(
                    get_value(complaint, "complaint_ref")
                ),

                str(
                    get_value(complaint, "guest_name")
                ),

                str(
                    get_value(
                        complaint,
                        "room_number",
                        "room"
                    )
                ),

                str(
                    get_value(complaint, "mobile")
                ),

                str(
                    get_value(complaint, "complaint")
                ),

                str(
                    get_value(
                        complaint,
                        "responsible_person"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "assigned_employee"
                    )
                ),

                str(current_department),

                str(
                    department_arabic(
                        current_department
                    )
                ),

                str(
                    department_english(
                        current_department
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "manager_notes"
                    )
                )

            ]).lower()

            if search.strip().lower() not in search_text:
                continue

        filtered.append(complaint)

    st.caption(
        f"عرض {len(filtered)} من أصل {total} شكوى"
    )

    # =================================================
    # EDITABLE COMPLAINT TABLE
    # =================================================

    if filtered:

        table_data = []

        for complaint in filtered:

            current_department = (
                NEEDS_REVIEW
                if needs_manager_review(complaint)
                else normalize_department(
                    complaint.get("department")
                )
            )

            has_image = bool(
                str(
                    complaint.get("image_path") or ""
                ).strip()
            )

            table_data.append({

                "رقم الشكوى":
                    complaint.get("_display_number"),

                "اسم النزيل":
                    get_value(
                        complaint,
                        "guest_name"
                    ),

                "رقم الغرفة":
                    get_value(
                        complaint,
                        "room_number",
                        "room"
                    ),

                "رقم الهاتف":
                    get_value(
                        complaint,
                        "mobile"
                    ),

                "التاريخ والوقت":
                    format_datetime(
                        complaint.get("created_at")
                    ),

                "الشكوى":
                    get_value(
                        complaint,
                        "complaint"
                    ),

                "القسم":
                    department_arabic(
                        current_department
                    ),

                "حالة التصنيف":
                    get_value(
                        complaint,
                        "ai_status",
                        default="Manual"
                    ),

                "المرفق":
                    "مرفق" if has_image else "لا يوجد",

                "الموظف المذكور":
                    get_value(
                        complaint,
                        "responsible_person"
                    ),

                "الموظف المسؤول":
                    get_value(
                        complaint,
                        "assigned_employee"
                    ),

                "ملاحظات المدير":
                    get_value(
                        complaint,
                        "manager_notes"
                    )
            })

        table_df = pd.DataFrame(
            table_data,
            index=[
                item.get("id")
                for item in filtered
            ]
        )

        table_df.index.name = "_database_id"

        # -------------------------------------------------
        # INLINE EDITOR
        # -------------------------------------------------

        editable_table = st.data_editor(

            table_df,

            use_container_width=True,

            hide_index=True,

            height=550,

            key="complaints_inline_editor",

            disabled=[
                column
                for column in table_df.columns

                if column not in (
                    "الموظف المسؤول",
                    "ملاحظات المدير"
                )
            ],

            column_config={

                "الموظف المسؤول":
                    st.column_config.TextColumn(
                        "الموظف المسؤول",
                        help="اسم الموظف المسؤول عن متابعة الشكوى",
                        max_chars=120,
                        width="medium"
                    ),

                "ملاحظات المدير":
                    st.column_config.TextColumn(
                        "ملاحظات المدير",
                        help="اكتبي ملاحظاتك حول الشكوى",
                        max_chars=1000,
                        width="large"
                    ),

                "الشكوى":
                    st.column_config.TextColumn(
                        "الشكوى",
                        width="large"
                    )
            }
        )

        st.caption(
            "يمكنك تعديل الموظف المسؤول وملاحظات المدير مباشرة "
            "داخل الجدول، ثم الضغط على حفظ التعديلات."
        )

        # -------------------------------------------------
        # SAVE EMPLOYEE AND MANAGER NOTES
        # -------------------------------------------------

        if st.button(
            "حفظ التعديلات",
            key="save_inline_complaint_changes",
            use_container_width=True
        ):

            try:

                saved_count = 0

                for row_id, row in editable_table.iterrows():

                    original = next(
                        (
                            item
                            for item in filtered

                            if str(item.get("id")) == str(row_id)
                        ),
                        None
                    )

                    if original is None:
                        continue

                    # EMPLOYEE

                    employee_value = row.get(
                        "الموظف المسؤول",
                        ""
                    )

                    employee_name = (
                        ""
                        if pd.isna(employee_value)
                        else str(employee_value).strip()
                    )

                    old_employee = str(
                        original.get("assigned_employee") or ""
                    ).strip()

                    # MANAGER NOTES

                    notes_value = row.get(
                        "ملاحظات المدير",
                        ""
                    )

                    manager_notes = (
                        ""
                        if pd.isna(notes_value)
                        else str(notes_value).strip()
                    )

                    old_notes = str(
                        original.get("manager_notes") or ""
                    ).strip()

                    # SAVE EMPLOYEE

                    if employee_name != old_employee:

                        save_assigned_employee(
                            client,
                            row_id,
                            employee_name
                        )

                        saved_count += 1

                    # SAVE MANAGER NOTES

                    if manager_notes != old_notes:

                        save_manager_notes(
                            client,
                            row_id,
                            manager_notes
                        )

                        saved_count += 1

                st.success(
                    "تم حفظ التعديلات بنجاح. "
                    f"عدد التعديلات: {saved_count}"
                )

                st.rerun()

            except Exception as error:

                st.error(
                    "تعذر حفظ التعديلات."
                )

                st.caption(str(error))
# =================================================
        # COMPLAINT DETAILS - ALL IN ONE SECTION
        # =================================================

        st.divider()

        st.markdown(
            '<div class="section-heading">تفاصيل الشكوى</div>',
            unsafe_allow_html=True
        )

        complaint_options = {
            (
                f"الشكوى رقم {item.get('_display_number')} — "
                f"{get_value(item, 'guest_name', default='نزيل')}"
            ): item
            for item in filtered
        }

        selected_complaint_label = st.selectbox(
            "اختيار الشكوى",
            list(complaint_options.keys()),
            index=0,
            key="selected_complaint_details"
        )

        complaint = complaint_options[selected_complaint_label]

        display_number = complaint.get(
            "_display_number",
            complaint.get("id")
        )

        database_id = complaint.get("id")

        guest_name = get_value(
            complaint,
            "guest_name",
            default="نزيل"
        )

        # -------------------------------------------------
        # ALL COMPLAINT INFORMATION
        # -------------------------------------------------

        with st.container(border=True):

            st.markdown("### معلومات النزيل والشكوى")

            col1, col2 = st.columns(2)

            with col1:

                st.write("**اسم النزيل:**")
                st.write(guest_name)

                st.write("**رقم الغرفة:**")
                st.write(
                    get_value(
                        complaint,
                        "room_number",
                        "room",
                        default="غير متوفر"
                    )
                )

                st.write("**رقم الهاتف:**")
                st.write(
                    get_value(
                        complaint,
                        "mobile",
                        default="غير متوفر"
                    )
                )

                st.write("**الموظف المذكور في الشكوى:**")
                st.write(
                    get_value(
                        complaint,
                        "responsible_person",
                        default="غير محدد"
                    )
                )

                st.write("**الموظف المسؤول عن المتابعة:**")
                st.write(
                    get_value(
                        complaint,
                        "assigned_employee",
                        default="لم يتم تحديد الموظف"
                    )
                )

            with col2:

                st.write("**رقم الشكوى:**")
                st.write(display_number)

                st.write("**التاريخ والوقت:**")
                st.write(
                    format_datetime(
                        complaint.get("created_at")
                    )
                )

                st.write("**حالة التصنيف:**")
                st.write(
                    get_value(
                        complaint,
                        "ai_status",
                        default="Manual"
                    )
                )

                st.write("**القسم الحالي:**")

                if needs_manager_review(complaint):
                    st.warning("بانتظار تحديد القسم")
                else:
                    st.success(
                        department_bilingual(
                            complaint.get("department")
                        )
                    )

            # -------------------------------------------------
            # COMPLAINT TEXT
            # -------------------------------------------------

            st.divider()

            st.markdown("### نص الشكوى")

            st.write(
                get_value(
                    complaint,
                    "complaint",
                    default="لا يوجد نص"
                )
            )

            # -------------------------------------------------
            # MANAGER NOTES
            # -------------------------------------------------

            st.divider()

            st.markdown("### ملاحظات المدير")

            manager_notes_value = get_value(
                complaint,
                "manager_notes",
                default=""
            )

            notes_input = st.text_area(
                "كتابة أو تعديل ملاحظات المدير",
                value=manager_notes_value,
                placeholder="اكتبي ملاحظاتك حول هذه الشكوى...",
                height=120,
                max_chars=1000,
                key=f"details_manager_notes_{database_id}"
            )

            if st.button(
                "حفظ ملاحظات المدير",
                key=f"save_details_notes_{database_id}",
                use_container_width=True
            ):

                try:
                    save_manager_notes(
                        client,
                        database_id,
                        notes_input
                    )

                    st.success("تم حفظ ملاحظات المدير بنجاح.")
                    st.rerun()

                except Exception as error:
                    st.error("تعذر حفظ ملاحظات المدير.")
                    st.caption(str(error))

            # -------------------------------------------------
            # IMAGE ATTACHMENT
            # -------------------------------------------------

            st.divider()

            st.markdown("### المرفق")

            image_path = complaint.get("image_path")

            if image_path:

                image_data = get_complaint_image(
                    client,
                    image_path
                )

                if image_data is not None:

                    st.image(
                        image_data,
                        caption="صورة الشكوى",
                        use_container_width=True
                    )

                else:

                    st.error("تعذر تحميل الصورة.")

            else:

                st.info(
                    "لا توجد صورة مرفقة لهذه الشكوى."
                )

        # =================================================
        # DEPARTMENT CORRECTION - AFTER ALL DETAILS
        # =================================================

        st.divider()

        with st.container(border=True):

            st.markdown(
                '<div class="section-heading">تعديل القسم</div>',
                unsafe_allow_html=True
            )

            current_department = normalize_department(
                complaint.get("department")
            )

            department_options = [
                NEEDS_REVIEW
            ] + DEPARTMENTS

            if current_department not in department_options:
                current_department = NEEDS_REVIEW

            current_index = department_options.index(
                current_department
            )

            selected_department_to_save = st.selectbox(
                "اختيار القسم الصحيح",
                department_options,
                index=current_index,
                format_func=lambda value: (
                    "بانتظار تحديد القسم"
                    if value == NEEDS_REVIEW
                    else department_bilingual(value)
                ),
                key=f"department_choice_{database_id}"
            )

            if st.button(
                "حفظ القسم",
                key=f"save_department_{database_id}",
                use_container_width=True
            ):

                if selected_department_to_save == NEEDS_REVIEW:

                    st.warning(
                        "اختاري قسمًا من القائمة قبل الحفظ."
                    )

                else:

                    try:

                        save_department_correction(
                            client,
                            database_id,
                            selected_department_to_save
                        )

                        st.success("تم حفظ القسم بنجاح.")
                        st.rerun()

                    except Exception as error:

                        st.error("تعذر حفظ القسم.")
                        st.caption(str(error))

    else:

        st.info("لا توجد شكاوى.")
# =================================================
    # ARCHIVE / START A NEW MONTH
    # =================================================

    st.divider()

    with st.container(border=True):

        st.html("""
<div style="text-align:center; padding:18px 10px 12px;">
    <div style="
        color:#18324B;
        font-size:25px;
        font-weight:800;
    ">
        أرشفة الشكاوى
    </div>
    <div style="
        color:#B18B52;
        font-size:14px;
        font-weight:600;
        margin-top:10px;
    ">
        حفظ سجلات الشهر الحالي والاستعداد لشهر جديد
    </div>
</div>
""")

        st.write("")

        archive_col1, archive_col2, archive_col3 = st.columns(
            [1, 2, 1]
        )

        with archive_col2:
            if st.button(
                "أرشفة الشكاوى وبدء شهر جديد",
                key="open_archive_confirmation_main",
                use_container_width=True,
                type="primary"
            ):
                st.session_state["confirm_archive_month"] = True
                st.rerun()

        if st.session_state.get("confirm_archive_month", False):

            st.divider()

            st.warning(
                "هل أنت متأكدة من أرشفة جميع الشكاوى الحالية؟ "
                "سيتم نقلها إلى جدول الأرشيف وإفراغ جدول الشكاوى "
                "ليكون جاهزًا للشهر الجديد."
            )

            confirm_col, cancel_col = st.columns(2)

            with confirm_col:
                if st.button(
                    "تأكيد الأرشفة",
                    key="confirm_archive_now_main",
                    use_container_width=True,
                    type="primary"
                ):
                    try:
                        with st.spinner("جاري أرشفة الشكاوى..."):
                            archived_total = archive_all_complaints(client)

                        st.session_state["confirm_archive_month"] = False

                        st.success(
                            f"تمت أرشفة {archived_total} شكوى بنجاح."
                        )
                        st.rerun()

                    except Exception as error:
                        st.error("تعذرت أرشفة الشكاوى.")
                        st.caption(str(error))

            with cancel_col:
                if st.button(
                    "إلغاء",
                    key="cancel_archive_now_main",
                    use_container_width=True
                ):
                    st.session_state["confirm_archive_month"] = False
                    st.rerun()
    # =================================================
    # EXCEL EXPORT
    # =================================================

    st.divider()

    st.markdown("""
        <div class="section-heading">
            Export Reports | تصدير التقارير
        </div>
    """, unsafe_allow_html=True)

    if complaints:

        try:

            excel_data = create_excel_report(
                complaints
            )

            st.download_button(

                label="تحميل تقرير Excel",

                data=excel_data,

                file_name="Al_Shohada_Complaints.xlsx",

                mime=(
                    "application/vnd.openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),

                use_container_width=True
            )

        except Exception as error:

            st.error(
                "تعذر إنشاء ملف Excel."
            )

            st.caption(str(error))

    else:

        st.info(
            "لا توجد بيانات للتصدير."
        )


# =====================================================
# 16. RUN APPLICATION
# =====================================================

if (
    not st.session_state.get("access_token")
    or not st.session_state.get("refresh_token")
):

    authenticated_client = login_page()

else:

    authenticated_client = get_authenticated_client()

    if authenticated_client is None:
        authenticated_client = login_page()

dashboard(authenticated_client)
