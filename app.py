import datetime, hmac
import streamlit as st
import config, ai, docgen, storage
from templates_data import TEMPLATES, URDU_TITLES

st.set_page_config(page_title="Bonjour | HR Document Center", page_icon="📄", layout="centered")

st.markdown("""
<style>
#MainMenu, footer, header [data-testid="stToolbar"] {visibility: hidden;}
.block-container {padding-top: 4.5rem; max-width: 820px;}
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
    page = st.radio("Navigation", ["New Document", "History"], key="nav", label_visibility="collapsed")
    st.divider()
    st.markdown("**Contact details on letterhead**")
    st.caption(f"{config.HR_EMAIL}  \n{config.HR_PHONE}  \n{config.ADDRESS}")
    st.divider()
    if st.button("Sign out", use_container_width=True):
        st.session_state.clear(); st.rerun()

header()

TYPES = list(TEMPLATES.keys())

def load_template():
    st.session_state.req = TEMPLATES[st.session_state.dtype]

def open_doc(row):
    st.session_state.doc_id = row["id"]
    st.session_state.title_edit = row.get("title") or ""
    st.session_state.body_edit = row.get("body") or ""
    st.session_state.fname = row.get("doc_type") or "Document"
    st.session_state.doc_ready = True
    st.session_state.nav = "New Document"

def save_current():
    if st.session_state.get("doc_id"):
        try:
            storage.update(st.session_state.doc_id, st.session_state.title_edit, st.session_state.body_edit)
        except Exception:
            pass

def persistence_note():
    if not storage.is_persistent():
        st.warning("History is currently stored temporarily and may be cleared when the app restarts. "
                   "Connect the database (see setup guide) to keep it permanently.")

# =============== NEW DOCUMENT ===============
if page == "New Document":
    if "req" not in st.session_state:
        st.session_state.dtype = TYPES[0]
        st.session_state.req = TEMPLATES[TYPES[0]]

    st.markdown("<div class='section-title'>Step 1 &nbsp;·&nbsp; Document details</div>", unsafe_allow_html=True)
    with st.container(border=True):
        c1, c2, c3 = st.columns([2, 1, 1])
        dtype = c1.selectbox("Document type", TYPES, key="dtype", on_change=load_template)
        lang = c2.selectbox("Language", ["English", "Urdu"], key="lang")
        tone = c3.selectbox("Tone", ["Formal", "Firm", "Friendly"], key="tone")
        c4, c5 = st.columns(2)
        emp = c4.text_input("Employee / recipient name", key="emp", placeholder="e.g. Ahmed Ali")
        dept = c5.text_input("Designation / department", key="dept", placeholder="e.g. Packing Department")
        st.text_area("Requirements (suggested text, edit freely)", key="req", height=230,
                     help="This text is suggested for the selected document type. Replace the [placeholders] "
                          "and add or remove lines as needed.")
        b1, b2 = st.columns([1, 3])
        b1.button("Reset suggestion", on_click=load_template, use_container_width=True)
        go = b2.button("Generate document", type="primary", use_container_width=True)
    st.markdown("<div class='note'>Tip: avoid entering sensitive data such as CNIC numbers or salary figures. "
                "Keep the [placeholders] and fill them in after downloading.</div>", unsafe_allow_html=True)

    if go:
        req = st.session_state.req
        if not req.strip():
            st.warning("Please describe the document requirements first.")
        else:
            details = "\n".join(x for x in (f"Employee/recipient: {emp}" if emp else "",
                                            f"Designation/department: {dept}" if dept else "", req) if x)
            with st.spinner("Drafting your document..."):
                try:
                    text = ai.generate(st.secrets["GEMINI_API_KEY"], dtype, details, lang, tone,
                                       datetime.date.today().strftime("%d %B %Y"))
                    base = dtype.split(" (")[0]
                    title = (URDU_TITLES.get(dtype, "") if lang == "Urdu" else ("" if base == "Other" else base))
                    st.session_state.title_edit = title
                    st.session_state.body_edit = text
                    st.session_state.fname = base
                    st.session_state.doc_ready = True
                    try:
                        st.session_state.doc_id = storage.add(dtype, title, emp, lang, text)
                    except Exception:
                        st.session_state.doc_id = None
                        st.warning("The document was created but could not be saved to History.")
                except ai.AIError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Something went wrong ({type(e).__name__}). Please try again.")

    if st.session_state.get("doc_ready"):
        st.markdown("<br><div class='section-title'>Step 2 &nbsp;·&nbsp; Review and download</div>", unsafe_allow_html=True)
        title = st.text_input("Document title", key="title_edit")
        body = st.text_area("Document text (editable)", key="body_edit", height=400)
        st.caption("Formatting: **bold**, '# Heading' for headings, '- ' for bullet points.")
        docx_bytes = docgen.build_docx(title, body)
        fname = st.session_state.get("fname", "Document")
        d0, d1, d2 = st.columns(3)
        d0.button("Save changes", on_click=save_current, use_container_width=True, disabled=not st.session_state.get("doc_id"))
        d1.download_button("Download Word (editable)", docx_bytes, f"{fname}.docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            on_click=save_current, use_container_width=True)
        try:
            d2.download_button("Download PDF", docgen.docx_to_pdf(docx_bytes), f"{fname}.pdf",
                               "application/pdf", on_click=save_current, use_container_width=True, type="primary")
        except Exception:
            d2.error("PDF could not be created. Please convert the Word file to PDF.")
        st.info("This document was drafted by AI. Please review it carefully before issuing it. "
                "Legal documents should be verified by the company's legal advisor.")

# =============== HISTORY ===============
else:
    st.markdown("<div class='section-title'>Document history</div>", unsafe_allow_html=True)
    persistence_note()
    q = st.text_input("Search", placeholder="Search by employee, document type or text", label_visibility="collapsed")
    try:
        rows = storage.list_docs(q)
    except Exception:
        rows = []
        st.error("History could not be loaded. Please check the database connection.")
    if not rows:
        st.info("No documents yet. Documents you generate will appear here automatically.")
    st.caption(f"{len(rows)} document(s)")
    for r in rows:
        who = f" · {r['employee']}" if r.get("employee") else ""
        with st.expander(f"{storage.fmt_time(r['created_at'])}  ·  {r['doc_type']}{who}"):
            body = r.get("body") or ""
            st.text(body[:600] + (" ..." if len(body) > 600 else ""))
            a, b, _ = st.columns([1, 1, 3])
            a.button("Open and download", key=f"o{r['id']}", on_click=open_doc, args=(r,), type="primary")
            with b.popover("Delete"):
                st.write("Delete this document permanently?")
                if st.button("Yes, delete", key=f"d{r['id']}"):
                    storage.delete(r["id"]); st.rerun()
