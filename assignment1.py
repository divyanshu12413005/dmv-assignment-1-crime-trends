"""
DMV Lab (UDS051) - Assignment 1
Topic 26: Emerging Trends in the Modus Operandi of Crime in India:
Possible use of AI and Data Analytics - an Integrated Assessment of
Criminal Methods, Investigation, Intelligence, Prosecution, and
Preventive Strategies.

Student: Divyanshu Singh Chauhan | Roll No: 12413005
Seed: np.random.seed(12413005)

DATASET NOTE (honest labelling): the dataset used here is SYNTHETIC.
It is generated in the published table structure of NCRB "Crime in
India" and seeded with the student's roll number (12413005). It is NOT
real NCRB data and must never be presented as such. It is used only to
demonstrate the complete data-mining / visualisation pipeline taught
in the course.

Run:  python3 assignment1.py
Outputs: data/crime_mo_data.csv, data/state_metadata.json,
         figures/*.png, dashboard.png, results.json
"""
import json
import os
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "data")
FIG = os.path.join(BASE, "figures")
os.makedirs(DATA, exist_ok=True)
os.makedirs(FIG, exist_ok=True)

SEED = 12413005
rng = np.random.default_rng(SEED)
np.random.seed(SEED)

# ----------------------------------------------------------------------
# 0. STATE METADATA (realistic, fixed reference values used only as
#    join keys / contextual features for the synthetic study)
# ----------------------------------------------------------------------
STATES = {
    "Uttar Pradesh":   dict(pop_m=235.7, urban_pct=22.3, police_per_lakh=138, literacy_pct=67.7),
    "Maharashtra":     dict(pop_m=128.0, urban_pct=45.2, police_per_lakh=168, literacy_pct=82.3),
    "Madhya Pradesh":  dict(pop_m=85.8,  urban_pct=27.6, police_per_lakh=145, literacy_pct=69.3),
    "Bihar":           dict(pop_m=129.7, urban_pct=11.3, police_per_lakh=95,  literacy_pct=61.8),
    "Rajasthan":       dict(pop_m=80.0,  urban_pct=24.9, police_per_lakh=152, literacy_pct=66.1),
    "West Bengal":     dict(pop_m=100.2, urban_pct=31.9, police_per_lakh=141, literacy_pct=77.1),
    "Karnataka":       dict(pop_m=68.4,  urban_pct=38.7, police_per_lakh=172, literacy_pct=75.4),
    "Tamil Nadu":      dict(pop_m=78.1,  urban_pct=48.4, police_per_lakh=178, literacy_pct=80.1),
    "Gujarat":         dict(pop_m=68.9,  urban_pct=42.6, police_per_lakh=155, literacy_pct=78.0),
    "Delhi":           dict(pop_m=20.0,  urban_pct=97.5, police_per_lakh=420, literacy_pct=86.2),
    "Kerala":          dict(pop_m=35.6,  urban_pct=47.7, police_per_lakh=198, literacy_pct=94.0),
    "Punjab":          dict(pop_m=30.7,  urban_pct=37.5, police_per_lakh=175, literacy_pct=75.8),
    "Haryana":         dict(pop_m=29.2,  urban_pct=34.9, police_per_lakh=162, literacy_pct=75.6),
    "Telangana":       dict(pop_m=38.2,  urban_pct=38.9, police_per_lakh=181, literacy_pct=66.5),
    "Assam":           dict(pop_m=35.6,  urban_pct=14.1, police_per_lakh=132, literacy_pct=72.2),
}
with open(os.path.join(DATA, "state_metadata.json"), "w") as f:
    json.dump(STATES, f, indent=2)

CATEGORIES = ["Theft", "Burglary", "Robbery", "Cybercrime",
              "Fraud/Cheating", "Assault", "Kidnapping", "NDPS/Drug-related"]
CAT_SHARE = {"Theft": 0.28, "Burglary": 0.16, "Robbery": 0.05, "Cybercrime": 0.08,
             "Fraud/Cheating": 0.14, "Assault": 0.12, "Kidnapping": 0.07,
             "NDPS/Drug-related": 0.10}
CAT_DIGITAL_BONUS = {"Theft": 2, "Burglary": 1, "Robbery": 3, "Cybercrime": 42,
                     "Fraud/Cheating": 22, "Assault": 1, "Kidnapping": 4,
                     "NDPS/Drug-related": 6}
CAT_GROWTH = {"Theft": 1.02, "Burglary": 1.01, "Robbery": 1.01, "Cybercrime": 1.18,
              "Fraud/Cheating": 1.09, "Assault": 1.02, "Kidnapping": 1.03,
              "NDPS/Drug-related": 1.06}
MODUS = ["Digital/Online", "Physical", "Organised", "Impersonation",
         "Social engineering"]
MO_BY_CAT = {
    "Theft":           [("Physical", .62), ("Organised", .18), ("Digital/Online", .12),
                        ("Social engineering", .05), ("Impersonation", .03)],
    "Burglary":        [("Physical", .78), ("Organised", .14), ("Digital/Online", .04),
                        ("Social engineering", .02), ("Impersonation", .02)],
    "Robbery":         [("Physical", .70), ("Organised", .22), ("Digital/Online", .04),
                        ("Impersonation", .02), ("Social engineering", .02)],
    "Cybercrime":      [("Digital/Online", .74), ("Social engineering", .12),
                        ("Impersonation", .09), ("Organised", .04), ("Physical", .01)],
    "Fraud/Cheating":  [("Social engineering", .38), ("Impersonation", .27),
                        ("Digital/Online", .25), ("Organised", .07), ("Physical", .03)],
    "Assault":         [("Physical", .88), ("Organised", .07), ("Digital/Online", .03),
                        ("Social engineering", .01), ("Impersonation", .01)],
    "Kidnapping":      [("Physical", .58), ("Organised", .30), ("Impersonation", .06),
                        ("Digital/Online", .04), ("Social engineering", .02)],
    "NDPS/Drug-related": [("Organised", .72), ("Physical", .16), ("Digital/Online", .07),
                        ("Social engineering", .03), ("Impersonation", .02)],
}

YEARS = list(range(2014, 2024))

# ----------------------------------------------------------------------
# 1. GENERATE SYNTHETIC DATA (seeded with roll number)
# ----------------------------------------------------------------------
rows = []
for state, meta in STATES.items():
    # state annual total ~ 1400 cases per million population
    state_total = meta["pop_m"] * 1400
    for year in YEARS:
        y_idx = year - 2014
        year_digital_base = 8 + 4.2 * y_idx          # 8% (2014) -> ~46% (2023)
        for cat in CATEGORIES:
            n = state_total * CAT_SHARE[cat] * (CAT_GROWTH[cat] ** y_idx)
            n *= rng.normal(1.0, 0.06)
            cases = max(50, int(round(n)))
            mo_names = [m for m, _ in MO_BY_CAT[cat]]
            mo_probs = [p for _, p in MO_BY_CAT[cat]]
            mo = rng.choice(mo_names, p=mo_probs)
            digital = year_digital_base + CAT_DIGITAL_BONUS[cat] + rng.normal(0, 5)
            digital = float(np.clip(digital, 0, 95))
            csr = float(np.clip(rng.normal(0.71, 0.05) + (0.02 if mo == "Physical" else -0.01), 0.55, 0.85))
            chargesheeted = int(round(cases * csr))
            arrests = int(round(chargesheeted * float(np.clip(rng.normal(0.78, 0.06), 0.55, 0.95))))
            rec_base = {"Theft": 38, "Burglary": 30, "Robbery": 34, "Cybercrime": 18,
                        "Fraud/Cheating": 24, "Assault": 22, "Kidnapping": 28,
                        "NDPS/Drug-related": 42}[cat]
            recovery = float(np.clip(rng.normal(rec_base, 7), 2, 90))
            rows.append(dict(state=state, year=year, category=cat,
                             modus_operandi=mo, cases_registered=cases,
                             cases_chargesheeted=chargesheeted, arrests=arrests,
                             recovery_rate_pct=round(recovery, 1),
                             digital_share_pct=round(digital, 1)))

df = pd.DataFrame(rows)
print(f"Generated rows: {len(df)}")

# --- deliberately inject data-quality problems (so cleaning has real work)
NUM_COLS = ["cases_registered", "cases_chargesheeted", "arrests",
            "recovery_rate_pct", "digital_share_pct"]
miss_mask = rng.random((len(df), len(NUM_COLS))) < 0.06
for j, col in enumerate(NUM_COLS):
    df.loc[miss_mask[:, j], col] = np.nan
# extreme outliers in cases_registered - the derived counts are scaled
# by the SAME factor, so the charge-sheeting ratio stays intact
out_idx = rng.choice(df.index, size=6, replace=False)
out_factor = rng.uniform(8, 12, size=6)
df.loc[out_idx, "cases_registered"] = (
    df.loc[out_idx, "cases_registered"] * out_factor).round()
df.loc[out_idx, "cases_chargesheeted"] = (
    df.loc[out_idx, "cases_chargesheeted"] * out_factor).round()
df.loc[out_idx, "arrests"] = (
    df.loc[out_idx, "arrests"] * out_factor).round()
# exact duplicate rows
df = pd.concat([df, df.sample(8, random_state=SEED)], ignore_index=True)
# conflicting duplicates: same key, different case counts (resolution rule below)
conf = df.iloc[[10, 500]].copy()
conf["cases_registered"] = (conf["cases_registered"] * 1.35).round()
conf["cases_chargesheeted"] = (conf["cases_chargesheeted"] * 1.30).round()
df = pd.concat([df, conf], ignore_index=True)
df.to_csv(os.path.join(DATA, "crime_mo_data.csv"), index=False)

R = {}   # results dictionary -> results.json (report reads ONLY from this)
R["rows_generated"] = int(len(df))
R["years"] = f"{min(YEARS)}-{max(YEARS)}"
R["n_states"] = len(STATES)
R["n_categories"] = len(CATEGORIES)

# ----------------------------------------------------------------------
# 2. LOAD + SCHEMA INTEGRATION + VERACITY AUDIT
# ----------------------------------------------------------------------
raw = pd.read_csv(os.path.join(DATA, "crime_mo_data.csv"))
meta = pd.DataFrame.from_dict(STATES, orient="index").reset_index().rename(
    columns={"index": "state"})
df = raw.merge(meta, on="state", how="left")
print(f"\nLoaded rows: {len(df)} | columns: {list(df.columns)}")
print(f"Merge check - unmatched states: {int(df['pop_m'].isna().sum())}")

miss = df[NUM_COLS].isna().mean() * 100
print("\nMissing value % per column:")
for c in NUM_COLS:
    print(f"  {c}: {miss[c]:.2f}%")
R["missing_pct"] = {c: round(float(miss[c]), 2) for c in NUM_COLS}
R["missing_overall_pct"] = round(float(df[NUM_COLS].isna().mean().mean() * 100), 2)

n_dup_exact = int(df.duplicated().sum())
print(f"Exact duplicate rows: {n_dup_exact}")
key = ["state", "year", "category", "modus_operandi"]
n_conflict_keys = int(df.duplicated(subset=key, keep=False).sum())
print(f"Rows sharing a (state, year, category, modus) key (incl. conflicts): "
      f"{n_conflict_keys}")
R["dup_exact"] = n_dup_exact
R["conflict_key_rows"] = n_conflict_keys

# range checks
bad = int(((df["cases_registered"] < 0) | (df["digital_share_pct"] < 0) |
           (df["digital_share_pct"] > 100) | (df["recovery_rate_pct"] < 0) |
           (df["recovery_rate_pct"] > 100)).sum())
print(f"Out-of-range values (negative / pct > 100): {bad}")
R["range_violations"] = bad

# ----------------------------------------------------------------------
# 3. PREPROCESSING
# ----------------------------------------------------------------------
# 3a. Entity / conflict resolution: exact duplicates dropped; conflicting
#     duplicates on the same key resolved by keeping the row with the
#     higher cases_registered (latest / most complete return assumed).
before = len(df)
df = df.drop_duplicates()
df = df.sort_values("cases_registered").drop_duplicates(subset=key, keep="last")
after_dedupe = len(df)
print(f"\nAfter dedupe: {after_dedupe} rows (removed {before - after_dedupe})")
R["rows_after_dedupe"] = int(after_dedupe)
R["rows_removed_dedupe"] = int(before - after_dedupe)

# 3b. Outlier detection: Z-score > 3 AND Tukey IQR fences, on cases_registered
from scipy import stats as st

x = df["cases_registered"].dropna()
z = np.abs(st.zscore(x))
n_z = int((z > 3).sum())
q1, q3 = x.quantile([0.25, 0.75])
iqr = q3 - q1
lo, hi = q1 - 1.5 * iqr, q3 + 1.5 * iqr
n_iqr = int(((x < lo) | (x > hi)).sum())
print(f"Outliers in cases_registered: Z-score>3 -> {n_z}, Tukey IQR fences -> {n_iqr}")
print(f"  IQR fences: [{lo:.0f}, {hi:.0f}]")
R["outlier_zscore"] = n_z
R["outlier_iqr"] = n_iqr
R["iqr_fences"] = [round(float(lo), 1), round(float(hi), 1)]
# Winsorise (cap) at the 99th percentile WITHIN each category, so the
# cap differs per category (no artificial identical values) and the
# charge-sheeting ratio is preserved: chargesheeted / arrests of a
# capped row are scaled by the same factor as its case count.
caps = {}
n_capped = 0
for cat, idx in df.groupby("category").groups.items():
    sub = df.loc[idx, "cases_registered"].dropna()
    cap_c = float(sub.quantile(0.99))
    caps[cat] = round(cap_c, 1)
    over = df.loc[idx, "cases_registered"] > cap_c
    n_capped += int(over.sum())
    scale = (cap_c / df.loc[idx[over], "cases_registered"]).values
    df.loc[idx[over], "cases_chargesheeted"] = (
        df.loc[idx[over], "cases_chargesheeted"] * scale)
    df.loc[idx[over], "arrests"] = df.loc[idx[over], "arrests"] * scale
    df.loc[idx[over], "cases_registered"] = cap_c
print(f"Winsorised {n_capped} values at per-category 99th percentiles:")
for cat, cap_c in caps.items():
    print(f"  {cat}: cap = {cap_c:.0f}")
R["winsorised_n"] = int(n_capped)
R["winsor_caps"] = caps

# 3c. Missing-value imputation (TREND-AWARE).
#     A plain group median would corrupt the data: Cybercrime grows
#     ~18% a year, so a missing 2014 value filled with the 2014-2023
#     group median is far too large (and it broke the charge-sheeting
#     ratio: 0.33 and 1.00 in the first run). So:
#     - cases_registered: nearest available year of the SAME
#       (state, category), scaled by the category's median year-over-year
#       growth ratio (estimated from the data itself);
#     - digital_share_pct: median of the SAME (category, year) across
#       states (captures both the year trend and the category level);
#     - recovery_rate_pct: (state, category) group median (no trend).
#     The two derived counts are imputed RATIO-AWARE:
#     chargesheeted = cases x (group median charge-sheeting rate),
#     arrests = chargesheeted x (group median arrest ratio).
#     kNN imputation is shown as a comparison on the standalone columns.
from sklearn.impute import KNNImputer, SimpleImputer

# snapshot of missingness BEFORE filling (for the kNN comparison).
# kNN is run on the FULL numeric frame (year, counts, state metadata),
# so its neighbours are meaningful; a 3-column kNN was a straw man.
num_feat_all = ["year", "cases_registered", "cases_chargesheeted", "arrests",
                "recovery_rate_pct", "digital_share_pct", "pop_m", "urban_pct",
                "police_per_lakh", "literacy_pct"]
med_cols = ["cases_registered", "recovery_rate_pct", "digital_share_pct"]
df_pre = df[num_feat_all].copy()
miss_mask = {c: df_pre[c].isna().values.copy() for c in med_cols}
X_knn = KNNImputer(n_neighbors=5).fit_transform(df_pre)

# category median YoY growth ratio for cases_registered (from the data)
piv = df.pivot_table(index=["state", "category"], columns="year",
                     values="cases_registered")
growth = {}
for cat in CATEGORIES:
    sub = piv.xs(cat, level="category")
    rs = []
    for y in range(2015, 2024):
        a, b = sub[y - 1], sub[y]
        ok = a.notna() & b.notna() & (a > 0)
        rs.extend((b[ok] / a[ok]).tolist())
    growth[cat] = float(np.median(rs)) if rs else 1.0
R["growth_cyber"] = round(growth["Cybercrime"], 3)
R["growth_theft"] = round(growth["Theft"], 3)

filled_cases = df["cases_registered"].copy()
for idx in df[df["cases_registered"].isna()].index:
    st_, cat_, yr_ = df.loc[idx, ["state", "category", "year"]]
    grp = df[(df["state"] == st_) & (df["category"] == cat_) &
             df["cases_registered"].notna()]
    if len(grp):
        near = grp.iloc[(grp["year"] - yr_).abs().argsort()[:1]]
        ny = int(near["year"].iloc[0])
        nv = float(near["cases_registered"].iloc[0])
        filled_cases.loc[idx] = nv * (growth[cat_] ** (yr_ - ny))
    else:
        filled_cases.loc[idx] = df[df["category"] == cat_][
            "cases_registered"].median()
df["cases_registered"] = filled_cases

df["digital_share_pct"] = df["digital_share_pct"].fillna(
    df.groupby(["category", "year"])["digital_share_pct"].transform("median"))
df["recovery_rate_pct"] = df["recovery_rate_pct"].fillna(
    df.groupby(["state", "category"])["recovery_rate_pct"].transform("median"))
for c in ["digital_share_pct", "recovery_rate_pct"]:
    df[c] = df[c].fillna(df.groupby("category")[c].transform("median"))
    df[c] = df[c].fillna(df[c].median())

print("\nImputation comparison (mean absolute difference vs trend-aware fill):")
R["imputation_mad"] = {}
for c in med_cols:
    j = num_feat_all.index(c)
    mask = miss_mask[c]
    mad = float(np.mean(np.abs(df[c].values[mask] - X_knn[mask, j]))) \
        if mask.sum() else 0.0
    print(f"  {c}: trend-aware fill, MAD(kNN vs trend-aware)={mad:.2f} "
          f"on {int(mask.sum())} imputed cells")
    R["imputation_mad"][c] = round(mad, 2)
R["medians"] = {c: round(float(np.nanmedian(df_pre[c])), 1) for c in med_cols}

# ratio-aware fill for the two derived counts (group medians of the ratios)
GRP = ["state", "category"]
tmp = df.assign(csr=df["cases_chargesheeted"] / df["cases_registered"],
                ar=df["arrests"] / df["cases_chargesheeted"])
csr_g = tmp.groupby(GRP)["csr"].transform("median")
csr_c = tmp.groupby("category")["csr"].transform("median")
ar_g = tmp.groupby(GRP)["ar"].transform("median")
ar_c = tmp.groupby("category")["ar"].transform("median")
m1 = df["cases_chargesheeted"].isna()
df.loc[m1, "cases_chargesheeted"] = (
    df.loc[m1, "cases_registered"] *
    csr_g[m1].fillna(csr_c[m1]).fillna(0.71)).round()
m2 = df["arrests"].isna()
df.loc[m2, "arrests"] = (
    df.loc[m2, "cases_chargesheeted"] *
    ar_g[m2].fillna(ar_c[m2]).fillna(0.78)).round()
# consistency rule: a charge-sheeted count can never exceed the
# registered count. Records still violating it after imputation are
# internally inconsistent (an inflated count whose case count is
# missing) and are REMOVED, not clipped - clipping would fabricate a
# charge-sheeting rate of exactly 1.00.
n_bad = int((df["cases_chargesheeted"] > df["cases_registered"]).sum())
if n_bad:
    df = df[df["cases_chargesheeted"] <= df["cases_registered"]].copy()
    print(f"Removed {n_bad} internally inconsistent record(s): "
          f"cases_chargesheeted > cases_registered")
R["rows_removed_inconsistent"] = n_bad
df["arrests"] = df[["arrests", "cases_chargesheeted"]].min(axis=1)
print(f"Ratio-imputed cases_chargesheeted: {int(m1.sum())} cells, "
      f"arrests: {int(m2.sum())} cells")
R["ratio_imputed_chargesheeted"] = int(m1.sum())
R["ratio_imputed_arrests"] = int(m2.sum())
R["rows_after_cleaning"] = int(len(df))

# 3d. Noise smoothing via equal-frequency binning of cases_registered
df["cases_bin"] = pd.qcut(df["cases_registered"], q=5,
                          labels=["Very Low", "Low", "Medium", "High", "Very High"])
bin_counts = df["cases_bin"].value_counts().sort_index()
print("\nEqual-frequency bins of cases_registered (noise smoothing):")
print(bin_counts.to_string())
R["bins"] = {str(k): int(v) for k, v in bin_counts.items()}
R["bin_edges"] = [round(float(e), 1) for e in
                  pd.qcut(df["cases_registered"], q=5, retbins=True)[1]]

# 3e. Derived feature
df["charge_sheeting_rate"] = df["cases_chargesheeted"] / df["cases_registered"]
df["charge_sheeting_rate"] = df["charge_sheeting_rate"].clip(0, 1)
print(f"\nCharge-sheeting rate: mean={df['charge_sheeting_rate'].mean():.3f}, "
      f"min={df['charge_sheeting_rate'].min():.3f}, "
      f"max={df['charge_sheeting_rate'].max():.3f}")
R["csr_mean"] = round(float(df["charge_sheeting_rate"].mean()), 3)
R["csr_min"] = round(float(df["charge_sheeting_rate"].min()), 3)
R["csr_max"] = round(float(df["charge_sheeting_rate"].max()), 3)
R["total_cases"] = int(df["cases_registered"].sum())
R["total_chargesheeted"] = int(df["cases_chargesheeted"].sum())
R["overall_csr"] = round(float(df["cases_chargesheeted"].sum() /
                               df["cases_registered"].sum()), 3)

# 3f. Redundancy tests: Pearson r matrix + chi-square (category x modus)
num_feat = ["year", "cases_registered", "cases_chargesheeted", "arrests",
            "recovery_rate_pct", "digital_share_pct", "pop_m", "urban_pct",
            "police_per_lakh", "literacy_pct"]
corr = df[num_feat].corr(numeric_only=True)
print("\nPearson correlation with digital_share_pct:")
print(corr["digital_share_pct"].sort_values(ascending=False).round(3).to_string())
R["corr_digital"] = {k: round(float(v), 3) for k, v in
                     corr["digital_share_pct"].sort_values(ascending=False).items()}
R["corr_cases_digital"] = round(float(corr.loc["cases_registered", "digital_share_pct"]), 3)
R["corr_year_digital"] = round(float(corr.loc["year", "digital_share_pct"]), 3)

ct = pd.crosstab(df["category"], df["modus_operandi"])
chi2, p_chi, dof, _ = st.chi2_contingency(ct)
print(f"\nChi-square test (category x modus_operandi): chi2={chi2:.1f}, "
      f"dof={dof}, p={p_chi:.3e}")
R["chi2"] = round(float(chi2), 1)
R["chi2_dof"] = int(dof)
R["chi2_p"] = float(p_chi)

# ----------------------------------------------------------------------
# 4. LEAKAGE-FREE SKLEARN PIPELINE
#    Target: HIGH DIGITAL SHARE (classification) - a state-year-category
#    row is "high" when its digital_share_pct is above the overall
#    median. (Charge-sheeting rate was rejected as a target: it is
#    largely policy-driven noise, so no honest model beats R2 ~ 0.3.)
#    Imputer + scaler are fit ONLY on the training split (inside the
#    Pipeline), so no leakage.
#    NOTE: "arrests" is deliberately EXCLUDED - it is derived from
#    cases_chargesheeted, so it would leak the target; digital_share_pct
#    itself is excluded because it DEFINES the target.
# ----------------------------------------------------------------------
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

FEAT_NUM = ["year", "cases_registered", "recovery_rate_pct",
            "pop_m", "urban_pct", "police_per_lakh", "literacy_pct"]
FEAT_CAT = ["state", "category", "modus_operandi"]
X = df[FEAT_NUM + FEAT_CAT]
DIG_MED = float(df["digital_share_pct"].median())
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
pred_tr = model.predict(Xtr)
pred_te = model.predict(Xte)
acc_tr = float(accuracy_score(ytr, pred_tr))
acc_te = float(accuracy_score(yte, pred_te))
cm = confusion_matrix(yte, pred_te)
print(f"\nLeakage-free pipeline (RandomForest classifier, 80/20, seed {SEED}):")
print(f"  Target: digital_share_pct > median ({DIG_MED:.1f}%)")
print(f"  Train accuracy = {acc_tr:.3f} | Test accuracy = {acc_te:.3f}")
print(f"  Confusion matrix (test):\n{cm}")
R["model"] = "RandomForestClassifier (200 trees, max_depth=8) in leakage-free Pipeline"
R["target"] = f"digital_share_pct > median ({DIG_MED:.1f}%)"
R["acc_train"] = round(acc_tr, 3)
R["acc_test"] = round(acc_te, 3)
R["confusion_matrix"] = [[int(v) for v in row] for row in cm.tolist()]
R["n_train"] = int(len(Xtr))
R["n_test"] = int(len(Xte))
R["digital_median"] = round(DIG_MED, 1)

# feature importances (from the fitted forest, names via the preprocessor)
ohe_names = list(model.named_steps["pre"].named_transformers_["cat"]
                 .get_feature_names_out(FEAT_CAT))
all_names = FEAT_NUM + ohe_names
imp = model.named_steps["rf"].feature_importances_
top = sorted(zip(all_names, imp), key=lambda t: -t[1])[:5]
print("  Top 5 features:")
for n_, v_ in top:
    print(f"    {n_}: {v_:.3f}")
R["top_features"] = [[n_, round(float(v_), 3)] for n_, v_ in top]

# ----------------------------------------------------------------------
# 5. REDUCTION & TRANSFORMATION
# ----------------------------------------------------------------------
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.preprocessing import MinMaxScaler, RobustScaler

# 5a. PCA on standardised numeric features
sc = StandardScaler()
Xn = sc.fit_transform(df[num_feat])
pca = PCA(random_state=SEED)
pca.fit(Xn)
evr = pca.explained_variance_ratio_
print("\nPCA explained variance ratio (first 5):",
      [round(float(v), 3) for v in evr[:5]])
print(f"  Cumulative (PC1-PC3): {float(evr[:3].sum()):.3f}")
R["pca_evr"] = [round(float(v), 3) for v in evr[:5]]
R["pca_cum3"] = round(float(evr[:3].sum()), 3)
R["pca_pc1_top"] = sorted(zip(num_feat, pca.components_[0]),
                          key=lambda t: -abs(t[1]))[:3]
R["pca_pc1_top"] = [[n_, round(float(v_), 3)] for n_, v_ in R["pca_pc1_top"]]

# 5b. k-Means numerosity reduction (k = 4) on the same scaled features
km = KMeans(n_clusters=4, n_init=10, random_state=SEED)
labels = km.fit_predict(Xn)
sizes = pd.Series(labels).value_counts().sort_index()
print("k-Means (k=4) cluster sizes:", sizes.to_dict())
R["kmeans_sizes"] = {int(k): int(v) for k, v in sizes.items()}
R["kmeans_inertia"] = round(float(km.inertia_), 1)
cent = pd.DataFrame(km.cluster_centers_, columns=num_feat)
R["kmeans_centre_digital"] = [round(float(v), 2) for v in
                              cent["digital_share_pct"].tolist()]

# 5c. Stratified sampling demo (20%, stratified by category)
from sklearn.model_selection import StratifiedShuffleSplit

sss = StratifiedShuffleSplit(n_splits=1, test_size=0.20, random_state=SEED)
for _, s_idx in sss.split(df, df["category"]):
    sample = df.iloc[s_idx]
print(f"Stratified 20% sample: {len(sample)} rows; per-category counts:")
print(sample["category"].value_counts().sort_index().to_string())
R["strat_sample_n"] = int(len(sample))
R["strat_counts"] = {str(k): int(v) for k, v in
                     sample["category"].value_counts().sort_index().items()}

# 5d. Robust scaling vs Min-Max under outliers (raw, pre-winsorising scale)
raw_cases = raw["cases_registered"].dropna().values.reshape(-1, 1)
mm = MinMaxScaler().fit_transform(raw_cases).ravel()
rb = RobustScaler().fit_transform(raw_cases).ravel()
print(f"\nScaling comparison on cases_registered (raw, with outliers):")
print(f"  MinMax: min={mm.min():.3f} max={mm.max():.3f} IQR={np.percentile(mm,75)-np.percentile(mm,25):.3f}")
print(f"  Robust: min={rb.min():.2f} max={rb.max():.2f} IQR={np.percentile(rb,75)-np.percentile(rb,25):.2f}")
R["minmax"] = [round(float(mm.min()), 3), round(float(mm.max()), 3),
               round(float(np.percentile(mm, 75) - np.percentile(mm, 25)), 3)]
R["robust"] = [round(float(rb.min()), 2), round(float(rb.max()), 2),
               round(float(np.percentile(rb, 75) - np.percentile(rb, 25)), 2)]

# 5e. Supervised discretisation of charge-sheeting rate (shallow tree)
from sklearn.tree import DecisionTreeRegressor, export_text

tree = DecisionTreeRegressor(max_depth=2, random_state=SEED)
tree.fit(df[["digital_share_pct", "cases_registered"]],
         df["charge_sheeting_rate"])
print("\nSupervised discretisation (depth-2 tree on charge_sheeting_rate):")
print(export_text(tree, feature_names=["digital_share_pct", "cases_registered"]))
thr = sorted(set(tree.tree_.threshold[tree.tree_.threshold > -2]))
R["tree_thresholds"] = [round(float(t), 2) for t in thr]
R["tree_text"] = export_text(
    tree, feature_names=["digital_share_pct", "cases_registered"])

# ----------------------------------------------------------------------
# 6. OLAP CUBE (state x year x category)
# ----------------------------------------------------------------------
cube = df.groupby(["state", "year", "category"])["cases_registered"].sum()
print("\n--- OLAP ---")
rollup = df.groupby(["state", "year"])["cases_registered"].sum()
print("Roll-up (state x year totals), head:")
print(rollup.head(6).to_string())
drill = df[(df["state"] == "Uttar Pradesh") & (df["year"] == 2023)] \
    .groupby("category")["cases_registered"].sum().sort_values(ascending=False)
print("\nDrill-down (Uttar Pradesh, 2023, by category):")
print(drill.to_string())
slice_delhi = df[df["state"] == "Delhi"].groupby("year")["cases_registered"].sum()
print("\nSlice (Delhi, all years):")
print(slice_delhi.to_string())
dice = df[(df["category"] == "Cybercrime") & (df["year"] >= 2020)] \
    .groupby("year")["cases_registered"].sum()
print("\nDice (Cybercrime, 2020-2023):")
print(dice.to_string())
pivot = df.pivot_table(index="state", columns="year",
                       values="cases_registered", aggfunc="sum")
print("\nPivot (state x year, totals) - first 5 states:")
print(pivot.head(5).to_string())
R["olap"] = {
    "rollup_up_2023": int(rollup.loc[("Uttar Pradesh", 2023)]),
    "rollup_delhi_2014": int(rollup.loc[("Delhi", 2014)]),
    "drill_up_2023": {str(k): int(v) for k, v in drill.items()},
    "slice_delhi": {str(k): int(v) for k, v in slice_delhi.items()},
    "dice_cyber": {str(k): int(v) for k, v in dice.items()},
    "pivot_up": {str(k): int(v) for k, v in pivot.loc["Uttar Pradesh"].items()},
}
R["cyber_2014"] = int(df[(df["category"] == "Cybercrime") &
                         (df["year"] == 2014)]["cases_registered"].sum())
R["cyber_2023"] = int(df[(df["category"] == "Cybercrime") &
                         (df["year"] == 2023)]["cases_registered"].sum())
R["cyber_growth_x"] = round(R["cyber_2023"] / max(R["cyber_2014"], 1), 2)

# ----------------------------------------------------------------------
# 7. HYPOTHESIS TESTING - One-Way ANOVA
#    H0: mean digital_share_pct is equal across modus_operandi groups.
# ----------------------------------------------------------------------
groups = [g["digital_share_pct"].values for _, g in
          df.groupby("modus_operandi")]
f_stat, p_anova = st.f_oneway(*groups)
print(f"\nOne-Way ANOVA (digital_share_pct by modus_operandi): "
      f"F = {f_stat:.2f}, p = {p_anova:.3e}")
R["anova_f"] = round(float(f_stat), 2)
R["anova_p"] = float(p_anova)
means_mo = df.groupby("modus_operandi")["digital_share_pct"].mean().round(1)
print("Group means (digital_share_pct):")
print(means_mo.to_string())
R["means_mo"] = {str(k): round(float(v), 1) for k, v in means_mo.items()}

# yearly digital-share trend + cybercrime trend (for the report)
yr = df.groupby("year").agg(total_cases=("cases_registered", "sum"),
                            digital=("digital_share_pct", "mean"),
                            cyber=("cases_registered",
                                   lambda s: s[df.loc[s.index, "category"]
                                               == "Cybercrime"].sum()))
yr = yr.reset_index()
R["yearly"] = [{"year": int(r.year), "total": int(r.total_cases),
                "digital": round(float(r.digital), 1),
                "cyber": int(r.cyber)} for r in yr.itertuples()]
R["digital_2014"] = round(float(yr.loc[yr["year"] == 2014, "digital"].iloc[0]), 1)
R["digital_2023"] = round(float(yr.loc[yr["year"] == 2023, "digital"].iloc[0]), 1)
state_tot = df.groupby("state")["cases_registered"].sum().sort_values(ascending=False)
R["state_totals"] = {str(k): int(v) for k, v in state_tot.items()}
cat_tot = df.groupby("category")["cases_registered"].sum().sort_values(ascending=False)
R["cat_totals"] = {str(k): int(v) for k, v in cat_tot.items()}
mo_tot = df.groupby("modus_operandi")["cases_registered"].sum().sort_values(ascending=False)
R["mo_totals"] = {str(k): int(v) for k, v in mo_tot.items()}
R["digital_overall_mean"] = round(float(df["digital_share_pct"].mean()), 1)
R["digital_overall_median"] = round(float(df["digital_share_pct"].median()), 1)

with open(os.path.join(BASE, "results.json"), "w") as f:
    json.dump(R, f, indent=2)
print("\nresults.json written.")

# ----------------------------------------------------------------------
# 8. VISUALISATION (grayscale / B&W-print-friendly: hatching + markers,
#    no colour dependence)
# ----------------------------------------------------------------------
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10,
    "axes.edgecolor": "black", "axes.linewidth": 0.8,
    "axes.grid": True, "grid.color": "#BBBBBB", "grid.linewidth": 0.5,
    "figure.dpi": 200, "savefig.dpi": 200,
})
GRAY = ["#000000", "#4D4D4D", "#808080", "#B2B2B2", "#D9D9D9"]
HATCH = ["", "///", "\\\\\\", "...", "xxx"]
MARK = ["o", "s", "^", "D", "v"]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name), dpi=200)
    plt.close(fig)
    print(f"  figure: {name}")


# F1 - histogram of cases_registered (log scale)
fig, ax = plt.subplots(figsize=(7.2, 4.2))
ax.hist(df["cases_registered"], bins=30, color="#808080", edgecolor="black",
        linewidth=0.6)
ax.set_xlabel("Cases registered (per state-year-category)")
ax.set_ylabel("Frequency")
ax.set_title("Fig 1. Distribution of cases registered (right-skewed)")
save(fig, "fig1_hist_cases.png")

# F2 - ECDF of digital_share_pct
fig, ax = plt.subplots(figsize=(7.2, 4.2))
xs = np.sort(df["digital_share_pct"].values)
ys = np.arange(1, len(xs) + 1) / len(xs)
ax.plot(xs, ys, color="black", linewidth=1.4)
ax.fill_between(xs, ys, step="pre", color="#D9D9D9")
ax.set_xlabel("Digital share of cases (%)")
ax.set_ylabel("Cumulative proportion")
ax.set_title("Fig 2. ECDF of digital share (median "
             f"{R['digital_overall_median']:.1f}%)")
save(fig, "fig2_ecdf_digital.png")

# F3 - box + violin of digital share by modus operandi
# (short labels: full names would collide in the narrow panels;
#  Digital = Digital/Online, Soc. eng. = Social engineering,
#  Impers. = Impersonation; all ink black for B&W printing)
SHORT = {"Digital/Online": "Digital", "Social engineering": "Soc. eng.",
         "Impersonation": "Impers.", "Organised": "Organised",
         "Physical": "Physical"}
fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.2))
order = df.groupby("modus_operandi")["digital_share_pct"].median() \
          .sort_values(ascending=False).index.tolist()
data = [df.loc[df["modus_operandi"] == m, "digital_share_pct"].values
        for m in order]
labels = [SHORT[m] for m in order]
bp = axes[0].boxplot(data, labels=labels, patch_artist=True,
                     medianprops=dict(color="black", linewidth=1.4),
                     whiskerprops=dict(color="black"),
                     capprops=dict(color="black"),
                     flierprops=dict(marker="o", markerfacecolor="white",
                                     markeredgecolor="black", markersize=4))
for patch in bp["boxes"]:
    patch.set_facecolor("#D9D9D9")
    patch.set_edgecolor("black")
axes[0].set_ylabel("Digital share (%)")
axes[0].set_title("(a) Box plot")
vp = axes[1].violinplot(data, showmeans=True)
for body in vp["bodies"]:
    body.set_facecolor("#B2B2B2")
    body.set_edgecolor("black")
for part in ("cmeans", "cmins", "cmaxes", "cbars"):
    if part in vp:
        vp[part].set_color("black")
axes[1].set_xticks(range(1, len(order) + 1))
axes[1].set_xticklabels(labels)
axes[1].set_title("(b) Violin plot")
fig.suptitle("Fig 3. Digital share by modus operandi")
save(fig, "fig3_box_violin_modus.png")

# F4 - correlation heatmap (grayscale)
fig, ax = plt.subplots(figsize=(7.6, 6.0))
im = ax.imshow(corr.values, cmap="gray_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(num_feat)))
ax.set_yticks(range(len(num_feat)))
ax.set_xticklabels(num_feat, rotation=45, ha="right", fontsize=8)
ax.set_yticklabels(num_feat, fontsize=8)
for i in range(len(num_feat)):
    for j in range(len(num_feat)):
        ax.text(j, i, f"{corr.values[i, j]:.2f}", ha="center", va="center",
                fontsize=7, color="white" if abs(corr.values[i, j]) > 0.55
                else "black")
ax.set_title("Fig 4. Pearson correlation matrix (numeric features)")
fig.colorbar(im, ax=ax, shrink=0.8)
save(fig, "fig4_corr_heatmap.png")

# F5 - trends: digital share + cybercrime cases, 2014-2023
fig, axes = plt.subplots(1, 2, figsize=(8.6, 4.2))
axes[0].plot(yr["year"], yr["digital"], marker="o", color="black",
             linewidth=1.6, label="Mean digital share")
axes[0].set_xlabel("Year")
axes[0].set_ylabel("Digital share (%)")
axes[0].set_title("(a) Digital share rises steadily")
for x_, y_ in zip(yr["year"], yr["digital"]):
    axes[0].annotate(f"{y_:.0f}", (x_, y_), textcoords="offset points",
                     xytext=(0, 6), ha="center", fontsize=7)
axes[1].plot(yr["year"], yr["cyber"], marker="s", color="black",
             linewidth=1.6, label="Cybercrime cases")
axes[1].set_xlabel("Year")
axes[1].set_ylabel("Cybercrime cases")
axes[1].set_title("(b) Cybercrime cases grow fastest")
axes[1].yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v/1000:.0f}k"))
save(fig, "fig5_trends.png")

# F6 - total cases by state (hatched bars)
fig, ax = plt.subplots(figsize=(8.2, 4.6))
stt = state_tot.sort_values()
bars = ax.barh(stt.index, stt.values, color="#B2B2B2", edgecolor="black",
               linewidth=0.7, hatch="///")
ax.set_xlabel("Total cases registered, 2014-2023")
ax.set_title("Fig 6. Total cases by state (10 years, all categories)")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v/1e6:.1f}M"))
save(fig, "fig6_state_totals.png")

# F7 - category totals
fig, ax = plt.subplots(figsize=(7.6, 4.4))
ctt = cat_tot.sort_values()
ax.barh(ctt.index, ctt.values, color="#808080", edgecolor="black",
        linewidth=0.7, hatch="\\\\\\")
ax.set_xlabel("Total cases registered, 2014-2023")
ax.set_title("Fig 7. Total cases by crime category")
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v/1e6:.1f}M"))
save(fig, "fig7_category_totals.png")

# ----------------------------------------------------------------------
# 9. EXECUTIVE DASHBOARD (6 panels, Tufte-style, grayscale)
# ----------------------------------------------------------------------
fig, axes = plt.subplots(2, 3, figsize=(11.7, 8.3))
fig.suptitle("Executive Dashboard - Crime Modus Operandi Trends, India "
             "(Synthetic data, NCRB format, 2014-2023)", fontsize=11,
             fontweight="bold")
# (a) digital share trend
axes[0, 0].plot(yr["year"], yr["digital"], marker="o", color="black", lw=1.6)
axes[0, 0].set_title("(a) Mean digital share (%)")
axes[0, 0].set_xlabel("Year")
# (b) cybercrime cases
axes[0, 1].bar(yr["year"], yr["cyber"], color="#B2B2B2", edgecolor="black",
               hatch="///")
axes[0, 1].set_title("(b) Cybercrime cases / year")
axes[0, 1].set_xlabel("Year")
axes[0, 1].yaxis.set_major_formatter(FuncFormatter(lambda v, p: f"{v/1000:.0f}k"))
# (c) category share pie -> bar (Tufte: bars, not pie)
share = (cat_tot / cat_tot.sum() * 100).sort_values()
axes[0, 2].barh(share.index, share.values, color="#808080",
                edgecolor="black", hatch="\\\\\\")
axes[0, 2].set_title("(c) Share of total cases (%)")
# (d) PCA scree
axes[1, 0].bar(range(1, 6), evr[:5] * 100, color="#D9D9D9",
               edgecolor="black")
axes[1, 0].plot(range(1, 6), np.cumsum(evr[:5]) * 100, marker="D",
                color="black", lw=1.4)
axes[1, 0].set_title("(d) PCA scree (%, cumulative line)")
axes[1, 0].set_xlabel("Principal component")
# (e) k-means cluster sizes
axes[1, 1].bar([f"C{k}" for k in sizes.index], sizes.values,
               color="#B2B2B2", edgecolor="black", hatch="...")
axes[1, 1].set_title("(e) k-Means clusters (k=4)")
axes[1, 1].set_ylabel("State-year-category rows")
# (f) charge-sheeting rate distribution
axes[1, 2].hist(df["charge_sheeting_rate"], bins=20, color="#808080",
                edgecolor="black", linewidth=0.6)
axes[1, 2].axvline(df["charge_sheeting_rate"].mean(), color="black",
                   linestyle="--", lw=1.2)
axes[1, 2].set_title("(f) Charge-sheeting rate (mean "
                     f"{df['charge_sheeting_rate'].mean():.2f})")
axes[1, 2].set_xlabel("Rate")
for ax in axes.ravel():
    ax.tick_params(labelsize=8)
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(os.path.join(BASE, "dashboard.png"), dpi=200)
plt.close(fig)
print("  figure: dashboard.png")

print("\nDONE - all figures written.")
