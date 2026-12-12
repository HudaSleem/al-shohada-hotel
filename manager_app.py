import streamlit as st
import pandas as pd
import base64

from pathlib import Path
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo

from supabase import create_client
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo

from ai_service import classify_department, NEEDS_REVIEW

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
    key: key for key in DEPARTMENT_NAMES
}
DEPARTMENT_ENGLISH_NAMES["Telephone and Central"] = "Operator"

DEPARTMENTS = list(DEPARTMENT_NAMES.keys())

# الحالة المعروضة للمدير، والقيمة الإنجليزية المحفوظة في قاعدة البيانات.
STATUS_LABELS = {
    "New": "جديدة",
    "In Progress": "قيد المعالجة",
    "Resolved": "تم الحل",
    "Closed": "مغلقة"
}
STATUS_VALUES = list(STATUS_LABELS.values())
STATUS_TO_DB = {arabic: english for english, arabic in STATUS_LABELS.items()}
DB_TO_STATUS = {english.lower(): arabic for english, arabic in STATUS_LABELS.items()}

# =====================================================
# 2. DESIGN
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {font-family:'Tajawal',sans-serif!important;}
.stApp {background:linear-gradient(135deg,#F0F0F0 0%,#E5E5E5 50%,#F5F5F5 100%)!important;}
.block-container {max-width:1500px;padding-top:1rem!important;padding-bottom:2rem;}
.hotel-title {text-align:center;color:#18324B;font-size:35px;font-weight:800;letter-spacing:2px;animation:fadeInUp .8s ease both;}
.hotel-subtitle {text-align:center;color:#B18B52;font-size:14px;font-weight:700;letter-spacing:3px;margin-bottom:18px;animation:fadeInUp 1s ease both;}
.page-title {text-align:center;color:#18324B;font-size:21px;font-weight:800;margin-top:12px;animation:fadeInUp 1.1s ease both;}
.page-title-line {width:45%;height:3px;background:linear-gradient(90deg,transparent,#B18B52,transparent);margin:10px auto 25px;border-radius:5px;}
.logo-container {display:flex;justify-content:center;align-items:center;width:100%;margin:35px auto 25px;padding-top:15px;animation:fadeInUp .7s ease both;}
.logo-container img {display:block;width:400px;max-width:95%;height:auto;object-fit:contain;margin:0 auto;}
.section-heading {color:#18324B;font-size:22px;font-weight:800;margin-top:12px;margin-bottom:22px;text-align:center;}
div[data-testid="stMetric"] {background:linear-gradient(145deg,#FFFFFF 0%,#F2F8FD 100%)!important;border:1px solid #B8D0E2!important;border-radius:19px!important;padding:24px 22px!important;min-height:125px;box-shadow:0 5px 16px rgba(24,50,75,.08);}
div[data-testid="stMetricLabel"] {color:#B18B52!important;font-size:18px!important;font-weight:800!important;}
div[data-testid="stMetricValue"] {color:#18324B!important;font-size:29px!important;font-weight:800!important;}
.stButton button,.stDownloadButton button {background:linear-gradient(135deg,#18324B,#254B68);color:white;border-radius:12px;border:1px solid #B18B52;font-family:'Tajawal',sans-serif;font-size:15px;font-weight:700;min-height:45px;}
.stButton button:hover,.stDownloadButton button:hover {background:linear-gradient(135deg,#B18B52,#D1B77F);color:#18324B;}
div[data-testid="stSidebar"] {background:linear-gradient(180deg,#18324B,#10283D);}
div[data-testid="stSidebar"] * {color:white;font-family:'Tajawal',sans-serif!important;}
.stTextInput label,.stSelectbox label,.stTextArea label {color:#18324B!important;font-weight:700!important;}
div[data-testid="stExpander"] {border:1px solid #B8D0E2;border-radius:12px;background:rgba(255,255,255,.55);}
div[data-testid="stSelectbox"]>div>div {background-color:rgba(255,255,255,.85);border-radius:10px;}
hr {border-color:#B8D0E2!important;}
@keyframes fadeInUp {from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:768px){.hotel-title{font-size:26px}.hotel-subtitle{font-size:11px}.page-title{font-size:18px}.section-heading{font-size:18px}.logo-container img{width:340px}.logo-container{margin-top:25px}}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer,[data-testid="stStatusWidget"],.viewerBadge_container__1QSob,.stDeployButton {display:none!important;}
</style>
""", unsafe_allow_html=True)

# =====================================================
# 3. SUPABASE CONNECTION
# =====================================================

def get_supabase():
    try:
        return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])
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
        encoded = base64.b64encode(logo_path.read_bytes()).decode("utf-8")
        st.markdown(f"""
            <div class="logo-container">
                <img src="data:image/png;base64,{encoded}" alt="شعار فندق الشهداء">
            </div>
        """, unsafe_allow_html=True)
    except Exception:
        st.warning("تعذر عرض شعار الفندق.")


# =====================================================
# 5. DEPARTMENT HELPERS
# =====================================================

def normalize_department(value):
    if value is None or not str(value).strip():
        return "Needs Review"
    text = str(value).strip().lower()
    aliases = {
        "food and beverage": "Food and Beverage", "food & beverage": "Food and Beverage",
        "f&b": "Food and Beverage", "housekeeping": "Housekeeping",
        "maintenance": "Maintenance", "reception": "Reception",
        "room service": "Room Service", "telephone and central": "Telephone and Central",
        "operator": "Telephone and Central", "telephone": "Telephone and Central",
        "central": "Telephone and Central", "bell desk": "Bell Desk",
        "security": "Security", "laundry": "Laundry",
        "information technology": "Information Technology", "it": "Information Technology",
        "parking": "Parking", "guest relations": "Guest Relations",
        "reservations": "Reservations", "public areas": "Public Areas",
        "other services": "Other Services", "other": "Other Services",
        "الأغذية والمشروبات": "Food and Beverage", "الاغذية والمشروبات": "Food and Beverage",
        "التدبير المنزلي": "Housekeeping", "الصيانة": "Maintenance",
        "الاستقبال": "Reception", "الإشراف الداخلي": "Room Service",
        "الاشراف الداخلي": "Room Service", "السنترال والاتصالات": "Telephone and Central",
        "السنترال": "Telephone and Central", "حمل الحقائب": "Bell Desk",
        "الأمن والسلامة": "Security", "الامن والسلامة": "Security",
        "المغسلة": "Laundry", "تقنية المعلومات": "Information Technology",
        "مواقف السيارات": "Parking", "علاقات النزلاء": "Guest Relations",
        "الحجوزات": "Reservations", "المرافق العامة": "Public Areas",
        "الخدمات الأخرى": "Other Services", "الخدمات الاخرى": "Other Services",
        "needs review": "Needs Review", "بانتظار التحليل": "Needs Review",
        "بانتظار تحديد القسم": "Needs Review", "بحاجة للمراجعة": "Needs Review"
    }
    return aliases.get(text, "Needs Review")


def department_arabic(value):
    department = normalize_department(value)
    return "بانتظار تحديد القسم" if department == "Needs Review" else DEPARTMENT_NAMES.get(department, "الخدمات الأخرى")


def department_english(value):
    department = normalize_department(value)
    return "Needs Review" if department == "Needs Review" else DEPARTMENT_ENGLISH_NAMES.get(department, "Other Services")


def department_bilingual(value):
    department = normalize_department(value)
    if department == "Needs Review":
        return "بانتظار تحديد القسم"
    return f"{department_english(department)} | {department_arabic(department)}"


def department_for_language(value, language):
    if normalize_department(value) == "Needs Review":
        return "بانتظار تحديد القسم"
    return department_arabic(value) if language in ("Arabic", "العربية") else department_english(value)


def get_value(record, *keys, default=""):
    for key in keys:
        value = record.get(key)
        if value is not None and str(value).strip():
            return value
    return default


def display_status(value):
    if value is None or not str(value).strip():
        return STATUS_LABELS["New"]
    return DB_TO_STATUS.get(str(value).strip().lower(), STATUS_LABELS["New"])


# =====================================================
# 6. COMPLAINT NUMBERING
# =====================================================

def assign_display_numbers(complaints):
    chronological = sorted(complaints, key=lambda item: int(item.get("id") or 0))
    for number, complaint in enumerate(chronological, start=1):
        complaint["_display_number"] = number
    chronological.reverse()
    return chronological


# =====================================================
# 7. AUTOMATIC MANAGER AUTHENTICATION
# =====================================================

def login_page():
    try:
        email = st.secrets["MANAGER_EMAIL"]
        password = st.secrets["MANAGER_PASSWORD"]
    except Exception:
        st.error("يلزم إضافة MANAGER_EMAIL و MANAGER_PASSWORD في Secrets الخاصة بتطبيق المدير.")
        st.stop()
    try:
        client = get_supabase()
        response = client.auth.sign_in_with_password({"email": email, "password": password})
        session = response.session
        if not session:
            st.error("تعذر إنشاء جلسة المدير. يرجى التحقق من بيانات المدير في Secrets.")
            st.stop()
        st.session_state["access_token"] = session.access_token
        st.session_state["refresh_token"] = session.refresh_token
        return client
    except Exception as error:
        st.error("تعذر الدخول التلقائي إلى لوحة المدير. يرجى التحقق من MANAGER_EMAIL و MANAGER_PASSWORD.")
        st.caption(str(error))
        st.stop()


# =====================================================
# 8. LOAD AND UPDATE COMPLAINTS
# =====================================================

def load_complaints(client):
    response = client.table("complaints").select("*").order("id", desc=True).execute()
    return response.data or []


def classify_unassigned_complaints(client, complaints):
    """
    Classify complaints that have no department or still need review.
    This runs silently: no progress panel or automatic-classification section
    is displayed in the manager dashboard.
    """
    changed = False

    for complaint in complaints:
        complaint_id = complaint.get("id")
        raw_department = str(complaint.get("department") or "").strip()
        normalized_department = normalize_department(raw_department)

        if not complaint_id:
            continue

        if raw_department and normalized_department != NEEDS_REVIEW:
            continue

        try:
            detected_department = classify_department(
                complaint.get("complaint") or "",
                complaint.get("language") or "Arabic"
            )

            if detected_department not in DEPARTMENTS:
                detected_department = NEEDS_REVIEW

            update_data = {
                "department": detected_department,
                "ai_status": "Completed",
                "analysis_error": None
            }
            response = (
                client.table("complaints")
                .update(update_data)
                .eq("id", complaint_id)
                .execute()
            )
            if response.data:
                changed = True

        except Exception as error:
            # Keep the complaint visible for manager correction if classification fails.
            try:
                client.table("complaints").update({
                    "ai_status": "Failed",
                    "analysis_error": str(error)[:500]
                }).eq("id", complaint_id).execute()
            except Exception:
                pass

    if changed:
        try:
            return client.table("complaints").select("*").order("id", desc=True).execute().data or []
        except Exception:
            pass

    return complaints



def save_complaint_status(client, complaint_id, selected_arabic_status):
    if selected_arabic_status not in STATUS_TO_DB:
        raise ValueError("الحالة المختارة غير صحيحة.")
    response = (
        client.table("complaints")
        .update({"status": STATUS_TO_DB[selected_arabic_status]})
        .eq("id", complaint_id)
        .execute()
    )
    if not response.data:
        raise RuntimeError("لم يتم تأكيد حفظ الحالة. يرجى التحقق من صلاحيات المدير على جدول الشكاوي.")
    return True


# =====================================================
# 9. SAVE MANAGER DEPARTMENT CORRECTION
# =====================================================

def save_department_correction(client, complaint_id, selected_department):
    if selected_department not in DEPARTMENTS:
        raise ValueError("يرجى تحديد قسم صحيح من القائمة.")
    response = (
        client.table("complaints")
        .update({"department": selected_department, "ai_status": "Completed", "analysis_error": None})
        .eq("id", complaint_id)
        .execute()
    )
    if not response.data:
        raise RuntimeError("لم يتم تأكيد حفظ تعديل القسم. يرجى التحقق من صلاحيات المدير.")
    return True


# =====================================================
# 10. DATE FORMAT
# =====================================================

def format_datetime(value):
    if not value:
        return "غير متوفر"
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=ZoneInfo("UTC"))
        return dt.astimezone(SAUDI_TIMEZONE).strftime("%d/%m/%Y - %I:%M %p")
    except Exception:
        return str(value)


# =====================================================
# 11. IMAGE LOADING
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
    if image_path.startswith(("https://", "http://")):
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
    """Return a data URI suitable for a small image cell in Streamlit's table."""
    image_data = get_complaint_image(client, image_path)
    if image_data is None:
        return None
    if isinstance(image_data, str):
        return image_data
    encoded = base64.b64encode(image_data).decode("utf-8")
    return f"data:image/jpeg;base64,{encoded}"


# =====================================================
# 12. EXCEL EXPORT
# =====================================================

def create_excel_report(complaints):
    export_rows = []
    for complaint in complaints:
        export_rows.append({
            "رقم الشكوى": complaint.get("_display_number"),
            "اسم النزيل": get_value(complaint, "guest_name"),
            "رقم الغرفة": get_value(complaint, "room_number", "room"),
            "رقم الهاتف": get_value(complaint, "mobile"),
            "التاريخ والوقت": format_datetime(complaint.get("created_at")),
            "الشكوى": get_value(complaint, "complaint"),
            "القسم": department_for_language(complaint.get("department"), complaint.get("language")),
            "الحالة": display_status(complaint.get("status")),
            "الموظف المذكور": get_value(complaint, "responsible_person"),
            "المرفق": "نعم" if complaint.get("image_path") else "لا"
        })
    df = pd.DataFrame(export_rows)
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="الشكاوي")
        ws = writer.sheets["الشكاوي"]
        white, navy, gold, blue = "FFFFFF", "18324B", "C5A46D", "DCEFFC"
        if ws.max_row >= 2:
            table = Table(displayName="جدول_الشكاوي", ref=ws.dimensions)
            table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showFirstColumn=False, showLastColumn=False, showRowStripes=True, showColumnStripes=False)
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
            ws.row_dimensions[row[0].row].height = 55
        widths = {"A": 16, "B": 25, "C": 15, "D": 20, "E": 25, "F": 55, "G": 30, "H": 18, "I": 25, "J": 15}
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
# 13. DASHBOARD
# =====================================================

def dashboard(client):
    show_logo()
    st.markdown('<div class="hotel-title">فندق الشهداء</div>', unsafe_allow_html=True)
    st.markdown('<div class="hotel-subtitle">BY PALM RICH | MAKKAH</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-title">لوحة تحكم المدير</div><div class="page-title-line"></div>', unsafe_allow_html=True)

    st.sidebar.title("فندق الشهداء")
    st.sidebar.subheader("لوحة المدير")
    st.sidebar.divider()
    if st.sidebar.button("تحديث البيانات", use_container_width=True):
        st.rerun()

    try:
        complaints = load_complaints(client)
        complaints = classify_unassigned_complaints(client, complaints)
        complaints = assign_display_numbers(complaints)
    except Exception as error:
        st.error("تعذر تحميل الشكاوي من Supabase.")
        st.caption(str(error))
        st.stop()

    st.markdown('<div class="section-heading">نظرة عامة على الشكاوي</div>', unsafe_allow_html=True)
    total = len(complaints)
    department_counts = {department: 0 for department in DEPARTMENTS}
    for complaint in complaints:
        department = normalize_department(complaint.get("department"))
        if department in department_counts:
            department_counts[department] += 1
    classified_counts = {department: count for department, count in department_counts.items() if count > 0}
    classified_total = sum(classified_counts.values())

    if classified_counts:
        top_department, top_count = max(classified_counts.items(), key=lambda item: item[1])
        top_name = department_arabic(top_department)
        top_percentage = top_count / classified_total * 100 if classified_total else 0
    else:
        top_name, top_percentage = "لا توجد بيانات", 0

    metric1, metric2, metric3 = st.columns(3)
    metric1.metric("إجمالي الشكاوي", total)
    metric2.metric("القسم الأكثر تكراراً للشكاوي", top_name)
    metric3.metric("نسبة القسم الأعلى", f"{top_percentage:.1f}%")

    st.divider()
    st.markdown('<div class="section-heading">إحصائيات الأقسام</div>', unsafe_allow_html=True)
    if classified_counts:
        stats_data = []
        for department, count in sorted(classified_counts.items(), key=lambda item: item[1], reverse=True):
            percentage = count / classified_total * 100 if classified_total else 0
            stats_data.append({"القسم": department_bilingual(department), "عدد الشكاوي": count, "النسبة": f"{percentage:.1f}%"})
        st.dataframe(pd.DataFrame(stats_data), use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد شكاوي مصنفة حتى الآن.")

    st.divider()
    st.markdown('<div class="section-heading">سجل الشكاوي</div>', unsafe_allow_html=True)
    search = st.text_input("البحث", placeholder="البحث بالاسم أو رقم الغرفة أو رقم الجوال أو نص الشكوى...")
    available_departments = sorted({normalize_department(c.get("department")) for c in complaints if normalize_department(c.get("department")) != "Needs Review"})
    selected_department = st.selectbox(
        "تصفية حسب القسم",
        ["All"] + available_departments,
        format_func=lambda value: "الكل" if value == "All" else department_bilingual(value)
    )

    filtered = []
    for complaint in complaints:
        current_department = normalize_department(complaint.get("department"))
        if selected_department != "All" and current_department != selected_department:
            continue
        if search.strip():
            search_text = " ".join([
                str(complaint.get("_display_number", "")), str(complaint.get("id", "")),
                str(get_value(complaint, "complaint_ref")), str(get_value(complaint, "guest_name")),
                str(get_value(complaint, "room_number", "room")), str(get_value(complaint, "mobile")),
                str(get_value(complaint, "complaint")), str(get_value(complaint, "responsible_person")),
                str(current_department), department_arabic(current_department), department_english(current_department)
            ]).lower()
            if search.strip().lower() not in search_text:
                continue
        filtered.append(complaint)

    st.caption(f"عرض {len(filtered)} من أصل {total} شكوى")

    if filtered:
        # Editable status directly in the complaints table.
        table_rows = []
        for complaint in filtered:
            table_rows.append({
                "معرّف الشكوى": complaint.get("id"),
                "رقم الشكوى": complaint.get("_display_number"),
                "اسم النزيل": get_value(complaint, "guest_name"),
                "رقم الغرفة": get_value(complaint, "room_number", "room"),
                "رقم الهاتف": get_value(complaint, "mobile"),
                "التاريخ": format_datetime(complaint.get("created_at")),
                "الشكوى": get_value(complaint, "complaint"),
                "القسم": department_for_language(complaint.get("department"), complaint.get("language")),
                "حالة الشكوى": display_status(complaint.get("status")),
                "ملاحظات المدير": get_value(complaint, "manager_notes"),
                "الصورة": get_complaint_image_for_table(client, complaint.get("image_path")),
                "الموظف المذكور": get_value(complaint, "responsible_person")
            })

        original_df = pd.DataFrame(table_rows)
        edited_df = st.data_editor(
            original_df,
            use_container_width=True,
            hide_index=True,
            height=500,
            key="complaints_status_editor",
            disabled=[
                column for column in original_df.columns
                if column not in ("حالة الشكوى", "ملاحظات المدير")
            ],
            column_config={
                "معرّف الشكوى": None,
                "حالة الشكوى": st.column_config.SelectboxColumn(
                    "حالة الشكوى",
                    help="يمكن تحديد الحالة المناسبة لكل شكوى.",
                    options=STATUS_VALUES,
                    required=True
                ),
                "الشكوى": st.column_config.TextColumn("الشكوى", width="large"),
                "ملاحظات المدير": st.column_config.TextColumn(
                    "ملاحظات المدير",
                    help="يمكن كتابة ملاحظات خاصة بالشكوى وحفظها.",
                    width="medium"
                ),
                "الصورة": st.column_config.ImageColumn(
                    "الصورة",
                    help="معاينة مصغّرة للصورة المرفقة بالشكوى.",
                    width="small"
                )
            },
            column_order=[
                "رقم الشكوى", "اسم النزيل", "رقم الغرفة", "رقم الهاتف",
                "التاريخ", "الشكوى", "الصورة", "القسم", "حالة الشكوى",
                "ملاحظات المدير", "الموظف المذكور"
            ]
        )

        if st.button("حفظ التعديلات", key="save_all_statuses", use_container_width=True):
            status_changes = []
            notes_changes = []

            for index, edited_row in edited_df.iterrows():
                complaint_id = edited_row["معرّف الشكوى"]

                old_status = original_df.loc[index, "حالة الشكوى"]
                new_status = edited_row["حالة الشكوى"]
                if old_status != new_status:
                    status_changes.append((complaint_id, new_status))

                old_notes = str(original_df.loc[index, "ملاحظات المدير"] or "")
                new_notes = str(edited_row["ملاحظات المدير"] or "")
                if old_notes != new_notes:
                    notes_changes.append((complaint_id, new_notes))

            if not status_changes and not notes_changes:
                st.info("لا توجد تعديلات للحفظ.")
            else:
                try:
                    for complaint_id, new_status in status_changes:
                        save_complaint_status(client, complaint_id, new_status)

                    for complaint_id, new_notes in notes_changes:
                        response = (
                            client.table("complaints")
                            .update({"manager_notes": new_notes})
                            .eq("id", complaint_id)
                            .execute()
                        )
                        if not response.data:
                            raise RuntimeError(
                                f"لم يتم تأكيد حفظ ملاحظات الشكوى رقم {complaint_id}."
                            )

                    st.success(
                        f"تم حفظ التعديلات بنجاح. "
                        f"الحالات: {len(status_changes)}، "
                        f"الملاحظات: {len(notes_changes)}."
                    )
                    st.rerun()
                except Exception as error:
                    st.error("تعذر حفظ بعض التعديلات. يرجى التحقق من الاتصال وصلاحيات المدير.")
                    st.caption(str(error))

        st.caption("يمكن تعديل حالة الشكوى وكتابة ملاحظات المدير مباشرة في الجدول، ثم الضغط على «حفظ التعديلات».")



        st.markdown("### تفاصيل الشكوى")
        complaint_options = {
            f"الشكوى رقم {item.get('_display_number')} — {get_value(item, 'guest_name', default='نزيل')}": item
            for item in filtered
        }
        selected_label = st.selectbox("تحديد رقم الشكوى", list(complaint_options.keys()), key="selected_complaint_details")
        complaint = complaint_options[selected_label]
        display_number = complaint.get("_display_number", complaint.get("id"))
        database_id = complaint.get("id")

        st.markdown("---")
        col1, col2 = st.columns(2)
        with col1:
            st.write("**اسم النزيل:**", get_value(complaint, "guest_name"))
            st.write("**رقم الغرفة:**", get_value(complaint, "room_number", "room"))
            st.write("**رقم الجوال:**", get_value(complaint, "mobile"))
            st.write("**الموظف المذكور:**", get_value(complaint, "responsible_person", default="غير محدد"))
        with col2:
            st.write("**رقم الشكوى:**", display_number)
            st.write("**التاريخ:**", format_datetime(complaint.get("created_at")))
            st.write("**حالة الشكوى:**", display_status(complaint.get("status")))
            st.write("**القسم:**", department_bilingual(complaint.get("department")))

        st.divider()
        st.markdown("**تعديل القسم**")
        current_department = normalize_department(complaint.get("department"))
        department_options = ["Needs Review"] + DEPARTMENTS
        if current_department not in department_options:
            current_department = "Needs Review"
        selected_department_to_save = st.selectbox(
            "تحديد القسم الصحيح",
            department_options,
            index=department_options.index(current_department),
            format_func=lambda value: "بانتظار تحديد القسم" if value == "Needs Review" else department_bilingual(value),
            key=f"department_choice_{database_id}"
        )
        if st.button("حفظ القسم", key=f"save_department_{database_id}", use_container_width=True):
            if selected_department_to_save == "Needs Review":
                st.warning("يرجى اختيار قسم من القائمة قبل الحفظ.")
            else:
                try:
                    save_department_correction(client, database_id, selected_department_to_save)
                    st.success("تم حفظ القسم بنجاح.")
                    st.rerun()
                except Exception as error:
                    st.error("تعذر حفظ القسم. يرجى المحاولة مرة أخرى.")
                    st.caption(str(error))

        st.divider()
        st.write("**نص الشكوى:**")
        st.write(get_value(complaint, "complaint", default="لا يوجد نص"))
        st.write("**ملاحظات المدير:**")
        st.write(get_value(complaint, "manager_notes", default="لا توجد ملاحظات"))

        st.divider()
        st.write("**المرفق:**")
        image_path = complaint.get("image_path")
        if image_path:
            image_data = get_complaint_image(client, image_path)
            if image_data is not None:
                st.image(image_data, caption="صورة الشكوى", use_container_width=True)
            else:
                st.error("تعذر تحميل الصورة من التخزين. يرجى التحقق من مسار الصورة وصلاحيات Storage.")
                st.caption(f"مسار الصورة: {clean_image_path(image_path)}")
        else:
            st.info("لا توجد صورة مرفقة لهذه الشكوى.")
    else:
        st.info("لا توجد شكاوي.")

    st.divider()
    st.markdown('<div class="section-heading">تصدير التقارير</div>', unsafe_allow_html=True)
    if complaints:
        st.download_button(
            label="تحميل تقرير إكسل",
            data=create_excel_report(complaints),
            file_name="Al_Shohada_Complaints.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True
        )
    else:
        st.info("لا توجد بيانات للتصدير.")


# =====================================================
# 14. RUN APPLICATION
# =====================================================

if not st.session_state.get("access_token") or not st.session_state.get("refresh_token"):
    authenticated_client = login_page()
else:
    authenticated_client = get_authenticated_client()
    if authenticated_client is None:
        authenticated_client = login_page()

dashboard(authenticated_client)
