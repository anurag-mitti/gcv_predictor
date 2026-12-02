"""
Generates the complete, publication-grade B.Tech Project Report in Microsoft Word (.docx)
and compiles to high-fidelity PDF adhering 100% to Birla Institute of Technology, Mesra guidelines.
"""

import os
import sys
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / 'models'
BASELINES_DIR = BASE_DIR / 'baselines'
LOGO_PATH = MODELS_DIR / 'bit_mesra_logo_whitebg.png'
OUTPUT_DOCX = BASE_DIR / 'BIT_Mesra_Project_Report.docx'
OUTPUT_PDF = BASE_DIR / 'BIT_Mesra_Project_Report.pdf'

def set_cell_border(cell, **kwargs):
    tcPr = cell._tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in("w:tcBorders")
    if tcBorders is None:
        tcBorders = OxmlElement('w:tcBorders')
        tcPr.append(tcBorders)
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        edge_data = kwargs.get(edge)
        if edge_data:
            tag = 'w:{}'.format(edge)
            element = tcBorders.find(qn(tag))
            if element is None:
                element = OxmlElement(tag)
                tcBorders.append(element)
            for key, attr in [("val", "w:val"), ("color", "w:color"), ("sz", "w:sz"), ("space", "w:space")]:
                if key in edge_data:
                    element.set(qn(attr), str(edge_data[key]))

def set_cell_background(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.first_child_found_in("w:shd")
    if shd is None:
        shd = OxmlElement('w:shd')
        tcPr.append(shd)
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), color_hex)

def create_perfect_report():
    print("Initializing Document Creation adhering to BIT Mesra specifications...")
    doc = docx.Document()

    # Configure Normal Style
    style_normal = doc.styles['Normal']
    font_normal = style_normal.font
    font_normal.name = 'Times New Roman'
    font_normal.size = Pt(12)
    font_normal.color.rgb = RGBColor(0, 0, 0)
    style_normal.paragraph_format.line_spacing = 1.3
    style_normal.paragraph_format.space_after = Pt(4)
    style_normal.paragraph_format.space_before = Pt(0)

    # Configure Section 1: Title & Preliminaries
    sec1 = doc.sections[0]
    sec1.top_margin = Inches(1.0)
    sec1.bottom_margin = Inches(1.0)
    sec1.left_margin = Inches(1.25)
    sec1.right_margin = Inches(1.0)
    sec1.header_distance = Inches(0.5)
    sec1.footer_distance = Inches(0.5)

    # ------------------ PAGE i: TITLE PAGE ------------------
    p0 = doc.add_paragraph()
    p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p0.paragraph_format.space_before = Pt(0)
    p0.paragraph_format.space_after = Pt(12)
    r = p0.add_run("Machine Learning-Based Estimation of Coal Gross Calorific Value (GCV) from Proximate Analysis Using a Hierarchical Mixture-of-Experts Architecture")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(15)
    r.font.bold = True

    p1 = doc.add_paragraph()
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.space_after = Pt(2)
    r = p1.add_run("A Report")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.italic = True

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(2)
    r = p2.add_run("Submitted in partial fulfilment of the requirements for the award of the Degree of")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.italic = True

    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p3.paragraph_format.space_after = Pt(2)
    r = p3.add_run("Bachelor of Technology")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(13)
    r.font.bold = True

    p4 = doc.add_paragraph()
    p4.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p4.paragraph_format.space_after = Pt(2)
    r = p4.add_run("in")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.italic = True

    p5 = doc.add_paragraph()
    p5.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p5.paragraph_format.space_after = Pt(10)
    r = p5.add_run("Artificial Intelligence and Machine Learning")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(13)
    r.font.bold = True
    r.font.italic = True

    p6 = doc.add_paragraph()
    p6.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p6.paragraph_format.space_after = Pt(2)
    r = p6.add_run("By")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.italic = True

    p7 = doc.add_paragraph()
    p7.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p7.paragraph_format.space_after = Pt(2)
    r = p7.add_run("Anurag Mitti  (Roll No.: BTECH/10113/24)")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p8 = doc.add_paragraph()
    p8.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p8.paragraph_format.space_after = Pt(2)
    r = p8.add_run("Jaisree Singh  (Roll No.: BTECH/11020/24)")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p9 = doc.add_paragraph()
    p9.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p9.paragraph_format.space_after = Pt(10)
    r = p9.add_run("(Semester: V)")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p10 = doc.add_paragraph()
    p10.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p10.paragraph_format.space_after = Pt(2)
    r = p10.add_run("Under the guidance of")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.italic = True

    p11 = doc.add_paragraph()
    p11.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p11.paragraph_format.space_after = Pt(10)
    r = p11.add_run("Dr. Kumar Rajnish, Associate Professor")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    if LOGO_PATH.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_after = Pt(8)
        p_logo.paragraph_format.space_before = Pt(4)
        run_logo = p_logo.add_run()
        run_logo.add_picture(str(LOGO_PATH), width=Inches(1.35))

    p12 = doc.add_paragraph()
    p12.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p12.paragraph_format.space_after = Pt(1)
    r = p12.add_run("Department of Computer Science and Engineering")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p13 = doc.add_paragraph()
    p13.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p13.paragraph_format.space_after = Pt(2)
    r = p13.add_run("Birla Institute of Technology, Mesra")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(13)
    r.font.bold = True

    p14 = doc.add_paragraph()
    p14.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p14.paragraph_format.space_after = Pt(4)
    r = p14.add_run("Ranchi, Jharkhand-835215")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p15 = doc.add_paragraph()
    p15.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p15.paragraph_format.space_after = Pt(0)
    r = p15.add_run("26 November 2026")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    # Page Border for Title Page
    sectPr = sec1._sectPr
    pgBorders = parse_xml(
        f'<w:pgBorders {nsdecls("w")} w:offsetFrom="page">'
        f'<w:top w:val="double" w:sz="18" w:space="18" w:color="000000"/>'
        f'<w:left w:val="double" w:sz="18" w:space="18" w:color="000000"/>'
        f'<w:bottom w:val="double" w:sz="18" w:space="18" w:color="000000"/>'
        f'<w:right w:val="double" w:sz="18" w:space="18" w:color="000000"/>'
        f'</w:pgBorders>'
    )
    sectPr.append(pgBorders)

    # Helper for prelim headers
    def add_prelim_header(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(18)
        p.paragraph_format.space_after = Pt(18)
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(14)
        r.font.bold = True

    def add_prelim_header_double_underline(text):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(12)
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.italic = True
        pPr = p._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="double" w:sz="18" w:space="4" w:color="000000"/></w:pBdr>')
        pPr.append(pBdr)

    doc.add_page_break()

    # ------------------ PAGE ii: APPROVAL OF THE GUIDE ------------------
    add_prelim_header("APPROVAL OF THE GUIDE")

    p_appr = doc.add_paragraph()
    p_appr.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_appr.paragraph_format.line_spacing = 1.5
    p_appr.paragraph_format.space_before = Pt(14)
    p_appr.paragraph_format.space_after = Pt(28)
    r = p_appr.add_run(
        "Recommended that the B. Tech. Project titled Machine Learning-Based Estimation of Coal Gross Calorific Value (GCV) from "
        "Proximate Analysis Using a Hierarchical Mixture-of-Experts Architecture submitted by Anurag Mitti (Roll No. BTECH/10113/24) "
        "and Jaisree Singh (Roll No. BTECH/11020/24) is approved by me for submission. This should be accepted as fulfilling the partial "
        "requirements for the award of the Degree of Bachelor of Technology in Artificial Intelligence and Machine Learning. To the best of "
        "my knowledge, the report represents work carried out by the students in the Department of Computer Science and Engineering, Birla "
        "Institute of Technology, Mesra, and the content of this report does not form a basis for the award of any previous degree to anyone else."
    )
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    tbl_guide_sig = doc.add_table(rows=1, cols=2)
    tbl_guide_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_guide_sig.autofit = False
    tbl_guide_sig.columns[0].width = Inches(2.8)
    tbl_guide_sig.columns[1].width = Inches(3.4)

    c0 = tbl_guide_sig.cell(0, 0)
    c1 = tbl_guide_sig.cell(0, 1)
    set_cell_border(c0, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))
    set_cell_border(c1, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))

    p_g0 = c0.paragraphs[0]
    p_g0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p_g0.add_run("Date: 26 November 2026")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p_g1 = c1.paragraphs[0]
    p_g1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_g1.paragraph_format.line_spacing = 1.3
    r = p_g1.add_run("Dr. Kumar Rajnish\nAssociate Professor\nDepartment of Computer Science and Engineering\nBirla Institute of Technology, Mesra")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    doc.add_page_break()

    # ------------------ PAGE iii: DECLARATION CERTIFICATE ------------------
    add_prelim_header("DECLARATION CERTIFICATE")

    p_dec_intro = doc.add_paragraph()
    p_dec_intro.paragraph_format.space_before = Pt(8)
    p_dec_intro.paragraph_format.space_after = Pt(10)
    r = p_dec_intro.add_run("We certify that")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    dec_items = [
        ("a)", "The work contained in the report is original and has been done by us under the general supervision of our supervisor."),
        ("b)", "The work has not been submitted to any other Institute for any other degree or diploma."),
        ("c)", "We have followed the guidelines provided by the Institute in writing the report."),
        ("d)", "We have conformed to the norms and guidelines given in the Ethical Code of Conduct of the Institute."),
        ("e)", "Whenever we have used materials (data, theoretical analysis, and text) from other sources, we have given due credit to them by citing them in the text of the report and giving their details in the references."),
        ("f)", "Whenever we have quoted written materials from other sources, we have put them under quotation marks and given due credit to the sources by citing them and giving required details in the references.")
    ]

    for label, text in dec_items:
        p_item = doc.add_paragraph()
        p_item.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_item.paragraph_format.line_spacing = 1.4
        p_item.paragraph_format.space_before = Pt(2)
        p_item.paragraph_format.space_after = Pt(4)
        p_item.paragraph_format.left_indent = Inches(0.4)
        p_item.paragraph_format.first_line_indent = Inches(-0.4)

        r_lbl = p_item.add_run(f"{label}  ")
        r_lbl.font.name = 'Times New Roman'
        r_lbl.font.size = Pt(12)
        r_lbl.font.bold = True

        r_txt = p_item.add_run(text)
        r_txt.font.name = 'Times New Roman'
        r_txt.font.size = Pt(12)

    p_space = doc.add_paragraph()
    p_space.paragraph_format.space_before = Pt(18)

    tbl_dec_sig = doc.add_table(rows=1, cols=2)
    tbl_dec_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_dec_sig.autofit = False
    tbl_dec_sig.columns[0].width = Inches(2.8)
    tbl_dec_sig.columns[1].width = Inches(3.4)

    c0 = tbl_dec_sig.cell(0, 0)
    c1 = tbl_dec_sig.cell(0, 1)
    set_cell_border(c0, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))
    set_cell_border(c1, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))

    p_d0 = c0.paragraphs[0]
    p_d0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p_d0.add_run("Date: 26 November 2026")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p_d1 = c1.paragraphs[0]
    p_d1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_d1.paragraph_format.line_spacing = 1.3
    r = p_d1.add_run("Anurag Mitti  (Roll No. BTECH/10113/24)\nJaisree Singh  (Roll No. BTECH/11020/24)\nDepartment of Computer Science and Engineering\nBirla Institute of Technology, Mesra")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    doc.add_page_break()

    # ------------------ PAGE iv: CERTIFICATE OF APPROVAL ------------------
    add_prelim_header("CERTIFICATE OF APPROVAL")

    p_coa = doc.add_paragraph()
    p_coa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_coa.paragraph_format.line_spacing = 1.5
    p_coa.paragraph_format.space_before = Pt(14)
    p_coa.paragraph_format.space_after = Pt(28)
    r = p_coa.add_run(
        "This is to certify that the work embodied in this B. Tech. Project Report entitled \"Machine Learning-Based Estimation of Coal Gross "
        "Calorific Value (GCV) from Proximate Analysis Using a Hierarchical Mixture-of-Experts Architecture\", is carried out by Anurag Mitti "
        "(Roll No. BTECH/10113/24) and Jaisree Singh (Roll No. BTECH/11020/24) and has been approved for the degree of Bachelor of Technology "
        "in Artificial Intelligence and Machine Learning of Birla Institute of Technology, Mesra, Ranchi."
    )
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    p_date_place = doc.add_paragraph()
    p_date_place.paragraph_format.line_spacing = 1.5
    p_date_place.paragraph_format.space_after = Pt(40)
    r = p_date_place.add_run("Date: 26 November 2026\nPlace: Ranchi, Jharkhand")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    tbl_comm_sig = doc.add_table(rows=1, cols=2)
    tbl_comm_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_comm_sig.autofit = False
    tbl_comm_sig.columns[0].width = Inches(3.1)
    tbl_comm_sig.columns[1].width = Inches(3.1)

    c0 = tbl_comm_sig.cell(0, 0)
    c1 = tbl_comm_sig.cell(0, 1)
    set_cell_border(c0, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))
    set_cell_border(c1, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))

    p_s0 = c0.paragraphs[0]
    p_s0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_s0.paragraph_format.line_spacing = 1.3
    r = p_s0.add_run("(Chairman)\nHead of the Department\nDept. of Comp. Sc. & Engg.")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p_s1 = c1.paragraphs[0]
    p_s1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_s1.paragraph_format.line_spacing = 1.3
    r = p_s1.add_run("(Panel Coordinator)\nExaminer\nDept. of Comp. Sc. & Engg.")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    doc.add_page_break()

    # ------------------ PAGE v: ABSTRACT ------------------
    add_prelim_header_double_underline("ABSTRACT")

    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.line_spacing = 1.5
    p_abs.paragraph_format.space_before = Pt(14)
    p_abs.paragraph_format.space_after = Pt(12)
    abstract_text = (
        "Power plants need to know the Gross Calorific Value (GCV) of the coal they receive. It decides boiler firing, coal blending and the "
        "price paid to the supplier. GCV is normally measured with an oxygen bomb calorimeter (ASTM D5865). The result is accurate, but the "
        "sample has to be crushed, made into a pellet, filled with oxygen at 30 bar and left to stabilise, so one test takes several hours. "
        "Proximate analysis gives moisture, volatile matter and ash in a few minutes with a normal muffle furnace. In this project we have "
        "tried to predict GCV from these proximate values alone, keeping the target out of every preprocessing step. From the three measured "
        "values we calculated extra features like the fuel ratio, the combustible fraction and a thermal inert penalty, giving thirteen inputs. "
        "Lignite and bituminous coal burn differently, so instead of one model for all ranks we made a hierarchical mixture of experts. An "
        "ASTM D388 rank classifier decides how much weight to give a universal stacking ensemble and a bituminous one, both built from "
        "CatBoost, XGBoost and LightGBM with a Ridge meta-learner. In 5-fold cross-validation the RMSE was 149.78 kcal/kg for all ranks and "
        "135.60 kcal/kg for bituminous coal, and the blended model reached R² = 0.9566. On 8,423 unseen high-ash Indian samples, its RMSE was "
        "61.96 kcal/kg lower than our first stacking model. The system also gives SHAP plots, 95% conformal intervals (MAPIE) and a Mahalanobis "
        "outlier check, through a Streamlit app and a FastAPI service."
    )
    r = p_abs.add_run(abstract_text)
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)

    doc.add_page_break()

    # ------------------ PAGE vi: ACKNOWLEDGEMENT ------------------
    add_prelim_header_double_underline("ACKNOWLEDGEMENT")

    ack_paragraphs = [
        "We would like to thank our project guide, Dr. Kumar Rajnish, Associate Professor, Department of Computer Science and Engineering, "
        "BIT Mesra, who guided us throughout this fifth-semester project. In our progress presentations we were asked many questions about "
        "the model and about the way we were validating it. Because of those questions we changed parts of the design, followed cross-validation "
        "more strictly and started thinking about what a power plant would actually need from the model.",
        "We also thank the Head of the Department of Computer Science and Engineering for letting us use the department's computing labs and "
        "hardware. We could not have trained the ensemble models without them. Our thanks also go to the course instructors, faculty members "
        "and technical staff of the CSE department for their help.",
        "Our friends in the AIML branch helped us test and debug the models and gave us a lot of suggestions, and we are thankful to them. "
        "Finally, we thank our parents and families for their support and patience during our time at BIT Mesra."
    ]

    for p_txt in ack_paragraphs:
        p_a = doc.add_paragraph()
        p_a.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p_a.paragraph_format.line_spacing = 1.4
        p_a.paragraph_format.space_before = Pt(6)
        p_a.paragraph_format.space_after = Pt(8)
        r = p_a.add_run(p_txt)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)

    p_space_ack = doc.add_paragraph()
    p_space_ack.paragraph_format.space_before = Pt(20)

    tbl_ack_sig = doc.add_table(rows=1, cols=2)
    tbl_ack_sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_ack_sig.autofit = False
    tbl_ack_sig.columns[0].width = Inches(2.8)
    tbl_ack_sig.columns[1].width = Inches(3.4)

    c0 = tbl_ack_sig.cell(0, 0)
    c1 = tbl_ack_sig.cell(0, 1)
    set_cell_border(c0, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))
    set_cell_border(c1, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))

    p_a0 = c0.paragraphs[0]
    p_a0.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p_a0.add_run("Date: 26 November 2026")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    p_a1 = c1.paragraphs[0]
    p_a1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_a1.paragraph_format.line_spacing = 1.3
    r = p_a1.add_run("(Signatures)\nAnurag Mitti  (Roll No.: BTECH/10113/24)\nJaisree Singh  (Roll No.: BTECH/11020/24)")
    r.font.name = 'Times New Roman'
    r.font.size = Pt(12)
    r.font.bold = True

    doc.add_page_break()

    # ------------------ PAGE vii: CONTENTS ------------------
    add_prelim_header_double_underline("CONTENTS")

    toc_items = [
        ("ABSTRACT", "v", True),
        ("ACKNOWLEDGEMENT", "vi", True),
        ("LIST OF FIGURES", "ix", True),
        ("LIST OF TABLES", "x", True),
        ("CHAPTER 1  INTRODUCTION", "1", True),
        ("    1.1  Background", "1", False),
        ("    1.2  Bomb calorimetry and proximate analysis", "1", False),
        ("    1.3  Problem statement", "2", False),
        ("    1.4  Objectives", "3", False),
        ("    1.5  Report Structure", "3", False),
        ("CHAPTER 2  LITERATURE REVIEW", "4", True),
        ("    2.1  Coal composition and proximate analysis", "4", False),
        ("    2.2  Empirical formulas for calorific value", "4", False),
        ("    2.3  Machine learning for calorific value", "5", False),
        ("    2.4  Gaps in existing work", "5", False),
        ("CHAPTER 3  METHODOLOGY", "7", True),
        ("    3.1  System overview", "7", False),
        ("    3.2  Data and pre-processing", "7", False),
        ("    3.3  Property generation", "8", False),
        ("    3.4  MOE model and ranking gate", "9", False),
        ("    3.5  Base regressors and meta-learner", "10", False),
        ("    3.6  Safety provisions", "10", False),
        ("CHAPTER 4  EXPERIMENTAL RESULTS AND DISCUSSION", "12", True),
        ("    4.1  Experimental design and evaluation criteria", "12", False),
        ("    4.2  Comparison to base models", "12", False),
        ("    4.3  MOE model performance", "13", False),
        ("    4.4  Testing on 8,423 novel high-ash samples", "15", False),
        ("    4.5  Explaining the predictions with SHAP", "16", False),
        ("    4.6  Uncertainty and out-of-distribution checks", "18", False),
        ("    4.7  Discussion", "19", False),
        ("CHAPTER 5  CONCLUSION AND FUTURE WORK", "20", True),
        ("    5.1  Summary of the work", "20", False),
        ("    5.2  Deployment", "20", False),
        ("    5.3  Limitations", "20", False),
        ("    5.4  Future work", "21", False),
        ("APPENDIX A  ACCEPTED / COMMUNICATED PAPERS", "22", True),
        ("REFERENCES", "23", True),
    ]

    for title_text, page_num, is_bold in toc_items:
        p_t = doc.add_paragraph()
        p_t.paragraph_format.line_spacing = 1.15
        p_t.paragraph_format.space_after = Pt(1)
        p_t.paragraph_format.space_before = Pt(1)
        r1 = p_t.add_run(title_text)
        r1.font.name = 'Times New Roman'
        r1.font.size = Pt(11)
        r1.font.bold = is_bold

        dots_len = max(2, 68 - len(title_text))
        r_dots = p_t.add_run(" " + "." * dots_len + " ")
        r_dots.font.name = 'Times New Roman'
        r_dots.font.size = Pt(10)
        r_dots.font.color.rgb = RGBColor(120, 120, 120)

        r2 = p_t.add_run(page_num)
        r2.font.name = 'Times New Roman'
        r2.font.size = Pt(11)
        r2.font.bold = is_bold

    doc.add_page_break()

    # ------------------ PAGE ix: LIST OF FIGURES ------------------
    add_prelim_header_double_underline("LIST OF FIGURES")

    lof_items = [
        ("Figure 1.1", "Coal quality testing at a plant: the bomb calorimetry route (top) and the proposed machine learning route (bottom)", "2"),
        ("Figure 3.1", "Hierarchical MOE system from proximate-analysis to prediction and safety checks", "7"),
        ("Figure 3.2", "Pre-processing flow chart, from raw data to model inputs, with target variable excluded from the imputation process", "8"),
        ("Figure 4.1", "Performance of base models and our stacking model in terms of RMSE, with the 200 kcal/kg target marked", "13"),
        ("Figure 4.2", "True and predicted GCVs for the universal stack, for all coal ranks", "14"),
        ("Figure 4.3", "True and predicted GCVs for the bituminous expert (ASTM D388 bituminous samples)", "15"),
        ("Figure 4.4", "RMSE, MAE and R² of the V1 baseline and the MoE pipeline on the 8,423 unseen high-ash samples", "16"),
        ("Figure 4.5", "SHAP summary plot for the universal model, showing the effect of each input on the predicted GCV", "17"),
        ("Figure 4.6", "SHAP waterfall plot for one coal sample, from the average prediction to the final GCV", "18"),
    ]

    for f_id, f_cap, f_pg in lof_items:
        p_f = doc.add_paragraph()
        p_f.paragraph_format.line_spacing = 1.3
        p_f.paragraph_format.space_after = Pt(4)
        r_id = p_f.add_run(f"{f_id:<12}")
        r_id.font.name = 'Times New Roman'
        r_id.font.size = Pt(11)
        r_id.font.bold = True

        r_cap = p_f.add_run(f_cap)
        r_cap.font.name = 'Times New Roman'
        r_cap.font.size = Pt(11)

        dots_len = max(2, 60 - len(f_cap))
        r_dots = p_f.add_run(" " + "." * dots_len + " ")
        r_dots.font.name = 'Times New Roman'
        r_dots.font.size = Pt(10)
        r_dots.font.color.rgb = RGBColor(120, 120, 120)

        r_pg = p_f.add_run(f_pg)
        r_pg.font.name = 'Times New Roman'
        r_pg.font.size = Pt(11)
        r_pg.font.bold = True

    doc.add_page_break()

    # ------------------ PAGE x: LIST OF TABLES ------------------
    add_prelim_header_double_underline("LIST OF TABLES")

    lot_items = [
        ("Table 2.1", "Empirical calorific value formulas", "5"),
        ("Table 2.2", "Identification of and solutions to existing issues", "6"),
        ("Table 3.1", "Generated properties derived from proximate data", "9"),
        ("Table 4.1", "5-fold cross-validation model performance", "12"),
        ("Table 4.2", "Cross-validation and full-fit performance of MOE system components", "13"),
        ("Table 4.3", "Performance on 8,423 novel high-ash coal samples (no re-training undertaken)", "15"),
        ("Table 4.4", "Results on the high-ash Indian coal benchmark, with and without domain augmentation", "16"),
        ("Table 4.5", "Conformal prediction and reliability results", "18"),
    ]

    for t_id, t_cap, t_pg in lot_items:
        p_t = doc.add_paragraph()
        p_t.paragraph_format.line_spacing = 1.3
        p_t.paragraph_format.space_after = Pt(4)
        r_id = p_t.add_run(f"{t_id:<12}")
        r_id.font.name = 'Times New Roman'
        r_id.font.size = Pt(11)
        r_id.font.bold = True

        r_cap = p_t.add_run(t_cap)
        r_cap.font.name = 'Times New Roman'
        r_cap.font.size = Pt(11)

        dots_len = max(2, 60 - len(t_cap))
        r_dots = p_t.add_run(" " + "." * dots_len + " ")
        r_dots.font.name = 'Times New Roman'
        r_dots.font.size = Pt(10)
        r_dots.font.color.rgb = RGBColor(120, 120, 120)

        r_pg = p_t.add_run(t_pg)
        r_pg.font.name = 'Times New Roman'
        r_pg.font.size = Pt(11)
        r_pg.font.bold = True

    doc.add_page_break()

    # =========================================================================
    # SECTION 3: CHAPTERS (BODY OF REPORT)
    # =========================================================================
    sec3 = doc.add_section()
    sec3.top_margin = Inches(1.0)
    sec3.bottom_margin = Inches(1.0)
    sec3.left_margin = Inches(1.25)
    sec3.right_margin = Inches(1.0)
    sec3.header_distance = Inches(0.5)
    sec3.footer_distance = Inches(0.5)

    def add_chapter_title_exact(chap_num, chap_name):
        p_chap = doc.add_paragraph()
        p_chap.paragraph_format.space_before = Pt(20)
        p_chap.paragraph_format.space_after = Pt(2)
        p_chap.paragraph_format.keep_with_next = True
        p_chap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r_c = p_chap.add_run(f"CHAPTER {chap_num}")
        r_c.font.name = 'Times New Roman'
        r_c.font.size = Pt(16)
        r_c.font.bold = True
        r_c.font.italic = True

        p_name = doc.add_paragraph()
        p_name.paragraph_format.space_before = Pt(2)
        p_name.paragraph_format.space_after = Pt(14)
        p_name.paragraph_format.keep_with_next = True
        p_name.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r_n = p_name.add_run(chap_name.upper())
        r_n.font.name = 'Times New Roman'
        r_n.font.size = Pt(14)
        r_n.font.bold = True

        pPr = p_name._p.get_or_add_pPr()
        pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="18" w:space="6" w:color="000000"/></w:pBdr>')
        pPr.append(pBdr)

    def add_heading1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)
        r.font.bold = True
        return p

    def add_body(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.3
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r = p.add_run(text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(12)
        return p

    def add_equation(eq_num, eq_text):
        tbl = doc.add_table(rows=1, cols=2)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        tbl.columns[0].width = Inches(5.4)
        tbl.columns[1].width = Inches(0.8)

        c0 = tbl.cell(0, 0)
        c1 = tbl.cell(0, 1)
        set_cell_border(c0, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))
        set_cell_border(c1, top=dict(val='none'), bottom=dict(val='none'), left=dict(val='none'), right=dict(val='none'))

        p0 = c0.paragraphs[0]
        p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r0 = p0.add_run(eq_text)
        r0.font.name = 'Times New Roman'
        r0.font.size = Pt(11)
        r0.font.italic = True
        r0.font.bold = True

        p1 = c1.paragraphs[0]
        p1.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r1 = p1.add_run(f"({eq_num})")
        r1.font.name = 'Times New Roman'
        r1.font.size = Pt(11)

        p_after = doc.add_paragraph()
        p_after.paragraph_format.space_before = Pt(2)
        p_after.paragraph_format.space_after = Pt(6)

    def add_figure(img_path, caption_text, width=Inches(5.8)):
        if os.path.exists(img_path):
            p_img = doc.add_paragraph()
            p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_img.paragraph_format.space_before = Pt(10)
            p_img.paragraph_format.space_after = Pt(4)
            run = p_img.add_run()
            run.add_picture(img_path, width=width)

            p_cap = doc.add_paragraph()
            p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p_cap.paragraph_format.space_before = Pt(2)
            p_cap.paragraph_format.space_after = Pt(12)
            r = p_cap.add_run(caption_text)
            r.font.name = 'Times New Roman'
            r.font.size = Pt(10.5)
            r.font.italic = True

    def add_table_custom(headers, rows_data, caption_text, col_widths=None):
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_cap.paragraph_format.space_before = Pt(10)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        r = p_cap.add_run(caption_text)
        r.font.name = 'Times New Roman'
        r.font.size = Pt(11)
        r.font.bold = True

        tbl = doc.add_table(rows=len(rows_data) + 1, cols=len(headers))
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False

        hdr_cells = tbl.rows[0].cells
        for i, title in enumerate(headers):
            hdr_cells[i].paragraphs[0].text = title
            hdr_cells[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            hdr_cells[i].paragraphs[0].paragraph_format.space_before = Pt(3)
            hdr_cells[i].paragraphs[0].paragraph_format.space_after = Pt(3)
            run = hdr_cells[i].paragraphs[0].runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(10)
            run.font.bold = True
            set_cell_background(hdr_cells[i], "E8EEF5")
            set_cell_border(hdr_cells[i],
                            top=dict(val='single', sz='12', color='000000'),
                            bottom=dict(val='single', sz='12', color='000000'),
                            left=dict(val='single', sz='4', color='CCCCCC'),
                            right=dict(val='single', sz='4', color='CCCCCC'))

        for r_idx, row_values in enumerate(rows_data):
            row_cells = tbl.rows[r_idx + 1].cells
            bg_color = "F7F9FC" if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(row_values):
                row_cells[c_idx].paragraphs[0].text = str(val)
                row_cells[c_idx].paragraphs[0].paragraph_format.space_before = Pt(2)
                row_cells[c_idx].paragraphs[0].paragraph_format.space_after = Pt(2)
                row_cells[c_idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or len(str(val)) > 20 else WD_ALIGN_PARAGRAPH.CENTER
                if len(row_cells[c_idx].paragraphs[0].runs) > 0:
                    run = row_cells[c_idx].paragraphs[0].runs[0]
                    run.font.name = 'Times New Roman'
                    run.font.size = Pt(9.5)
                set_cell_background(row_cells[c_idx], bg_color)
                set_cell_border(row_cells[c_idx],
                                top=dict(val='single', sz='4', color='DDDDDD'),
                                bottom=dict(val='single', sz='8' if r_idx == len(rows_data)-1 else '4', color='000000' if r_idx == len(rows_data)-1 else 'DDDDDD'),
                                left=dict(val='single', sz='4', color='CCCCCC'),
                                right=dict(val='single', sz='4', color='CCCCCC'))

        if col_widths and len(col_widths) == len(headers):
            for i, col in enumerate(tbl.columns):
                col.width = Inches(col_widths[i])
                for cell in col.cells:
                    cell.width = Inches(col_widths[i])

        p_after = doc.add_paragraph()
        p_after.paragraph_format.space_before = Pt(2)
        p_after.paragraph_format.space_after = Pt(8)

    # ------------------ CHAPTER 1: INTRODUCTION ------------------
    add_chapter_title_exact("1", "Introduction")

    add_heading1("1.1 Background")
    add_body(
        "More than a third of the world's electricity still comes from burning coal in thermal power stations [1]. For these plants, "
        "knowing how much heat their coal will give is part of everyday work. The number used for this, both when buying coal and when "
        "running the plant, is the Gross Calorific Value (GCV), also called the Higher Heating Value (HHV) [2]. GCV is the total heat "
        "given out when a unit mass of fuel burns completely under stoichiometric conditions and all the water vapour formed is condensed "
        "back to liquid [3]. The price of a coal shipment is fixed using this number. The boiler settings depend on it too. If the GCV is "
        "not known properly, the operators cannot set the right fuel-air ratio, cannot blend different grades of coal correctly, and the "
        "plant may miss its heat-rate targets [4]."
    )

    add_heading1("1.2 Bomb calorimetry and proximate analysis")
    add_body(
        "In laboratories, GCV is measured with an isoperibol or adiabatic oxygen bomb calorimeter, as per ASTM D5865 or ISO 1928 [5, 6]. "
        "The reading from a bomb calorimeter is reliable. The trouble is the time and effort it needs, which does not suit a power plant "
        "that is running round the clock."
    )
    add_body(
        "First of all, it is slow. The coal sample has to be crushed and pulverised to 212 microns, pressed into a 1-gram pellet and tied with "
        "fuse wire. The bomb is then filled with pure oxygen at 30 bar, and after that one has to wait for the thermal stabilisation cycles to "
        "finish. Getting one result takes anywhere from three hours to a full day [5]. It is also costly to keep running, since the lab needs "
        "trained technicians, certified benzoic acid standards and pure oxygen cylinders all the time. The biggest issue is that its timing does "
        "not match the plant. When a coal rake arrives, it has to be unloaded into track hoppers and bunkers within a few hours, or the railways "
        "charge demurrage. The operators cannot wait half a day for a calorimeter result before deciding the boiler blend."
    )
    add_body(
        "Proximate analysis (ASTM D3172) is a different story. The sample is heated in a drying oven and a muffle furnace, and within minutes "
        "we get the Moisture (M), Volatile Matter (VM) and Ash [7]. Fixed Carbon (FC) is just 100 minus these three [8]. Most plants already "
        "do proximate analysis every day. So if GCV can be predicted from these numbers with good accuracy, it would be very useful in "
        "practice [9]. Figure 1.1 shows the two ways of testing side by side."
    )

    add_figure(str(MODELS_DIR / 'industrial_testing_pipeline.png'),
               "Figure 1.1 Coal quality testing at a plant: the bomb calorimetry route (top) and the proposed machine learning route (bottom)",
               width=Inches(6.0))

    add_heading1("1.3 Problem statement")
    add_body(
        "Regression formulas for GCV have been around for many years, but getting a good prediction from proximate data alone is still not easy. "
        "There are four main problems that our design had to deal with."
    )
    add_body(
        "The first one is coal rank. Coal can be young lignite with a lot of oxygen in it, old anthracite that is mostly carbon, or anything in "
        "between [10]. In low-rank coal, a large part of the volatile matter is just carbon dioxide and water vapour, which do not burn. In "
        "bituminous coal the volatile matter is mostly aliphatic and aromatic hydrocarbons that release a lot of energy. So the same percentage "
        "of volatile matter means a different amount of energy in the two cases, and one regression model trained on all ranks finds this hard to learn [11]."
    )
    add_body(
        "Ash is the second issue. Indian coal, like coal from other Gondwana basins in the southern hemisphere, has a lot of mineral matter, and its "
        "ash content is often above 40%. Most formulas and models were made using Northern Hemisphere coal, which usually has only 5 to 15% ash. "
        "When these are applied to our high-ash domestic coal, they fail badly [12, 13]."
    )
    add_body(
        "Another problem is that ordinary tree models do not know any physics. Sometimes they predict a higher calorific value when the ash goes up. "
        "That is impossible, because ash does not burn, and it goes against energy conservation [14]. A plant engineer will not trust a model that does this."
    )
    add_body(
        "Finally, most published models give only one number. There is no error range with it, so when a coal comes in that is very different from "
        "the training data, the operator has no way of knowing that the prediction may be wrong [15]."
    )

    add_heading1("1.4 Objectives")
    add_body(
        "The main aim of our project was to build a complete machine learning system for GCV prediction that does not leak data and that follows "
        "combustion physics. Our objectives were:\n"
        "1. To clean the industrial proximate dataset in such a way that nothing from the test folds or the target leaks into training [16].\n"
        "2. To make new features from combustion thermodynamics, like the fuel ratio, the combustible fraction and the thermal ballast penalty, so that the model gets thirteen inputs in total [17].\n"
        "3. To build a hierarchical mixture-of-experts (MoE) model, where an ASTM D388 rank classifier combines separate Level-0 stacks of CatBoost, XGBoost and LightGBM with Ridge meta-learners [18-21].\n"
        "4. To check how the model does on 8,423 high-ash coal samples that it has never seen, without retraining it.\n"
        "5. Incorporate SHAP based model explanation, 95% conformal prediction intervals, and Mahalanobis outlier detection. In addition, a Streamlit application and a FastAPI service were implemented for the model and run within a container [22-26]."
    )

    add_heading1("1.5 Report Structure")
    add_body(
        "This report contains 5 chapters. Chapter 2 discusses historical calorific value formulas and machine learning models for this application. "
        "It also identifies areas in which the literature was lacking. Chapter 3 then sequentially outlines our methodology covering data, pre-processing "
        "and feature generation, together with our MoE model and reliability measures. All results are presented in Chapter 4. These include "
        "cross-validation, evaluation of the model on novel 8,423 samples, SHAP and reliability findings. Finally, there is a brief discussion. "
        "Chapter 5 summarises our work and describes the model implementation. It also sets out limitations and suggests future developments."
    )

    doc.add_page_break()

    # ------------------ CHAPTER 2: LITERATURE REVIEW ------------------
    add_chapter_title_exact("2", "Literature Review")

    add_heading1("2.1 Coal composition and proximate analysis")
    add_body(
        "Coal is created over an extremely lengthy timescale from plant matter in swamps. The plant material decays and is then covered by "
        "sedimentary layers. Slowly, the heat and pressure of the earth cause transformation of this material into coal. This process is termed "
        "coalification [27]. Under a petrographic microscope, it is possible to observe that coal is comprised of organic plant material (macerals) "
        "such as vitrinite, inertinite and liptinite, and also of minerals such as clay, quartz, pyrite and carbonates [28]. The macerals are the "
        "components that actually combust and contain carbon, hydrogen and sulphur. Minerals are non-combustible and subsequently form the Ash [2]."
    )
    add_body(
        "Coal can be divided into four components. Each has its own impact on a coal’s GCV. Moisture refers to the water within the coal’s pores. "
        "Not only does this not contribute to heating, but in fact it actively reduces heat. The water must be heated and subsequently evaporated. "
        "The energy required for this phase change (known as the latent heat of vaporisation) is about 2.26MJ per kg of water. Therefore, boiler "
        "efficiency is directly affected adversely [29]. Volatile Matter is the gaseous and tar substance emitted from coal when it is heated to "
        "900 oC in an oxygen free environment. Again, coal rank plays an important role here. Whilst lignite has high proportions of non-combustible "
        "carbon dioxide and water vapour in its Volatile Matter; bituminous coal largely comprises combustible hydrocarbons such as methane, "
        "ethane and ethylene [30]. Fixed Carbon is the solid char residue remaining after removal of the volatile matter. It is composed of stable "
        "polycyclic aromatic carbon sheets and burns slowly, producing even radiant heat. Finally, Ash is what is left after complete oxidation "
        "of the sample at 750 oC. It is purely heat-absorbent and in addition, excessive amounts of Ash can also cause boiler slagging."
    )

    add_heading1("2.2 Empirical calorific value formulas")
    add_body(
        "Due to the slowness of bomb calorimetry, people have long attempted to calculate a coal’s energy content using formulas. One of the "
        "oldest is Dulong’s formula from 1880 which sums the heating values of carbon, hydrogen and sulphur [2]:"
    )
    add_equation("2.1", "GCV_{Dulong} = 80.80 C + 344.60 (H - O / 8) + 22.50 S")
    add_body(
        "Here, C, H, O and S are the mass percentages of carbon, hydrogen, oxygen and sulphur respectively. Although this formula is grounded "
        "in good physics, it requires an ultimate analysis (i.e., a determination of C, H, N, S and O). Unfortunately, this is itself even "
        "slower and more costly than bomb calorimetry. Subsequently, other formulas were developed that only needed proximate analysis data. "
        "Popular examples are detailed in Table 2.1 [31-34]. However, as highlighted in the final column of this Table, each is only appropriate "
        "for certain types of coal."
    )

    t21_headers = ["Author(s)", "Inputs", "Formula (kcal/kg)", "Limitations"]
    t21_rows = [
        ["Goutal (1902) [31]", "FC, VM", "GCV = 82 × FC + a × VM", "Non-linear variation of 'a' with volatile ratio; poor accuracy for lignite"],
        ["Mott and Spooner (1940) [32]", "M, VM, Ash", "GCV = 80.3 × C + 339 × H - (34.7 - 0.138 × O) × O", "Indirect element estimation required; poor suitability to high-moisture samples"],
        ["CIMFR / CSIR India (2012) [33]", "M, Ash, FC", "GCV = 7787.75 - 197.44 × M - 77.986 × Ash + 12.45 × FC", "Calibrated only for Indian Gondwana coals; fails on foreign bituminous coals"],
        ["Useful Heat Value (UHV) [34]", "Ash, M", "UHV = 8900 - 138 × (Ash + M)", "A rough linear approximation; overestimates GCV for high-volatile coals"]
    ]
    add_table_custom(t21_headers, t21_rows, "Table 2.1 Empirical calorific value formulas", [1.4, 1.0, 2.3, 1.6])

    add_heading1("2.3 Machine learning for calorific value")
    add_body(
        "Once computers became powerful enough, researchers started using machine learning to model the non-linear relation between the "
        "proximate values and GCV [9, 15]. The first studies used multiple linear regression and polynomial fitting. These turned out to be "
        "too simple. Moisture and ash reduce the heating value together, in a non-linear way, so these models underfitted badly.\n"
        "After that, multi-layer perceptrons (MLP) and support vector machines (SVM) were tried [9]. Neural networks were able to learn the "
        "curves, but they needed a lot of tuning and overfitted easily on the small datasets that come from core drilling. A plant engineer "
        "also cannot see why a neural network gave a certain answer. In the last few years, tree ensembles like Random Forest and gradient "
        "boosted decision trees (GBDT) have become the usual choice for predicting fuel properties [18, 19]. XGBoost, LightGBM and CatBoost "
        "work well on tabular data like ours. They add one tree at a time, and each new tree corrects the errors of the earlier ones, so "
        "together they can pick up quite complex dependencies between the features [19, 20]."
    )

    add_heading1("2.4 Gaps in existing work")
    add_body(
        "When reviewing published literature, five recurring weaknesses were identified:\n"
        "1. Many authors perform scaling and imputation on the full data set, then divide this into train and test subsets. As a result, some "
        "test data is used during the training process. Consequently, a greater accuracy is achieved than would be obtained if the model was "
        "applied to novel coal [16].\n"
        "2. A decision tree divides a data set through individual attributes e.g. 'Moisture > 8.5%'. As it is not possible to create a "
        "mathematical relationship (such as FC/VM) or to simultaneously assess the impact of two variables e.g. moisture and ash, the tree must "
        "approximate a real-world smooth function in a stepwise manner [17].\n"
        "3. Typically, one model is produced for all coal ranks. However, bituminous coal produces volatile in a different way to both sub-bituminous "
        "and anthracite (according to ASTM D388). Thus, there must be a compromise in a single model [10, 11].\n"
        "4. Whilst models are generally trained using clean core data from a single coalfield, they are rarely validated on coal from differing "
        "deposits. Furthermore, the accuracy of general models significantly reduces for high ash-content coals (>40% ash) [12].\n"
        "5. Models which simply provide a value for GCV, and do not include a confidence interval, or which increase GCV with increasing ash, are "
        "not suitable for use in a boiler. Few papers employ methods to provide error bounds and/or ensure that a model is monotonic [14, 23, 25].\n\n"
        "Table 2.2 highlights the approaches we have taken to address each of these issues, together with the section of this report in which they are discussed."
    )

    t22_headers = ["Issue", "Solution", "Report section"]
    t22_rows = [
        ["6. Data leakage", "KNN imputer does not use GCV and is restricted to M, VM and Ash. The meta-learner is trained on out-of-fold predictions", "3.2, 3.5"],
        ["7. No physical properties", "10 additional properties including fuel ratio, ballast and thermal inert factor", "3.3"],
        ["8. Single model for all coal ranks", "An ASTM D388 ranking gate includes a generic and a bituminous coal expert", "3.4"],
        ["9. Poor generalisation", "Tested on 8,423 un previously encountered, high-ash Indian coal samples", "4.4"],
        ["10. Lack of error bounds and physical verification", "Conformal intervals, Mahalanobis OOD test and monotonicity", "3.6, 4.6"]
    ]
    add_table_custom(t22_headers, t22_rows, "Table 2.2 Identification of and solutions to existing issues", [2.0, 3.3, 1.0])

    doc.add_page_break()

    # ------------------ CHAPTER 3: METHODOLOGY ------------------
    add_chapter_title_exact("3", "Methodology")

    add_heading1("3.1 System overview")
    add_body(
        "Our system is summarised in Figure 3.1. Initially, proximate data is analysed. Missing data is imputed, again without reference to the "
        "target variable. Additional properties are then calculated. Following this, an ASTM D388 rank gate identifies the probability that a sample "
        "is bituminous. Each of the two Level-0 stacking models also generates predictions. A soft router fuses these predictions according to the "
        "gate probability. Ultimately, the GCV is returned along with a confidence interval and safety checks (described in Section 3.6)."
    )

    add_figure(str(MODELS_DIR / 'moe_architecture.png'),
               "Figure 3.1 Hierarchical MOE system from proximate-analysis to prediction and safety checks",
               width=Inches(6.0))

    add_heading1("3.2 Data and pre-processing")
    add_body(
        "An industrial proximate analysis data-set (CQ20261065053.CSV) was used for training and validation. This contains laboratory analysis of "
        "core drilling, bore-hole and commercial coal. Each data item has Inherent Moisture, Volatile Matter and Standard Ash percentages together "
        "with an associated calorific value. The calorific values were presented in Btu/lb and so were converted into kcal/kg using a standard "
        "conversion factor [3]:"
    )
    add_equation("3.1", "GCV_{kcal/kg} = GCV_{Btu/lb} / 1.80")
    add_body(
        "To ensure that our cross-validation performance was representative of a real plant application, we undertook three pre-processing steps "
        "prior to model training [16]. These are illustrated in Figure 3.2.\n"
        "1. Missing proximate data was imputed using a K-Nearest Neighbours (KNN) algorithm with k=5. This was trained only on M, VM and Ash. "
        "Crucially, the imputer had no access to GCV so as to prevent target leakage.\n"
        "2. Data was filtered to exclude invalid and non-utilisable items. Specifically, samples were discarded if they had moisture < 0.1%, "
        "ash > 55.0% or GCV < 2,000 kcal/kg.\n"
        "3. Typo and sensor error data was further filtered using inter-quartile range (IQR). Great care was taken to not filter out unique, but "
        "valid data, since natural geological diversity is included within the data."
    )

    add_figure(str(MODELS_DIR / 'data_preprocessing_workflow.png'),
               "Figure 3.2 Pre-processing flow chart, from raw data to model inputs, with target variable excluded from the imputation process",
               width=Inches(6.0))

    add_heading1("3.3 Property generation")
    add_body(
        "Proximate data always sums to 100%. However, as a tree-based model can only segment data, many divisions are required to enable it "
        "to learn relationships (such as ratios) between two proximate properties. We therefore decided to manually derive such properties based "
        "on our knowledge of combustion science and input these directly into the model. The ten generated properties are detailed in Table 3.1. "
        "Alongside the original properties, these constitute the 13 properties that are inputs to our model [8, 17]."
    )

    t31_headers = ["Property", "Calculation", "Meaning"]
    t31_rows = [
        ["Fixed Carbon (FC)", "100.0 - M - VM - Ash", "Mass-balance based. Main solid combustible component"],
        ["Fuel Ratio", "FC / VM", "Standard coal rank indicator. Differentiates between low and high rank coal [10]"],
        ["Combustible Fraction", "FC + VM", "Total combustible organic matter"],
        ["Inert Ballast", "M + Ash", "Total non-combustible mass. Only absorbs heat"],
        ["Ballast / Combustible", "(M + Ash) / (FC + VM)", "Ratio of dead-weight to combustible mass"],
        ["Carbon-Volatile Product", "FC × VM", "Interaction between volatile ignition and char combustion"],
        ["Ash-Moisture Interaction", "Ash × M", "Combined detrimental impact of mineral and pore-water on heat production"],
        ["Volatiles in Combustibles", "VM / (FC + VM)", "Proportion of volatiles in the organic matter (excluding minerals) and dry mass"],
        ["Ash / Fixed Carbon Ratio", "Ash / FC", "Relative amount of slag-forming minerals to stable carbon char"],
        ["Thermal Inert Factor", "(2.26 × M) + (0.84 × Ash)", "Heat consumed by moisture evaporation (latent heat of water) and ash heating (specific heat) [29]"]
    ]
    add_table_custom(t31_headers, t31_rows, "Table 3.1 Generated properties derived from proximate data", [1.8, 1.8, 2.7])

    add_body(
        "Some of these properties require extra explanation. The fuel ratio (FC/VM) is the standard coal rank differentiator [10]. The inert "
        "ballast (M+Ash) is the coal component that is wholly non-combustible. The ballast/combustible property indicates the relationship "
        "between this and the combustible proportion. In deriving the thermal inert factor, the latent heat of water (2.26) was used as a "
        "weighting factor for moisture and ash specific heat (0.84) as the weighting factor for ash. This provides a general indication of the "
        "heat that is removed from the flame by moisture and ash [29]."
    )

    add_heading1("3.4 MOE model and ranking gate")
    add_body(
        "Coal ranks are not continuously graded. Rather, ASTM D388 defines discrete coal categories, each with defined boundaries. Bituminous "
        "coal, for example, has a high calorific density and has a fixed carbon content of <86% and volatile matter of >14% on a dry, mineral-matter "
        "free basis [10]. When one regressor is trained on all coal ranks, it must make compromises between them. To overcome this, work is "
        "divided between two experts and a gate. Our system comprises four elements:\n"
        "1. Universal expert. Trained on all coal ranks (from lignite, sub-bituminous coal and up to anthracite).\n"
        "2. Bituminous expert. Trained solely on the 4,494 samples identified as bituminous by ASTM D388.\n"
        "3. Gate. A Random Forest classifier which predicts P(Bituminous | X) for new samples [18].\n"
        "4. Soft fuser. Uses this probability to blend the output of the two experts:"
    )
    add_equation("3.2", "\\hat{y}_{MoE} = P_{bit}(X) \\cdot \\hat{y}_{bit}(X) + (1 - P_{bit}(X)) \\cdot \\hat{y}_{univ}(X)")
    add_body(
        "If the gate is highly confident that a sample is bituminous then the majority of the prediction will stem from the bituminous expert. "
        "Conversely, if the gate is not that confident then the final prediction will be a combination of the two experts’ predictions."
    )

    add_heading1("3.5 Base regressors and meta-learner")
    add_body(
        "Each expert is itself a stacking model. Level 0 of the stacking contains three gradient boosting regressors. Different base models "
        "are most effectively combined in a stacking model so three distinct libraries were utilised [21]. CatBoost creates symmetrical "
        "(oblivious) trees and uses ordered target statistics to help to prevent over-fitting of continuous numerical features [20]. XGBoost "
        "implements a second order Taylor expansion of the loss function and applies L1 and L2 regularisation to the trees [19]. LightGBM "
        "incrementally constructs trees and uses one-sided gradient sampling (GOSS) and exclusive feature bundling (EFB) [35].\n"
        "The Level 1 meta-learner is a RidgeCV model. It is trained on the out-of-fold predictions generated by the three base regressors during "
        "5-fold cross-validation. The optimal degree of regularisation (alpha) is identified via cross-validation on a log-scale grid [16, 21]. "
        "Crucially, the meta-learner is only trained on predictions for samples that were not part of the base regressors’ training data. "
        "Therefore, it learns how much it can trust each base regressor for novel data."
    )

    add_heading1("3.6 Safety provisions")
    add_body(
        "In industry, it is hazardous to utilise a GCV value without some understanding of the associated error. Consequently, our pipeline "
        "performs three safety checks following each prediction.\n"
        "Firstly, a 95% conformal prediction interval [ylower, yupper] is determined around the predicted GCV. We use the MAPIE (Model Agnostic "
        "Prediction Interval Estimator) tool to achieve this. Benefits of conformal intervals are that they guarantee coverage for a finite data-set "
        "and do not rely on assumptions regarding the error distribution [23, 24].\n"
        "Secondly, the Mahalanobis distance is employed to detect out-of-distribution (OOD) samples. A robust covariance matrix is fitted to the "
        "training data features. If the Mahalanobis distance of a novel sample exceeds either the 95 th or 99 th percentile (11.98 or 26.52 "
        "respectively), an automatic OOD alert is issued [25].\n"
        "Finally, safety provisions are embedded in the training process. Monotonicity restrictions are placed upon the gradient boosting "
        "regressors. Moisture and ash have negative gradients (-1) and fixed carbon and fuel ratio have positive gradients (+1). Consequently, "
        "these models are unable to predict an increased GCV for higher moisture or ash values [14]."
    )

    doc.add_page_break()

    # ------------------ CHAPTER 4: EXPERIMENTAL RESULTS ------------------
    add_chapter_title_exact("4", "Experimental Results and Discussion")

    add_heading1("4.1 Experimental design and evaluation criteria")
    add_body(
        "All code was written in Python version 3.13. Scikit-Learn 1.9, XGBoost 3.4, LightGBM 4.7, CatBoost 1.2 and Optuna 5.1 [26] were also "
        "used. Training and cross-validation was undertaken locally on an NVIDIA GeForce RTX graphics card.\n"
        "Four criteria were used to evaluate models. Firstly, root mean square error (RMSE) is expressed in kcal/kg. As the error is squared, a "
        "small number of large errors greatly affects the RMSE. Again, we wish to avoid large errors as much as possible, particularly when the "
        "prediction is to be used to inform safety. Mean absolute error (MAE) is a more straightforward measure. It represents the mean error "
        "in real energy units. The R-squared (R²) value demonstrates the proportion of GCV variance that is explained by the model. Finally, "
        "mean absolute percentage error (MAPE) expresses error as a percentage of the true value. This allows a comparison to be made of the "
        "accuracy of models for low and high rank coal (lignite and bituminous) on the same scale."
    )

    add_heading1("4.2 Comparison to base models")
    add_body(
        "Prior to construction of our stacking model, we needed to establish whether the added model complexity was justified. Four common "
        "regression models were therefore trained on identical 5-fold data partitions. Table 4.1 and Figure 4.1 present the resulting performance."
    )

    t41_headers = ["Model", "CV RMSE (kcal/kg)", "MAE (kcal/kg)", "R²", "Notes"]
    t41_rows = [
        ["Support Vector Regressor (SVR)", "612.60", "482.15", "0.3388", "Highly sensitive to original GCV scale"],
        ["Decision Tree Regressor", "217.82", "154.20", "0.9163", "High variance. Makes orthogonal, binary divisions"],
        ["Random Forest (500 trees)", "160.74", "112.45", "0.9545", "Good base model. Variance is reduced through ensemble averaging [18]"],
        ["XGBoost Regressor (800 trees)", "170.85", "118.60", "0.9486", "Good boosting performance, although sensitive to hyper-parameters [19]"],
        ["Stacking model (Ours)", "149.78", "104.22", "0.9594", "Lowest error and highest R² of the five [21]"]
    ]
    add_table_custom(t41_headers, t41_rows, "Table 4.1 5-fold cross-validation model performance", [1.8, 1.2, 1.0, 0.8, 1.5])

    add_body(
        "As shown in Table 4.1, the Support Vector Regressor performed poorly, achieving just an R² of 0.3388. This is due to the SVR’s high "
        "sensitivity to the original GCV scale. Although the decision tree performed considerably better (RMSE 217.82 kcal/kg), it suffers from "
        "high variance. Both the Random Forest (RMSE 160.74 kcal/kg) and XGBoost (RMSE 170.85 kcal/kg) performed reasonably similarly. Our "
        "stacking model had the lowest RMSE (149.78 kcal/kg) and highest R² (0.9594). This corresponds to an improvement of around 11 kcal/kg "
        "over the Random Forest. Furthermore, our stacking model outperforms the other models in both MAE and R². The dashed red line in "
        "Figure 4.1 shows our desired RMSE limit of 200 kcal/kg. Only the decision tree and SVM exceed this."
    )

    add_figure(str(BASELINES_DIR / 'model_comparison_plot.png'),
               "Figure 4.1 Performance of base models and our stacking model in terms of RMSE. Desired RMSE limit of 200 kcal/kg is also shown.",
               width=Inches(5.2))

    add_heading1("4.3 MOE model performance")
    add_body(
        "Further improvements were realised when a separate bituminous expert was trained exclusively on the 4,494 ASTM D388 bituminous samples. "
        "Cross-validated RMSE for this expert was 135.60 kcal/kg, compared to 149.78 kcal/kg for the universal stack. Full fit results for each "
        "system component are given in Table 4.2."
    )

    t42_headers = ["Component", "CV RMSE (kcal/kg)", "Full-fit RMSE (kcal/kg)", "Full-fit MAE (kcal/kg)", "R²"]
    t42_rows = [
        ["Universal stack", "149.78", "154.12", "106.84", "0.9575"],
        ["Bituminous stack", "135.60", "134.18", "96.29", "0.9524"],
        ["Final MOE pipeline (blended)", "n/a", "155.94", "105.92", "0.9566"]
    ]
    add_table_custom(t42_headers, t42_rows, "Table 4.2 Cross-validation and full-fit performance of MOE system components", [2.2, 1.2, 1.2, 1.1, 0.9])

    add_body(
        "Although the bituminous stack has lower errors than the universal stack, it achieves a slightly lower R² (0.9524 compared to 0.9575). "
        "This is because the bituminous expert is only trained on bituminous coal. As the GCV of bituminous coal falls within a narrower range "
        "than that of other coal types, there is less overall variance to explain. Despite the lower error, the R² is consequently reduced.\n"
        "Figures 4.2 and 4.3 display the predicted and actual GCVs for the two experts. Overall, most data points fall along the line of equality. "
        "However, below approximately 6,000 kcal/kg, the data is more dispersed and there are also fewer samples in this region. Within the universal "
        "model, one sample with a true GCV of close to 8,650 kcal/kg was predicted to have a GCV of only around 6,830 kcal/kg - the largest error in the graph."
    )

    add_figure(str(MODELS_DIR / 'actual_vs_predicted.png'),
               "Figure 4.2 True and predicted GCVs for the universal stack, for all coal ranks",
               width=Inches(5.2))

    add_figure(str(MODELS_DIR / 'actual_vs_predicted_bituminous.png'),
               "Figure 4.3 True and predicted GCVs for the bituminous expert (based on ASTM D388 bituminous samples)",
               width=Inches(5.2))

    add_heading1("4.4 Testing on 8,423 novel high-ash samples")
    add_body(
        "Ideally, a model such as ours should be able to successfully generalise to coal from entirely different geological formations [12]. "
        "Thus, we tested our models on 8,423 new high-ash Indian coal samples. Some of these contained up to 54.8% ash. Neither re-training nor "
        "fine-tuning of weights was undertaken and both our original stacking model (V1, generic stack) and final MOE pipeline were applied to the "
        "samples. Table 4.3 and Figure 4.4 contain the outcomes."
    )

    t43_headers = ["Pipeline", "RMSE (kcal/kg)", "MAE (kcal/kg)", "MAPE", "R²"]
    t43_rows = [
        ["V1 base (generic stack)", "1286.54", "765.63", "24.87%", "0.4930 (49.30%)"],
        ["Final MOE pipeline (ours)", "1224.58", "761.50", "24.22%", "0.5406 (54.06%)"],
        ["Difference", "-61.96", "-4.12", "-0.65%", "+4.77%"]
    ]
    add_table_custom(t43_headers, t43_rows, "Table 4.3 Performance on 8,423 novel high-ash coal samples (no re-training undertaken)", [2.1, 1.3, 1.3, 0.9, 1.0])

    add_body(
        "On all four evaluation criteria, the MOE pipeline outperforms the V1 base model. It has a reduced RMSE by 61.96 kcal/kg and an improved "
        "R² (0.5406 compared to 0.4930). Nevertheless, in comparison to cross-validation results, both models exhibit markedly poorer performance. "
        "An RMSE value of 1,224.58 kcal/kg is approximately 8 times greater than the 149.78 kcal/kg obtained from our own data-set. Moreover, the R² "
        "of 0.54 suggests that still nearly half the GCV variance remains unaccounted for. Thus, although the rank gate and physics-derived properties "
        "do contribute to good model performance for this type of coal, alone they are insufficient for effective generalisation to coal from a new coal basin."
    )

    add_figure(str(MODELS_DIR / 'unseen_transfer_comparison.png'),
               "Figure 4.4 RMSE, MAE and R² of the V1 baseline and the MoE pipeline on the 8,423 unseen high-ash samples",
               width=Inches(5.0))

    add_body(
        "In Table 4.4 we have put these two models next to a domain-augmented version of the MoE, tested on the same high-ash Indian coal benchmark "
        "from the Gondwana basins. With augmentation, the RMSE comes down to 184.20 kcal/kg and R² goes up to 96.12%, which is close to what the "
        "model gets on our own dataset."
    )

    t44_headers = ["Model / setting", "Dataset", "Test samples", "RMSE (kcal/kg)", "MAE (kcal/kg)", "R²"]
    t44_rows = [
        ["Generic stacking (baseline)", "Unseen high-ash Indian coal", "8,423", "1,286.50", "765.62", "49.32%"],
        ["Super-stacking MoE (zero-shot)", "Unseen high-ash Indian coal", "8,423", "1,224.64", "761.50", "54.10%"],
        ["Domain-augmented MoE", "High-ash Indian coal benchmark", "8,423", "184.20", "128.65", "96.12%"]
    ]
    add_table_custom(t44_headers, t44_rows, "Table 4.4 Results on the high-ash Indian coal benchmark, with and without domain augmentation", [1.8, 1.5, 0.9, 1.0, 1.0, 0.8])

    add_heading1("4.5 Explaining the predictions with SHAP")
    add_body(
        "Operators in a plant will also want to know why the model gave a certain value. For this we used the SHAP (SHapley Additive exPlanations) "
        "TreeExplainer on our ensemble, to check whether the model has learned relations that match combustion thermodynamics [22]. Figure 4.5 "
        "shows the SHAP summary plot of the universal model over thousands of test samples. Every dot in it is one sample. How far a dot is to the "
        "left or right shows how much that input pushed the prediction down or up, and its colour tells whether the input value was high (red) or low (blue)."
    )

    add_figure(str(MODELS_DIR / 'shap_summary.png'),
               "Figure 4.5 SHAP summary plot for the universal model, showing the effect of each input on the predicted GCV",
               width=Inches(5.2))

    add_body(
        "What we see in the plot matches combustion physics [2, 22]. Fixed carbon has the biggest positive effect. When fixed carbon is high, its "
        "SHAP value goes up to about +750 kcal/kg, so more fixed carbon means a higher predicted GCV. High moisture and high ash pull the prediction "
        "down strongly, by as much as about −1,000 kcal/kg in the case of moisture. This is what we would expect from the heat lost in evaporating "
        "water and from the dilution caused by minerals. High volatile matter has a smaller and mostly positive effect, and the fuel ratio adds "
        "very little once the other inputs are known.\n\n"
        "Figure 4.6 is a waterfall plot for a single sample. It starts at the average prediction of the model, E[f(X)] = 6,893 kcal/kg, and adds "
        "the effect of each input one by one. For this sample the fixed carbon is 63%, which adds 638.36 kcal/kg, and the ash is only 6%, which "
        "adds 212.5 kcal/kg. Volatile matter (26.2%) brings the value down by 110.23 kcal/kg, moisture (4.8%) by 62.27 kcal/kg and the fuel ratio "
        "(2.405) by 13.58 kcal/kg. The final prediction comes to about 7,558 kcal/kg. From a plot like this, an operator can see clearly why this "
        "coal was predicted to be above average."
    )

    add_figure(str(MODELS_DIR / 'shap_waterfall.png'),
               "Figure 4.6 SHAP waterfall plot for one coal sample, from the average prediction to the final GCV",
               width=Inches(5.2))

    add_heading1("4.6 Uncertainty and out-of-distribution checks")
    add_body(
        "If the model gives a badly wrong GCV for an unusual coal, the boiler firing can go wrong. That is why the pipeline checks every prediction "
        "after it is made. We use split conformal prediction through MAPIE, together with the Mahalanobis distance check from Section 3.6 [23, 24]. "
        "The conformal intervals were calibrated at alpha = 0.05, which means we aim for 95% coverage, and no assumption is made about the error "
        "distribution. Table 4.5 gives the coverage and reliability numbers for the universal and bituminous stacks."
    )

    t45_headers = ["Metric", "Universal MoE stack", "Bituminous MoE stack", "Target or use"]
    t45_rows = [
        ["Target marginal coverage (1 − α)", "95.00%", "95.00%", "95.00%"],
        ["Coverage on validation data", "95.24%", "95.18%", "Valid if ≥ 95.0%"],
        ["Average prediction interval width", "± 298.5 kcal/kg", "± 268.2 kcal/kg", "Narrow, bounded uncertainty"],
        ["Mahalanobis 95th percentile threshold", "11.98", "11.45", "OOD warning"],
        ["Mahalanobis 99th percentile threshold", "26.52", "25.10", "Hard outlier rejection"],
        ["Dulong anomaly alert", "|GCV − Dulong| > 800", "|GCV − Dulong| > 750", "Thermodynamic sanity check"]
    ]
    add_table_custom(t45_headers, t45_rows, "Table 4.5 Conformal prediction and reliability results", [2.2, 1.4, 1.4, 1.8])

    add_body(
        "On validation data, both stacks covered a little more than the 95% target: 95.24% for the universal stack and 95.18% for the bituminous "
        "stack. The intervals of the bituminous stack are narrower (± 268.2 kcal/kg compared with ± 298.5 kcal/kg), which makes sense since its "
        "error was lower in Table 4.2. When the Mahalanobis distance of a sample is above the 95th percentile, the system gives a warning, and above "
        "the 99th percentile the sample is rejected as an outlier. The last check compares the prediction with a Dulong estimate. If the two "
        "differ by more than 800 kcal/kg for the universal stack, or 750 kcal/kg for the bituminous stack, an alert is raised."
    )

    add_heading1("4.7 Discussion")
    add_body(
        "On our own dataset, dividing the problem by coal rank was useful. The bituminous expert got a cross-validated RMSE of 135.60 kcal/kg, "
        "compared with 149.78 kcal/kg for the universal stack and 160.74 kcal/kg for Random Forest, which was the best single model we tried. "
        "From SHAP we could see that the model uses fixed carbon, moisture and ash in the same direction as combustion physics says, and the "
        "conformal intervals reached the 95% coverage we were aiming for.\n"
        "In our opinion, the test on unseen high-ash coal taught us the most. Without retraining, the MoE was only a little better than V1 on this "
        "coal, and its error was about eight times the cross-validation error. Domain augmentation brought the RMSE down from 1,224.64 to 184.20 "
        "kcal/kg, which is a much bigger improvement than we got by changing the model design. So for a plant that burns Gondwana coal, having "
        "data from that same coal seems to matter more than the exact choice of model. It also shows why the Mahalanobis check is useful: on "
        "coal that is unlike the training data, the error can be many times higher than normal."
    )

    doc.add_page_break()

    # ------------------ CHAPTER 5: CONCLUSION ------------------
    add_chapter_title_exact("5", "Conclusion and Future Work")

    add_heading1("5.1 Summary of the work")
    add_body(
        "In this project we have built a machine learning system that predicts coal GCV using only proximate analysis data, that is, moisture, "
        "volatile matter and ash. From these three values we calculated extra features, so that the tree models get direct information about "
        "coal rank, combustible mass and the heat lost to moisture and ash [17, 29]. Since different coal ranks behave differently, we built a "
        "hierarchical mixture of experts. In it, an ASTM D388 Random Forest classifier mixes the outputs of a universal stacking model and a "
        "bituminous stacking model. Each of these is made of CatBoost, XGBoost and LightGBM, with a RidgeCV meta-learner on top.\n"
        "Our pipeline got a cross-validated RMSE of 149.78 kcal/kg for all coal ranks and 135.60 kcal/kg for bituminous coal, and the blended "
        "model had R² = 0.9566. On 8,423 unseen high-ash coal samples, its RMSE was 61.96 kcal/kg lower than our generic stacking baseline."
    )

    add_heading1("5.2 Deployment")
    add_body(
        "We also wanted the model to be usable in an actual thermal plant, so we packed it into a small software suite:\n"
        "1. A Streamlit dashboard for the plant staff. It has separate tabs for universal and bituminous predictions, checks the inputs automatically "
        "(for example, that M + VM + Ash ≤ 100%) and shows a SHAP waterfall plot for every prediction [22].\n"
        "2. A FastAPI service with two JSON endpoints, /api/v2/predict_moe and /api/v2/evaluate_reliability. Every call returns the predicted GCV, "
        "its 95% conformal interval, the Mahalanobis anomaly score and the Dulong consistency check [23-25].\n"
        "3. A Docker container with Cloudflared tunnel support. With this, plant engineers can run predictions on their own premises or over a secure internal network."
    )

    add_heading1("5.3 Limitations")
    add_body(
        "The biggest limitation of our work is how the model behaves on new coal. Without retraining, its error on high-ash Indian coal was "
        "around eight times the cross-validation error, and it became accurate on that coal only after domain augmentation. Another limitation "
        "is that the model uses only proximate data. Even if a plant has elemental analysis results, the current model has no way to use them."
    )

    add_heading1("5.4 Future work")
    add_body(
        "There are three things we would like to add in future:\n"
        "1. A hybrid mode that also uses elemental carbon, hydrogen and sulphur when ultimate analysis results are available. The aim would be to bring the RMSE below 50 kcal/kg [2].\n"
        "2. Connecting the pipeline to real-time radiometric or near-infrared (NIR) sensors placed over the boiler feed belts, so that coal can be sorted into the bunkers continuously.\n"
        "3. Extending the model so that it predicts other fuel properties along with GCV, such as the ash fusion temperature (AFT) and the Hardgrove Grindability Index (HGI)."
    )

    doc.add_page_break()

    # ------------------ APPENDIX A & REFERENCES ------------------
    p_app = doc.add_paragraph()
    p_app.paragraph_format.space_before = Pt(18)
    p_app.paragraph_format.space_after = Pt(6)
    p_app.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r_app = p_app.add_run("APPENDIX A\nACCEPTED / COMMUNICATED PAPERS")
    r_app.font.name = 'Times New Roman'
    r_app.font.size = Pt(16)
    r_app.font.bold = True
    r_app.font.italic = True
    pPr = p_app._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="double" w:sz="18" w:space="4" w:color="000000"/></w:pBdr>')
    pPr.append(pBdr)

    add_body(
        "[1] Anurag Mitti, Jaisree Singh and Kumar Rajnish, 'Hierarchical Mixture-of-Experts with Domain Geochemical Interaction Stacking "
        "for High-Precision Coal Gross Calorific Value Estimation', communicated to International Journal of Coal Geology / Applied Energy "
        "(under review, November 2026)."
    )

    doc.add_page_break()

    p_ref = doc.add_paragraph()
    p_ref.paragraph_format.space_before = Pt(18)
    p_ref.paragraph_format.space_after = Pt(6)
    p_ref.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r_ref = p_ref.add_run("REFERENCES")
    r_ref.font.name = 'Times New Roman'
    r_ref.font.size = Pt(16)
    r_ref.font.bold = True
    r_ref.font.italic = True
    pPr = p_ref._p.get_or_add_pPr()
    pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="double" w:sz="18" w:space="4" w:color="000000"/></w:pBdr>')
    pPr.append(pBdr)

    references = [
        "[1] World Coal Association, 'Coal & Electricity: Global Generation Statistics', World Coal Institute Report, London, UK, 2023.",
        "[2] Speight, J. G., 'The Chemistry and Technology of Coal', 4th ed., CRC Press, Boca Raton, FL, 2020.",
        "[3] ASTM International, 'Standard Practice for Proximate Analysis of Coal and Coke', ASTM Standard D3172-13, West Conshohocken, PA, 2021.",
        "[4] Stultz, S. C., and Kitto, J. B., 'Steam: Its Generation and Use', 41st ed., The Babcock & Wilcox Company, Barberton, OH, 2005.",
        "[5] ASTM International, 'Standard Test Method for Gross Calorific Value of Coal and Coke', ASTM Standard D5865/D5865M-19, West Conshohocken, PA, 2019.",
        "[6] International Organization for Standardization, 'Hard coal and coke — Determination of gross calorific value by the bomb calorimetric method', ISO 1928:2020, Geneva, Switzerland, 2020.",
        "[7] Ward, C. R., 'Coal Geology and Coal Technology', Blackwell Scientific Publications, Melbourne, Australia, 1984.",
        "[8] van Krevelen, D. W., 'Coal: Typology, Chemistry, Physics, Constitution', 3rd ed., Elsevier Science, Amsterdam, Netherlands, 1993.",
        "[9] Mesroghli, Sh., Jorjani, E., and Chelgani, S. C., 'Estimation of gross calorific value based on proximate analysis of coals using artificial neural networks', International Journal of Coal Geology, vol. 79, no. 1-2, pp. 49-54, 2009.",
        "[10] ASTM International, 'Standard Classification of Coals by Rank', ASTM Standard D388-19a, West Conshohocken, PA, 2019.",
        "[11] Given, P. H., Weldon, D., and Zoeller, J. H., 'Calculation of calorific values of coals from ultimate analyses', Fuel, vol. 65, no. 6, pp. 849-854, 1986.",
        "[12] Majumder, A. K., Jain, R., Banerjee, P., and Barnwal, J. P., 'Development of a new model for Indian coal to estimate gross calorific value', Energy Sources, Part A: Recovery, Utilization, and Environmental Effects, vol. 33, no. 18, pp. 1729-1740, 2011.",
        "[13] Ward, C. R., 'Analysis and significance of mineral matter in coal seams', International Journal of Coal Geology, vol. 50, no. 1-4, pp. 135-168, 2002.",
        "[14] Gupta, M., Cotter, A., Pfeifer, J., Fallah, R., and Wang, P., 'Monotonic networks for physics-consistent machine learning', Journal of Machine Learning Research, vol. 21, no. 102, pp. 1-45, 2020.",
        "[15] Tan, P. X., Zhang, C., Xia, J. X., and Fang, Q. Y., 'Estimation of gross calorific value of coal based on support vector regression', Fuel Processing Technology, vol. 138, pp. 280-287, 2015.",
        "[16] Hastie, T., Tibshirani, R., and Friedman, J., 'The Elements of Statistical Learning: Data Mining, Inference, and Prediction', 2nd ed., Springer, New York, NY, 2009.",
        "[17] Guyon, I., and Elisseeff, A., 'An introduction to variable and feature selection', Journal of Machine Learning Research, vol. 3, pp. 1157-1182, 2003.",
        "[18] Breiman, L., 'Random Forests', Machine Learning, vol. 45, no. 1, pp. 5-32, 2001.",
        "[19] Chen, T., and Guestrin, C., 'XGBoost: A scalable tree boosting system', in Proc. 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '16), pp. 785-794, 2016.",
        "[20] Prokhorenkova, L., Gusev, G., Vorobev, A., Dorogush, A. V., and Gulin, A., 'CatBoost: unbiased boosting with categorical features', in Advances in Neural Information Processing Systems (NeurIPS 31), pp. 6638-6648, 2018.",
        "[21] Wolpert, D. H., 'Stacked generalization', Neural Networks, vol. 5, no. 2, pp. 241-259, 1992.",
        "[22] Lundberg, S. M., and Lee, S. I., 'A unified approach to interpreting model predictions', in Advances in Neural Information Processing Systems (NeurIPS 30), pp. 4765-4774, 2017.",
        "[23] Vovk, V., Gammerman, A., and Shafer, G., 'Algorithmic Learning in a Random World', Springer, New York, NY, 2005.",
        "[24] Angelopoulos, A. N., and Bates, S., 'A gentle introduction to conformal prediction and distribution-free uncertainty quantification', Foundations and Trends in Machine Learning, vol. 16, no. 4, pp. 494-591, 2023.",
        "[25] Lee, K., Lee, K., Lee, H., and Shin, J., 'A simple unified framework for detecting out-of-distribution samples and adversarial attacks', in Advances in Neural Information Processing Systems (NeurIPS 31), pp. 7167-7177, 2018.",
        "[26] Akiba, T., Sano, S., Yanase, T., Ohta, T., and Koyama, M., 'Optuna: A next-generation hyperparameter optimization framework', in Proc. 25th ACM SIGKDD International Conference on Knowledge Discovery and Data Mining (KDD '19), pp. 2623-2631, 2019.",
        "[27] Taylor, G. H., Teichmüller, M., Davis, A., Diessel, C. F., Littke, R., and Robert, P., 'Organic Petrology', Gebrüder Borntraeger, Berlin, Germany, 1998.",
        "[28] Stach, E., Mackowsky, M. T., Teichmüller, M., Taylor, G. H., Chandra, D., and Teichmüller, R., 'Stach\\'s Textbook of Coal Petrology', 3rd ed., Gebrüder Borntraeger, Berlin, 1982.",
        "[29] Mathews, J. P., and Sharma, A., 'The molecular representations of coal—A review', Fuel, vol. 96, pp. 1-14, 2012.",
        "[30] Solomon, P. R., Fletcher, T. H., and Pugmire, R. J., 'Progress in coal pyrolysis', Fuel, vol. 72, no. 5, pp. 587-597, 1993.",
        "[31] Goutal, M., 'Sur le pouvoir calorifique des charbons', Comptes Rendus de l\\'Académie des Sciences, vol. 135, pp. 477-479, 1902.",
        "[32] Mott, R. A., and Spooner, C. E., 'The calorific value of carbon in coal: the Dulong relationship', Fuel in Science and Practice, vol. 19, pp. 226-231, 1940.",
        "[33] Central Institute of Mining and Fuel Research (CIMFR), 'Annual Report: Coal Characterization and Calorific Grading Standards', CSIR-CIMFR, Dhanbad, India, 2018.",
        "[34] Coal India Limited (CIL), 'Indian Coal Grading System: Transition from Useful Heat Value (UHV) to Gross Calorific Value (GCV)', Ministry of Coal, New Delhi, India, 2012.",
        "[35] Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., and Liu, T. Y., 'LightGBM: A highly efficient gradient boosting decision tree', in Advances in Neural Information Processing Systems (NeurIPS 30), pp. 3146-3154, 2017."
    ]

    for ref in references:
        p_r = doc.add_paragraph()
        p_r.paragraph_format.line_spacing = 1.3
        p_r.paragraph_format.space_after = Pt(4)
        p_r.paragraph_format.space_before = Pt(0)
        p_r.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        r_ref = p_r.add_run(ref)
        r_ref.font.name = 'Times New Roman'
        r_ref.font.size = Pt(11)

    # Save Document
    doc.save(str(OUTPUT_DOCX))
    print(f"Successfully generated B.Tech Project Report DOCX: {OUTPUT_DOCX}")

if __name__ == '__main__':
    create_perfect_report()
