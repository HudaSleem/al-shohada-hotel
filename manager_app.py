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
from openpyxl.drawing.image import Image as XLImage

from ai_service import classify_department

# Keep this constant here so the dashboard also works with an older ai_service.py.
NEEDS_REVIEW = "Needs Review"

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

# Database IDs remain unchanged for compatibility with old records.
# Only the displayed labels are changed.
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

# English display labels. The stored department IDs are not changed.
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
    padding-top: 2rem !important;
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

.login-panel {
    animation: fadeInUp 1s ease both;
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
    background: linear-gradient(135deg, #18324B, #254B68);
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
    background: linear-gradient(135deg, #B18B52, #D1B77F);
    color: #18324B;
}

div[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #18324B, #10283D);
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

/* Hide Streamlit header and toolbar */
header[data-testid="stHeader"],
[data-testid="stToolbar"],
[data-testid="stDecoration"],
#MainMenu {
    display: none !important;
}

/* Hide Streamlit footer and branding */
footer,
[data-testid="stStatusWidget"],
.viewerBadge_container__1QSob,
.stDeployButton {
    display: none !important;
}

/* Remove extra top space */
.block-container {
    padding-top: 1rem !important;
}

/* Hide Streamlit footer and floating controls */
footer {
    visibility: hidden !important;
    display: none !important;
}

#MainMenu {
    visibility: hidden !important;
    display: none !important;
}

div[data-testid="stStatusWidget"] {
    display: none !important;
}

div[data-testid="stDecoration"] {
    display: none !important;
}

.viewerBadge_container__1QSob {
    display: none !important;
}

.viewerBadge_link__qRIco {
    display: none !important;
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
    if value is None or not str(value).strip():
        return NEEDS_REVIEW

    text = str(value).strip().lower()

    if text in ("needs review", "need review", "review required",
                "pending ai analysis", "بانتظار التحليل", "بحاجة للمراجعة"):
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

    return DEPARTMENT_NAMES.get(department, "الخدمات الأخرى")


def department_english(value):
    department = normalize_department(value)

    if department == NEEDS_REVIEW:
        return "Needs Review"

    return DEPARTMENT_ENGLISH_NAMES.get(department, "Other Services")


def department_bilingual(value):
    department = normalize_department(value)

    if department == NEEDS_REVIEW:
        return "بانتظار تحديد القسم"

    return (
        f"{department_english(department)} | "
        f"{department_arabic(department)}"
    )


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
        '<div class="page-title">تسجيل الدخول إلى لوحة التحكم</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="page-title-line"></div>',
        unsafe_allow_html=True
    )

    _, center, _ = st.columns([1, 2.4, 1])

    with center:
        email = st.text_input(
            "البريد الإلكتروني",
            placeholder="يرجى إدخال البريد الإلكتروني"
        )

        password = st.text_input(
            "كلمة المرور",
            type="password",
            placeholder="يرجى إدخال كلمة المرور"
        )

        if st.button("تسجيل الدخول", use_container_width=True):
            if not email.strip() or not password:
                st.warning("يرجى إدخال البريد الإلكتروني وكلمة المرور.")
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
                st.session_state["auto_attempted_ids_v2"] = set()

                st.success("تم تسجيل الدخول بنجاح.")
                st.rerun()

            except Exception as error:
                st.error(
                    "تعذر تسجيل الدخول. يرجى التحقق من البريد الإلكتروني وكلمة المرور."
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
# 9. AI STATUS / REVIEW STATUS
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


def needs_manager_review(complaint):
    if is_pending_ai(complaint):
        return True

    return normalize_department(
        complaint.get("department")
    ) == NEEDS_REVIEW


def ai_status_arabic(value):
    status = str(value or "").strip().lower()
    labels = {
        "pending": "بانتظار التصنيف",
        "processing": "جاري التصنيف",
        "completed": "مكتمل",
        "failed": "تعذر التصنيف"
    }
    return labels.get(status, "بانتظار التصنيف" if not status else str(value))


# =====================================================
# 10. AUTOMATIC KEYWORD CLASSIFICATION
# =====================================================

def analyze_pending_complaints(client, complaints):
    # New key forces one fresh classification attempt for previously stuck complaints.
    if "auto_attempted_ids_v2" not in st.session_state:
        st.session_state["auto_attempted_ids_v2"] = set()

    attempted_ids = st.session_state["auto_attempted_ids_v2"]
    pending = []

    for complaint in complaints:
        database_id = complaint.get("id")

        if not database_id:
            continue

        department_value = normalize_department(complaint.get("department"))
        needs_reclassification = (
            is_pending_ai(complaint)
            or department_value == NEEDS_REVIEW
            or str(complaint.get("department") or "").strip() == "بانتظار تحديد القسم"
        )
        if not needs_reclassification:
            continue

        if database_id in attempted_ids:
            continue

        pending.append(complaint)

    if not pending:
        return complaints

    st.markdown("""
        <div class="section-heading">
            التصنيف التلقائي للأقسام
            التصنيف التلقائي للأقسام
        </div>
    """, unsafe_allow_html=True)

    st.info(
        f"تم العثور على {len(pending)} شكوى بانتظار تحديد القسم. "
        "جاري التصنيف..."
    )

    progress = st.progress(0)
    message = st.empty()

    completed = 0
    failed = 0
    needs_review_count = 0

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

            # Local keyword classification: no Gemini/API call and no retry delay.
            department = classify_department(
                complaint.get("complaint") or "",
                complaint.get("language") or "Arabic"
            )

            if department == NEEDS_REVIEW:
                needs_review_count += 1
            else:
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
        st.success(f"اكتمل تصنيف {completed} شكوى.")

    if needs_review_count:
        st.warning(
            f"{needs_review_count} شكوى تحتاج إلى تحديد القسم من المدير."
        )

    if failed:
        st.warning(
            f"تعذر حفظ تصنيف {failed} شكوى. "
            "يمكن إعادة المحاولة عند تحديث لوحة المدير."
        )

    try:
        refreshed = load_complaints(client)
        return assign_display_numbers(refreshed)
    except Exception:
        return complaints


# =====================================================
# 11. SAVE MANAGER DEPARTMENT CORRECTION
# =====================================================

def save_department_correction(client, complaint_id, selected_department):
    if selected_department not in DEPARTMENTS:
        raise ValueError("يرجى اختيار قسم صحيح من القائمة.")

    # Save only the final department. No field or label records
    # whether the department came from automatic classification
    # or was selected by the manager.
    response = (
        client.table("complaints")
        .update({
            "department": selected_department,
            "ai_status": "Completed",
            "analysis_error": None
        })
        .eq("id", complaint_id)
        .execute()
    )

    if not response.data:
        raise RuntimeError(
            "لم يتم تأكيد حفظ التعديل من قاعدة البيانات. "
            "تحققي من صلاحيات المدير على جدول complaints."
        )

    return True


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
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))

        dt = dt.astimezone(SAUDI_TIMEZONE)

        return dt.strftime("%d/%m/%Y - %I:%M %p")

    except Exception:
        return str(value)


# =====================================================
# 13. IMAGE LOADING FROM PRIVATE STORAGE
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


def get_complaint_image_for_table(client, image_path):
    """Return a browser-renderable image URL for Streamlit's ImageColumn."""
    image_data = get_complaint_image(client, image_path)

    if not image_data:
        return None

    # Public/external image URL can be used directly.
    if isinstance(image_data, str):
        return image_data

    if not isinstance(image_data, bytes):
        return None

    # Detect common image formats so the data URI has the right MIME type.
    if image_data.startswith(b"\x89PNG\r\n\x1a\n"):
        mime_type = "image/png"
    elif image_data.startswith(b"RIFF") and image_data[8:12] == b"WEBP":
        mime_type = "image/webp"
    elif image_data.startswith(b"GIF8"):
        mime_type = "image/gif"
    else:
        mime_type = "image/jpeg"

    encoded = base64.b64encode(image_data).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"


# =====================================================
# 14. EXCEL EXPORT
# =====================================================

def create_excel_report(complaints, client):
    export_rows = []

    for complaint in complaints:
        department_export = department_for_language(
            complaint.get("department"),
            complaint.get("language")
        )
        export_rows.append({
            "رقم الشكوى / Complaint ID": complaint.get("_display_number"),
            "اسم النزيل / Guest Name": get_value(complaint, "guest_name"),
            "رقم الغرفة / Room": get_value(complaint, "room_number", "room"),
            "رقم الهاتف / Mobile": get_value(complaint, "mobile"),
            "التاريخ والوقت / Date & Time": format_datetime(complaint.get("created_at")),
            "الشكوى / Complaint": get_value(complaint, "complaint"),
            "القسم / Department": department_export,
            "الموظف المذكور / Reported Employee": get_value(complaint, "responsible_person"),
            "الصورة / Image": "الصورة مرفقة" if complaint.get("image_path") else "لا توجد صورة"
        })

    df = pd.DataFrame(export_rows)
    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Complaints")
        ws = writer.sheets["Complaints"]

        white, navy, gold, blue = "FFFFFF", "18324B", "C5A46D", "DCEFFC"

        if ws.max_row >= 2:
            table = Table(displayName="ComplaintsTable", ref=ws.dimensions)
            table.tableStyleInfo = TableStyleInfo(
                name="TableStyleMedium2",
                showFirstColumn=False,
                showLastColumn=False,
                showRowStripes=True,
                showColumnStripes=False
            )
            ws.add_table(table)

        for cell in ws[1]:
            cell.font = Font(name="Arial", size=12, bold=True, color=white)
            cell.fill = PatternFill(fill_type="solid", fgColor=navy)
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            cell.border = Border(bottom=Side(style="medium", color=gold))

        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Arial", size=11, color=navy)
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                if cell.row % 2 == 0:
                    cell.fill = PatternFill(fill_type="solid", fgColor=blue)
            ws.row_dimensions[row[0].row].height = 78

        widths = {"A": 20, "B": 25, "C": 15, "D": 20, "E": 25, "F": 55, "G": 30, "H": 28, "I": 22}
        for column, width in widths.items():
            ws.column_dimensions[column].width = width

        # إدراج الصورة نفسها داخل ملف Excel لكل شكوى.
        for excel_row, complaint in enumerate(complaints, start=2):
            image_path = complaint.get("image_path")
            if not image_path:
                continue

            try:
                image_data = get_complaint_image(client, image_path)

                if isinstance(image_data, str) and image_data.startswith(("https://", "http://")):
                    try:
                        import requests
                        response = requests.get(image_data, timeout=15)
                        response.raise_for_status()
                        image_data = response.content
                    except Exception:
                        image_data = None

                if not isinstance(image_data, bytes) or not image_data:
                    ws.cell(row=excel_row, column=9).value = "تعذر تحميل الصورة"
                    continue

                excel_image = XLImage(BytesIO(image_data))
                scale = min(125 / excel_image.width, 85 / excel_image.height, 1)
                excel_image.width = int(excel_image.width * scale)
                excel_image.height = int(excel_image.height * scale)
                excel_image.anchor = f"I{excel_row}"
                ws.add_image(excel_image)

            except Exception:
                ws.cell(row=excel_row, column=9).value = "تعذر تحميل الصورة"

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
            لوحة تحكم المدير
        </div>
        <div class="page-title-line"></div>
    """, unsafe_allow_html=True)

    # SIDEBAR
    st.sidebar.title("فندق الشهداء")
    st.sidebar.subheader("لوحة المدير")
    st.sidebar.divider()

    if st.sidebar.button(
        "تحديث البيانات",
        use_container_width=True
    ):
        st.session_state["auto_attempted_ids_v2"] = set()
        st.rerun()

    if st.sidebar.button(
        "تسجيل الخروج",
        use_container_width=True
    ):
        try:
            client.auth.sign_out()
        except Exception:
            pass

        st.session_state.pop("access_token", None)
        st.session_state.pop("refresh_token", None)
        st.session_state.pop("auto_attempted_ids_v2", None)

        st.rerun()

    # LOAD DATA
    try:
        complaints = load_complaints(client)
        complaints = assign_display_numbers(complaints)

    except Exception as error:
        st.error("تعذر تحميل الشكاوى من Supabase.")
        st.caption(str(error))
        st.stop()

    # AUTOMATIC LOCAL CLASSIFICATION
    complaints = analyze_pending_complaints(client, complaints)

    pending_count = sum(
        1 for complaint in complaints
        if needs_manager_review(complaint)
    )

    failed_complaints = [
        complaint for complaint in complaints
        if str(complaint.get("ai_status") or "").lower() == "failed"
    ]

    if failed_complaints:
        with st.expander("تفاصيل أخطاء التصنيف"):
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
            نظرة عامة على الشكاوى
        </div>
    """, unsafe_allow_html=True)

    total = len(complaints)

    department_counts = {
        department: 0 for department in DEPARTMENTS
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
            "القسم الأكثر استقبالاً",
            top_name
        )

    with fourth:
        st.metric(
            "النسبة المئوية",
            f"{top_percentage:.1f}%"
        )

    st.divider()

    # DEPARTMENT STATISTICS
    st.markdown("""
        <div class="section-heading">
            إحصائيات الأقسام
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
                "القسم": department_arabic(department),
                "عدد الشكاوى": count,
                "النسبة": f"{percentage:.1f}%"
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
            سجل الشكاوى
        </div>
    """, unsafe_allow_html=True)

    search = st.text_input(
        "البحث",
        placeholder="البحث بالاسم أو رقم الغرفة أو الجوال أو نص الشكوى..."
    )

    available_departments = sorted({
        normalize_department(complaint.get("department"))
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

    filtered = []

    for complaint in complaints:
        current_department = (
            NEEDS_REVIEW
            if needs_manager_review(complaint)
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
                str(department_arabic(current_department)),
                str(department_english(current_department))
            ]).lower()

            if search.strip().lower() not in search_text:
                continue

        filtered.append(complaint)

    st.caption(f"عرض {len(filtered)} من أصل {total} شكوى")

    # COMPLAINT TABLE
    if filtered:
        table_data = []

        for complaint in filtered:
            department_display = department_arabic(
                complaint.get("department")
            )

            image_for_table = get_complaint_image_for_table(
                client,
                complaint.get("image_path")
            )

            table_data.append({
                "رقم الشكوى": complaint.get("_display_number"),
                "اسم النزيل": get_value(complaint, "guest_name"),
                "رقم الغرفة": get_value(complaint, "room_number", "room"),
                "رقم الجوال": get_value(complaint, "mobile"),
                "التاريخ والوقت": format_datetime(complaint.get("created_at")),
                "الشكوى": get_value(complaint, "complaint"),
                "القسم": department_display,
                "الصورة": image_for_table,
                "الموظف المذكور": get_value(complaint, "responsible_person")
            })

        st.dataframe(
            pd.DataFrame(table_data),
            column_config={
                "الصورة": st.column_config.ImageColumn(
                    "الصورة",
                    help="صورة الشكوى المرفقة",
                    width="small"
                )
            },
            use_container_width=True,
            hide_index=True,
            height=500
        )

        # ---------------------------------------------
        # ONE COMPLAINT SELECTION LIST
        # ---------------------------------------------

        st.markdown(
            "### تفاصيل الشكوى"
        )

        complaint_options = {
            (
                f"الشكوى رقم {item.get('_display_number')} — "
                f"{get_value(item, 'guest_name', default='Guest')}"
            ): item
            for item in filtered
        }

        selected_complaint_label = st.selectbox(
            "اختر رقم الشكوى",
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

        st.markdown("---")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**اسم النزيل:**")
            st.write(guest_name)

            st.write("**رقم الغرفة:**")
            st.write(
                get_value(complaint, "room_number", "room")
            )

            st.write("**رقم الجوال:**")
            st.write(get_value(complaint, "mobile"))

            st.write("**الموظف المذكور:**")
            st.write(
                get_value(
                    complaint,
                    "responsible_person",
                    default="غير محدد"
                )
            )

        with col2:
            st.write("**رقم الشكوى:**")
            st.write(display_number)

            st.write("**التاريخ:**")
            st.write(
                format_datetime(complaint.get("created_at"))
            )

            st.write("**القسم:**")

            if needs_manager_review(complaint):
                st.warning("بانتظار تحديد القسم")
            else:
                st.success(
                    department_arabic(complaint.get("department"))
                )

        # ---------------------------------------------
        # MANAGER DEPARTMENT SELECTION
        # ---------------------------------------------

        st.divider()
        st.markdown("**تحديد القسم**")

        current_department = normalize_department(
            complaint.get("department")
        )

        department_options = [NEEDS_REVIEW] + DEPARTMENTS

        if current_department not in department_options:
            current_department = NEEDS_REVIEW

        current_index = department_options.index(current_department)

        selected_department_to_save = st.selectbox(
            "اختر القسم الصحيح",
            department_options,
            index=current_index,
            format_func=lambda value: (
                "بانتظار تحديد القسم"
                if value == NEEDS_REVIEW
                else department_arabic(value)
            ),
            key=f"department_choice_{database_id}"
        )

        if st.button(
            "حفظ القسم",
            key=f"save_department_{database_id}",
            use_container_width=True
        ):
            if selected_department_to_save == NEEDS_REVIEW:
                st.warning("يرجى اختيار قسم من القائمة قبل الحفظ.")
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
                    st.error("تعذر حفظ القسم. حاولي مرة أخرى.")
                    st.caption(str(error))

        st.divider()

        st.write("**نص الشكوى:**")
        st.write(
            get_value(
                complaint,
                "complaint",
                default="لا يوجد نص"
            )
        )

        # IMAGE ATTACHMENT
        st.divider()
        st.write("**المرفق:**")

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
                st.error(
                    "تعذر تحميل الصورة من التخزين. "
                    "تحققي من مسار الصورة وصلاحيات Storage."
                )
                st.caption(
                    f"مسار الصورة: {clean_image_path(image_path)}"
                )
        else:
            st.info("لا توجد صورة مرفقة لهذه الشكوى.")

    else:
        st.info("لا توجد شكاوى.")

    st.divider()

    # EXPORT
    st.markdown("""
        <div class="section-heading">
            تصدير التقارير
        </div>
    """, unsafe_allow_html=True)

    if complaints:
        excel_data = create_excel_report(complaints, client)

        st.download_button(
            label="تحميل تقرير إكسل",
            data=excel_data,
            file_name="Al_Shohada_Complaints.xlsx",
            mime=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            use_container_width=True
        )
    else:
        st.info("لا توجد بيانات للتصدير.")


# =====================================================
# 16. RUN APPLICATION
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
