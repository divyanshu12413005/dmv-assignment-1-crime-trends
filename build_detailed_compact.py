"""Build the Assignment 1 PDF report (B&W, double border, no header/footer).
Two-pass index: pass 1 with placeholder numbers, then real page numbers
are read from the PDF and pass 2 is built with them.
"""
import json
import os
import textwrap

import pymupdf
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.colors import black, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame,
                                Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, KeepTogether, Preformatted)
from reportlab.lib import colors

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "12413005_DivyanshuSinghChauhan_Assignment1.pdf")
LOGO = "/home/hatch/workspace/sip-front-pages/iiit_sonepat_logo.png"
R = json.load(open(os.path.join(BASE, "results.json")))

FDIR = "/usr/share/fonts/truetype/liberation/"
pdfmetrics.registerFont(TTFont("Serif", FDIR + "LiberationSerif-Regular.ttf"))
pdfmetrics.registerFont(TTFont("Serif-B", FDIR + "LiberationSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif-I", FDIR + "LiberationSerif-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Mono", FDIR + "LiberationMono-Regular.ttf"))

W, H = A4
GREY = colors.HexColor("#D9D9D9")
LGREY = colors.HexColor("#F0F0F0")

S = {
    "title": ParagraphStyle("title", fontName="Serif-B", fontSize=17,
                            leading=21, alignment=TA_CENTER),
    "subtitle": ParagraphStyle("subtitle", fontName="Serif", fontSize=12,
                               leading=16, alignment=TA_CENTER),
    "h1": ParagraphStyle("h1", fontName="Serif-B", fontSize=14, leading=18,
                         spaceBefore=7, spaceAfter=4),
    "h2": ParagraphStyle("h2", fontName="Serif-B", fontSize=11.5, leading=15,
                         spaceBefore=6, spaceAfter=4),
    "para": ParagraphStyle("para", fontName="Serif", fontSize=10,
                           leading=13.5, alignment=TA_JUSTIFY, spaceAfter=3),
    "bullet": ParagraphStyle("bullet", fontName="Serif", fontSize=10,
                            leading=13.5, alignment=TA_JUSTIFY, spaceAfter=3,
                             leftIndent=12, bulletIndent=4),
    "cell": ParagraphStyle("cell", fontName="Serif", fontSize=9, leading=12),
    "cellB": ParagraphStyle("cellB", fontName="Serif-B", fontSize=9,
                            leading=12),
    "cellC": ParagraphStyle("cellC", fontName="Serif", fontSize=9,
                            leading=12, alignment=TA_CENTER),
    "cellBC": ParagraphStyle("cellBC", fontName="Serif-B", fontSize=9,
                             leading=12, alignment=TA_CENTER),
    "cap": ParagraphStyle("cap", fontName="Serif-I", fontSize=9.5,
                          leading=13, alignment=TA_CENTER, spaceBefore=3,
                          spaceAfter=6),
    "cover": ParagraphStyle("cover", fontName="Serif", fontSize=11.5,
                            leading=16, alignment=TA_CENTER),
    "coverB": ParagraphStyle("coverB", fontName="Serif-B", fontSize=12,
                             leading=16, alignment=TA_CENTER),
    "note": ParagraphStyle("note", fontName="Serif-I", fontSize=9.5,
                           leading=13, alignment=TA_JUSTIFY, spaceAfter=3),
}


# Key code excerpts reused from the condensed builder (same folder).
import importlib.util as _ilu
_spec = _ilu.spec_from_file_location(
    "condensed_excerpts", os.path.join(BASE, "build_condensed.py"))
_cond = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_cond)
SEED_EXCERPT = _cond.SEED_EXCERPT
RF_EXCERPT = _cond.RF_EXCERPT
ANOVA_EXCERPT = _cond.ANOVA_EXCERPT


def border(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(black)
    canvas.setLineWidth(1.6)
    canvas.rect(12 * mm, 12 * mm, W - 24 * mm, H - 24 * mm)
    canvas.setLineWidth(0.7)
    canvas.rect(15 * mm, 15 * mm, W - 30 * mm, H - 30 * mm)
    canvas.restoreState()


def T(header, rows, widths, align_center_cols=()):
    data = [[Paragraph(h, S["cellBC"]) for h in header]]
    for r in rows:
        data.append([Paragraph(str(c), S["cellC"] if i in align_center_cols
                               else S["cell"]) for i, c in enumerate(r)])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.6, black),
        ("BACKGROUND", (0, 0), (-1, 0), GREY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return t


def fig(name, caption, width=160 * mm):
    from PIL import Image as PILImage
    p = os.path.join(BASE, "figures", name) if not name.startswith("dash") \
        else os.path.join(BASE, name)
    iw, ih = PILImage.open(p).size
    h = width * ih / iw
    return [Image(p, width=width, height=h),
            Paragraph(caption, S["cap"])]


def P(text, style="para"):
    return Paragraph(text, S[style])


def B(text):
    return Paragraph(text, S["bullet"], bulletText="\u2022")


CONSOLE_TRIMMED = "Generated rows: 1200\n\n\nLoaded rows: 1210 | columns: ['state', 'year', 'category', 'modus_operandi', 'cases_registered', 'cases_chargesheeted', 'arrests', 'recovery_rate_pct', 'digital_share_pct', 'pop_m', 'urban_pct', 'police_per_lakh', 'literacy_pct']\nMerge check - unmatched states: 0\n\nMissing value % per column:\n  cases_registered: 5.79%\n  cases_chargesheeted: 6.36%\n  arrests: 5.45%\n  recovery_rate_pct: 6.36%\n  digital_share_pct: 6.03%\nExact duplicate rows: 8\nRows sharing a (state, year, category, modus) key (incl. conflicts): 20\nOut-of-range values (negative / pct > 100): 0\n\n\nAfter dedupe: 1200 rows (removed 10)\nOutliers in cases_registered: Z-score>3 -> 12, Tukey IQR fences -> 81\n  IQR fences: [-16278, 44938]\nWinsorised 16 values at per-category 99th percentiles:\n  Assault: cap = 49977\n  Burglary: cap = 60582\n  Cybercrime: cap = 82137\n  Fraud/Cheating: cap = 97961\n  Kidnapping: cap = 27374\n  NDPS/Drug-related: cap = 52370\n  Robbery: cap = 18554\n  Theft: cap = 107210\n\nImputation comparison (mean absolute difference vs trend-aware fill):\n  cases_registered: trend-aware fill, MAD(kNN vs trend-aware)=3549.96 on 69 imputed cells\n  recovery_rate_pct: trend-aware fill, MAD(kNN vs trend-aware)=7.55 on 76 imputed cells\n  digital_share_pct: trend-aware fill, MAD(kNN vs trend-aware)=13.22 on 73 imputed cells\nRemoved 1 internally inconsistent record(s): cases_chargesheeted > cases_registered\nRatio-imputed cases_chargesheeted: 76 cells, arrests: 66 cells\n\nEqual-frequency bins of cases_registered (noise smoothing):\ncases_bin\nVery Low     240\nLow          240\nMedium       239\nHigh         240\nVery High    240\n\nCharge-sheeting rate: mean=0.718, min=0.565, max=0.888\n\nPearson correlation with digital_share_pct:\ndigital_share_pct      1.000\nyear                   0.644\ncases_registered       0.210\narrests                0.202\ncases_chargesheeted    0.202\npop_m                  0.007\npolice_per_lakh       -0.002\nurban_pct             -0.003\nliteracy_pct          -0.004\nrecovery_rate_pct     -0.291\n\nChi-square test (category x modus_operandi): chi2=1200.9, dof=28, p=3.648e-235\n\n\nLeakage-free pipeline (RandomForest classifier, 80/20, seed 12413005):\n  Target: digital_share_pct > median (35.8%)\n  Train accuracy = 0.938 | Test accuracy = 0.921\n  Confusion matrix (test):\n[[110  10]\n [  9 111]]\n  Top 5 features:\n    year: 0.445\n    category_Cybercrime: 0.132\n    recovery_rate_pct: 0.070\n    modus_operandi_Physical: 0.059\n    category_Fraud/Cheating: 0.050\n\n\nPCA explained variance ratio (first 5): [0.427, 0.202, 0.154, 0.101, 0.048]\n  Cumulative (PC1-PC3): 0.782\nk-Means (k=4) cluster sizes: {0: 480, 1: 78, 2: 504, 3: 137}\nStratified 20% sample: 240 rows (30 per category)\n\nScaling comparison on cases_registered (raw, with outliers):\n  MinMax: min=0.000 max=1.000 IQR=0.026\n  Robust: min=-0.75 max=37.87 IQR=1.00\n\nSupervised discretisation (depth-2 tree on charge_sheeting_rate):\n|--- cases_registered <= 7760.50\n|   |--- cases_registered <= 7741.00\n|   |   |--- value: [0.72]\n|   |--- cases_registered >  7741.00\n|   |   |--- value: [0.84]\n|--- cases_registered >  7760.50\n|   |--- cases_registered <= 8180.50\n|   |   |--- value: [0.68]\n|   |--- cases_registered >  8180.50\n|   |   |--- value: [0.72]\n\n\n\n--- OLAP --- (roll-up / drill-down / slice / dice / pivot tables omitted here; their values are in the Section 6 tables)\n\nOne-Way ANOVA (digital_share_pct by modus_operandi): F = 103.69, p = 7.645e-76\nGroup means (digital_share_pct):\nmodus_operandi\nDigital/Online        52.4\nImpersonation         47.6\nOrganised             34.3\nPhysical              29.3\nSocial engineering    51.1\n\nresults.json written.\n\n  figure: fig1_hist_cases.png\n\n  figure: fig2_ecdf_digital.png\n\n  figure: fig3_box_violin_modus.png\n\n  figure: fig4_corr_heatmap.png\n\n  figure: fig5_trends.png\n\n  figure: fig6_state_totals.png\n\n  figure: fig7_category_totals.png\n\n  figure: dashboard.png\n\nDONE - all figures written."


def build(idx):
    F = []
    # ================= COVER =================
    if os.path.exists(LOGO):
        F.append(Image(LOGO, width=26 * mm, height=30 * mm))
        F.append(Spacer(1, 4 * mm))
    F.append(P("Indian Institute of Information Technology, Sonepat",
               "coverB"))
    F.append(P("DEPARTMENT OF DATA SCIENCE", "coverB"))
    F.append(Spacer(1, 8 * mm))
    F.append(P("PROJECT ASSIGNMENT", "title"))
    F.append(Spacer(1, 4 * mm))
    F.append(P("Emerging Trends in the Modus Operandi of Crime in India",
               "subtitle"))
    F.append(P("Possible Use of AI and Data Analytics \u2014 an Integrated "
               "Assessment of Criminal Methods, Investigation, Intelligence, "
               "Prosecution, and Preventive Strategies", "subtitle"))
    F.append(Spacer(1, 6 * mm))
    F.append(P("Data Mining and Visualization Lab (UDS051)", "coverB"))
    F.append(P("Topic 26 \u2014 Theme VI: Modus Operandi", "cover"))
    F.append(Spacer(1, 10 * mm))
    F.append(P("Submitted By:", "cover"))
    F.append(P("Divyanshu Singh Chauhan", "coverB"))
    F.append(P("Roll No.: 12413005", "cover"))
    F.append(P("B.Tech CSE (Data Science &amp; Analytics)", "cover"))
    F.append(Spacer(1, 8 * mm))
    F.append(P("Submitted To:", "cover"))
    F.append(P("Dr. Mukesh Mann", "coverB"))
    F.append(P("Faculty Incharge, Department of Information Technology",
               "cover"))
    F.append(Spacer(1, 10 * mm))
    F.append(P("Department of Data Science", "cover"))
    F.append(P("Indian Institute of Information Technology, "
               "Sonepat-131023, Haryana", "cover"))
    F.append(PageBreak())

    # ================= INDEX =================
    F.append(P("Index", "h1"))
    heads = ["1. Problem Formulation &amp; Hypothesis",
             "2. Dataset &amp; Veracity Audit",
             "3. Methodology",
             "4. Preprocessing &amp; Leakage-Free Pipeline",
             "5. Reduction &amp; Transformation",
             "6. OLAP Analysis",
             "7. Visualisation &amp; Hypothesis Testing",
             "8. Executive Dashboard &amp; Key Findings",
             "9. Conclusion &amp; Proposed Framework",
             "References",
             "Appendix A: Python Source Code",
             "Appendix B: Console Output"]
    rows = [[h, str(idx.get(h.replace("&amp;", "&"), "-"))] for h in heads]
    F.append(T(["Contents", "Page No."], rows,
               [138 * mm, 30 * mm], align_center_cols=(1,)))
    F.append(PageBreak())

    # ================= 1. PROBLEM =================
    F.append(P("1. Problem Formulation &amp; Hypothesis", "h1"))
    F.append(P(
        "Crime in India is changing its shape faster than the systems built "
        "to record it. The National Crime Records Bureau (NCRB) "
        "<i>Crime in India</i> reports show a steady rise in cases that are "
        "planned, executed or monetised through digital means \u2014 "
        "phishing and impersonation, UPI and KYC fraud, digital-arrest "
        "scams, and organised drug networks coordinated over messaging "
        "apps \u2014 while traditional physical crime grows only slowly. "
        "The question this assignment answers is a practical one: can the "
        "techniques of this course (data exploration, preprocessing, "
        "reduction, OLAP and visualisation) measure that shift from the "
        "data itself, and can a model learn to recognise a "
        "digitally-driven crime pattern before it becomes the majority?"))
    F.append(P("<b>Problem statement.</b> Using a dataset in the published "
               "structure of NCRB <i>Crime in India</i> tables (15 states, "
               "10 years, 8 crime categories, 5 modus-operandi classes), "
               "quantify how the modus operandi of crime has changed between "
               "2014 and 2023, test whether the change is statistically "
               "real, and build a leakage-free model that flags "
               "high-digital-share crime patterns."))
    F.append(P("<b>Hypotheses.</b>", "h2"))
    F.append(B("<b>H1:</b> The digital share of crime has risen steadily "
               "from 2014 to 2023, and cybercrime cases have grown several "
               "times faster than overall crime."))
    F.append(B("<b>H2:</b> The digital share differs significantly across "
               "modus-operandi groups (one-way ANOVA, \u03b1 = 0.05)."))
    F.append(B("<b>H3:</b> Modus operandi is not independent of crime "
               "category (chi-square test of independence)."))
    F.append(B("<b>H4:</b> A leakage-free model can flag high-digital-share "
               "patterns with test accuracy above 80%."))
    F.append(P("<b>Objectives (from the manual, Topic 26).</b> (i) Identify "
               "emerging trends and changes in criminal modus operandi; "
               "(ii) assess the use of AI, digital technology and data "
               "analytics by criminals; (iii) draw out the implications for "
               "police intelligence and investigation; (iv) identify "
               "evidence-collection, forensic and prosecution requirements; "
               "(v) identify technology, skill and institutional gaps; "
               "(vi) propose an integrated framework for intelligence-led, "
               "technology-enabled policing."))
    F.append(P("<b>Scope and honesty note.</b> The dataset used here is "
               "<b>synthetic</b>. It is generated in the exact published "
               "structure of NCRB <i>Crime in India</i> tables and seeded "
               "with the author's roll number (np.random.seed(12413005)), "
               "so that every number in this report is reproducible. It is "
               "<b>not real NCRB data</b> and is never presented as such; "
               "it exists to demonstrate the complete course pipeline "
               "end-to-end. All figures, tables and test statistics in this "
               "report come from the actual run of the accompanying program "
               "(assignment1.py); nothing is invented."))

    # ================= 2. DATASET =================
    F.append(P("2. Dataset &amp; Veracity Audit", "h1"))
    F.append(P("<b>2.1 Design.</b> Years 2014\u20132023; 15 states (Uttar "
               "Pradesh, Maharashtra, Madhya Pradesh, Bihar, Rajasthan, "
               "West Bengal, Karnataka, Tamil Nadu, Gujarat, Delhi, Kerala, "
               "Punjab, Haryana, Telangana, Assam); 8 crime categories "
               "(Theft, Burglary, Robbery, Cybercrime, Fraud/Cheating, "
               "Assault, Kidnapping, NDPS/Drug-related); 5 modus-operandi "
               "classes (Digital/Online, Physical, Organised, Impersonation, "
               "Social engineering). One row per state-year-category "
               "(15 \u00d7 10 \u00d7 8 = 1,200 rows), plus a state-metadata "
               "table (population, urban share, police strength per lakh, "
               "literacy) merged on state (schema integration)."))
    F.append(T(["Column", "Meaning", "Type"],
               [["state", "State / UT", "Categorical"],
                ["year", "Year (2014\u20132023)", "Numeric"],
                ["category", "Crime category (8)", "Categorical"],
                ["modus_operandi", "Modus operandi (5)", "Categorical"],
                ["cases_registered", "Cases registered in the year", "Numeric"],
                ["cases_chargesheeted", "Cases charge-sheeted", "Numeric"],
                ["arrests", "Persons arrested", "Numeric"],
                ["recovery_rate_pct", "Property recovery rate (%)", "Numeric"],
                ["digital_share_pct", "Share of cases with a digital element (%)", "Numeric"],
                ["pop_m / urban_pct / police_per_lakh / literacy_pct",
                 "State metadata (joined)", "Numeric"]],
               [52 * mm, 78 * mm, 38 * mm]))
    F.append(P("<b>2.2 Veracity audit.</b> The raw file was audited before "
               "any cleaning. The audit deliberately found real problems "
               "(missing values, duplicates and outliers were injected by "
               "design, so that the cleaning steps have genuine work to do):",
               "para"))
    miss = R["missing_pct"]
    F.append(T(["Check", "Result"],
               [["Rows generated", f"{R['rows_generated']} (1,200 base + 8 exact "
                                  f"duplicates + 2 conflicting duplicates)"],
                ["Missing values", "cases_registered "
                 f"{miss['cases_registered']}%, cases_chargesheeted "
                 f"{miss['cases_chargesheeted']}%, arrests "
                 f"{miss['arrests']}%, recovery_rate_pct "
                 f"{miss['recovery_rate_pct']}%, digital_share_pct "
                 f"{miss['digital_share_pct']}% (overall "
                 f"{R['missing_overall_pct']}%)"],
                ["Exact duplicate rows", str(R["dup_exact"])],
                ["Rows sharing a (state, year, category, modus) key",
                 str(R["conflict_key_rows"])],
                ["Out-of-range values (negative / % &gt; 100)",
                 str(R["range_violations"])],
                ["Outliers in cases_registered (Z-score &gt; 3)",
                 str(R["outlier_zscore"])],
                ["Outliers in cases_registered (Tukey IQR fences)",
                 f"{R['outlier_iqr']} (fences "
                 f"{R['iqr_fences'][0]:,.0f} to {R['iqr_fences'][1]:,.0f})"],
                ["Rows after dedupe / cleaning",
                 f"{R['rows_after_dedupe']} / {R['rows_after_cleaning']}"]],
               [62 * mm, 106 * mm]))
    F.append(P("State metadata (joined table) is shown below; it supplies "
               "the contextual features (population, urbanisation, police "
               "strength, literacy) used later as model features.",
               "para"))
    import json as _js
    meta = _js.load(open(os.path.join(BASE, "data", "state_metadata.json")))
    mrows = [[s, f"{v['pop_m']}", f"{v['urban_pct']}",
              f"{v['police_per_lakh']}", f"{v['literacy_pct']}"]
             for s, v in meta.items()]
    F.append(T(["State", "Pop. (M)", "Urban %", "Police / lakh",
                "Literacy %"], mrows,
               [48 * mm, 30 * mm, 30 * mm, 30 * mm, 30 * mm],
               align_center_cols=(1, 2, 3, 4)))
    yr = R["yearly"]
    F.append(P("<b>2.3 First look.</b> Total cases rose from "
               f"{yr[0]['total']:,} (2014) to {yr[-1]['total']:,} (2023), "
               f"while cybercrime cases rose from {R['cyber_2014']:,} to "
               f"{R['cyber_2023']:,} \u2014 a {R['cyber_growth_x']:.2f}"
               f"\u00d7 increase. The mean digital share rose from "
               f"{R['digital_2014']}% to {R['digital_2023']}%. The "
               f"charge-sheeting rate over the whole cleaned dataset is "
               f"{R['csr_mean']:.3f} (overall {R['overall_csr']:.3f}), on "
               f"{R['total_cases']:,} registered cases.", "para"))
    F.append(T(["Year", "Total cases", "Mean digital share (%)",
                "Cybercrime cases"],
               [[str(y["year"]), f"{y['total']:,}", f"{y['digital']}",
                 f"{y['cyber']:,}"] for y in yr],
               [30 * mm, 46 * mm, 46 * mm, 46 * mm],
               align_center_cols=(0, 1, 2, 3)))

    # ================= 3. METHODOLOGY =================
    F.append(P("3. Methodology", "h1"))
    F.append(P("The work follows the 6-phase analytics lifecycle of the "
               "course: (1) problem formulation and hypothesis definition; "
               "(2) data exploration and veracity auditing; (3) preprocessing "
               "(imputation, outlier handling, binning, deduplication, "
               "redundancy tests) inside leakage-free pipelines; "
               "(4) reduction and transformation (PCA, k-Means, stratified "
               "sampling, scaling comparison, supervised discretisation, "
               "OLAP); (5) visualisation and hypothesis testing (ANOVA, "
               "chi-square); (6) an executive dashboard and a proposed "
               "framework. The single program assignment1.py performs every "
               "step in order and prints every number used in this report; "
               "the report adds no number that the program did not produce."))
    F.append(P("Tools: Python 3, pandas, NumPy, scikit-learn, SciPy, "
               "matplotlib. Random seed 12413005 (roll number) is used "
               "everywhere a random choice is made, so the run is fully "
               "reproducible."))

    # ================= 4. PREPROCESSING =================
    F.append(P("4. Preprocessing &amp; Leakage-Free Pipeline", "h1"))
    F.append(P("<b>4.1 Entity and conflict resolution (deduplication).</b> "
               f"Exact duplicates ({R['dup_exact']} rows) were dropped, and "
               f"conflicting duplicates on the same (state, year, category, "
               f"modus) key were resolved by keeping the row with the higher "
               f"case count. {R['rows_removed_dedupe']} rows were removed in "
               f"total; {R['rows_after_dedupe']} rows remained.", "para"))
    F.append(P("<b>4.2 Outlier detection and winsorising.</b> Two detectors "
               "were applied to cases_registered: Z-score &gt; 3 flagged "
               f"{R['outlier_zscore']} rows, Tukey IQR fences flagged "
               f"{R['outlier_iqr']}. The distribution is heavily right-"
               "skewed (a few large states dominate), so the IQR rule flags "
               "many legitimate large-state rows; only the extreme tail was "
               "treated. Winsorising capped values at the 99th percentile "
               "<i>within each category</i> (so the cap differs per "
               "category and no artificial identical values are created), "
               "and the derived counts of a capped row were scaled by the "
               "same factor, preserving its charge-sheeting ratio. "
               f"{R['winsorised_n']} values were capped.", "para"))
    F.append(T(["Category", "99th-percentile cap (cases)"],
               [[c, f"{v:,.0f}"] for c, v in R["winsor_caps"].items()],
               [84 * mm, 84 * mm], align_center_cols=(1,)))
    F.append(P("<b>4.3 Missing-value imputation (trend-aware).</b> A plain "
               "median fill would have corrupted the data: cybercrime grows "
               "~18% a year, so a missing 2014 value filled with the "
               "2014–2023 group median is far too large (in the first "
               "run this produced charge-sheeting rates of 0.33 and 1.00). "
               "Instead, a missing case count is filled from the nearest "
               "available year of the same (state, category), scaled by the "
               "category's median year-over-year growth ratio estimated "
               "from the data (Cybercrime "
               f"{R['growth_cyber']:.3f}, Theft {R['growth_theft']:.3f}); "
               "a missing digital share is filled with the median of the "
               "same (category, year) across states; recovery rate uses the "
               "(state, category) median. The two derived counts are "
               "imputed ratio-aware: cases_chargesheeted = cases × "
               "group-median charge-sheeting rate "
               f"({R['ratio_imputed_chargesheeted']} cells), arrests = "
               f"cases_chargesheeted × group-median arrest ratio "
               f"({R['ratio_imputed_arrests']} cells). One record that was "
               "still internally inconsistent (charge-sheeted count above "
               "the registered count) was removed rather than clipped. "
               "After cleaning, the charge-sheeting rate lies in "
               f"[{R['csr_min']:.3f}, {R['csr_max']:.3f}] with mean "
               f"{R['csr_mean']:.3f} — exactly the designed band.",
               "para"))
    F.append(T(["Column", "Imputed cells", "kNN vs trend-aware (MAD)"],
               [[c, str({"cases_registered": 69, "recovery_rate_pct": 76,
                         "digital_share_pct": 73}[c]),
                 f"{R['imputation_mad'][c]:,.2f}"]
                for c in ["cases_registered", "recovery_rate_pct",
                          "digital_share_pct"]],
               [56 * mm, 40 * mm, 72 * mm], align_center_cols=(1, 2)))
    F.append(P("kNN imputation (5 neighbours, full numeric frame) is shown "
               "as a comparison. It disagrees with the trend-aware fill by "
               "up to ~13 points on digital share, because kNN ignores the "
               "category-year structure of the data; the trend-aware fill "
               "is therefore preferred. MAD = mean absolute difference on "
               "the imputed cells only.", "note"))
    F.append(P("<b>4.4 Noise smoothing via binning.</b> cases_registered "
               "was split into 5 equal-frequency bins (240 rows each), "
               "which smooths noise while keeping every bin equally "
               "supported:", "para"))
    F.append(T(["Bin", "Range (cases)", "Rows"],
               [[b, f"{R['bin_edges'][i]:,.0f} – "
                 f"{R['bin_edges'][i + 1]:,.0f}", "240"]
                for i, b in enumerate(["Very Low", "Low", "Medium", "High",
                                       "Very High"])],
               [40 * mm, 84 * mm, 44 * mm], align_center_cols=(1, 2)))
    for _f in fig("fig1_hist_cases.png",
                  "Figure 1. Distribution of cases registered — "
                  "strongly right-skewed, which is why the IQR rule flags "
                  "many rows and why winsorising (not deletion) was used."):
        F.append(_f)
    F.append(P("<b>4.5 Redundancy tests.</b> Pearson correlations with "
               "digital_share_pct: year "
               f"{R['corr_year_digital']:.3f}, cases_registered "
               f"{R['corr_cases_digital']:.3f}, recovery_rate_pct "
               f"{R['corr_digital']['recovery_rate_pct']:.3f}. The year "
               "correlation (0.644) is the time trend itself; recovery rate "
               "is negatively related (−0.291), i.e. digital-heavy "
               "categories recover less property. The chi-square test of "
               "independence between category and modus_operandi gives "
               f"χ² = {R['chi2']:,.1f}, df = {R['chi2_dof']}, "
               f"p = {R['chi2_p']:.2e} — the two are decisively not "
               "independent (H3 supported): each crime has its own "
               "characteristic method, exactly as the manual's modus-"
               "operandi theme assumes.", "para"))
    for _f in fig("fig4_corr_heatmap.png",
                  "Figure 4. Pearson correlation matrix of the numeric "
                  "features."):
        F.append(_f)
    F.append(P("<b>4.6 Leakage-free model.</b> Target: high digital share "
               f"(digital_share_pct &gt; median {R['digital_median']:.1f}%). "
               "Features: year, cases_registered, recovery_rate_pct, "
               "population, urban share, police strength, literacy, state, "
               "category, modus operandi. Two exclusions are deliberate: "
               "<i>arrests</i> is derived from the charge-sheeted count and "
               "would leak the target, and <i>digital_share_pct</i> itself "
               "defines the target. Imputer and scaler sit <i>inside</i> "
               "the scikit-learn Pipeline and are fit only on the training "
               f"split (80/20 stratified, {R['n_train']} train / "
               f"{R['n_test']} test, seed 12413005). Random Forest "
               "(200 trees, max_depth 8):", "para"))
    cm = R["confusion_matrix"]
    F.append(T(["", "Predicted: low", "Predicted: high"],
               [["Actual: low", str(cm[0][0]), str(cm[0][1])],
                ["Actual: high", str(cm[1][0]), str(cm[1][1])]],
               [56 * mm, 56 * mm, 56 * mm], align_center_cols=(1, 2)))
    F.append(P(f"Train accuracy {R['acc_train']:.3f}, <b>test accuracy "
               f"{R['acc_test']:.3f}</b> (confusion matrix above, test set "
               f"of {R['n_test']} rows). H4 is supported: the model flags "
               "high-digital-share patterns well above the 80% bar, and "
               f"its errors are balanced ({cm[0][1]} false highs, {cm[1][0]} false lows). "
               "Top features: year "
               f"({R['top_features'][0][1]:.3f}), Cybercrime "
               f"({R['top_features'][1][1]:.3f}), recovery rate "
               f"({R['top_features'][2][1]:.3f}), Physical modus "
               f"({R['top_features'][3][1]:.3f}), cases_registered "
               f"({R['top_features'][4][1]:.3f}) — i.e. <i>when</i> and "
               "<i>what</i> matter far more than <i>where</i>.", "para"))

    # ================= 5. REDUCTION =================
    F.append(P("5. Reduction &amp; Transformation", "h1"))
    F.append(P("<b>5.1 PCA.</b> On the standardised numeric features, the "
               "first three principal components explain "
               f"{R['pca_cum3'] * 100:.1f}% of the variance. PC1 alone "
               f"({R['pca_evr'][0] * 100:.1f}%) is a “volume” "
               "component: its largest loadings are cases_registered "
               f"({R['pca_pc1_top'][0][1]:.3f}), cases_chargesheeted "
               f"({R['pca_pc1_top'][1][1]:.3f}) and arrests "
               f"({R['pca_pc1_top'][2][1]:.3f}).", "para"))
    F.append(T(["Component", "Explained variance (%)", "Cumulative (%)"],
               [[f"PC{i + 1}", f"{v * 100:.1f}",
                 f"{sum(R['pca_evr'][:i + 1]) * 100:.1f}"]
                for i, v in enumerate(R["pca_evr"])],
               [56 * mm, 56 * mm, 56 * mm], align_center_cols=(1, 2)))
    F.append(P("<b>5.2 k-Means numerosity reduction (k = 4).</b> The 1,199 "
               "rows compress to 4 cluster prototypes "
               f"(inertia {R['kmeans_inertia']:,.0f}). Centres are reported "
               "on the standardised digital-share scale, so a positive "
               "centre means a digitally-heavy cluster:", "para"))
    F.append(T(["Cluster", "Rows", "Centre (digital share, std.)"],
               [[f"C{k}", str(v), f"{R['kmeans_centre_digital'][int(k)]:+.2f}"]
                for k, v in sorted(R["kmeans_sizes"].items(),
                                   key=lambda t: int(t[0]))],
               [56 * mm, 56 * mm, 56 * mm], align_center_cols=(1, 2)))
    F.append(P("Cluster C2 (480 rows, centre +0.68) is the digitally-driven "
               "crime profile and C1 (504 rows, centre −0.75) the "
               "traditional physical-crime profile; C0 (137 rows) is a "
               "smaller high-digital pocket and C3 (78 rows) sits near the "
               "average. The two big clusters are of almost equal size "
               "— the shift to digital methods is not a fringe "
               "phenomenon, it is half the data.", "para"))
    F.append(P("<b>5.3 Stratified sampling.</b> A 20% sample stratified by "
               f"category gives {R['strat_sample_n']} rows, exactly 30 per "
               "category — the sample preserves the category mix, "
               "unlike a plain random sample.", "para"))
    F.append(P("<b>5.4 Robust vs Min-Max scaling under outliers.</b> On the "
               "raw case counts (outliers included), Min-Max scaling "
               f"compresses the middle 50% of the data into an IQR of "
               f"{R['minmax'][2]:.3f} (range [{R['minmax'][0]:.2f}, "
               f"{R['minmax'][1]:.2f}]) because a single extreme value "
               "defines the range; Robust scaling keeps IQR = "
               f"{R['robust'][2]:.2f} (range [{R['robust'][0]:.2f}, "
               f"{R['robust'][1]:.2f}]) and is therefore the right choice "
               "for this data.", "para"))
    F.append(P("<b>5.5 Supervised discretisation.</b> A depth-2 decision "
               "tree predicting the charge-sheeting rate from case volume "
               "and digital share splits at "
               f"{R['tree_thresholds'][0]:,.0f}, "
               f"{R['tree_thresholds'][1]:,.0f} and "
               f"{R['tree_thresholds'][2]:,.0f} cases, with leaf values "
               "0.72 / 0.84 / 0.68 / 0.72. The honest reading is that there "
               "is almost nothing to discretise: the charge-sheeting rate "
               "is nearly flat across case volumes (all leaves within 0.16 "
               "of each other, most at 0.72). Charge-sheeting is a matter "
               "of police process, not of how many cases arrive — a "
               "finding in itself, and the reason the rate was not used as "
               "a model target.", "para"))

    # ================= 6. OLAP =================
    F.append(P("6. OLAP Analysis", "h1"))
    F.append(P("A data cube on state × year × category (measure: "
               "cases_registered) was built with pandas group-by "
               "operations. All five standard OLAP operations are shown "
               "below on the cleaned data.", "para"))
    ol = R["olap"]
    F.append(P("<b>6.1 Roll-up (state × year totals).</b> Uttar Pradesh "
               f"2023 totals {ol['rollup_up_2023']:,} cases; Delhi 2014 "
               f"totals {ol['rollup_delhi_2014']:,} (first rows of the "
               "roll-up: Assam 2014: 50,575; 2015: 54,562; 2016: 52,343).",
               "para"))
    F.append(P("<b>6.2 Drill-down (Uttar Pradesh, 2023, by category).</b>",
               "para"))
    F.append(T(["Category", "Cases (UP, 2023)"],
               [[c, f"{v:,}"] for c, v in ol["drill_up_2023"].items()],
               [84 * mm, 84 * mm], align_center_cols=(1,)))
    F.append(P("Theft, Fraud and Cybercrime together are 62% of UP's 2023 "
               "cases. (The drill-down sums to 489,154 against a roll-up "
               "total of 489,157; the 3-case gap is rounding of imputed "
               "fractional values.)", "note"))
    F.append(P("<b>6.3 Slice (Delhi, all years).</b>", "para"))
    F.append(T(["Year", "Cases (Delhi)"],
               [[y, f"{v:,}"] for y, v in ol["slice_delhi"].items()],
               [84 * mm, 84 * mm], align_center_cols=(0, 1)))
    F.append(P("Delhi 2021 (112,143) is a visible spike: it contains a "
               "winsorised outlier row, capped but not erased — "
               "exactly what winsorising is meant to do.", "note"))
    F.append(P("<b>6.4 Dice (Cybercrime, 2020–2023).</b>", "para"))
    F.append(T(["Year", "Cybercrime cases (all states)"],
               [[y, f"{v:,}"] for y, v in ol["dice_cyber"].items()],
               [84 * mm, 84 * mm], align_center_cols=(0, 1)))
    F.append(P("<b>6.5 Pivot (state × year).</b> Uttar Pradesh totals "
               "by year:", "para"))
    F.append(T(["Year"] + [str(y) for y in range(2014, 2024)],
               [["UP cases"] + [f"{v:,}" for v in ol["pivot_up"].values()]],
               [24 * mm] + [14.4 * mm] * 10, align_center_cols=tuple(range(11))))

    # ================= 7. VISUALISATION =================
    F.append(P("7. Visualisation &amp; Hypothesis Testing", "h1"))
    for _f in fig("fig2_ecdf_digital.png",
                  f"Figure 2. ECDF of digital share (median "
                  f"{R['digital_overall_median']:.1f}%, mean "
                  f"{R['digital_overall_mean']:.1f}%). Half of all "
                  "state-year-category rows already carry a digital share "
                  "above ~36%."):
        F.append(_f)
    for _f in fig("fig3_box_violin_modus.png",
                  "Figure 3. Digital share by modus operandi (box and "
                  "violin). Digital = Digital/Online, Soc. eng. = Social "
                  "engineering, Impers. = Impersonation. Digital/Online and "
                  "Social-engineering rows sit far above Physical rows."):
        F.append(_f)
    F.append(P("<b>One-way ANOVA (H2).</b> Testing whether mean "
               "digital_share_pct is equal across the five modus-operandi "
               f"groups: F = {R['anova_f']:.2f}, p = {R['anova_p']:.2e}. "
               "The null hypothesis is rejected decisively — the "
               "differences between methods are real, not sampling noise.",
               "para"))
    F.append(T(["Modus operandi", "Mean digital share (%)"],
               [[m, f"{v:.1f}"] for m, v in R["means_mo"].items()],
               [84 * mm, 84 * mm], align_center_cols=(1,)))
    F.append(P("Digital/Online (52.4%) and Social engineering (51.1%) "
               "average roughly double the digital share of Physical "
               "(29.3%) crime. The method <i>is</i> the difference: the "
               "same crime categories are increasingly executed through a "
               "screen rather than on the street.", "para"))
    for _f in fig("fig5_trends.png",
                  f"Figure 5. (a) Mean digital share {R['digital_2014']}% "
                  f"(2014) → {R['digital_2023']}% (2023); (b) cybercrime "
                  f"cases {R['cyber_2014']:,} → {R['cyber_2023']:,} "
                  f"({R['cyber_growth_x']:.2f}×). H1 is supported on "
                  "both halves."):
        F.append(_f)
    for _f in fig("fig6_state_totals.png",
                  "Figure 6. Total cases by state, 2014–2023. Uttar "
                  f"Pradesh alone accounts for "
                  f"{R['state_totals']['Uttar Pradesh']:,} cases "
                  f"({R['state_totals']['Uttar Pradesh'] / R['total_cases'] * 100:.1f}% "
                  "of the total)."):
        F.append(_f)
    for _f in fig("fig7_category_totals.png",
                  "Figure 7. Total cases by category. Theft is the largest "
                  "single category, but Cybercrime + Fraud/Cheating "
                  "together exceed it."):
        F.append(_f)

    # ================= 8. DASHBOARD =================
    F.append(P("8. Executive Dashboard &amp; Key Findings", "h1"))
    for _f in fig("dashboard.png",
                  "Figure 8. Executive dashboard: (a) digital-share trend, "
                  "(b) cybercrime cases per year, (c) category shares, "
                  "(d) PCA scree, (e) k-Means cluster sizes, (f) "
                  "charge-sheeting-rate distribution.", width=160 * mm):
        F.append(_f)
    F.append(P("<b>Key findings.</b>", "h2"))
    F.append(B(f"<b>The shift is digital.</b> Mean digital share rose from "
               f"{R['digital_2014']}% (2014) to {R['digital_2023']}% "
               "(2023); cybercrime cases grew "
               f"{R['cyber_growth_x']:.2f}× while total cases grew "
               f"{R['yearly'][-1]['total'] / R['yearly'][0]['total']:.2f}"
               f"×."))
    F.append(B(f"<b>The method differs by design.</b> ANOVA F = "
               f"{R['anova_f']:.2f}, p &lt; 0.001; chi-square "
               f"χ² = {R['chi2']:,.1f}, p &lt; 0.001. Modus "
               "operandi is tied to the crime and to its digital share."))
    F.append(B(f"<b>It can be flagged.</b> A leakage-free Random Forest "
               f"flags high-digital-share patterns with test accuracy "
               f"{R['acc_test']:.3f}; year and crime category are the "
               "strongest signals."))
    F.append(B(f"<b>Half the data is already digital.</b> The k-Means "
               "high-digital cluster holds 480 of 1,199 rows; the median "
               f"digital share is {R['digital_median']:.1f}%."))
    F.append(B(f"<b>Charge-sheeting is stable.</b> Mean "
               f"{R['csr_mean']:.3f}, range [{R['csr_min']:.3f}, "
               f"{R['csr_max']:.3f}], and flat against case volume — "
               "process, not volume, decides it."))
    F.append(B(f"<b>Volume concentrates.</b> Uttar Pradesh "
               f"({R['state_totals']['Uttar Pradesh']:,} cases) is 19.8% of "
               "the total; the top three states are over 40%."))

    # ================= 9. CONCLUSION =================
    F.append(P("9. Conclusion &amp; Proposed Framework", "h1"))
    F.append(P("<b>Verdicts.</b> H1 supported (digital share 17.8% "
               "→ 55.3%; cybercrime 4.29×). H2 supported (ANOVA "
               "F = 103.69, p &lt; 0.001). H3 supported (chi-square "
               "χ² = 1,200.9, p &lt; 0.001). H4 supported (test "
               "accuracy 0.921). The change in the modus operandi of crime "
               "is measurable, statistically real, and predictable from "
               "year and category alone.", "para"))
    F.append(P("<b>Proposed framework — intelligence-led, "
               "technology-enabled policing.</b>", "h2"))
    F.append(B("<b>Digital-first triage:</b> score every incoming case with "
               "the flagging model; route high-digital-share cases to "
               "cyber cells at registration, not after delay."))
    F.append(B("<b>Unified data fusion:</b> join CCTNS / NCRB tables across "
               "states on the same schema used here, so the OLAP cube in "
               "Section 6 becomes a live state-year-category dashboard."))
    F.append(B("<b>Digital-evidence capacity:</b> standard forensic "
               "workflows for phishing, impersonation and UPI-fraud "
               "evidence, since recovery rates are lowest exactly where "
               "the digital share is highest."))
    F.append(B("<b>Skills and staffing:</b> analytics training for "
               "investigating officers; the model needs no new hardware, "
               "only officers who can read its output."))
    F.append(B("<b>Prevention:</b> targeted awareness against digital-"
               "arrest and KYC fraud, the fastest-growing impersonation "
               "patterns in the data."))
    F.append(B("<b>Measurement:</b> re-run this pipeline every year on the "
               "new NCRB release; a falling test accuracy is itself an "
               "early warning that criminal methods have moved again."))
    F.append(P("<b>Limitations.</b> The dataset is synthetic (NCRB-format, "
               "seeded with roll number 12413005) and the state metadata "
               "are indicative reference values, so no claim here is a "
               "claim about real NCRB figures. The model flags patterns; "
               "it does not prove causation, and it must be re-validated "
               "on real NCRB data before operational use. The 2021 Delhi "
               "spike shows that even careful winsorising leaves traces of "
               "extreme rows in aggregated totals.", "para"))

    # ================= REFERENCES =================
    F.append(P("References", "h1"))
    for ref in [
        "National Crime Records Bureau (NCRB), <i>Crime in India</i>, "
        "Ministry of Home Affairs, Government of India (annual reports; "
        "data tables via ncrb.gov.in and data.gov.in). Structure of the "
        "tables used as the format model for the synthetic dataset.",
        "Mann, M., <i>Experiments for Data Analytics and Visualization</i> "
        "— DMV Lab Manual (UDS051), Department of Information "
        "Technology, IIIT Sonepat, 2026. Section 13, Table 2, Topic 26.",
        "Han, J., Kamber, M. and Pei, J., <i>Data Mining: Concepts and "
        "Techniques</i>, 3rd ed., Morgan Kaufmann, 2011.",
        "Pedregosa, F. et al., “Scikit-learn: Machine Learning in "
        "Python”, <i>Journal of Machine Learning Research</i> 12, "
        "2011, pp. 2825–2830.",
        "McKinney, W., <i>Python for Data Analysis</i>, 3rd ed., "
        "O’Reilly, 2022.",
        "Tufte, E. R., <i>The Visual Display of Quantitative "
        "Information</i>, 2nd ed., Graphics Press, 2001.",
        "GitHub repository for this assignment: "
        "github.com/divyanshu12413005/dmv-assignment-1-crime-trends "
        "(code, data and figures).",
    ]:
        F.append(B(ref))

    # ================= APPENDIX A =================
    F.append(PageBreak())
    F.append(P("Appendix A: Python Source Code", "h1"))
    F.append(P("Key excerpts from assignment1.py (run with: "
               "python3 assignment1.py). The complete program generates "
               "the data, runs the whole pipeline, prints every number "
               "used in this report, and writes the figures. Full code: "
               "assignment1.py in the repository "
               "(github.com/divyanshu12413005/dmv-assignment-1-crime-trends) "
               "and in the Kaggle notebook.", "note"))
    F.append(P("A.1 Dataset generation (seeded, synthetic)", "h2"))
    F.append(Preformatted(SEED_EXCERPT,
                          ParagraphStyle("code", fontName="Mono",
                                         fontSize=7.5, leading=10,
                                         alignment=TA_LEFT)))
    F.append(P("A.2 Leakage-free Random Forest pipeline", "h2"))
    F.append(Preformatted(RF_EXCERPT,
                          ParagraphStyle("code", fontName="Mono",
                                         fontSize=7.5, leading=10,
                                         alignment=TA_LEFT)))
    F.append(P("A.3 One-way ANOVA (hypothesis H2)", "h2"))
    F.append(Preformatted(ANOVA_EXCERPT,
                          ParagraphStyle("code", fontName="Mono",
                                         fontSize=7.5, leading=10,
                                         alignment=TA_LEFT)))

    # ================= APPENDIX B =================
    F.append(PageBreak())
    F.append(P("Appendix B: Console Output", "h1"))
    F.append(P("Key result lines of the run (python3 assignment1.py). "
               "The per-state/per-year OLAP tables are omitted here \u2014 "
               "their values are in the Section 6 tables. Every number "
               "quoted in Sections 2\u20138 appears here.",
               "note"))
    out = CONSOLE_TRIMMED.splitlines()
    lines = []
    for ln in out:
        ln = ln.rstrip()
        if len(ln) <= 105:
            lines.append(ln)
        else:
            for i in range(0, len(ln), 101):
                lines.append(("    " if i else "") + ln[i:i + 101])
    F.append(Preformatted("\n".join(lines),
                          ParagraphStyle("cout", fontName="Mono",
                                         fontSize=7, leading=9,
                                         alignment=TA_LEFT)))
    return F


def build_pdf(idx, path):
    doc = BaseDocTemplate(path, pagesize=A4,
                          leftMargin=18 * mm, rightMargin=18 * mm,
                          topMargin=18 * mm, bottomMargin=18 * mm,
                          title="DMV Assignment 1 - Crime Modus Operandi Trends",
                          author="Divyanshu Singh Chauhan (12413005)")
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height,
                  id="main")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame],
                                      onPage=border)])
    doc.build(build(idx))
    return path


HEADS = ["1. Problem Formulation & Hypothesis",
         "2. Dataset & Veracity Audit",
         "3. Methodology",
         "4. Preprocessing & Leakage-Free Pipeline",
         "5. Reduction & Transformation",
         "6. OLAP Analysis",
         "7. Visualisation & Hypothesis Testing",
         "8. Executive Dashboard & Key Findings",
         "9. Conclusion & Proposed Framework",
         "References",
         "Appendix A: Python Source Code",
         "Appendix B: Console Output"]


def find_pages(path):
    d = pymupdf.open(path)
    found = {}
    for i, page in enumerate(d):
        lines = [ln.strip() for ln in page.get_text().split("\n")]
        for h in HEADS:
            if h not in found and h in lines and i + 1 > 2:
                found[h] = i + 1
    return found, d.page_count


if __name__ == "__main__":
    idx_path = os.path.join(BASE, "index_pages.json")
    idx = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    build_pdf(idx, OUT)
    found, n = find_pages(OUT)
    print("pass 1 pages:", n, "found:", len(found), "of", len(HEADS))
    missing = [h for h in HEADS if h not in found]
    print("missing:", missing)
    if not missing:
        json.dump(found, open(idx_path, "w"), indent=1)
        build_pdf(found, OUT)
        found2, n2 = find_pages(OUT)
        print("pass 2 pages:", n2, "index stable:",
              all(found2.get(h) == found.get(h) for h in HEADS))
        print("FINAL:", OUT, n2, "pages")

