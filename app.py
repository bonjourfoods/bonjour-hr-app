import datetime, hmac
import streamlit as st
import config, ai, docgen

st.set_page_config(page_title="Bonjour HR Documents", page_icon="📄", layout="centered")

def login():
    st.image(config.LOGO_PATH, width=180)
    st.subheader("HR Login")
    pw = st.text_input("Password", type="password")
    if st.button("Login", type="primary"):
        if hmac.compare_digest(pw, st.secrets["APP_PASSWORD"]):
            st.session_state.ok = True; st.rerun()
        else:
            st.error("Password ghalat hai.")

if not st.session_state.get("ok"):
    login(); st.stop()

st.image(config.LOGO_PATH, width=140)
st.title("HR Document Maker")

TYPES = ["Offer Letter", "Appointment Letter", "Experience Letter", "Warning Notice", "Show Cause Notice",
         "Leave Application", "Termination Letter", "Salary Certificate", "Employment Agreement",
         "NOC / Verification Letter", "Other (requirement mein likhen)"]
c1, c2 = st.columns(2)
dtype = c1.selectbox("Document ki qism", TYPES)
lang = c2.selectbox("Zubaan", ["English", "Urdu (اردو)"])
req = st.text_area("Requirement likhen", height=170,
    placeholder="Misal: Ahmed Ali, Packing Dept, ko 3 din ghair-hazri par warning notice. Date: 1-3 Dec 2026.")

if st.button("Document banayen", type="primary", disabled=not req.strip()):
    with st.spinner("Document ban raha hai..."):
        try:
            text = ai.generate(st.secrets["GEMINI_API_KEY"], dtype, req, lang,
                               datetime.date.today().strftime("%d %B %Y"))
            st.session_state.title = dtype.split(" (")[0]
            st.session_state.body = text
        except Exception as e:
            st.error(f"AI se jawab nahi aaya. Thori der baad dobara try karein. ({type(e).__name__})")

if "body" in st.session_state:
    st.divider()
    st.caption("Neeche text edit kar saktay hain. Edit ke baad dobara files banayen.")
    title = st.text_input("Document ka title", st.session_state.title)
    body = st.text_area("Document text", st.session_state.body, height=380)
    docx_bytes = docgen.build_docx(title, body)
    d1, d2 = st.columns(2)
    d1.download_button("⬇ Word (editable)", docx_bytes, f"{title}.docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document", use_container_width=True)
    try:
        d2.download_button("⬇ PDF", docgen.docx_to_pdf(docx_bytes), f"{title}.pdf",
                           "application/pdf", use_container_width=True)
    except Exception:
        d2.error("PDF nahi bani. Word file se PDF bana lein.")
    st.warning("AI ka draft final karne se pehle zaroor parh lein.")
