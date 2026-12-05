import datetime, hmac
import streamlit as st
import config, ai, docgen

st.set_page_config(page_title="Bonjour | HR Document Center", page_icon="📄", layout="centered")

st.markdown("""
<style>
#MainMenu, footer, header [data-testid="stToolbar"] {visibility: hidden;}
.block-container {padding-top: 2rem; max-width: 820px;}
.brand-bar {display:flex; align-items:center; gap:18px; padding:14px 0 18px 0; border-bottom:3px solid #1B4782; margin-bottom:22px;}
.brand-bar h1 {font-size:1.55rem; margin:0; color:#1B4782; font-weight:700; line-height:1.2;}
.brand-bar p {margin:2px 0 0 0; color:#6B7280; font-size:0.92rem;}
.section-title {font-size:1.05rem; font-weight:700; color:#1B4782; margin:6px 0 2px 0;}
div[data-testid="stForm"] {background:#fff; border:1px solid #E5E7EB; border-radius:12px; padding:22px;}
.stButton>button, .stDownloadButton>button {border-radius:8px; font-weight:600; padding:0.55rem 1rem;}
.login-card {text-align:center; margin-top:40px;}
.note {font-size:0.82rem; color:#6B7280;}
</style>
""", unsafe_allow_html=True)

def header():
    c1, c2 = st.columns([1, 5], vertical_alignment="center")
    c1.image(config.LOGO_PATH, width=110)
    c2.markdown(f"<div style='border-left:3px solid #1B4782;padding-left:16px'>"
                f"<div style='font-size:1.6rem;font-weight:700;color:#1B4782;line-height:1.2'>HR Document Center</div>"
                f"<div style='color:#6B7280;font-size:0.92rem'>{config.COMPANY_NAME} &middot; Human Resources</div></div>",
                unsafe_allow_html=True)
    st.markdown("<hr style='margin:14px 0 20px 0;border:0;border-top:1px solid #D1D5DB'>", unsafe_allow_html=True)

# ---------- Login ----------
def login():
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.markdown("<div class='login-card'>", unsafe_allow_html=True)
        st.image(config.LOGO_PATH, width=170)
        st.markdown("<h3 style='color:#1B4782;margin-bottom:0'>HR Document Center</h3>"
                    "<p style='color:#6B7280'>Authorised HR personnel only</p></div>", unsafe_allow_html=True)
        with st.form("login"):
            pw = st.text_input("Password", type="password", placeholder="Enter your password")
            if st.form_submit_button("Sign in", type="primary", use_container_width=True):
                if hmac.compare_digest(pw, st.secrets["APP_PASSWORD"]):
                    st.session_state.ok = True; st.rerun()
                else:
                    st.error("Incorrect password. Please try again.")

if not st.session_state.get("ok"):
    login(); st.stop()

# ---------- Sidebar ----------
with st.sidebar:
    st.image(config.LOGO_PATH, width=120)
    st.markdown("**HR Document Center**")
    st.caption("Generate professional HR documents on company letterhead in Word and PDF.")
    st.divider()
    st.markdown("**Contact details on letterhead**")
    st.caption(f"{config.HR_EMAIL}  \n{config.HR_PHONE}  \n{config.ADDRESS}")
    st.divider()
    if st.button("Sign out", use_container_width=True):
        st.session_state.clear(); st.rerun()

header()

TYPES = ["Offer Letter", "Appointment Letter", "Joining Letter", "Experience Certificate", "Salary Certificate",
         "Warning Letter", "Show Cause Notice", "Explanation Request", "Leave Application", "Leave Approval Letter",
         "Promotion Letter", "Salary Increment Letter", "Transfer Letter", "Resignation Acceptance",
         "Termination Letter", "Employment Agreement", "Non-Disclosure Agreement", "No Objection Certificate",
         "Employment Verification Letter", "Other (describe below)"]

# ---------- Step 1 ----------
st.markdown("<div class='section-title'>Step 1 &nbsp;·&nbsp; Document details</div>", unsafe_allow_html=True)
with st.form("details"):
    c1, c2, c3 = st.columns([2, 1, 1])
    dtype = c1.selectbox("Document type", TYPES)
    lang = c2.selectbox("Language", ["English", "Urdu"])
    tone = c3.selectbox("Tone", ["Formal", "Firm", "Friendly"])
    c4, c5 = st.columns(2)
    emp = c4.text_input("Employee / recipient name", placeholder="e.g. Ahmed Ali")
    dept = c5.text_input("Designation / department", placeholder="e.g. Packing Department")
    req = st.text_area("Requirements", height=150,
        placeholder="Describe what the document should contain. Example: Warning for 3 days of unauthorised absence from 1 to 3 December 2026; "
                    "request a written explanation within 2 working days.")
    go = st.form_submit_button("Generate document", type="primary", use_container_width=True)
st.markdown("<div class='note'>Tip: avoid entering sensitive data such as CNIC numbers or salary figures in the requirements. "
            "Use placeholders and fill them in after downloading.</div>", unsafe_allow_html=True)

if go:
    if not req.strip():
        st.warning("Please describe the document requirements first.")
    else:
        details = "\n".join(x for x in (f"Employee/recipient: {emp}" if emp else "",
                                        f"Designation/department: {dept}" if dept else "", req) if x)
        with st.spinner("Drafting your document..."):
            try:
                st.session_state.body = ai.generate(st.secrets["GEMINI_API_KEY"], dtype, details, lang, tone,
                                                    datetime.date.today().strftime("%d %B %Y"))
                st.session_state.title = dtype.split(" (")[0]
            except ai.AIError as e:
                st.error(str(e))
            except Exception as e:
                st.error(f"Something went wrong ({type(e).__name__}). Please try again.")

# ---------- Step 2 ----------
if "body" in st.session_state:
    st.markdown("<br><div class='section-title'>Step 2 &nbsp;·&nbsp; Review and download</div>", unsafe_allow_html=True)
    title = st.text_input("Document title", st.session_state.title)
    body = st.text_area("Document text (editable)", st.session_state.body, height=400)
    st.caption("Formatting: **bold**, '# Heading' for headings, '- ' for bullet points.")
    docx_bytes = docgen.build_docx(title, body)
    fname = title.strip() or "Document"
    d1, d2 = st.columns(2)
    d1.download_button("Download Word (editable)", docx_bytes, f"{fname}.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
    try:
        d2.download_button("Download PDF", docgen.docx_to_pdf(docx_bytes), f"{fname}.pdf",
                           "application/pdf", use_container_width=True, type="primary")
    except Exception:
        d2.error("PDF could not be created. Please convert the Word file to PDF.")
    st.info("This document was drafted by AI. Please review it carefully before issuing it. "
            "Legal documents should be verified by the company's legal advisor.")
