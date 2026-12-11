import streamlit as st
import sqlite3
import pandas as pd
import base64
from io import BytesIO
from pathlib import Path
from datetime import datetime
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from html import escape

from ai_service import start_worker


# =====================================================
# 1. APP SETTINGS
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "complaints.db"
LOGO_PATH = BASE_DIR / "logo.png"

st.set_page_config(
    page_title="Al Shohada Hotel | Manager Dashboard",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. DEPARTMENT NAMES
# =====================================================

DEPARTMENT_NAMES = {
    "Food and Beverage": "الأغذية والمشروبات",
    "Housekeeping": "التدبير المنزلي",
    "Maintenance": "الصيانة",
    "Reception": "الاستقبال",
    "Room Service": "الإشراف الداخلي",
    "Operator": "السنترال والاتصالات",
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


# =====================================================
# 3. DEPARTMENT NORMALIZATION
# =====================================================

def normalize_department(value):

    if value is None or not str(value).strip():
        return "Other Services"

    text = str(value).strip().lower()

    aliases = {
        "food and beverage": "Food and Beverage",
        "food & beverage": "Food and Beverage",
        "food and beverage department": "Food and Beverage",
        "f&b": "Food and Beverage",
        "f and b": "Food and Beverage",
        "الأغذية والمشروبات": "Food and Beverage",
        "الاغذية والمشروبات": "Food and Beverage",
        "البوفيه والمطاعم": "Food and Beverage",
        "البوفيه": "Food and Beverage",
        "المطاعم": "Food and Beverage",

        "housekeeping": "Housekeeping",
        "housekeeping department": "Housekeeping",
        "التدبير المنزلي": "Housekeeping",
        "النظافة": "Housekeeping",

        "maintenance": "Maintenance",
        "maintenance department": "Maintenance",
        "الصيانة": "Maintenance",

        "reception": "Reception",
        "reception department": "Reception",
        "الاستقبال": "Reception",

        "room service": "Room Service",
        "room service department": "Room Service",
        "خدمة الغرف": "Room Service",
        "الإشراف الداخلي": "Room Service",
        "الاشراف الداخلي": "Room Service",

        "operator": "Operator",
        "operator department": "Operator",
        "telephone and central": "Operator",
        "telephone": "Operator",
        "central": "Operator",
        "السنترال": "Operator",
        "الاتصالات": "Operator",
        "السنترال والاتصالات": "Operator",

        "bell desk": "Bell Desk",
        "bell desk department": "Bell Desk",
        "حمل الحقائب": "Bell Desk",

        "security": "Security",
        "security department": "Security",
        "الأمن والسلامة": "Security",
        "الامن والسلامة": "Security",

        "laundry": "Laundry",
        "laundry department": "Laundry",
        "المغسلة": "Laundry",

        "information technology": "Information Technology",
        "information technology department": "Information Technology",
        "it": "Information Technology",
        "تقنية المعلومات": "Information Technology",

        "parking": "Parking",
        "parking department": "Parking",
        "مواقف السيارات": "Parking",

        "guest relations": "Guest Relations",
        "guest relations department": "Guest Relations",
        "علاقات النزلاء": "Guest Relations",

        "reservations": "Reservations",
        "reservations department": "Reservations",
        "الحجوزات": "Reservations",

        "public areas": "Public Areas",
        "public areas department": "Public Areas",
        "المرافق العامة": "Public Areas",

        "other services": "Other Services",
        "other services department": "Other Services",
        "other": "Other Services",
        "خدمات أخرى": "Other Services",
        "خدمات اخرى": "Other Services",
        "الخدمات الأخرى": "Other Services",
        "الخدمات الاخرى": "Other Services",
        "غير محدد": "Other Services",
        "غير مصنف": "Other Services",
        "unclassified": "Other Services",
        "unknown": "Other Services"
    }

    parts = [part.strip() for part in text.split("|")]

    for part in parts:

        key = " ".join(part.split())
        key = key.replace("قسم ", "").strip()
        key = key.replace(" department", "").strip()

        if key in aliases:
            return aliases[key]

    return "Other Services"


def department_arabic(value):

    department = normalize_department(value)

    return DEPARTMENT_NAMES.get(
        department,
        "الخدمات الأخرى"
    )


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
# 4. PAGE DESIGN + ANIMATIONS
# =====================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;600;700;800&display=swap');


/* ================= GENERAL ================= */

html, body, [class*="css"] {
    font-family: 'Tajawal', sans-serif !important;
}

.stApp {
    background: linear-gradient(
        135deg,
        #F8F5EF 0%,
        #EAE2D5 55%,
        #F5F0E7 100%
    );
}

.block-container {
    max-width: 1500px;
    padding-top: 1.2rem;
    padding-bottom: 2rem;
    animation: pageEnter 0.9s ease-out both;
}


/* ================= ENTRANCE ANIMATION ================= */

@keyframes pageEnter {
    from {
        opacity: 0;
        transform: translateY(18px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes logoEnter {
    from {
        opacity: 0;
        transform: translateY(-15px) scale(0.96);
    }
    to {
        opacity: 1;
        transform: translateY(0) scale(1);
    }
}

@keyframes cardEnter {
    from {
        opacity: 0;
        transform: translateY(22px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@keyframes titleEnter {
    from {
        opacity: 0;
        transform: translateY(12px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.logo-container {
    margin-top: 35px;
    margin-bottom: 12px;
    animation: logoEnter 1s ease-out both;
}

.hotel-title {
    text-align: center;
    color: #18324B;
    font-size: 35px;
    font-weight: 800;
    letter-spacing: 2px;
    animation: titleEnter 1s ease-out both;
}

.hotel-subtitle {
    text-align: center;
    color: #B18B52;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
    margin-bottom: 18px;
    animation: titleEnter 1.15s ease-out both;
}

.page-title {
    text-align: center;
    color: #18324B;
    font-size: 21px;
    font-weight: 800;
    margin-top: 12px;
    margin-bottom: 5px;
    animation: titleEnter 1.2s ease-out both;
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


/* ================= SECTION TITLES ================= */

.section-heading {
    color: #18324B;
    font-size: 22px;
    font-weight: 800;
    margin-top: 12px;
    margin-bottom: 22px;
    text-align: center;
    width: 100%;
    animation: titleEnter 0.8s ease-out both;
}


/* ================= FOUR OVERVIEW CARDS ================= */

div[data-testid="stMetric"] {
    background: linear-gradient(
        145deg,
        #FFFFFF 0%,
        #F8F2E8 100%
    ) !important;

    border: 1px solid #D8C39B !important;
    border-radius: 19px !important;

    padding: 24px 22px !important;
    min-height: 135px;

    box-shadow:
        0 5px 16px rgba(24, 50, 75, 0.08),
        inset 0 1px 0 rgba(255,255,255,0.8);

    animation: cardEnter 0.85s ease-out both;
    transition: all 0.3s ease;
}

/* Staggered card entrance */

div[data-testid="stMetric"]:nth-of-type(1) {
    animation-delay: 0.12s;
}

div[data-testid="stMetric"]:nth-of-type(2) {
    animation-delay: 0.25s;
}

div[data-testid="stMetric"]:nth-of-type(3) {
    animation-delay: 0.38s;
}

div[data-testid="stMetric"]:nth-of-type(4) {
    animation-delay: 0.51s;
}

/* Card hover */

div[data-testid="stMetric"]:hover {
    transform: translateY(-5px);
    border-color: #B18B52 !important;

    box-shadow:
        0 10px 23px rgba(24, 50, 75, 0.13);
}

/* Metric labels */

/* عناوين المربعات */
div[data-testid="stMetricLabel"] {
    color: #C49A45 !important;
    font-family: 'Tajawal', sans-serif !important;
    font-size: 20px !important;
    font-weight: 800 !important;
    margin-bottom: 10px !important;
}

/* الأرقام والنصوص تحت العناوين */
div[data-testid="stMetricValue"] {
    color: #18324B !important;
    font-family: 'Tajawal', sans-serif !important;
    font-size: 29px !important;
    font-weight: 800 !important;
    letter-spacing: 0.3px;
}

/* Metric supporting text */

div[data-testid="stMetricDelta"] {
    color: #71806F !important;
    font-family: 'Tajawal', sans-serif !important;
}


/* ================= BUTTONS ================= */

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
    transition: all 0.25s ease;
}

.stButton button:hover,
.stDownloadButton button:hover {
    background: linear-gradient(
        135deg,
        #B18B52,
        #D1B77F
    );

    color: #18324B;
    transform: translateY(-2px);
    box-shadow: 0 5px 13px rgba(24,50,75,0.15);
}


/* ================= SIDEBAR ================= */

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


/* ================= TABLE ================= */

div[data-testid="stDataFrame"] {
    border: 1px solid #D8C7A6;
    border-radius: 13px;
    overflow: hidden;
    box-shadow: 0 4px 12px rgba(24,50,75,0.06);
}


/* ================= INPUTS ================= */

.stTextInput label,
.stSelectbox label {
    color: #18324B !important;
    font-family: 'Tajawal', sans-serif !important;
    font-weight: 700 !important;
}

.stTextInput input,
.stSelectbox div,
.stTextArea textarea {
    font-family: 'Tajawal', sans-serif !important;
    border-radius: 10px !important;
}


/* ================= CAPTION ================= */

.stCaption,
div[data-testid="stCaptionContainer"] {
    color: #8A795F !important;
    font-family: 'Tajawal', sans-serif !important;
}


/* ================= DIVIDER ================= */

hr {
    border-color: #D9CBB4 !important;
}


/* ================= MOBILE ================= */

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

    div[data-testid="stMetric"] {
        padding: 17px 14px !important;
        min-height: 115px;
    }

    div[data-testid="stMetricLabel"] {
        font-size: 14px !important;
    }

    div[data-testid="stMetricValue"] {
        font-size: 27px !important;
    }
}


/* ================= REDUCED MOTION ================= */

@media (prefers-reduced-motion: reduce) {

    .block-container,
    .logo-container,
    .hotel-title,
    .hotel-subtitle,
    .page-title,
    .section-heading,
    div[data-testid="stMetric"] {
        animation: none !important;
    }

    div[data-testid="stMetric"],
    .stButton button,
    .stDownloadButton button {
        transition: none !important;
    }
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 5. DATABASE
# =====================================================

def get_connection():

    conn = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )

    conn.row_factory = sqlite3.Row

    return conn


def initialize_database():

    conn = get_connection()

    try:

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
                assigned_to TEXT,
                manager_notes TEXT,
                complaint_ref TEXT,
                image_path TEXT,
                responsible_person TEXT
            )
        """)

        existing_columns = {
            row["name"]
            for row in conn.execute(
                "PRAGMA table_info(complaints)"
            )
        }

        required_columns = {
            "created_at": "TEXT",
            "guest_name": "TEXT",
            "mobile": "TEXT",
            "room": "TEXT",
            "room_number": "TEXT",
            "language": "TEXT",
            "complaint": "TEXT",
            "department": "TEXT",
            "assigned_to": "TEXT",
            "manager_notes": "TEXT",
            "complaint_ref": "TEXT",
            "image_path": "TEXT",
            "ai_status": "TEXT DEFAULT 'Pending'",
            "responsible_person": "TEXT"
        }

        for column, data_type in required_columns.items():

            if column not in existing_columns:

                conn.execute(
                    f"ALTER TABLE complaints ADD COLUMN {column} {data_type}"
                )

        conn.commit()

    finally:
        conn.close()


initialize_database()

# Start AI worker
start_worker(DB_PATH)


# =====================================================
# 6. HOTEL LOGO
# =====================================================

def show_logo(width=290):

    if LOGO_PATH.exists():

        encoded = base64.b64encode(
            LOGO_PATH.read_bytes()
        ).decode("utf-8")

        st.markdown(
            f"""
            <div class="logo-container" style="
                width:100%;
                display:flex;
                justify-content:center;
                align-items:center;
            ">
                <img
                    src="data:image/png;base64,{encoded}"
                    style="
                        width:{width}px;
                        height:auto;
                        display:block;
                        object-fit:contain;
                    "
                >
            </div>
            """,
            unsafe_allow_html=True
        )


# =====================================================
# 7. DEPARTMENT STATISTICS
# =====================================================

def get_department_counts(complaints):

    counts = {
        department: 0
        for department in DEPARTMENT_NAMES
    }

    for complaint in complaints:

        department_value = complaint.get("department")

        if not department_value:
            continue

        if str(department_value).strip() == "Pending AI Analysis":
            continue

        department = normalize_department(department_value)

        counts[department] += 1

    return counts


# =====================================================
# 8. LOAD DATA
# =====================================================

def load_complaints():

    conn = get_connection()

    try:

        rows = conn.execute(
            "SELECT * FROM complaints ORDER BY id DESC"
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


def format_datetime(value):

    if not value:
        return "غير متوفر"

    try:

        dt = datetime.fromisoformat(
            str(value).strip()
        )

        return dt.strftime("%d/%m/%Y - %I:%M %p")

    except (ValueError, TypeError):

        return str(value)


def get_image_data_uri(image_path):

    if not image_path:
        return None

    path = Path(image_path)

    if not path.exists():
        return None

    extension = path.suffix.lower()

    if extension == ".png":
        mime_type = "image/png"

    elif extension in (".jpg", ".jpeg"):
        mime_type = "image/jpeg"

    else:
        return None

    try:

        encoded = base64.b64encode(
            path.read_bytes()
        ).decode("utf-8")

        return f"data:{mime_type};base64,{encoded}"

    except OSError:

        return None


# =====================================================
# 9. DASHBOARD
# =====================================================

def dashboard():

    # HOTEL HEADER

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

    st.sidebar.subheader(
        "Manager Dashboard | لوحة المدير"
    )

    st.sidebar.divider()

    if st.sidebar.button(
        "Refresh Data | تحديث البيانات",
        use_container_width=True
    ):

        st.rerun()


    # LOAD DATA

    complaints = load_complaints()


    # =================================================
    # OVERVIEW - FOUR CARDS IN TWO ROWS
    # =================================================

    st.markdown("""
        <div class="section-heading">
            Complaints Overview | نظرة عامة على الشكاوى
        </div>
    """, unsafe_allow_html=True)

    total = len(complaints)

    department_counts = get_department_counts(
        complaints
    )

    classified_counts = {
        department: count
        for department, count in department_counts.items()
        if count > 0
    }

    if classified_counts:

        top_department, top_count = max(
            classified_counts.items(),
            key=lambda item: item[1]
        )

        top_department_name = department_arabic(
            top_department
        )

        classified_total = sum(
            classified_counts.values()
        )

        top_percentage = (
            top_count / classified_total * 100
            if classified_total
            else 0
        )

    else:

        top_department_name = "لا توجد بيانات"
        top_count = 0
        top_percentage = 0


    # FIRST ROW

    col1, col2 = st.columns(2, gap="medium")

    with col1:

        st.metric(
            "Total Complaints | إجمالي الشكاوى",
            total
        )

    with col2:

        st.metric(
            "Top Department | القسم الأكثر استقبالاً",
            top_department_name
        )


    # SECOND ROW

    col3, col4 = st.columns(2, gap="medium")

    with col3:

        st.metric(
            "Complaints | عدد الشكاوى",
            top_count
        )

    with col4:

        st.metric(
            "Percentage | النسبة المئوية",
            f"{top_percentage:.1f}%"
        )


    st.divider()


    # =================================================
    # COMPLAINT RECORDS
    # =================================================

    st.markdown("""
        <div class="section-heading">
            Complaints Records | سجل الشكاوى
        </div>
    """, unsafe_allow_html=True)


    # SEARCH

    search = st.text_input(
        "Search | البحث",
        placeholder="Guest name, room number, employee name or complaint ID..."
    )


    # DEPARTMENT FILTER

    departments = sorted({
        normalize_department(c.get("department"))
        for c in complaints
        if c.get("department")
        and str(c.get("department")).strip()
        != "Pending AI Analysis"
    })

    selected_department = st.selectbox(
        "Filter by Department | تصفية حسب القسم",
        ["All"] + departments,
        format_func=lambda value: (
            "All | الكل"
            if value == "All"
            else department_bilingual(value)
        )
    )


    # FILTER DATA

    filtered = []

    for c in complaints:

        current_department = normalize_department(
            c.get("department")
        )

        if selected_department != "All":

            if current_department != selected_department:
                continue

        if search.strip():

            search_text = " ".join([
                str(c.get("id", "")),
                str(get_value(c, "complaint_ref", default="")),
                str(get_value(c, "guest_name", default="")),
                str(get_value(c, "room_number", "room", default="")),
                str(get_value(c, "mobile", default="")),
                str(get_value(c, "complaint", default="")),
                str(get_value(c, "responsible_person", default="")),
                str(get_value(c, "assigned_to", default="")),
                str(current_department),
                str(department_arabic(current_department))
            ]).lower()

            if search.strip().lower() not in search_text:
                continue

        filtered.append(c)


    st.caption(
        f"Showing {len(filtered)} of {total} complaints"
    )


    # =================================================
    # COMPLAINT TABLE
    # =================================================

    if filtered:

        table_data = []

        for c in filtered:

            department = c.get("department")

            is_arabic = c.get("language") in (
                "Arabic",
                "العربية"
            )

            if (
                not department
                or str(department).strip() == "Pending AI Analysis"
            ):

                department_display = (
                    "بانتظار التحليل"
                    if is_arabic
                    else "Pending AI Analysis"
                )

            else:

                department = normalize_department(
                    department
                )

                department_display = (
                    department_arabic(department)
                    if is_arabic
                    else department
                )


            table_data.append({

                "رقم الشكوى / Complaint ID":
                    c.get("id"),

                "اسم النزيل / Guest Name":
                    get_value(c, "guest_name", default=""),

                "رقم الغرفة / Room":
                    get_value(c, "room_number", "room", default=""),

                "رقم الهاتف / Mobile":
                    get_value(c, "mobile", default=""),

                "التاريخ والوقت / Date & Time":
                    format_datetime(c.get("created_at")),

                "الشكوى / Complaint":
                    get_value(c, "complaint", default=""),

                "صورة الشكوى / Attachment":
                    get_image_data_uri(c.get("image_path")),

                "القسم / Department":
                    department_display,

                "الموظف المذكور / Reported Employee":
                    get_value(c, "responsible_person", default="")

            })


        st.dataframe(
            pd.DataFrame(table_data),
            use_container_width=True,
            hide_index=True,
            height=500,
            column_config={

                "رقم الشكوى / Complaint ID":
                    st.column_config.NumberColumn(
                        width="small"
                    ),

                "اسم النزيل / Guest Name":
                    st.column_config.TextColumn(
                        width="medium"
                    ),

                "رقم الغرفة / Room":
                    st.column_config.TextColumn(
                        width="small"
                    ),

                "رقم الهاتف / Mobile":
                    st.column_config.TextColumn(
                        width="medium"
                    ),

                "التاريخ والوقت / Date & Time":
                    st.column_config.TextColumn(
                        width="medium"
                    ),

                "الشكوى / Complaint":
                    st.column_config.TextColumn(
                        width="large"
                    ),

                "صورة الشكوى / Attachment":
                    st.column_config.ImageColumn(
                        "صورة الشكوى",
                        width="small"
                    ),

                "القسم / Department":
                    st.column_config.TextColumn(
                        width="medium"
                    ),

                "الموظف المذكور / Reported Employee":
                    st.column_config.TextColumn(
                        width="medium"
                    )

            }
        )

    else:

        st.info(
            "No complaints found | لا توجد شكاوى"
        )


    # =================================================
    # EXPORT REPORTS - EXCEL
    # =================================================

    st.divider()

    st.markdown("""
        <div class="section-heading">
            Export Reports | تصدير التقارير
        </div>
    """, unsafe_allow_html=True)


    if complaints:

        export_rows = []

        for c in complaints:

            department = c.get("department")

            is_arabic = c.get("language") in (
                "Arabic",
                "العربية"
            )

            if (
                not department
                or str(department).strip() == "Pending AI Analysis"
            ):

                department_export = (
                    "بانتظار التحليل"
                    if is_arabic
                    else "Pending AI Analysis"
                )

            else:

                department = normalize_department(
                    department
                )

                department_export = (
                    department_arabic(department)
                    if is_arabic
                    else department
                )


            export_rows.append({

                "رقم الشكوى / Complaint ID":
                    c.get("id"),

                "اسم النزيل / Guest Name":
                    get_value(c, "guest_name", default=""),

                "رقم الغرفة / Room":
                    get_value(c, "room_number", "room", default=""),

                "رقم الهاتف / Mobile":
                    get_value(c, "mobile", default=""),

                "التاريخ والوقت / Date & Time":
                    format_datetime(c.get("created_at")),

                "الشكوى / Complaint":
                    get_value(c, "complaint", default=""),

                "الصورة المرفقة / Attachment":
                    "مرفقة" if c.get("image_path") else "لا توجد صورة",

                "القسم / Department":
                    department_export,

                "الموظف المذكور / Reported Employee":
                    get_value(c, "responsible_person", default=""),

                "ملاحظات المدير / Manager Notes":
                    get_value(c, "manager_notes", default="")

            })


        # CREATE EXCEL FILE

        df = pd.DataFrame(export_rows)

        excel_buffer = BytesIO()

        with pd.ExcelWriter(
            excel_buffer,
            engine="openpyxl"
        ) as writer:

            df.to_excel(
                writer,
                index=False,
                sheet_name="Complaints"
            )

            ws = writer.sheets["Complaints"]

            navy = "18324B"
            gold = "C5A46D"
            beige = "F7F3EA"
            white = "FFFFFF"


            # EXCEL TABLE

            excel_table = Table(
                displayName="ComplaintsTable",
                ref=ws.dimensions
            )

            table_style = TableStyleInfo(
                name="TableStyleMedium2",
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )

            excel_table.tableStyleInfo = table_style

            ws.add_table(excel_table)


            # HEADER DESIGN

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


            # DATA DESIGN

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

                    cell.border = Border(
                        bottom=Side(
                            style="thin",
                            color="E5DFD3"
                        )
                    )

                    if cell.row % 2 == 0:

                        cell.fill = PatternFill(
                            fill_type="solid",
                            fgColor=beige
                        )

                ws.row_dimensions[row[0].row].height = 55


            # COLUMN WIDTHS

            column_widths = {
                "A": 17,
                "B": 25,
                "C": 15,
                "D": 20,
                "E": 25,
                "F": 55,
                "G": 20,
                "H": 30,
                "I": 28,
                "J": 45
            }

            for column, width in column_widths.items():

                ws.column_dimensions[column].width = width


            # SHEET SETTINGS

            ws.sheet_view.rightToLeft = True

            ws.freeze_panes = "A2"

            ws.auto_filter.ref = ws.dimensions

            ws.row_dimensions[1].height = 45

            ws.sheet_view.showGridLines = False


            # PRINT SETTINGS

            ws.sheet_properties.pageSetUpPr.fitToPage = True

            ws.page_setup.fitToWidth = 1

            ws.page_setup.fitToHeight = 0

            ws.page_setup.orientation = "landscape"

            ws.page_margins.left = 0.25

            ws.page_margins.right = 0.25


        excel_buffer.seek(0)

        st.download_button(
            label="DOWNLOAD EXCEL REPORT | تحميل تقرير Excel",
            data=excel_buffer.getvalue(),
            file_name="Al_Shohada_Complaints.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            key="download_complaints_excel"
        )

    else:

        st.info(
            "No records to export | لا توجد بيانات للتصدير"
        )


# =====================================================
# 10. RUN APPLICATION
# =====================================================

dashboard()