#!/usr/bin/env python3
"""Condensed 13-15 page version of DMV Assignment 1 (Crime Trends).
Same style as the QuantumNet hardcopy: cover border only on page 1,
blank page 2, Index page 3 with real page numbers (two-pass build),
B&W Liberation Serif, grey-header tables, mono code blocks.
Numbers are the Kaggle run of 8 Dec 2026 (test accuracy 0.921).
"""
import os, json
from xml.sax.saxutils import escape
import pymupdf
from PIL import Image as PILImage
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                Spacer, Table, TableStyle, Image, PageBreak)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BASE = os.path.dirname(os.path.abspath(__file__))
FD = "/usr/share/fonts/truetype/liberation"
for nm, f in [("Serif", "LiberationSerif-Regular"), ("Serif-Bold", "LiberationSerif-Bold"),
              ("Serif-Italic", "LiberationSerif-Italic"), ("Mono", "LiberationMono-Regular")]:
    pdfmetrics.registerFont(TTFont(nm, f"{FD}/{f}.ttf"))
pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="Serif-Bold", italic="Serif-Italic")
BLACK = colors.black
HDR_BG = colors.HexColor("#E8E8E8")

def st(name, **kw):
    base = dict(fontName="Serif", fontSize=11.5, leading=16.5, textColor=BLACK,
                alignment=TA_JUSTIFY, spaceAfter=7)
    base.update(kw); return ParagraphStyle(name, **base)

S = {
 "cover_title": st("cover_title", fontName="Serif-Bold", fontSize=17, leading=22, alignment=TA_CENTER, spaceAfter=4),
 "cover_big": st("cover_big", fontName="Serif-Bold", fontSize=14, leading=19, alignment=TA_CENTER, spaceAfter=3),
 "cover_line": st("cover_line", fontSize=12.5, leading=17, alignment=TA_CENTER, spaceAfter=2),
 "h1": st("h1", fontName="Serif-Bold", fontSize=14.5, leading=19, alignment=TA_LEFT, spaceBefore=10, spaceAfter=6),
 "h2": st("h2", fontName="Serif-Bold", fontSize=12.5, leading=17, alignment=TA_LEFT, spaceBefore=10, spaceAfter=5),
 "para": st("para"),
 "bullet": st("bullet", leftIndent=15, bulletIndent=4, spaceAfter=3),
 "cell": st("cell", fontSize=10, leading=13.5, spaceAfter=0),
 "cellb": st("cellb", fontName="Serif-Bold", fontSize=10, leading=13.5, spaceAfter=0),
 "code": st("code", fontName="Mono", fontSize=7.9, leading=10.4, alignment=TA_LEFT, spaceAfter=0),
 "cap": st("cap", fontSize=10.5, leading=14, alignment=TA_CENTER, spaceBefore=3, spaceAfter=10),
 "ref": st("ref", leftIndent=12, firstLineIndent=-12, spaceAfter=4),
}

def border(canvas, doc):
    # Border only on the cover page (page 1); all other pages are borderless
    if doc.page != 1:
        return
    canvas.saveState(); canvas.setStrokeColor(BLACK)
    canvas.setLineWidth(2.2); canvas.rect(9 * mm, 9 * mm, A4[0] - 18 * mm, A4[1] - 18 * mm)
    canvas.setLineWidth(0.7); canvas.rect(11.5 * mm, 11.5 * mm, A4[0] - 23 * mm, A4[1] - 23 * mm)
    canvas.restoreState()

def make_table(header, rows, widths):
    data = [[Paragraph(escape(c), S["cellb"]) for c in header]]
    for r in rows:
        data.append([Paragraph(escape(c), S["cell"]) for c in r])
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, BLACK),
                           ("BACKGROUND", (0, 0), (-1, 0), HDR_BG),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
                           ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]))
    return t

def mono(text):
    return [Paragraph(escape(l).replace(" ", "&nbsp;") if l.strip() else "&nbsp;", S["code"])
            for l in text.split("\n")]

SEED_EXCERPT = """SEED = 12413005
rng = np.random.default_rng(SEED)
np.random.seed(SEED)
# one row per state-year-category (15 x 10 x 8 = 1,200 rows)
year_digital_base = 8 + 4.2 * y_idx   # 8% (2014) -> ~46% (2023)
digital = year_digital_base + CAT_DIGITAL_BONUS[cat] + rng.normal(0, 5)
digital = float(np.clip(digital, 0, 95))
csr = float(np.clip(rng.normal(0.71, 0.05)
          + (0.02 if mo == "Physical" else -0.01), 0.55, 0.85))"""

RF_EXCERPT = """# Target: high digital share (digital_share_pct > median 35.8%).
# "arrests" is EXCLUDED - derived from cases_chargesheeted, so it
# would leak the target; digital_share_pct itself defines the target.
FEAT_NUM = ["year", "cases_registered", "recovery_rate_pct",
            "pop_m", "urban_pct", "police_per_lakh", "literacy_pct"]
FEAT_CAT = ["state", "category", "modus_operandi"]
y = (df["digital_share_pct"] > DIG_MED).astype(int)
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.20,
                                      random_state=SEED, stratify=y)
pre = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")),
                      ("sc", StandardScaler())]), FEAT_NUM),
    ("cat", OneHotEncoder(handle_unknown="ignore"), FEAT_CAT),
])
model = Pipeline([("pre", pre),
                  ("rf", RandomForestClassifier(n_estimators=200, max_depth=8,
                                                min_samples_leaf=5,
                                                random_state=SEED, n_jobs=-1))])
model.fit(Xtr, ytr)
acc_te = float(accuracy_score(yte, model.predict(Xte)))
cm = confusion_matrix(yte, model.predict(Xte))"""

ANOVA_EXCERPT = """# 7. HYPOTHESIS TESTING - One-Way ANOVA
#    H0: mean digital_share_pct is equal across modus_operandi groups.
groups = [g["digital_share_pct"].values for _, g in
          df.groupby("modus_operandi")]
f_stat, p_anova = st.f_oneway(*groups)
print(f"\\nOne-Way ANOVA (digital_share_pct by modus_operandi): "
      f"F = {f_stat:.2f}, p = {p_anova:.3e}")
R["anova_f"] = round(float(f_stat), 2)
R["anova_p"] = float(p_anova)"""

OUTPUT_EXCERPT = """Leakage-free pipeline (RandomForest classifier, 80/20, seed 12413005):
  Target: digital_share_pct > median (35.8%)
  Train accuracy = 0.938 | Test accuracy = 0.921
  Confusion matrix (test):
[[110  10]
 [  9 111]]
  Top 5 features:
    year: 0.445
    category_Cybercrime: 0.132
    recovery_rate_pct: 0.070
    modus_operandi_Physical: 0.059
    category_Fraud/Cheating: 0.050

One-Way ANOVA (digital_share_pct by modus_operandi): F = 103.69, p = 7.645e-76"""

INDEX_TITLES = ["1. Introduction & Objectives", "2. Dataset",
                "3. Data Cleaning & Preparation", "4. Exploratory Analysis",
                "5. Statistical Analysis", "6. Machine Learning",
                "7. Clustering & Dimensionality Reduction",
                "8. OLAP & Executive Dashboard",
                "9. Conclusion & Recommendations", "References",
                "Appendix A: Key Code Excerpts"]

def main():
    out = os.path.join(BASE, "12413005_DivyanshuSinghChauhan_Assignment1_Condensed.pdf")
    doc = BaseDocTemplate(out, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                          topMargin=16 * mm, bottomMargin=16 * mm,
                          title="DMV Assignment 1 - Crime Trends (Condensed)", author="Divyanshu Singh Chauhan")
    doc.addPageTemplates([PageTemplate(id="all", frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height)], onPage=border)])
    F = []
    # ---------- COVER ----------
    F += [Spacer(1, 8 * mm),
          Image(os.path.join(BASE, "iiit_sonepat_logo.png"), width=32 * mm, height=32 * mm * 230 / 200, hAlign="CENTER"),
          Spacer(1, 7 * mm),
          Paragraph("DATA MINING AND VISUALIZATION LAB (UDS051)", S["cover_big"]),
          Paragraph("MANDATORY COURSE ASSIGNMENT 1", S["cover_big"]),
          Spacer(1, 4 * mm),
          Paragraph("Emerging Trends in the Modus Operandi of Crime in India:<br/>Possible use of AI and Data Analytics", S["cover_title"]),
          Paragraph("An Integrated Assessment of Criminal Methods, Investigation, Intelligence, Prosecution, and Preventive Strategies", S["cover_line"]),
          Spacer(1, 9 * mm),
          Paragraph("Submitted By:", S["cover_line"]),
          Paragraph("<b>Divyanshu Singh Chauhan</b> &nbsp;|&nbsp; Roll No: <b>12413005</b>", S["cover_line"]),
          Paragraph("B.Tech CSE (Data Science &amp; Analytics)", S["cover_line"]),
          Spacer(1, 8 * mm),
          Paragraph("Submitted To:", S["cover_line"]),
          Paragraph("<b>Dr. Mukesh Mann</b>", S["cover_big"]),
          Paragraph("Faculty Incharge, Department of Information Technology", S["cover_line"]),
          Spacer(1, 10 * mm),
          Paragraph("DEPARTMENT OF DATA SCIENCE", S["cover_line"]),
          Paragraph("Indian Institute of Information Technology, Sonepat-131023, Haryana", S["cover_line"]),
          PageBreak()]
    # ---------- BLANK PAGE + INDEX ----------
    F.append(Paragraph("&nbsp;", S["para"]))
    F.append(PageBreak())
    F.append(Paragraph("Index", S["h1"]))
    idx = json.load(open(os.path.join(BASE, "index_pages_condensed.json"))) if os.path.exists(os.path.join(BASE, "index_pages_condensed.json")) else {}
    rows = [[t, str(idx.get(t, "-"))] for t in INDEX_TITLES]
    F.append(make_table(["Contents", "Page No."], rows, [130 * mm, 46 * mm]))
    F.append(PageBreak())
    # ---------- BLANK PAGE AFTER INDEX ----------
    F.append(Paragraph("&nbsp;", S["para"]))
    F.append(PageBreak())
    # ---------- 1 INTRODUCTION ----------
    F.append(Paragraph("1. Introduction &amp; Objectives", S["h1"]))
    F.append(Paragraph("Crime in India is changing its shape faster than the systems built to record it. The National Crime Records Bureau (NCRB) Crime in India reports show a steady rise in cases that are planned, executed or monetised through digital means \u2014 phishing and impersonation, UPI and KYC fraud, digital-arrest scams, and organised drug networks coordinated over messaging apps \u2014 while traditional physical crime grows only slowly. The question this assignment answers is a practical one: can the techniques of this course (data exploration, preprocessing, reduction, OLAP and visualisation) measure that shift from the data itself, and can a model learn to recognise a digitally-driven crime pattern before it becomes the majority?", S["para"]))
    F.append(Paragraph("<b>Problem statement.</b> Using a dataset in the published structure of NCRB Crime in India tables (15 states, 10 years, 8 crime categories, 5 modus-operandi classes), quantify how the modus operandi of crime has changed between 2014 and 2023, test whether the change is statistically real, and build a leakage-free model that flags high-digital-share crime patterns.", S["para"]))
    F.append(Paragraph("<b>Hypotheses.</b>", S["para"]))
    for h in ["<b>H1:</b> The digital share of crime has risen steadily from 2014 to 2023, and cybercrime cases have grown several times faster than overall crime.",
              "<b>H2:</b> The digital share differs significantly across modus-operandi groups (one-way ANOVA, \u03b1 = 0.05).",
              "<b>H3:</b> Modus operandi is not independent of crime category (chi-square test of independence).",
              "<b>H4:</b> A leakage-free model can flag high-digital-share patterns with test accuracy above 80%."]:
        F.append(Paragraph(h, S["bullet"], bulletText="\u2022"))
    F.append(Paragraph("<b>Objectives (manual, Topic 26).</b> (i) Identify emerging trends and changes in criminal modus operandi; (ii) assess the use of AI, digital technology and data analytics by criminals; (iii) draw out the implications for police intelligence and investigation; (iv) identify evidence-collection, forensic and prosecution requirements; (v) identify technology, skill and institutional gaps; (vi) propose an integrated framework for intelligence-led, technology-enabled policing.", S["para"]))
    F.append(Paragraph("<b>Method.</b> The work follows the 6-phase analytics lifecycle of the course: (1) problem formulation and hypothesis definition; (2) data exploration and veracity auditing; (3) preprocessing (imputation, outlier handling, binning, deduplication, redundancy tests) inside leakage-free pipelines; (4) reduction and transformation (PCA, k-Means, stratified sampling, scaling comparison, supervised discretisation, OLAP); (5) visualisation and hypothesis testing (ANOVA, chi-square); (6) an executive dashboard and a proposed framework. The single program assignment1.py performs every step in order and prints every number used in this report; the report adds no number that the program did not produce. Tools: Python 3, pandas, NumPy, scikit-learn, SciPy, matplotlib. Random seed 12413005 (roll number) is used everywhere a random choice is made, so the run is fully reproducible.", S["para"]))
    F.append(Paragraph("<b>Honesty note.</b> The dataset used here is <b>synthetic</b>. It is generated in the exact published structure of NCRB Crime in India tables and seeded with the author's roll number (np.random.seed(12413005)), so that every number in this report is reproducible. It is <b>not real NCRB data</b> and is never presented as such; it exists to demonstrate the complete course pipeline end-to-end. All figures, tables and test statistics in this report come from the actual run of the accompanying program (assignment1.py); nothing is invented.", S["para"]))
    # ---------- 2 DATASET ----------
    F.append(Paragraph("2. Dataset", S["h1"]))
    F.append(Paragraph("<b>2.1 Design.</b> Years 2014\u20132023; 15 states (Uttar Pradesh, Maharashtra, Madhya Pradesh, Bihar, Rajasthan, West Bengal, Karnataka, Tamil Nadu, Gujarat, Delhi, Kerala, Punjab, Haryana, Telangana, Assam); 8 crime categories (Theft, Burglary, Robbery, Cybercrime, Fraud/Cheating, Assault, Kidnapping, NDPS/Drug-related); 5 modus-operandi classes (Digital/Online, Physical, Organised, Impersonation, Social engineering). One row per state-year-category (15 \u00d7 10 \u00d7 8 = 1,200 rows), plus a state-metadata table (population, urban share, police strength per lakh, literacy) merged on state (schema integration).", S["para"]))
    F.append(make_table(["Column", "Meaning", "Type"],
                        [["state", "State / UT", "Categorical"],
                         ["year", "Year (2014\u20132023)", "Numeric"],
                         ["category", "Crime category (8)", "Categorical"],
                         ["modus_operandi", "Modus operandi (5)", "Categorical"],
                         ["cases_registered", "Cases registered in the year", "Numeric"],
                         ["cases_chargesheeted", "Cases charge-sheeted", "Numeric"],
                         ["arrests", "Persons arrested", "Numeric"],
                         ["recovery_rate_pct", "Property recovery rate (%)", "Numeric"],
                         ["digital_share_pct", "Share of cases with a digital element (%)", "Numeric"],
                         ["pop_m / urban_pct / police_per_lakh / literacy_pct", "State metadata (joined)", "Numeric"]],
                        [62 * mm, 76 * mm, 38 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("<b>2.2 Veracity audit.</b> The raw file was audited before any cleaning. Missing values, duplicates and outliers were injected by design, so that the cleaning steps have genuine work to do.", S["para"]))
    F.append(make_table(["Check", "Result"],
                        [["Rows generated", "1,210 (1,200 base + 8 exact duplicates + 2 conflicting duplicates)"],
                         ["Missing values", "cases_registered 5.79%, cases_chargesheeted 6.36%, arrests 5.45%, recovery_rate_pct 6.36%, digital_share_pct 6.03% (overall 6.0%)"],
                         ["Exact duplicate rows", "8"],
                         ["Rows sharing a (state, year, category, modus) key", "20"],
                         ["Out-of-range values (negative / % &gt; 100)", "0"],
                         ["Outliers in cases_registered (Z-score &gt; 3)", "12"],
                         ["Outliers in cases_registered (Tukey IQR fences)", "81 (fences \u221216,278 to 44,938)"],
                         ["Rows after dedupe / cleaning", "1,200 / 1,199"]],
                        [76 * mm, 100 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("State metadata (joined table) is shown below; it supplies the contextual features (population, urbanisation, police strength, literacy) used later as model features.", S["para"]))
    F.append(make_table(["State", "Pop. (M)", "Urban %", "Police / lakh", "Literacy %"],
                        [["Uttar Pradesh", "235.7", "22.3", "138", "67.7"],
                         ["Maharashtra", "128.0", "45.2", "168", "82.3"],
                         ["Madhya Pradesh", "85.8", "27.6", "145", "69.3"],
                         ["Bihar", "129.7", "11.3", "95", "61.8"],
                         ["Rajasthan", "80.0", "24.9", "152", "66.1"],
                         ["West Bengal", "100.2", "31.9", "141", "77.1"],
                         ["Karnataka", "68.4", "38.7", "172", "75.4"],
                         ["Tamil Nadu", "78.1", "48.4", "178", "80.1"],
                         ["Gujarat", "68.9", "42.6", "155", "78.0"],
                         ["Delhi", "20.0", "97.5", "420", "86.2"],
                         ["Kerala", "35.6", "47.7", "198", "94.0"],
                         ["Punjab", "30.7", "37.5", "175", "75.8"],
                         ["Haryana", "29.2", "34.9", "162", "75.6"],
                         ["Telangana", "38.2", "38.9", "181", "66.5"],
                         ["Assam", "35.6", "14.1", "132", "72.2"]],
                        [52 * mm, 28 * mm, 28 * mm, 36 * mm, 32 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("<b>2.3 First look.</b> Total cases rose from 1,632,869 (2014) to 2,628,459 (2023), while cybercrime cases rose from 130,305 to 559,532 \u2014 a 4.29\u00d7 increase. The mean digital share rose from 17.8% to 55.3%. The charge-sheeting rate over the whole cleaned dataset is 0.718, on 20,958,209 registered cases.", S["para"]))
    # ---------- 3 CLEANING ----------
    F.append(Paragraph("3. Data Cleaning &amp; Preparation", S["h1"]))
    F.append(Paragraph("<b>3.1 Deduplication.</b> Exact duplicates (8 rows) were dropped, and conflicting duplicates on the same (state, year, category, modus) key were resolved by keeping the row with the higher case count. 10 rows were removed in total; 1,200 rows remained.", S["para"]))
    F.append(Paragraph("<b>3.2 Outlier detection and winsorising.</b> Two detectors were applied to cases_registered: Z-score &gt; 3 flagged 12 rows, Tukey IQR fences flagged 81. The distribution is heavily right-skewed (a few large states dominate), so the IQR rule flags many legitimate large-state rows; only the extreme tail was treated. Winsorising capped values at the 99th percentile within each category (so the cap differs per category and no artificial identical values are created), and the derived counts of a capped row were scaled by the same factor, preserving its charge-sheeting ratio. 16 values were capped: Assault 49,977; Burglary 60,582; Cybercrime 82,137; Fraud/Cheating 97,961; Kidnapping 27,374; NDPS/Drug-related 52,370; Robbery 18,554; Theft 107,210.", S["para"]))
    F.append(Paragraph("<b>3.3 Missing-value imputation (trend-aware).</b> A plain median fill would have corrupted the data: cybercrime grows ~18% a year, so a missing 2014 value filled with the 2014\u20132023 group median is far too large (in the first run this produced charge-sheeting rates of 0.33 and 1.00). Instead, a missing case count is filled from the nearest available year of the same (state, category), scaled by the category's median year-over-year growth ratio estimated from the data (Cybercrime 1.189, Theft 1.020); a missing digital share is filled with the median of the same (category, year) across states; recovery rate uses the (state, category) median. The two derived counts are imputed ratio-aware: cases_chargesheeted = cases \u00d7 group-median charge-sheeting rate (76 cells), arrests = cases_chargesheeted \u00d7 group-median arrest ratio (66 cells). One record that was still internally inconsistent (charge-sheeted count above the registered count) was removed rather than clipped. After cleaning, the charge-sheeting rate lies in [0.565, 0.888] with mean 0.718 \u2014 exactly the designed band.", S["para"]))
    F.append(make_table(["Column", "Imputed cells", "kNN vs trend-aware (MAD)"],
                        [["cases_registered", "69", "3,549.96"],
                         ["recovery_rate_pct", "76", "7.55"],
                         ["digital_share_pct", "73", "13.22"]],
                        [52 * mm, 44 * mm, 80 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("kNN imputation (5 neighbours, full numeric frame) is shown as a comparison. It disagrees with the trend-aware fill by up to ~13 points on digital share, because kNN ignores the category-year structure of the data; the trend-aware fill is therefore preferred. MAD = mean absolute difference on the imputed cells only.", S["para"]))
    F.append(Paragraph("<b>3.4 Noise smoothing via binning.</b> cases_registered was split into 5 equal-frequency bins (240 rows each), which smooths noise while keeping every bin equally supported: Very Low 1,302\u20135,822; Low 5,822\u20139,336; Medium 9,336\u201315,321; High 15,321\u201325,928; Very High 25,928\u2013107,210.", S["para"]))
    F.append(Paragraph("<b>3.5 Redundancy tests.</b> Pearson correlations with digital_share_pct: year 0.644, cases_registered 0.210, recovery_rate_pct \u22120.291. The year correlation (0.644) is the time trend itself; recovery rate is negatively related (\u22120.291), i.e. digital-heavy categories recover less property.", S["para"]))
    # ---------- 4 EDA ----------
    F.append(Paragraph("4. Exploratory Analysis", S["h1"]))
    F.append(Paragraph("The yearly picture is the heart of the assignment. Total cases grew 1.61\u00d7 over the decade, but cybercrime grew 4.29\u00d7 and the mean digital share more than tripled, from 17.8% to 55.3%. The ECDF of digital share has median 35.8% and mean 37.0% \u2014 half of all state-year-category rows already carry a digital share above ~36%.", S["para"]))
    F.append(make_table(["Year", "Total cases", "Mean digital share (%)", "Cybercrime cases"],
                        [["2014", "1,632,869", "17.8", "130,305"],
                         ["2015", "1,741,544", "22.4", "159,680"],
                         ["2016", "1,842,929", "26.6", "180,797"],
                         ["2017", "1,835,795", "30.2", "202,889"],
                         ["2018", "1,982,232", "35.1", "256,427"],
                         ["2019", "2,085,117", "38.9", "306,969"],
                         ["2020", "2,195,082", "43.3", "359,738"],
                         ["2021", "2,489,942", "47.8", "490,189"],
                         ["2022", "2,524,235", "52.4", "485,872"],
                         ["2023", "2,628,459", "55.3", "559,532"]],
                        [24 * mm, 44 * mm, 56 * mm, 52 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("Volume concentrates: Uttar Pradesh alone accounts for 4,153,361 cases (19.8% of the total) and the top three states are over 40%. By category, Theft is the largest single category, but Cybercrime + Fraud/Cheating together exceed it.", S["para"]))
    iw, ih = PILImage.open(os.path.join(BASE, "figures", "fig5_trends.png")).size
    w = 172 * mm
    F.append(Image(os.path.join(BASE, "figures", "fig5_trends.png"), width=w, height=w * ih / iw))
    F.append(Paragraph("Figure 1: (a) Mean digital share 17.8% (2014) \u2192 55.3% (2023); (b) cybercrime cases 130,305 \u2192 559,532 (4.29\u00d7). H1 is supported on both halves.", S["cap"]))
    # ---------- 5 STATS ----------
    F.append(Paragraph("5. Statistical Analysis", S["h1"]))
    F.append(Paragraph("<b>Chi-square test of independence (H3).</b> Testing whether crime category and modus operandi are independent: \u03c7\u00b2 = 1,200.9, df = 28, p = 3.65e-235. The two are decisively not independent \u2014 each crime has its own characteristic method, exactly as the manual's modus-operandi theme assumes. H3 is supported.", S["para"]))
    F.append(Paragraph("<b>One-way ANOVA (H2).</b> Testing whether mean digital_share_pct is equal across the five modus-operandi groups: F = 103.69, p = 7.65e-76. The null hypothesis is rejected decisively \u2014 the differences between methods are real, not sampling noise. H2 is supported.", S["para"]))
    F.append(make_table(["Modus operandi", "Mean digital share (%)"],
                        [["Digital/Online", "52.4"],
                         ["Impersonation", "47.6"],
                         ["Organised", "34.3"],
                         ["Physical", "29.3"],
                         ["Social engineering", "51.1"]],
                        [88 * mm, 88 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("Digital/Online (52.4%) and Social engineering (51.1%) average roughly double the digital share of Physical (29.3%) crime. The method is the difference: the same crime categories are increasingly executed through a screen rather than on the street.", S["para"]))
    iw, ih = PILImage.open(os.path.join(BASE, "figures", "fig3_box_violin_modus.png")).size
    w = 172 * mm
    F.append(Image(os.path.join(BASE, "figures", "fig3_box_violin_modus.png"), width=w, height=w * ih / iw))
    F.append(Paragraph("Figure 2: Digital share by modus operandi (box and violin). Digital/Online and Social-engineering rows sit far above Physical rows.", S["cap"]))
    # ---------- 6 ML ----------
    F.append(Paragraph("6. Machine Learning", S["h1"]))
    F.append(Paragraph("<b>Target and features.</b> Target: high digital share (digital_share_pct &gt; median 35.8%). Features: year, cases_registered, recovery_rate_pct, population, urban share, police strength, literacy, state, category, modus operandi. Two exclusions are deliberate: arrests is derived from the charge-sheeted count and would leak the target, and digital_share_pct itself defines the target.", S["para"]))
    F.append(Paragraph("<b>Leakage-free pipeline.</b> Imputer and scaler sit inside the scikit-learn Pipeline and are fit only on the training split (80/20 stratified, 959 train / 240 test, seed 12413005). Random Forest (200 trees, max_depth 8, min_samples_leaf 5):", S["para"]))
    F.append(make_table(["Model", "Train accuracy", "Test accuracy"],
                        [["Random Forest (200 trees, max_depth 8)", "0.938", "0.921"]],
                        [88 * mm, 44 * mm, 44 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(make_table(["", "Predicted: low", "Predicted: high"],
                        [["Actual: low", "110", "10"],
                         ["Actual: high", "9", "111"]],
                        [44 * mm, 66 * mm, 66 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("Table 1: Confusion matrix on the test set (240 rows). Train accuracy 0.938, test accuracy 0.921. H4 is supported: the model flags high-digital-share patterns well above the 80% bar, and its errors are balanced (10 false highs, 9 false lows). Top features: year (0.445), Cybercrime (0.132), recovery rate (0.070), Physical modus (0.059), Fraud/Cheating (0.050) \u2014 i.e. when and what matter far more than where.", S["para"]))
    F.append(Paragraph("The feature ranking is itself a finding. The model leans on the calendar and the crime type, not on the state: no state feature appears in the top five. A new case is flagged as digitally-driven mainly because of when it happened and what it is, which is why the same model can be re-run every year on the new NCRB release without retraining on a different state mix.", S["para"]))
    # ---------- 7 REDUCTION ----------
    F.append(Paragraph("7. Clustering &amp; Dimensionality Reduction", S["h1"]))
    F.append(Paragraph("<b>7.1 PCA.</b> On the standardised numeric features, the first three principal components explain 78.2% of the variance. PC1 alone (42.7%) is a \u201cvolume\u201d component: its largest loadings are cases_registered (0.437), cases_chargesheeted (0.436) and arrests (0.434).", S["para"]))
    F.append(make_table(["Component", "Explained variance (%)", "Cumulative (%)"],
                        [["PC1", "42.7", "42.7"],
                         ["PC2", "20.2", "62.9"],
                         ["PC3", "15.4", "78.3"],
                         ["PC4", "10.1", "88.4"],
                         ["PC5", "4.8", "93.2"]],
                        [44 * mm, 66 * mm, 66 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("<b>7.2 k-Means numerosity reduction (k = 4).</b> The 1,199 rows compress to 4 cluster prototypes (inertia 5,953). Centres are reported on the standardised digital-share scale, so a positive centre means a digitally-heavy cluster.", S["para"]))
    F.append(make_table(["Cluster", "Rows", "Centre (digital share, std.)"],
                        [["C0", "137", "+0.36"],
                         ["C1", "504", "\u22120.75"],
                         ["C2", "480", "+0.68"],
                         ["C3", "78", "\u22120.05"]],
                        [44 * mm, 44 * mm, 88 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("Cluster C2 (480 rows, centre +0.68) is the digitally-driven crime profile and C1 (504 rows, centre \u22120.75) the traditional physical-crime profile; C0 (137 rows) is a smaller high-digital pocket and C3 (78 rows) sits near the average. The two big clusters are of almost equal size \u2014 the shift to digital methods is not a fringe phenomenon, it is half the data.", S["para"]))
    F.append(Paragraph("<b>7.3 Stratified sampling.</b> A 20% sample stratified by category gives 240 rows, exactly 30 per category \u2014 the sample preserves the category mix, unlike a plain random sample.", S["para"]))
    F.append(Paragraph("<b>7.4 Robust vs Min-Max scaling under outliers.</b> On the raw case counts (outliers included), Min-Max scaling compresses the middle 50% of the data into an IQR of 0.026 (range [0.00, 1.00]) because a single extreme value defines the range; Robust scaling keeps IQR = 1.00 (range [\u22120.75, 37.87]) and is therefore the right choice for this data.", S["para"]))
    F.append(Paragraph("<b>7.5 Supervised discretisation.</b> A depth-2 decision tree predicting the charge-sheeting rate from case volume and digital share splits at 7,741, 7,760 and 8,180 cases, with leaf values 0.72 / 0.84 / 0.68 / 0.72. The honest reading is that there is almost nothing to discretise: the charge-sheeting rate is nearly flat across case volumes (all leaves within 0.16 of each other, most at 0.72). Charge-sheeting is a matter of police process, not of how many cases arrive \u2014 a finding in itself, and the reason the rate was not used as a model target.", S["para"]))
    # ---------- 8 OLAP + DASHBOARD ----------
    F.append(Paragraph("8. OLAP &amp; Executive Dashboard", S["h1"]))
    F.append(Paragraph("A data cube on state \u00d7 year \u00d7 category (measure: cases_registered) was built with pandas group-by operations. All five standard OLAP operations are shown below on the cleaned data.", S["para"]))
    F.append(make_table(["Operation", "What was done", "Key value"],
                        [["Roll-up", "State \u00d7 year totals", "Uttar Pradesh 2023: 489,157 cases; Delhi 2014: 27,725"],
                         ["Drill-down", "Uttar Pradesh, 2023, by category", "Theft 103,967; Fraud/Cheating 97,960; Cybercrime 82,136 \u2014 top 3 are 62% of the state total"],
                         ["Slice", "Delhi, all years", "2021 spike: 112,143 cases \u2014 a winsorised outlier row, capped but not erased"],
                         ["Dice", "Cybercrime, 2020\u20132023", "359,738 / 490,189 / 485,872 / 559,532"],
                         ["Pivot", "State \u00d7 year (Uttar Pradesh)", "325,383 (2014) \u2192 489,157 (2023)"]],
                        [28 * mm, 52 * mm, 96 * mm]))
    F.append(Spacer(1, 2 * mm))
    F.append(Paragraph("The drill-down sums to 489,154 against a roll-up total of 489,157; the 3-case gap is rounding of imputed fractional values.", S["para"]))
    iw, ih = PILImage.open(os.path.join(BASE, "dashboard.png")).size
    w = 172 * mm
    F.append(Image(os.path.join(BASE, "dashboard.png"), width=w, height=w * ih / iw))
    F.append(Paragraph("Figure 3: Executive dashboard: (a) digital-share trend, (b) cybercrime cases per year, (c) category shares, (d) PCA scree, (e) k-Means cluster sizes, (f) charge-sheeting-rate distribution.", S["cap"]))
    F.append(Paragraph("<b>Key findings.</b> The shift is digital: mean digital share rose from 17.8% (2014) to 55.3% (2023); cybercrime cases grew 4.29\u00d7 while total cases grew 1.61\u00d7. The method differs by design: ANOVA F = 103.69, p &lt; 0.001; chi-square \u03c7\u00b2 = 1,200.9, p &lt; 0.001. Modus operandi is tied to the crime and to its digital share. It can be flagged: a leakage-free Random Forest flags high-digital-share patterns with test accuracy 0.921; year and crime category are the strongest signals. Half the data is already digital: the k-Means high-digital cluster holds 480 of 1,199 rows; the median digital share is 35.8%. Charge-sheeting is stable: mean 0.718, range [0.565, 0.888], and flat against case volume \u2014 process, not volume, decides it. Volume concentrates: Uttar Pradesh (4,153,361 cases) is 19.8% of the total; the top three states are over 40%.", S["para"]))
    # ---------- 9 CONCLUSION ----------
    F.append(Paragraph("9. Conclusion &amp; Recommendations", S["h1"]))
    F.append(Paragraph("<b>Verdicts.</b> H1 supported (digital share 17.8% \u2192 55.3%; cybercrime 4.29\u00d7). H2 supported (ANOVA F = 103.69, p &lt; 0.001). H3 supported (chi-square \u03c7\u00b2 = 1,200.9, p &lt; 0.001). H4 supported (test accuracy 0.921). The change in the modus operandi of crime is measurable, statistically real, and predictable from year and category alone.", S["para"]))
    F.append(Paragraph("<b>Proposed framework \u2014 intelligence-led, technology-enabled policing.</b>", S["para"]))
    for b in ["<b>Digital-first triage:</b> score every incoming case with the flagging model; route high-digital-share cases to cyber cells at registration, not after delay.",
              "<b>Unified data fusion:</b> join CCTNS / NCRB tables across states on the same schema used here, so the OLAP cube in Section 8 becomes a live state-year-category dashboard.",
              "<b>Digital-evidence capacity:</b> standard forensic workflows for phishing, impersonation and UPI-fraud evidence, since recovery rates are lowest exactly where the digital share is highest.",
              "<b>Skills and staffing:</b> analytics training for investigating officers; the model needs no new hardware, only officers who can read its output.",
              "<b>Prevention:</b> targeted awareness against digital-arrest and KYC fraud, the fastest-growing impersonation patterns in the data.",
              "<b>Measurement:</b> re-run this pipeline every year on the new NCRB release; a falling test accuracy is itself an early warning that criminal methods have moved again."]:
        F.append(Paragraph(b, S["bullet"], bulletText="\u2022"))
    F.append(Paragraph("<b>Limitations.</b> The dataset is synthetic (NCRB-format, seeded with roll number 12413005) and the state metadata are indicative reference values, so no claim here is a claim about real NCRB figures. The model flags patterns; it does not prove causation, and it must be re-validated on real NCRB data before operational use. The 2021 Delhi spike shows that even careful winsorising leaves traces of extreme rows in aggregated totals.", S["para"]))
    # ---------- REFERENCES ----------
    F.append(Paragraph("References", S["h1"]))
    for r in ["National Crime Records Bureau (NCRB), Crime in India, Ministry of Home Affairs, Government of India (annual reports; data tables via ncrb.gov.in and data.gov.in). Structure of the tables used as the format model for the synthetic dataset.",
              "Mann, M., Experiments for Data Analytics and Visualization \u2014 DMV Lab Manual (UDS051), Department of Information Technology, IIIT Sonepat, 2026. Section 13, Table 2, Topic 26.",
              "Han, J., Kamber, M. and Pei, J., Data Mining: Concepts and Techniques, 3rd ed., Morgan Kaufmann, 2011.",
              "Pedregosa, F. et al., \u201cScikit-learn: Machine Learning in Python\u201d, Journal of Machine Learning Research 12, 2011, pp. 2825\u20132830.",
              "McKinney, W., Python for Data Analysis, 3rd ed., O\u2019Reilly, 2022.",
              "Tufte, E. R., The Visual Display of Quantitative Information, 2nd ed., Graphics Press, 2001.",
              "GitHub repository for this assignment: github.com/divyanshu12413005/dmv-assignment-1-crime-trends (code, data and figures)."]:
        F.append(Paragraph(r, S["ref"]))
    # ---------- APPENDIX A ----------
    F.append(Paragraph("Appendix A: Key Code Excerpts", S["h1"]))
    F.append(Paragraph("Short excerpts from assignment1.py (the complete program). The full code is in the repository and in the Kaggle notebook; it generates the data, runs the whole pipeline, prints every number used in this report, and writes the figures.", S["para"]))
    F.append(Paragraph("A.1 Dataset generation (seeded, synthetic)", S["h2"]))
    F.extend(mono(SEED_EXCERPT))
    F.append(Spacer(1, 3 * mm))
    F.append(Paragraph("A.2 Leakage-free Random Forest pipeline", S["h2"]))
    F.extend(mono(RF_EXCERPT))
    F.append(Spacer(1, 3 * mm))
    F.append(Paragraph("A.3 One-way ANOVA (hypothesis H2)", S["h2"]))
    F.extend(mono(ANOVA_EXCERPT))
    F.append(Spacer(1, 3 * mm))
    F.append(Paragraph("A.4 Actual program output (key lines, Kaggle run)", S["h2"]))
    F.extend(mono(OUTPUT_EXCERPT))
    doc.build(F)
    d = pymupdf.open(out)
    print("FINAL:", out, d.page_count, "pages,", round(os.path.getsize(out) / 1024, 1), "KB")

if __name__ == "__main__":
    main()
