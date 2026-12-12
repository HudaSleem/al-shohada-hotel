import streamlit as st
import pandas as pd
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

BUCKET_NAME = "complaint-images"
SAUDI_TIMEZONE = ZoneInfo("Asia/Riyadh")

DEPARTMENT_NAMES = {
    "Food and Beverage": "الأغذية والمشروبات",
    "Housekeeping": "التدبير المنزلي",
    "Maintenance": "الصيانة",
    "Reception": "الاستقبال",
    "Room Service": "الإشراف الداخلي",
    "Telephone and Central": "السنترال والاتصالات",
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
        #F8F5EF 0%,
        #EAE2D5 55%,
        #F5F0E7 100%
    );
    
.block-container {
    max-width: 1500px;
    padding-top: 3.5rem !important;
    padding-bottom: 2rem;
}

.hotel-title {
    text-align: center;
    color: #18324B;
    font-size: 35px;
    font-weight: 800;
    letter-spacing: 2px;
}

.hotel-subtitle {
    text-align: center;
    color: #B18B52;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 3px;
    margin-bottom: 18px;
}

.page-title {
    text-align: center;
    color: #18324B;
    font-size: 21px;
    font-weight: 800;
    margin-top: 12px;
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
        #F8F2E8 100%
    ) !important;
    border: 1px solid #D8C39B !important;
    border-radius: 19px !important;
    padding: 24px 22px !important;
    min-height: 125px;
    box-shadow: 0 5px 16px rgba(24, 50, 75, 0.08);
}

div[data-testid="stMetricLabel"] {
    color: #C49A45 !important;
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

hr {
    border-color: #D9CBB4 !important;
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

    client = get_supabase()

    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")

    if not access_token or not refresh_token:
        return None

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
# 4. DEPARTMENT HELPERS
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

    return DEPARTMENT_NAMES.get(
        department,
        "الخدمات الأخرى"
    )


def department_bilingual(value):

    department = normalize_department(value)

    return (
        f"{department} | "
        f"{department_arabic(department)}"
    )


def get_value(record, *keys, default=""):

    for key in keys:
        value = record.get(key)

        if value is not None and str(value).strip():
            return value

    return default


# =====================================================
# 5. COMPLAINT NUMBERING
# =====================================================

def assign_display_numbers(complaints):

    # ترتيب السجلات من الأقدم إلى الأحدث
    chronological = sorted(
        complaints,
        key=lambda item: int(item.get("id") or 0)
    )

    # رقم عرض متسلسل، لا يغير id الأصلي في Supabase
    for number, complaint in enumerate(
        chronological,
        start=1
    ):
        complaint["_display_number"] = number

    # عرض الأحدث أولاً في لوحة المدير
    chronological.reverse()

    return chronological


# =====================================================
# 6. LOGIN
# =====================================================

def login_page():

    from pathlib import Path

    import base64

    logo_path = Path(__file__).resolve().parent / "logo.png"

if logo_path.exists():
    _, logo_col, _ = st.columns([1, 2, 1])

    with logo_col:
        st.image(
            str(logo_path),
            width=300
        )
else:
    st.error("لم يتم العثور على ملف logo.png")

            f"""

            <div style="text-align:center; margin-bottom:15px;">

                <img

                    src="data:image/png;base64,{logo_base64}"

                    style="width:300px; max-width:85%; height:auto; object-fit:contain;"

                >

            </div>

            """,

            unsafe_allow_html=True

        )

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

    left, center, right = st.columns([1, 1.4, 1])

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

        if st.button(

            "LOGIN | تسجيل الدخول",

            use_container_width=True

        ):

            if not email.strip() or not password:

                st.warning("فضلاً أدخل البريد الإلكتروني وكلمة المرور.")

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

                st.success("تم تسجيل الدخول بنجاح.")

                st.rerun()

            except Exception:

                st.error(

                    "تعذر تسجيل الدخول. تأكد من البريد الإلكتروني وكلمة المرور."

                )
# =====================================================
# 7. LOAD COMPLAINTS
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
# 8. AI CLASSIFICATION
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
        or ai_status in (
            "pending",
            "failed"
        )
    )


def analyze_pending_complaints(client, complaints):

    pending = [
        complaint
        for complaint in complaints
        if is_pending_ai(complaint)
    ]

    if not pending:
        st.info(
            "لا توجد شكاوى بانتظار تحديد القسم."
        )
        return

    progress = st.progress(0)
    message = st.empty()

    completed = 0
    failed = 0

    for index, complaint in enumerate(pending):

        database_id = complaint.get("id")
        display_number = complaint.get("_display_number", "?")

        complaint_text = complaint.get("complaint") or ""
        language = complaint.get("language") or "Arabic"

        message.info(
            f"جاري تحديد قسم الشكوى رقم {display_number}..."
        )

        try:

            client.table("complaints").update({
                "ai_status": "Processing"
            }).eq(
                "id",
                database_id
            ).execute()

            department = classify_department(
                complaint_text,
                language
            )

            department = normalize_department(
                department
            )

            client.table("complaints").update({
                "department": department,
                "ai_status": "Completed",
                "analysis_error": None
            }).eq(
                "id",
                database_id
            ).execute()

            completed += 1

        except Exception as error:

            failed += 1

            try:
                client.table("complaints").update({
                    "ai_status": "Failed",
                    "analysis_error": str(error)[:500]
                }).eq(
                    "id",
                    database_id
                ).execute()

            except Exception:
                pass

        progress.progress(
            (index + 1) / len(pending)
        )

    message.empty()
    progress.empty()

    if failed == 0:
        st.success(
            f"اكتمل تحديد القسم بنجاح لـ {completed} شكوى."
        )
    else:
        st.warning(
            f"تم تحليل {completed} شكوى، "
            f"وتعذر تحليل {failed} شكوى."
        )

    st.rerun()


# =====================================================
# 9. DATE FORMAT - SAUDI TIME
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

        dt = dt.astimezone(
            SAUDI_TIMEZONE
        )

        return dt.strftime(
            "%d/%m/%Y - %I:%M %p"
        )

    except Exception:
        return str(value)


# =====================================================
# 10. PRIVATE STORAGE IMAGES
# =====================================================

def get_signed_image_url(client, image_path):

    if not image_path:
        return None

    image_path = str(image_path).strip()

    if image_path.startswith("http://") or image_path.startswith("https://"):
        return image_path

    try:

        response = client.storage.from_(
            BUCKET_NAME
        ).create_signed_url(
            image_path,
            3600
        )

        if isinstance(response, dict):
            return (
                response.get("signedURL")
                or response.get("signedUrl")
                or response.get("signed_url")
            )

        return None

    except Exception:
        return None


# =====================================================
# 11. EXCEL EXPORT
# =====================================================

def create_excel_report(complaints):

    export_rows = []

    # استخدام رقم العرض نفسه الموجود في لوحة المدير
    for complaint in complaints:

        department = complaint.get("department")

        if is_pending_ai(complaint):
            department_export = "بانتظار التحليل"

        else:
            normalized = normalize_department(
                department
            )

            if complaint.get("language") in (
                "Arabic",
                "العربية"
            ):
                department_export = department_arabic(
                    normalized
                )
            else:
                department_export = normalized

        export_rows.append({

            "رقم الشكوى / Complaint ID":
                complaint.get("_display_number"),

            "اسم النزيل / Guest Name":
                get_value(
                    complaint,
                    "guest_name"
                ),

            "رقم الغرفة / Room":
                get_value(
                    complaint,
                    "room_number",
                    "room"
                ),

            "رقم الهاتف / Mobile":
                get_value(
                    complaint,
                    "mobile"
                ),

            "التاريخ والوقت / Date & Time":
                format_datetime(
                    complaint.get("created_at")
                ),

            "الشكوى / Complaint":
                get_value(
                    complaint,
                    "complaint"
                ),

            "القسم / Department":
                department_export,

            "الموظف المذكور / Reported Employee":
                get_value(
                    complaint,
                    "responsible_person"
                ),

            "ملاحظات المدير / Manager Notes":
                get_value(
                    complaint,
                    "manager_notes"
                ),

            "حالة تحليل القسم / AI Status":
                get_value(
                    complaint,
                    "ai_status",
                    default="Pending"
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
            sheet_name="Complaints"
        )

        ws = writer.sheets["Complaints"]

        white = "FFFFFF"
        navy = "18324B"
        gold = "C5A46D"
        beige = "F7F3EA"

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
                        fgColor=beige
                    )

            ws.row_dimensions[
                row[0].row
            ].height = 55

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
            "J": 22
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
# 12. DASHBOARD
# =====================================================

def dashboard(client):

    st.markdown(
        '<div class="hotel-title">AL SHOHADA HOTEL</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="hotel-subtitle">'
        'BY PALM RICH | MAKKAH'
        '</div>',
        unsafe_allow_html=True
    )

    st.markdown("""
        <div class="page-title">
            Manager Dashboard | لوحة تحكم المدير
        </div>
        <div class="page-title-line"></div>
    """, unsafe_allow_html=True)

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

    if st.sidebar.button(
        "Logout | تسجيل الخروج",
        use_container_width=True
    ):

        try:
            client.auth.sign_out()
        except Exception:
            pass

        st.session_state.pop(
            "access_token",
            None
        )

        st.session_state.pop(
            "refresh_token",
            None
        )

        st.rerun()

    # LOAD DATA

    try:

        complaints = load_complaints(client)

        # ترقيم الشكاوى من 1 حسب ترتيب إنشائها
        complaints = assign_display_numbers(
            complaints
        )

    except Exception as error:

        st.error(
            "تعذر تحميل الشكاوى من Supabase."
        )

        st.caption(str(error))
        st.stop()

    # =================================================
    # AI ANALYSIS SECTION
    # =================================================

    pending_count = sum(
        1
        for complaint in complaints
        if is_pending_ai(complaint)
    )

    st.markdown("""
        <div class="section-heading">
            AI Department Classification |
            تحديد القسم بالذكاء الاصطناعي
        </div>
    """, unsafe_allow_html=True)

    col_ai1, col_ai2 = st.columns([2, 1])

    with col_ai1:

        st.info(
            f"عدد الشكاوى التي تحتاج إلى تحديد القسم: "
            f"{pending_count}"
        )

    with col_ai2:

        if st.button(
            "Analyze Pending Complaints | تحليل الشكاوى",
            use_container_width=True,
            disabled=(pending_count == 0)
        ):

            analyze_pending_complaints(
                client,
                complaints
            )

    st.caption(
        "اضغطي زر تحليل الشكاوى لبدء تحديد الأقسام "
        "للشكاوى التي ما زالت بانتظار التحليل."
    )

    st.divider()

    # =================================================
    # OVERVIEW
    # =================================================

    st.markdown("""
        <div class="section-heading">
            Complaints Overview | نظرة عامة على الشكاوى
        </div>
    """, unsafe_allow_html=True)

    total = len(complaints)

    department_counts = {
        department: 0
        for department in DEPARTMENTS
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
        top_count = 0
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

    # =================================================
    # DEPARTMENT STATISTICS
    # =================================================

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
                if classified_total
                else 0
            )

            stats_data.append({

                "Department | القسم":
                    department_bilingual(department),

                "Complaints | عدد الشكاوى":
                    count,

                "Percentage | النسبة":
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

    # =================================================
    # COMPLAINT RECORDS
    # =================================================

    st.markdown("""
        <div class="section-heading">
            Complaints Records | سجل الشكاوى
        </div>
    """, unsafe_allow_html=True)

    search = st.text_input(
        "Search | البحث",
        placeholder=(
            "Guest name, room number, mobile or complaint..."
        )
    )

    available_departments = sorted({
        normalize_department(
            complaint.get("department")
        )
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
            else normalize_department(
                complaint.get("department")
            )
        )

        if selected_department != "All":

            if current_department != selected_department:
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
                    get_value(
                        complaint,
                        "complaint_ref"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "guest_name"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "room_number",
                        "room"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "mobile"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "complaint"
                    )
                ),

                str(
                    get_value(
                        complaint,
                        "responsible_person"
                    )
                ),

                str(current_department),

                str(
                    department_arabic(
                        current_department
                    )
                )

            ]).lower()

            if search.strip().lower() not in search_text:
                continue

        filtered.append(complaint)

    st.caption(
        f"Showing {len(filtered)} of {total} complaints"
    )

    # =================================================
    # COMPLAINT TABLE
    # =================================================

    if filtered:

        table_data = []

        for complaint in filtered:

            if is_pending_ai(complaint):

                department_display = (
                    "بانتظار التحليل"
                    if complaint.get("language") in (
                        "Arabic",
                        "العربية"
                    )
                    else "Pending AI Analysis"
                )

            else:

                department = normalize_department(
                    complaint.get("department")
                )

                department_display = (
                    department_arabic(department)
                    if complaint.get("language") in (
                        "Arabic",
                        "العربية"
                    )
                    else department
                )

            table_data.append({

                "Complaint ID | رقم الشكوى":
                    complaint.get("_display_number"),

                "Guest Name | اسم النزيل":
                    get_value(
                        complaint,
                        "guest_name"
                    ),

                "Room | رقم الغرفة":
                    get_value(
                        complaint,
                        "room_number",
                        "room"
                    ),

                "Mobile | رقم الهاتف":
                    get_value(
                        complaint,
                        "mobile"
                    ),

                "Date & Time | التاريخ":
                    format_datetime(
                        complaint.get("created_at")
                    ),

                "Complaint | الشكوى":
                    get_value(
                        complaint,
                        "complaint"
                    ),

                "Department | القسم":
                    department_display,

                "AI Status | حالة التحليل":
                    get_value(
                        complaint,
                        "ai_status",
                        default="Pending"
                    ),

                "Reported Employee | الموظف المذكور":
                    get_value(
                        complaint,
                        "responsible_person"
                    )

            })

        st.dataframe(
            pd.DataFrame(table_data),
            use_container_width=True,
            hide_index=True,
            height=500
        )

        # =================================================
        # COMPLAINT DETAILS AND IMAGES
        # =================================================

        st.markdown(
            "### Complaint Details | تفاصيل الشكاوى"
        )

        for complaint in filtered:

            database_id = complaint.get("id")
            display_number = complaint.get(
                "_display_number",
                database_id
            )

            guest_name = get_value(
                complaint,
                "guest_name",
                default="Guest"
            )

            with st.expander(
                f"Complaint #{display_number} — {guest_name}"
            ):

                st.write(
                    "**Complaint ID | رقم الشكوى:**",
                    display_number
                )

                st.write(
                    "**Guest Name | اسم النزيل:**",
                    guest_name
                )

                st.write(
                    "**Room | رقم الغرفة:**",
                    get_value(
                        complaint,
                        "room_number",
                        "room"
                    )
                )

                st.write(
                    "**Mobile | رقم الهاتف:**",
                    get_value(
                        complaint,
                        "mobile"
                    )
                )

                st.write(
                    "**Date | التاريخ:**",
                    format_datetime(
                        complaint.get("created_at")
                    )
                )

                st.write(
                    "**Complaint | نص الشكوى:**"
                )

                st.write(
                    get_value(
                        complaint,
                        "complaint",
                        default="لا يوجد نص"
                    )
                )

                if is_pending_ai(complaint):

                    st.warning(
                        "القسم لم يتم تحديده بعد."
                    )

                else:

                    st.write(
                        "**Department | القسم:**",
                        department_bilingual(
                            complaint.get("department")
                        )
                    )

                st.write(
                    "**Reported Employee | الموظف المذكور:**",
                    get_value(
                        complaint,
                        "responsible_person",
                        default="غير محدد"
                    )
                )

                st.write(
                    "**Manager Notes | ملاحظات المدير:**",
                    get_value(
                        complaint,
                        "manager_notes",
                        default="لا توجد ملاحظات"
                    )
                )

                image_path = complaint.get(
                    "image_path"
                )

                if image_path:

                    image_url = get_signed_image_url(
                        client,
                        image_path
                    )

                    if image_url:

                        st.image(
                            image_url,
                            caption=(
                                "Complaint Attachment | صورة الشكوى"
                            ),
                            use_container_width=True
                        )

                    else:

                        st.warning(
                            "تعذر تحميل الصورة المرفقة."
                        )

    else:

        st.info(
            "No complaints found | لا توجد شكاوى."
        )

    st.divider()

    # =================================================
    # EXPORT
    # =================================================

    st.markdown("""
        <div class="section-heading">
            Export Reports | تصدير التقارير
        </div>
    """, unsafe_allow_html=True)

    if complaints:

        excel_data = create_excel_report(
            complaints
        )

        st.download_button(
            label=(
                "DOWNLOAD EXCEL REPORT | "
                "تحميل تقرير Excel"
            ),
            data=excel_data,
            file_name="Al_Shohada_Complaints.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            use_container_width=True
        )

    else:

        st.info(
            "No records to export | لا توجد بيانات للتصدير."
        )


# =====================================================
# 13. RUN APPLICATION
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

        dashboard(
            authenticated_client
        )
