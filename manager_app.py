import streamlit as st
import pandas as pd
import base64
import html as html_lib
import requests

from pathlib import Path
from io import BytesIO
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image
from supabase import create_client
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.table import Table, TableStyleInfo
from openpyxl.drawing.image import Image as XLImage


# =====================================================
# 1. APP SETTINGS
# =====================================================
st.set_page_config(
    page_title="فندق الشهداء | لوحة تحكم المدير",
    layout="wide",
    initial_sidebar_state="collapsed"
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
# 2. DESIGN - DESKTOP + MOBILE
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"], .stApp {font-family:'Tajawal',sans-serif!important;}
.stApp {background:linear-gradient(135deg,#F0F0F0 0%,#E5E5E5 50%,#F5F5F5 100%)!important;}
.block-container {max-width:1500px;padding:1rem 1.5rem 2rem!important;}
.hotel-title {text-align:center!important;direction:ltr!important;color:#18324B;font-size:35px;font-weight:800;letter-spacing:2px;animation:fadeInUp .8s ease both;}
.hotel-subtitle {text-align:center!important;direction:ltr!important;color:#B18B52;font-size:14px;font-weight:700;letter-spacing:3px;margin-bottom:18px;}
.page-title {text-align:center!important;color:#18324B;font-size:21px;font-weight:800;margin-top:12px;}
.page-title-line {width:45%;height:3px;background:linear-gradient(90deg,transparent,#B18B52,transparent);margin:10px auto 25px;border-radius:5px;}
.logo-container {display:flex;justify-content:center;align-items:center;width:100%;margin:25px auto 20px;padding-top:10px;}
.logo-container img {display:block;width:400px;max-width:95%;height:auto;object-fit:contain;margin:0 auto;}
.section-heading {color:#18324B;font-size:22px;font-weight:800;margin:12px 0 22px;text-align:center!important;}
div[data-testid="stMetric"] {background:linear-gradient(145deg,#FFFFFF 0%,#F2F8FD 100%)!important;border:1px solid #B8D0E2!important;border-radius:19px!important;padding:22px 18px!important;min-height:115px;box-shadow:0 5px 16px rgba(24,50,75,.08);min-width:0!important;}
div[data-testid="stMetricLabel"] {color:#B18B52!important;font-size:17px!important;font-weight:800!important;}
div[data-testid="stMetricValue"] {color:#18324B!important;font-size:28px!important;font-weight:800!important;}
.stButton button,.stDownloadButton button {background:linear-gradient(135deg,#18324B,#254B68)!important;color:white!important;border-radius:12px!important;border:1px solid #B18B52!important;font-family:'Tajawal',sans-serif!important;font-size:15px!important;font-weight:700!important;min-height:45px;}
.stButton button:hover,.stDownloadButton button:hover {background:linear-gradient(135deg,#B18B52,#D1B77F)!important;color:#18324B!important;}
div[data-testid="stSidebar"] {background:linear-gradient(180deg,#18324B,#10283D)!important;}
div[data-testid="stSidebar"] * {color:white!important;font-family:'Tajawal',sans-serif!important;}
.stTextInput label,.stSelectbox label,.stTextArea label {color:#18324B!important;font-weight:700!important;}
div[data-testid="stExpander"] {border:1px solid #B8D0E2;border-radius:12px;background:rgba(255,255,255,.55);}
div[data-testid="stSelectbox"]>div>div {background-color:rgba(255,255,255,.85);border-radius:10px;}
hr {border-color:#B8D0E2!important;}
[data-testid="stMainBlockContainer"],[data-testid="stSidebar"] {direction:rtl!important;}
[data-testid="stMarkdownContainer"],[data-testid="stCaptionContainer"],[data-testid="stAlert"],[data-testid="stExpander"] {direction:rtl!important;text-align:right!important;}
[data-testid="stTextInput"] input,[data-testid="stTextArea"] textarea,[data-baseweb="select"] {direction:rtl!important;text-align:right!important;}
/* Keep all form text readable in BOTH light and dark device themes */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-baseweb="select"] > div,
[data-baseweb="select"] input,
[data-baseweb="select"] span,
[data-baseweb="select"] div,
[role="listbox"],
[role="option"] {
    color:#18324B!important;
    -webkit-text-fill-color:#18324B!important;
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-baseweb="select"] > div {
    background-color:#FFFFFF!important;
    caret-color:#18324B!important;
}
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color:#718096!important;
    -webkit-text-fill-color:#718096!important;
    opacity:1!important;
}
[data-testid="stSidebar"] {text-align:right!important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {text-align:right!important;}
.stats-table-wrap {width:100%;overflow-x:auto;border:1px solid #D9E1E8;border-radius:10px;background:rgba(255,255,255,.78);}
.stats-table {width:100%;border-collapse:collapse;table-layout:fixed;direction:rtl;font-family:'Tajawal',sans-serif!important;}
.stats-table th,.stats-table td {text-align:center!important;vertical-align:middle!important;padding:12px 10px;border-bottom:1px solid #E3E8ED;overflow-wrap:anywhere;}
.stats-table th {color:#18324B;background:#EAF1F6;font-weight:800;}
.stats-table td {color:#263746;font-weight:500;}
.stats-table tbody tr:last-child td {border-bottom:0;}
.image-gallery {width:100%;border-collapse:collapse;direction:rtl;background:#fff;border-radius:12px;overflow:hidden;}
.image-gallery th {background:#18324B;color:#fff;padding:11px;text-align:center;}
.image-gallery td {padding:10px;text-align:center;border-bottom:1px solid #E3E8ED;color:#18324B;}
.image-gallery img {width:64px;height:64px;object-fit:cover;border-radius:9px;border:1px solid #B18B52;}
@keyframes fadeInUp {from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}
header[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],#MainMenu,footer,[data-testid="stStatusWidget"],.viewerBadge_container__1QSob,.stDeployButton {display:none!important;}
@media screen and (max-width:768px) {
.block-container {padding:.65rem .65rem 1.5rem!important;}
.hotel-title {font-size:25px!important;letter-spacing:1px!important;}
.hotel-subtitle {font-size:10px!important;letter-spacing:2px!important;}
.page-title {font-size:19px!important;}
.section-heading {font-size:18px!important;margin:10px 0 15px!important;}
.logo-container {margin:12px auto!important;padding-top:4px!important;}
.logo-container img {width:260px!important;max-width:90%!important;}
[data-testid="stHorizontalBlock"] {display:flex!important;flex-direction:column!important;flex-wrap:nowrap!important;gap:10px!important;width:100%!important;direction:ltr!important;}
[data-testid="stHorizontalBlock"]>[data-testid="column"] {display:block!important;flex:1 1 auto!important;width:100%!important;min-width:100%!important;max-width:100%!important;direction:rtl!important;}
div[data-testid="stMetric"] {padding:13px 12px!important;min-height:90px!important;border-radius:14px!important;}
div[data-testid="stMetricLabel"] {font-size:14px!important;}
div[data-testid="stMetricValue"] {font-size:23px!important;}
[data-testid="stVerticalBlockBorderWrapper"] {width:100%!important;max-width:100%!important;min-width:0!important;}
[data-testid="stMarkdownContainer"] {max-width:100%!important;overflow-wrap:anywhere!important;word-break:normal!important;}
[data-testid="stDataFrame"],[data-testid="stDataEditor"] {max-width:100%!important;overflow-x:auto!important;}
.stButton button,.stDownloadButton button {width:100%!important;min-height:46px!important;font-size:14px!important;}
[data-testid="stTextInput"],[data-testid="stTextArea"],[data-testid="stSelectbox"] {width:100%!important;}
[data-testid="stSidebar"] {max-width:85vw!important;}
}
/* FORCE NAVY TEXT IN BOTH LIGHT AND DARK MODES */

/* Main dashboard text */
[data-testid="stAppViewContainer"] .main .block-container p,
[data-testid="stAppViewContainer"] .main .block-container label,
[data-testid="stAppViewContainer"] .main .block-container [data-testid="stMarkdownContainer"],
[data-testid="stAppViewContainer"] .main .block-container [data-testid="stCaptionContainer"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* All input fields */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
    background: #FFFFFF !important;
    caret-color: #18324B !important;
}

/* Dropdown selected text and options */
[data-testid="stSelectbox"] *,
[data-baseweb="select"] *,
[data-baseweb="popover"] *,
[role="listbox"] *,
[role="option"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Placeholder text */
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
    opacity: 0.65 !important;
}

/* Complaint details */
[data-testid="stAppViewContainer"] .main .block-container .stMarkdown p,
[data-testid="stAppViewContainer"] .main .block-container [data-testid="stText"] {
    color: #18324B !important;
}

/* Preserve white buttons */
.stButton button,
.stDownloadButton button {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Preserve white sidebar text */
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
/* ===================================
   MOBILE METRIC CARDS - CENTER ALIGNMENT
=================================== */

div[data-testid="stMetric"] {
    width: 100% !important;
    max-width: 620px !important;
    margin-left: auto !important;
    margin-right: auto !important;
    box-sizing: border-box !important;
}

@media screen and (max-width: 768px) {
    [data-testid="stHorizontalBlock"] {
        align-items: center !important;
    }

    [data-testid="stHorizontalBlock"] > [data-testid="column"] {
        align-items: center !important;
    }

    div[data-testid="stMetric"] {
        width: 100% !important;
        max-width: 620px !important;
        margin: 0 auto !important;
    }
}

/* ===================================
   ALERTS - CLEAR TEXT AND BACKGROUND
=================================== */

[data-testid="stAlert"] {
    background: #EAF1F6 !important;
    border: 1px solid #B8D0E2 !important;
    border-radius: 12px !important;
}

[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* ===================================
   COMPLAINT DETAILS - NAVY TEXT
=================================== */

[data-testid="stAppViewContainer"] .main .block-container
[data-testid="stMarkdownContainer"] p {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* ===================================
   BUTTONS - PRESERVE WHITE TEXT
=================================== */

.stButton button,
.stDownloadButton button {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* SIDEBAR */
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
/* =========================================
   FORCE READABLE TEXT IN LIGHT & DARK MODE
========================================= */

/* Main page text */
[data-testid="stAppViewContainer"] .main,
[data-testid="stAppViewContainer"] .main p,
[data-testid="stAppViewContainer"] .main label,
[data-testid="stAppViewContainer"] .main span,
[data-testid="stAppViewContainer"] .main h1,
[data-testid="stAppViewContainer"] .main h2,
[data-testid="stAppViewContainer"] .main h3,
[data-testid="stAppViewContainer"] .main [data-testid="stMarkdownContainer"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Input fields */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input {
    background-color: #FFFFFF !important;
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
    caret-color: #18324B !important;
}

/* Select boxes */
[data-testid="stSelectbox"] div,
[data-testid="stSelectbox"] span,
[data-baseweb="select"] *,
[data-baseweb="popover"] *,
[role="listbox"] *,
[role="option"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Data editor and tables */
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    color: #18324B !important;
}

/* Alerts */
[data-testid="stAlert"],
[data-testid="stAlert"] p,
[data-testid="stAlert"] span {
    background-color: #EAF1F6 !important;
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Metrics */
[data-testid="stMetricLabel"],
[data-testid="stMetricValue"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Buttons */
.stButton button,
.stDownloadButton button {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Sidebar */
[data-testid="stSidebar"],
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
/* FIX: FORCE DARK TEXT EVERYWHERE IN LIGHT & DARK MODE */

:root {
    --text-color: #18324B !important;
    --secondary-text-color: #18324B !important;
    --background-color: #F0F0F0 !important;
    --secondary-background-color: #FFFFFF !important;
}

/* All text inside the main page */
[data-testid="stAppViewContainer"] .main .block-container,
[data-testid="stAppViewContainer"] .main .block-container *:not(button):not(svg):not(path):not(img) {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Streamlit text elements */
[data-testid="stText"],
[data-testid="stMarkdownContainer"],
[data-testid="stCaptionContainer"],
[data-testid="stMarkdownContainer"] *,
.stMarkdown *,
.stText,
.stCaption {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
}

/* Inputs and dropdowns */
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] *,
[data-baseweb="select"] *,
[role="listbox"] *,
[role="option"] {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
    background-color: #FFFFFF !important;
}

/* Sidebar stays white */
[data-testid="stSidebar"],
[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

/* Buttons stay white */
.stButton button,
.stDownloadButton button,
.stButton button *,
.stDownloadButton button * {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}
/* REMOVE COLORED BOXES FROM SUCCESS AND INFO MESSAGES */

[data-testid="stAlert"],
[data-testid="stAlert"] > div,
div[role="alert"] {
    background: transparent !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
}

/* Keep alert text clear */
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] div {
    color: #18324B !important;
    -webkit-text-fill-color: #18324B !important;
    font-size: 17px !important;
    font-weight: 600 !important;
}

/* Remove alert icons */
[data-testid="stAlert"] svg {
    display: none !important;
}

/* Remove extra colored padding */
[data-testid="stAlert"] {
    padding: 5px 0 !important;
    margin: 5px 0 !important;
}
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
        st.markdown(
            f'<div class="logo-container"><img src="data:image/png;base64,{encoded}" alt="Al Shohada Hotel Logo"></div>',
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
        "food and beverage": "Food and Beverage", "food & beverage": "Food and Beverage", "f&b": "Food and Beverage",
        "housekeeping": "Housekeeping", "maintenance": "Maintenance", "reception": "Reception",
        "room service": "Room Service", "telephone and central": "Telephone and Central",
        "operator": "Telephone and Central", "telephone": "Telephone and Central", "central": "Telephone and Central",
        "bell desk": "Bell Desk", "security": "Security", "laundry": "Laundry",
        "information technology": "Information Technology", "it": "Information Technology", "parking": "Parking",
        "guest relations": "Guest Relations", "reservations": "Reservations", "public areas": "Public Areas",
        "other services": "Other Services", "other": "Other Services",
        "الأغذية والمشروبات": "Food and Beverage", "الاغذية والمشروبات": "Food and Beverage",
        "التدبير المنزلي": "Housekeeping", "الصيانة": "Maintenance", "الاستقبال": "Reception",
        "الإشراف الداخلي": "Room Service", "الاشراف الداخلي": "Room Service",
        "السنترال والاتصالات": "Telephone and Central", "السنترال": "Telephone and Central",
        "حمل الحقائب": "Bell Desk", "الأمن والسلامة": "Security", "الامن والسلامة": "Security",
        "المغسلة": "Laundry", "تقنية المعلومات": "Information Technology", "مواقف السيارات": "Parking",
        "علاقات النزلاء": "Guest Relations", "الحجوزات": "Reservations", "المرافق العامة": "Public Areas",
        "الخدمات الأخرى": "Other Services", "الخدمات الاخرى": "Other Services"
    }
    return aliases.get(text, NEEDS_REVIEW)


def department_arabic(value):
    department = normalize_department(value)
    return "بانتظار تحديد القسم" if department == NEEDS_REVIEW else DEPARTMENT_NAMES.get(department, "الخدمات الأخرى")


def department_english(value):
    department = normalize_department(value)
    return "Needs Review" if department == NEEDS_REVIEW else DEPARTMENT_ENGLISH_NAMES.get(department, "Other Services")


def department_bilingual(value):
    department = normalize_department(value)
    return "بانتظار تحديد القسم" if department == NEEDS_REVIEW else department_arabic(department)


def department_for_language(value, language):
    if normalize_department(value) == NEEDS_REVIEW:
        return "بانتظار تحديد القسم" if language in ("Arabic", "العربية") else "Needs Review"
    return department_arabic(value) if language in ("Arabic", "العربية") else department_english(value)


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
    chronological = sorted(complaints, key=lambda item: int(item.get("id") or 0))
    for number, complaint in enumerate(chronological, start=1):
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
        st.error("يلزم إضافة MANAGER_EMAIL و MANAGER_PASSWORD في Secrets الخاصة بتطبيق المدير.")
        st.stop()
    try:
        client = get_supabase()
        response = client.auth.sign_in_with_password({"email": email, "password": password})
        session = response.session
        if not session:
            st.error("تعذر إنشاء جلسة المدير. يرجى التحقق من بيانات الدخول في Secrets.")
            st.stop()
        st.session_state["access_token"] = session.access_token
        st.session_state["refresh_token"] = session.refresh_token
        return client
    except Exception as error:
        st.error("تعذر الدخول التلقائي إلى لوحة المدير. يرجى التحقق من MANAGER_EMAIL و MANAGER_PASSWORD.")
        st.caption(str(error))
        st.stop()


# =====================================================
# 8. LOAD COMPLAINTS
# =====================================================
def load_complaints(client):
    response = client.table("complaints").select("*").order("id", desc=True).execute()
    return response.data or []


# =====================================================
# 9. DEPARTMENT REVIEW
# =====================================================
def needs_manager_review(complaint):
    return normalize_department(complaint.get("department")) == NEEDS_REVIEW


# =====================================================
# 10. SAVE MANAGER CHANGES
# =====================================================
def save_department_correction(client, complaint_id, selected_department):
    if selected_department not in DEPARTMENTS:
        raise ValueError("يرجى اختيار قسم صحيح من القائمة.")
    response = client.table("complaints").update({
        "department": selected_department,
        "ai_status": "Manual",
        "analysis_error": None
    }).eq("id", complaint_id).execute()
    if not response.data:
        raise RuntimeError("لم يتم تأكيد حفظ القسم.")
    return True


def save_assigned_employee(client, complaint_id, employee_name):
    employee_name = str(employee_name or "").strip()
    response = client.table("complaints").update({
        "assigned_employee": employee_name or None
    }).eq("id", complaint_id).execute()
    if not response.data:
        raise RuntimeError("لم يتم تأكيد حفظ اسم الموظف. يرجى التأكد من وجود عمود assigned_employee في Supabase.")
    return True


def save_manager_notes(client, complaint_id, notes):
    notes = str(notes or "").strip()
    response = client.table("complaints").update({
        "manager_notes": notes or None
    }).eq("id", complaint_id).execute()
    if not response.data:
        raise RuntimeError("لم يتم تأكيد حفظ ملاحظات المدير. يرجى التأكد من وجود عمود manager_notes في Supabase.")
    return True


# =====================================================
# 11. DELETE ALL CURRENT COMPLAINTS
# =====================================================
def delete_all_complaints(client):
    current_records = (
        client.table("complaints").select("id").order("id", desc=True).execute()
    ).data or []
    if not current_records:
        return 0

    deleted_count = len(current_records)
    client.table("complaints").delete().neq("id", -1).execute()

    remaining = client.table("complaints").select("id").limit(1).execute().data or []
    if remaining:
        raise RuntimeError(
            "لم يتم حذف جميع الشكاوى. تحقق من صلاحيات DELETE وسياسات RLS في Supabase."
        )
    return deleted_count


# =====================================================
# 12. DATE FORMAT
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
# 13. IMAGE LOADING
# =====================================================
def clean_image_path(image_path):
    path = str(image_path or "").strip()
    if not path:
        return ""
    prefix = BUCKET_NAME + "/"
    if path.startswith(prefix):
        path = path[len(prefix):]
    return path.lstrip("/")


@st.cache_data(show_spinner=False, ttl=300, max_entries=500)
def _download_public_image(url):
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    return response.content


def get_complaint_image(client, image_path):
    if not image_path:
        return None
    image_path = str(image_path).strip()
    try:
        if image_path.startswith(("https://", "http://")):
            return _download_public_image(image_path)
        storage_path = clean_image_path(image_path)
        if not storage_path:
            return None
        image_data = client.storage.from_(BUCKET_NAME).download(storage_path)
        if isinstance(image_data, bytes):
            return image_data
        if hasattr(image_data, "read"):
            return image_data.read()
        return None
    except Exception:
        return None


def get_complaint_image_url(client, image_path):
    """Return a short-lived URL suitable for Streamlit's ImageColumn."""
    if not image_path:
        return ""
    path = str(image_path).strip()
    if path.startswith(("https://", "http://")):
        return path
    storage_path = clean_image_path(path)
    if not storage_path:
        return ""
    try:
        result = client.storage.from_(BUCKET_NAME).create_signed_url(storage_path, 604800)
        if isinstance(result, dict):
            return result.get("signedURL") or result.get("signedUrl") or ""
        return getattr(result, "signed_url", "") or ""
    except Exception:
        return ""


def image_thumbnail_bytes(image_data, size=(100, 100)):
    """Return a compact JPEG thumbnail as bytes."""
    try:
        with Image.open(BytesIO(image_data)) as source:
            source = source.convert("RGB")
            source.thumbnail(size)
            output = BytesIO()
            source.save(output, format="JPEG", quality=82, optimize=True)
            return output.getvalue()
    except Exception:
        return None


def clickable_thumbnail_html(image_data, width=64):
    """Thumbnail opens the original image in a new browser tab."""
    if not image_data:
        return '<span style="color:#888;">لا يوجد</span>'
    try:
        mime = "image/jpeg"
        try:
            with Image.open(BytesIO(image_data)) as im:
                mime = Image.MIME.get(im.format, "image/jpeg")
        except Exception:
            pass
        encoded = base64.b64encode(image_data).decode("ascii")
        safe_src = f"data:{mime};base64,{encoded}"
        return (
            f'<a href="{safe_src}" target="_blank" rel="noopener" '
            f'title="اضغط لفتح الصورة بالحجم الكامل">'
            f'<img src="{safe_src}" alt="صورة الشكوى" '
            f'style="width:{width}px;height:{width}px;object-fit:cover;'
            'border-radius:9px;border:1px solid #B18B52;cursor:zoom-in;">'
            '</a>'
        )
    except Exception:
        return '<span style="color:#888;">تعذر عرض الصورة</span>'


def clickable_full_image_html(image_data, max_width=420):
    """Show a preview that opens the original image in a separate browser tab."""
    if not image_data:
        return '<span style="color:#888;">لا توجد صورة</span>'
    try:
        mime = "image/jpeg"
        with Image.open(BytesIO(image_data)) as im:
            mime = Image.MIME.get(im.format, "image/jpeg")
        encoded = base64.b64encode(image_data).decode("ascii")
        source = f"data:{mime};base64,{encoded}"
        return (
            '<div style="text-align:right;direction:rtl;">'
            f'<a href="{source}" target="_blank" rel="noopener" '
            'title="اضغط لفتح الصورة بالحجم الأصلي" '
            'style="display:inline-block;cursor:zoom-in;">'
            f'<img src="{source}" alt="صورة الشكوى" '
            f'style="display:block;max-width:{max_width}px;max-height:420px;'
            'width:auto;height:auto;object-fit:contain;border-radius:12px;'
            'border:1px solid #B18B52;box-shadow:0 3px 12px rgba(0,0,0,.12);">'
            '</a><div style="font-size:13px;color:#8A6A3C;margin-top:7px;">'
            'اضغط على الصورة لفتحها بالحجم الأصلي</div></div>'
        )
    except Exception:
        return '<span style="color:#888;">تعذر عرض الصورة</span>'


def add_image_hyperlinks_to_xlsx(xlsx_bytes, image_urls):
    """Attach external hyperlinks to embedded Excel pictures so clicking opens originals."""
    if not image_urls:
        return xlsx_bytes
    xdr_ns = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
    a_ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    r_ns = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    rel_ns = "http://schemas.openxmlformats.org/package/2006/relationships"
    ET.register_namespace("xdr", xdr_ns)
    ET.register_namespace("a", a_ns)
    ET.register_namespace("r", r_ns)
    source = BytesIO(xlsx_bytes)
    output = BytesIO()
    with zipfile.ZipFile(source, "r") as zin, zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "xl/drawings/drawing1.xml":
                root = ET.fromstring(data)
                pics = root.findall(f".//{{{xdr_ns}}}pic")
                rel_path = "xl/drawings/_rels/drawing1.xml.rels"
                try:
                    rel_root = ET.fromstring(zin.read(rel_path))
                except KeyError:
                    rel_root = ET.Element(f"{{{rel_ns}}}Relationships")
                used_ids = {rel.attrib.get("Id") for rel in rel_root}
                next_id = 1
                for pic, url in zip(pics, image_urls):
                    if not url:
                        continue
                    c_nv_pr = pic.find(f".//{{{xdr_ns}}}cNvPr")
                    if c_nv_pr is None:
                        continue
                    while f"rId{next_id}" in used_ids:
                        next_id += 1
                    rel_id = f"rId{next_id}"
                    used_ids.add(rel_id)
                    next_id += 1
                    click = ET.SubElement(c_nv_pr, f"{{{a_ns}}}hlinkClick")
                    click.set(f"{{{r_ns}}}id", rel_id)
                    relationship = ET.SubElement(rel_root, f"{{{rel_ns}}}Relationship")
                    relationship.set("Id", rel_id)
                    relationship.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink")
                    relationship.set("Target", url)
                    relationship.set("TargetMode", "External")
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                zout.writestr(item, data)
                rel_data = ET.tostring(rel_root, encoding="utf-8", xml_declaration=True)
                zout.writestr(rel_path, rel_data)
            elif item.filename == "xl/drawings/_rels/drawing1.xml.rels":
                # Replaced together with drawing1.xml above.
                continue
            else:
                zout.writestr(item, data)
        if "xl/drawings/drawing1.xml" not in zin.namelist():
            return xlsx_bytes
    return output.getvalue()


def add_excel_image(ws, image_data, cell_reference, max_size=(78, 78)):
    """Embed an image in an Excel cell while preserving the source bytes."""
    if not image_data:
        return False
    try:
        with Image.open(BytesIO(image_data)) as source:
            source = source.convert("RGB")
            source.thumbnail(max_size)
            image_width, image_height = source.size
            output = BytesIO()
            source.save(output, format="PNG")
        output.seek(0)
        excel_image = XLImage(output)
        excel_image.width = image_width
        excel_image.height = image_height
        ws.add_image(excel_image, cell_reference)
        return True
    except Exception:
        return False


# =====================================================
# 14. EXCEL EXPORT
# =====================================================
def create_excel_report(complaints, client):
    export_rows = []
    image_data_by_row = {}
    image_url_by_row = {}

    for excel_row, complaint in enumerate(complaints, start=2):
        current_department = (
            NEEDS_REVIEW if needs_manager_review(complaint)
            else normalize_department(complaint.get("department"))
        )
        image_data = get_complaint_image(client, complaint.get("image_path"))
        if image_data:
            image_data_by_row[excel_row] = image_data
            image_url_by_row[excel_row] = get_complaint_image_url(client, complaint.get("image_path"))

        export_rows.append({
            "رقم الشكوى": complaint.get("_display_number"),
            "اسم النزيل": get_value(complaint, "guest_name"),
            "رقم الغرفة": get_value(complaint, "room_number", "room"),
            "رقم الهاتف": get_value(complaint, "mobile"),
            "التاريخ والوقت": format_datetime(complaint.get("created_at")),
            "الشكوى": get_value(complaint, "complaint"),
            "القسم": department_arabic(current_department),
            "حالة التصنيف": get_value(complaint, "ai_status", default="Manual"),
            "المرفق": "" if image_data else "لا يوجد",
            "الموظف المذكور": get_value(complaint, "responsible_person"),
            "الموظف المسؤول": get_value(complaint, "assigned_employee"),
            "ملاحظات المدير": get_value(complaint, "manager_notes")
        })

    df = pd.DataFrame(export_rows)
    buffer = BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="الشكاوي")
        ws = writer.sheets["الشكاوي"]

        white, navy, gold, light_blue = "FFFFFF", "18324B", "C5A46D", "DCEFFC"

        if ws.max_row >= 2 and ws.max_column >= 1:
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
                    cell.fill = PatternFill(fill_type="solid", fgColor=light_blue)
            ws.row_dimensions[row[0].row].height = 66

        widths = {
            "A": 15, "B": 25, "C": 15, "D": 20, "E": 25, "F": 55,
            "G": 25, "H": 20, "I": 16, "J": 25, "K": 28, "L": 45
        }
        for column, width in widths.items():
            ws.column_dimensions[column].width = width

        # Embed each complaint photo in its own attachment cell and enlarge the row.
        for excel_row, image_data in image_data_by_row.items():
            add_excel_image(ws, image_data, f"I{excel_row}", max_size=(145, 105))
            ws.row_dimensions[excel_row].height = 86

        ws.sheet_view.rightToLeft = True
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False
        ws.row_dimensions[1].height = 45
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.page_setup.orientation = "landscape"

    buffer.seek(0)
    excel_bytes = buffer.getvalue()
    # Clicking an embedded picture in Excel opens its original image URL.
    return add_image_hyperlinks_to_xlsx(
        excel_bytes,
        [image_url_by_row[row] for row in sorted(image_data_by_row)]
    )


# =====================================================
# 15. DASHBOARD
# =====================================================
def dashboard(client):
    show_logo()
    st.markdown('<div class="hotel-title">AL SHOHADA HOTEL</div>', unsafe_allow_html=True)
    st.markdown('<div class="hotel-subtitle">BY PALM RICH | MAKKAH</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-title">لوحة تحكم المدير</div><div class="page-title-line"></div>', unsafe_allow_html=True)

    st.sidebar.title("فندق الشهداء")
    st.sidebar.subheader("لوحة المدير")
    st.sidebar.divider()
    if st.sidebar.button("تحديث البيانات", use_container_width=True):
        st.rerun()

    try:
        complaints = assign_display_numbers(load_complaints(client))
    except Exception as error:
        st.error("تعذر تحميل الشكاوي من Supabase.")
        st.caption(str(error))
        st.stop()

    # OVERVIEW
    st.markdown('<div class="section-heading">نظرة عامة على الشكاوي</div>', unsafe_allow_html=True)
    total = len(complaints)
    pending_count = sum(1 for item in complaints if needs_manager_review(item))
    department_counts = {department: 0 for department in DEPARTMENTS}

    for complaint in complaints:
        if not needs_manager_review(complaint):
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

    first, second = st.columns(2)
    with first:
        st.metric("إجمالي الشكاوي", total)
    with second:
        st.metric("بانتظار تحديد القسم", pending_count)
    third, fourth = st.columns(2)
    with third:
        st.metric("القسم الأكثر تكرارًا للشكاوي", top_name)
    with fourth:
        st.metric("النسبة المئوية", f"{top_percentage:.1f}%")

    st.divider()

    # DEPARTMENT STATISTICS
    st.markdown('<div class="section-heading">إحصائيات الأقسام</div>', unsafe_allow_html=True)
    if classified_counts:
        stats_data = []
        for department, count in sorted(classified_counts.items(), key=lambda item: item[1], reverse=True):
            percentage = count / classified_total * 100 if classified_total else 0
            stats_data.append({
                "القسم": department_arabic(department),
                "عدد الشكاوي": count,
                "النسبة": f"{percentage:.1f}%"
            })

        table_rows_html = "".join(
            "<tr>"
            f"<td>{html_lib.escape(str(row['القسم']))}</td>"
            f"<td>{html_lib.escape(str(row['عدد الشكاوي']))}</td>"
            f"<td>{html_lib.escape(str(row['النسبة']))}</td>"
            "</tr>"
            for row in stats_data
        )
        stats_table_html = (
            '<div class="stats-table-wrap"><table class="stats-table">'
            '<thead><tr><th>القسم</th><th>عدد الشكاوي</th><th>النسبة</th></tr></thead>'
            f'<tbody>{table_rows_html}</tbody></table></div>'
        )
        st.markdown(stats_table_html, unsafe_allow_html=True)
    else:
        st.info("لا توجد شكاوي مصنفة حتى الآن.")

    st.divider()

    # COMPLAINT RECORDS
    st.markdown('<div class="section-heading">سجل الشكاوي</div>', unsafe_allow_html=True)
    search = st.text_input(
        "البحث",
        placeholder="اسم النزيل أو رقم الغرفة أو الهاتف أو نص الشكوى..."
    )
    available_departments = sorted({
        normalize_department(item.get("department"))
        for item in complaints if not needs_manager_review(item)
    })
    selected_department = st.selectbox(
        "تصفية حسب القسم",
        ["All"] + available_departments,
        format_func=lambda value: "الكل" if value == "All" else department_bilingual(value)
    )

    filtered = []
    for complaint in complaints:
        current_department = (
            NEEDS_REVIEW if needs_manager_review(complaint)
            else normalize_department(complaint.get("department"))
        )
        if selected_department != "All" and current_department != selected_department:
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
                str(get_value(complaint, "assigned_employee")),
                str(current_department),
                str(department_arabic(current_department)),
                str(department_english(current_department)),
                str(get_value(complaint, "manager_notes"))
            ]).lower()
            if search.strip().lower() not in search_text:
                continue
        filtered.append(complaint)

    st.caption(f"عرض {len(filtered)} من أصل {total} شكوى")

    # TABLE + SAVE BUTTON
    if filtered:
        table_data = []
        for complaint in filtered:
            current_department = (
                NEEDS_REVIEW if needs_manager_review(complaint)
                else normalize_department(complaint.get("department"))
            )
            image_url = get_complaint_image_url(client, complaint.get("image_path"))
            table_data.append({
                "رقم الشكوى": complaint.get("_display_number"),
                "اسم النزيل": get_value(complaint, "guest_name"),
                "رقم الغرفة": get_value(complaint, "room_number", "room"),
                "رقم الهاتف": get_value(complaint, "mobile"),
                "التاريخ والوقت": format_datetime(complaint.get("created_at")),
                "الشكوى": get_value(complaint, "complaint"),
                "القسم": department_arabic(current_department),
                "حالة التصنيف": get_value(complaint, "ai_status", default="Manual"),
                "المرفق": image_url,
                "الموظف المذكور": get_value(complaint, "responsible_person"),
                "الموظف المسؤول": get_value(complaint, "assigned_employee"),
                "ملاحظات المدير": get_value(complaint, "manager_notes")
            })

        table_df = pd.DataFrame(table_data, index=[item.get("id") for item in filtered])
        table_df.index.name = "_database_id"

        editable_table = st.data_editor(
            table_df,
            use_container_width=True,
            hide_index=True,
            height=550,
            key="complaints_inline_editor",
            disabled=[
                column for column in table_df.columns
                if column not in ("الموظف المسؤول", "ملاحظات المدير")
            ],
            column_config={
                "الموظف المسؤول": st.column_config.TextColumn(
                    "الموظف المسؤول",
                    help="اسم الموظف المسؤول عن متابعة الشكوى",
                    max_chars=120,
                    width="medium"
                ),
                "ملاحظات المدير": st.column_config.TextColumn(
                    "ملاحظات المدير",
                    help="أدخل ملاحظات حول الشكوى",
                    max_chars=1000,
                    width="large"
                ),
                "الشكوى": st.column_config.TextColumn("الشكوى", width="large"),
                "المرفق": st.column_config.ImageColumn(
                    "المرفق",
                    help="صورة الشكوى المرفقة، اضغط عليها لعرضها",
                    width="small"
                )
            }
        )

        if st.button("حفظ التعديلات", key="save_inline_complaint_changes", use_container_width=True):
            try:
                saved_count = 0
                for row_id, row in editable_table.iterrows():
                    original = next(
                        (item for item in filtered if str(item.get("id")) == str(row_id)),
                        None
                    )
                    if original is None:
                        continue

                    employee_value = row.get("الموظف المسؤول", "")
                    employee_name = "" if pd.isna(employee_value) else str(employee_value).strip()
                    old_employee = str(original.get("assigned_employee") or "").strip()

                    notes_value = row.get("ملاحظات المدير", "")
                    manager_notes = "" if pd.isna(notes_value) else str(notes_value).strip()
                    old_notes = str(original.get("manager_notes") or "").strip()

                    if employee_name != old_employee:
                        save_assigned_employee(client, row_id, employee_name)
                        saved_count += 1
                    if manager_notes != old_notes:
                        save_manager_notes(client, row_id, manager_notes)
                        saved_count += 1

                st.success(f"تم حفظ التعديلات بنجاح. عدد التعديلات: {saved_count}")
                st.rerun()
            except Exception as error:
                st.error("تعذر حفظ التعديلات.")
                st.caption(str(error))
    else:
        st.info("لا توجد شكاوي تطابق خيارات البحث أو التصفية.")

    # DELETE CURRENT COMPLAINTS - OFFER EXCEL BACKUP FIRST
    st.divider()
    with st.container(border=True):
        st.markdown("""
        <div style="text-align:center;padding:12px 10px 8px;">
            <div style="color:#18324B;font-size:20px;font-weight:800;">حذف جميع الشكاوى</div>
            <div style="color:#B18B52;font-size:14px;font-weight:600;margin-top:8px;">
                يمكن تحميل نسخة Excel من الشكاوى قبل حذفها نهائيًا من الجدول الحالي.
            </div>
        </div>
        """, unsafe_allow_html=True)

        delete_col1, delete_col2, delete_col3 = st.columns([1, 2, 1])
        with delete_col2:
            if st.button(
                "حذف جميع الشكاوى",
                key="open_delete_confirmation_main",
                use_container_width=True,
                type="primary",
                disabled=(total == 0)
            ):
                st.session_state["confirm_delete_complaints"] = True
                st.session_state["delete_backup_choice"] = None
                st.rerun()

        if st.session_state.get("confirm_delete_complaints", False):
            st.warning(
                f"هل ترغب في حذف جميع الشكاوى الحالية وعددها {total} شكوى؟ "
                "يمكن تحميل ملف Excel للاحتفاظ بنسخة قبل الحذف. "
                "الحذف نهائي من جدول الشكاوى الحالي."
            )

            if st.session_state.get("delete_backup_choice") is None:
                choice_col1, choice_col2 = st.columns(2)
                with choice_col1:
                    if st.button("نعم، أريد تحميل Excel", key="choose_delete_with_excel", use_container_width=True):
                        st.session_state["delete_backup_choice"] = "download"
                        st.rerun()
                with choice_col2:
                    if st.button("لا، متابعة بدون تحميل", key="choose_delete_without_excel", use_container_width=True):
                        st.session_state["delete_backup_choice"] = "skip"
                        st.rerun()

            elif st.session_state.get("delete_backup_choice") == "download":
                try:
                    backup_excel = create_excel_report(complaints, client)
                    st.download_button(
                        label="تحميل نسخة Excel قبل الحذف",
                        data=backup_excel,
                        file_name=f"Al_Shohada_Complaints_Backup_{datetime.now(SAUDI_TIMEZONE).strftime('%Y%m%d_%H%M')}.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        key="download_complaints_backup_before_delete",
                        use_container_width=True
                    )
                    st.info(
                        "بعد تحميل الملف، اضغط على زر تأكيد الحذف. "
                        "إذا لم يبدأ التنزيل، لا تتابع الحذف قبل حفظ نسخة من البيانات."
                    )
                except Exception as error:
                    st.error("تعذر إنشاء نسخة Excel. لم يتم حذف أي شكوى.")
                    st.caption(str(error))

            elif st.session_state.get("delete_backup_choice") == "skip":
                st.warning(
                    "تم اختيار المتابعة دون تحميل نسخة Excel. "
                    "تأكد من الرغبة في حذف جميع الشكاوى نهائيًا."
                )

            if st.session_state.get("delete_backup_choice") in ("download", "skip"):
                final_col1, final_col2 = st.columns(2)
                with final_col1:
                    if st.button(
                        "تأكيد حذف جميع الشكاوى",
                        key="confirm_delete_all_complaints_now",
                        use_container_width=True,
                        type="primary"
                    ):
                        try:
                            with st.spinner("جاري حذف الشكاوى..."):
                                deleted_total = delete_all_complaints(client)

                            st.session_state["confirm_delete_complaints"] = False
                            st.session_state["delete_backup_choice"] = None
                            st.success(
                                f"تم حذف {deleted_total} شكوى بنجاح. "
                                "أصبح جدول الشكاوى جاهزًا لاستقبال الشكاوى الجديدة."
                            )
                            st.rerun()
                        except Exception as error:
                            st.error(
                                "تعذر حذف الشكاوى. لم يتم تأكيد إفراغ الجدول. "
                                "تحقق من صلاحيات DELETE وسياسات RLS في Supabase."
                            )
                            st.caption(str(error))

                with final_col2:
                    if st.button("إلغاء", key="cancel_delete_all_complaints", use_container_width=True):
                        st.session_state["confirm_delete_complaints"] = False
                        st.session_state["delete_backup_choice"] = None
                        st.rerun()

    # COMPLAINT DETAILS + DEPARTMENT CORRECTION
    if filtered:
        st.divider()
        st.markdown('<div class="section-heading">تفاصيل الشكوى</div>', unsafe_allow_html=True)

        complaint_options = {
            f"الشكوى رقم {item.get('_display_number')} — {get_value(item, 'guest_name', default='نزيل')}": item
            for item in filtered
        }
        selected_complaint_label = st.selectbox(
            "اختيار الشكوى",
            list(complaint_options.keys()),
            index=0,
            key="selected_complaint_details"
        )
        complaint = complaint_options[selected_complaint_label]
        display_number = complaint.get("_display_number", complaint.get("id"))
        database_id = complaint.get("id")
        guest_name = get_value(complaint, "guest_name", default="نزيل")

        with st.container(border=True):
            st.markdown("### معلومات النزيل والشكوى")
            col1, col2 = st.columns(2)

            with col1:
                st.write("**اسم النزيل:**")
                st.write(guest_name)
                st.write("**رقم الغرفة:**")
                st.write(get_value(complaint, "room_number", "room", default="غير متوفر"))
                st.write("**رقم الهاتف:**")
                st.write(get_value(complaint, "mobile", default="غير متوفر"))
                st.write("**الموظف المذكور في الشكوى:**")
                st.write(get_value(complaint, "responsible_person", default="غير محدد"))
                st.write("**الموظف المسؤول عن المتابعة:**")
                st.write(get_value(complaint, "assigned_employee", default="لم يتم تحديد الموظف"))

            with col2:
                st.write("**رقم الشكوى:**")
                st.markdown(
                f'<div style="color:#18324B !important;'
                f'background:transparent !important;'
                f'border:none !important;'
                f'box-shadow:none !important;'
                f'font-size:18px;font-weight:600;'
                f'text-align:right;direction:rtl;">{display_number}</div>',
                unsafe_allow_html=True
                )
                st.write("**التاريخ والوقت:**")
                st.write(format_datetime(complaint.get("created_at")))
                st.write("**حالة التصنيف:**")
                st.write(get_value(complaint, "ai_status", default="Manual"))
                st.write("**القسم الحالي:**")
                if needs_manager_review(complaint):
                    st.warning("بانتظار تحديد القسم")
                else:
                    st.success(department_bilingual(complaint.get("department")))

            st.divider()
            st.markdown("### نص الشكوى")
            st.write(get_value(complaint, "complaint", default="لا يوجد نص"))
            st.divider()
            st.markdown("### المرفق")

            image_path = complaint.get("image_path")
            if image_path:
                image_data = get_complaint_image(client, image_path)
                if image_data:
                    st.markdown(clickable_full_image_html(image_data), unsafe_allow_html=True)
                else:
                    st.error("تعذر تحميل الصورة.")
            else:
                st.info("لا توجد صورة مرفقة لهذه الشكوى.")

        st.divider()
        with st.container(border=True):
            st.markdown('<div class="section-heading">تعديل القسم</div>', unsafe_allow_html=True)
            current_department = normalize_department(complaint.get("department"))
            department_options = [NEEDS_REVIEW] + DEPARTMENTS
            if current_department not in department_options:
                current_department = NEEDS_REVIEW
            current_index = department_options.index(current_department)

            selected_department_to_save = st.selectbox(
                "اختيار القسم الصحيح",
                department_options,
                index=current_index,
                format_func=lambda value: "بانتظار تحديد القسم" if value == NEEDS_REVIEW else department_bilingual(value),
                key=f"department_choice_{database_id}"
            )

            if st.button("حفظ القسم", key=f"save_department_{database_id}", use_container_width=True):
                if selected_department_to_save == NEEDS_REVIEW:
                    st.warning("يرجى اختيار قسم من القائمة قبل الحفظ.")
                else:
                    try:
                        save_department_correction(client, database_id, selected_department_to_save)
                        st.success("تم حفظ القسم بنجاح.")
                        st.rerun()
                    except Exception as error:
                        st.error("تعذر حفظ القسم.")
                        st.caption(str(error))

    # EXCEL EXPORT - LAST SECTION
    st.divider()
    st.markdown('<div class="section-heading">Export Reports | تصدير التقارير</div>', unsafe_allow_html=True)

    if complaints:
        try:
            excel_data = create_excel_report(complaints, client)
            st.download_button(
                label="تحميل تقرير Excel",
                data=excel_data,
                file_name="Al_Shohada_Complaints.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True
            )
        except Exception as error:
            st.error("تعذر إنشاء ملف Excel.")
            st.caption(str(error))
    else:
        st.info("لا توجد بيانات للتصدير.")


# =====================================================
# 16. RUN APPLICATION
# =====================================================
if not st.session_state.get("access_token") or not st.session_state.get("refresh_token"):
    authenticated_client = login_page()
else:
    authenticated_client = get_authenticated_client()
    if authenticated_client is None:
        authenticated_client = login_page()

dashboard(authenticated_client)
