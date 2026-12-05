import io, os, re, subprocess, tempfile
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import config

BLUE = RGBColor(0x1B, 0x47, 0x82)

def _border(par, side, color="1B4782", sz=8):
    pPr = par._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr"); e = OxmlElement(f"w:{side}")
    for k, v in (("val", "single"), ("sz", str(sz)), ("space", "4"), ("color", color)):
        e.set(qn(f"w:{k}"), v)
    b.append(e); pPr.append(b)

def _add_inline(par, text, size=11):
    """**bold** support"""
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if part:
            r = par.add_run(part); r.bold = (i % 2 == 1); r.font.size = Pt(size)

def build_docx(title, body):
    doc = Document()
    st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.2)
    sec.top_margin, sec.bottom_margin = Cm(1.2), Cm(2.6)
    sec.header_distance, sec.footer_distance = Cm(0.6), Cm(0.8)

    # Header: logo (upar)
    hp = sec.header.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hp.add_run().add_picture(config.LOGO_PATH, height=Cm(2.4))
    _border(hp, "bottom")
    sec.top_margin = Cm(3.6)

    # Footer: HR email, phone, address (neeche)
    fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _border(fp, "top")
    r = fp.add_run(f"{config.COMPANY_NAME} | HR Department"); r.bold = True; r.font.size = Pt(9); r.font.color.rgb = BLUE
    for line in ((f"Email: {config.HR_EMAIL}   |   Phone: {config.HR_PHONE}" if config.HR_EMAIL else f"Phone: {config.HR_PHONE}"), f"Address: {config.ADDRESS}"):
        p = sec.footer.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        rr = p.add_run(line); rr.font.size = Pt(9); rr.font.color.rgb = RGBColor(0x40, 0x40, 0x40)

    # Body
    if title:
        t = doc.add_paragraph(); t.alignment = WD_ALIGN_PARAGRAPH.CENTER
        t.paragraph_format.space_after = Pt(10)
        rt = t.add_run(title.upper()); rt.bold = True; rt.font.size = Pt(14); rt.font.color.rgb = BLUE
    for line in body.splitlines():
        s = line.strip()
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
        if not s:
            p.paragraph_format.space_after = Pt(0); continue
        if s.startswith("# "):
            r = p.add_run(s[2:]); r.bold = True; r.font.size = Pt(12); continue
        if re.match(r"^[-*] ", s):
            p.style = "List Bullet"; s = s[2:]
        _add_inline(p, s)
    bio = io.BytesIO(); doc.save(bio); return bio.getvalue()

def docx_to_pdf(docx_bytes):
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "doc.docx")
        open(src, "wb").write(docx_bytes)
        subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", d, src],
                       check=True, timeout=120, capture_output=True)
        return open(os.path.join(d, "doc.pdf"), "rb").read()
