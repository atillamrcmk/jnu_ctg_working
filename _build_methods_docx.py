import copy
import glob
import json
import re
from pathlib import Path

import docx
import latex2mathml.converter as l2m
import numpy as np
import pandas as pd
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree

HERE = Path(__file__).parent
RUN = HERE / "JNU_CTG_Tez" / "runs" / "full_7b2fd30341"
FIG = RUN / "figures" / "methods"
CACHE = HERE / "JNU_CTG_Tez" / "cache"
DATA = Path(r"C:\Users\ATILLAMERCIMEK\Downloads\JNU-CTG\JNU-CTG")
TEMPLATE = [p for p in glob.glob(r"C:\Users\ATILLAMERCIMEK\Downloads\*.docx") if "ablon" in p][0]
OUT = HERE / "Yontem_Bolumu_JNU_CTG.docx"
XSLT = etree.XSLT(etree.parse(r"C:\Program Files\Microsoft Office\root\Office16\MML2OMML.XSL"))

# ------------------------------------------------------------------ facts from the run
P = json.load(open(RUN / "protocol.json", encoding="utf-8"))["protocol"]
ENV = json.load(open(RUN / "environment.json", encoding="utf-8"))
MAN = json.load(open(RUN / "manifest.json", encoding="utf-8"))
AUD = json.load(open(RUN / "tables" / "audit.json", encoding="utf-8"))
FLOW = pd.read_csv(RUN / "tables" / "cohort_flow.csv")
FOLDS = pd.read_csv(RUN / "tables" / "fold_summary.csv")
SEL = pd.read_csv(RUN / "tables" / "selected_hyperparameters.csv")
RMAP = pd.read_csv(RUN / "record_patient_fold_map.csv", dtype={"record_id": str})
TF = [json.load(open(p)) for p in sorted((RUN / "transforms").glob("fold*_inner0.json"))]
WB = [json.load(open(p, encoding="utf-8"))["arm_params"] for p in sorted((RUN / "final").glob("fold*/cnn/wbce/done.json"))]
THR_RULES = {json.load(open(p, encoding="utf-8"))["threshold_rule"].split(" ")[0] for p in (RUN / "final").glob("fold*/*/*/done.json")}
N_TRAIN_RUNS = len(list(RUN.glob("**/done_train.json")))
TOTAL_H = sum(json.load(open(p, encoding="utf-8"))["total_sec"] for p in RUN.glob("**/done_train.json")) / 3600
EVENTS = [json.loads(l) for l in open(RUN / "experiment_log.jsonl", encoding="utf-8")]
N_FAILED_TRIALS = sum(e["kind"] == "optuna_trial_failed" for e in EVENTS)
assert THR_RULES == {"max_F1_iç_doğrulama"}, THR_RULES

fin = FLOW.iloc[-1]
N_REC, N_PT, N_POSPT, N_POSREC = int(fin.kayit), int(fin.hasta), int(fin.pozitif_hasta), int(fin.pozitif_kayit)
fmt = lambda v: f"{int(v):,}"


# ------------------------------------------------------------------ descriptive table (patient level)
def descriptives():
    meta = pd.read_csv(DATA / "metadata.csv", encoding="utf-8-sig", low_memory=False, dtype={"record_id": str})
    meta = meta[meta.record_id.isin(set(RMAP.record_id))].copy()
    raw = np.load(CACHE / "raw_7200.npy", mmap_mode="r")
    ids = json.load(open(CACHE / "raw_7200_ids.json", encoding="utf-8")); pos = {r: i for i, r in enumerate(ids)}
    rows = np.array([pos[r] for r in meta.record_id])
    fmiss = np.empty(len(rows)); uzero = np.empty(len(rows))
    for s in range(0, len(rows), 2048):
        blk = np.asarray(raw[np.sort(rows[s:s + 2048])])
        order = np.argsort(np.argsort(rows[s:s + 2048]))
        fmiss[s:s + 2048] = (blk[:, 0] == 0).mean(1)[order]; uzero[s:s + 2048] = (blk[:, 1] == 0).mean(1)[order]
    meta["fhr_missing_pct"] = 100 * fmiss; meta["uc_zero_pct"] = 100 * uzero
    for c in ["maternal_age", "gravidity", "parity", "bmi"]:
        meta[c] = pd.to_numeric(meta[c], errors="coerce")
    meta["n_rec"] = meta.groupby("patient_id").record_id.transform("size")
    first = meta.sort_values("record_id").groupby("patient_id").head(1)

    def mi(s, d=1):
        s = s.dropna(); q1, q2, q3 = np.percentile(s, [25, 50, 75])
        return f"{q2:.{d}f} [{q1:.{d}f}–{q3:.{d}f}]"

    out = []
    groups = [("All", first, meta), ("Asphyxia", first[first.neonatal_asphyxia == 1], meta[meta.neonatal_asphyxia == 1]),
              ("No asphyxia", first[first.neonatal_asphyxia == 0], meta[meta.neonatal_asphyxia == 0])]
    spec = [
        ("Patients, n", lambda f, m: fmt(len(f))),
        ("Recordings, n", lambda f, m: fmt(len(m))),
        ("Recordings per patient", lambda f, m: mi(f.n_rec, 0)),
        ("Maternal age, years", lambda f, m: mi(f.maternal_age, 0)),
        ("Gravidity", lambda f, m: mi(f.gravidity, 0)),
        ("Parity", lambda f, m: mi(f.parity, 0)),
        ("BMI, kg/m²", lambda f, m: mi(f.bmi, 1)),
        ("BMI missing, % of patients", lambda f, m: f"{100 * f.bmi.isna().mean():.1f}"),
        ("FHR samples missing, % per recording", lambda f, m: mi(m.fhr_missing_pct, 1)),
        ("UC samples equal to 0, % per recording", lambda f, m: mi(m.uc_zero_pct, 1)),
    ]
    for name, fn in spec:
        out.append([name] + [fn(f, m) for _, f, m in groups])
    return pd.DataFrame(out, columns=["Characteristic"] + [g[0] for g in groups])


DESC = descriptives()

# ------------------------------------------------------------------ document helpers
doc = docx.Document(TEMPLATE)
body = doc.element.body
for el in list(body):
    if el.tag != qn("w:sectPr"):
        body.remove(el)
sec = doc.sections[0]
TEXT_W = sec.page_width - sec.left_margin - sec.right_margin

normal = doc.styles["Normal"]
normal.font.size = Pt(11)
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.line_spacing = 1.15

EQ_N = [0]
TOKEN = re.compile(r"(\*\*.+?\*\*|\*.+?\*|\[\[.+?\]\]|\$.+?\$|`.+?`)")


def omml(latex, display=False):
    m = l2m.convert(latex, display="block" if display else "inline")
    return copy.deepcopy(XSLT(etree.fromstring(m)).getroot())


def add_runs(p, text, size=None):
    for tok in TOKEN.split(text):
        if not tok:
            continue
        if tok.startswith("**"):
            r = p.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("[["):
            r = p.add_run("[" + tok[2:-2] + "]"); r.bold = True
            r.font.highlight_color = WD_COLOR_INDEX.YELLOW
        elif tok.startswith("$"):
            p._p.append(omml(tok[1:-1])); continue
        elif tok.startswith("`"):
            r = p.add_run(tok[1:-1]); r.font.name = "Consolas"
        elif tok.startswith("*"):
            r = p.add_run(tok[1:-1]); r.italic = True
        else:
            r = p.add_run(tok)
        if size:
            r.font.size = size
    return p


def para(text, align=WD_ALIGN_PARAGRAPH.JUSTIFY, style="Normal"):
    p = doc.add_paragraph(style=style); p.alignment = align
    return add_runs(p, text)


def h2(t): doc.add_paragraph(t, style="Heading 2")
def h3(t): doc.add_paragraph(t, style="Heading 3")


def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Paragraph"); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.9); p.paragraph_format.first_line_indent = Cm(-0.45)
        p.paragraph_format.space_after = Pt(3)
        add_runs(p, "•  " + it)


def equation(latex, label=True):
    EQ_N[0] += 1
    t = doc.add_table(rows=1, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    w1, w2 = int(TEXT_W * 0.9), int(TEXT_W * 0.1)
    for cell, w in zip(t.rows[0].cells, (w1, w2)):
        cell.width = w
    p = t.rows[0].cells[0].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p._p.append(omml(latex, display=True))
    q = t.rows[0].cells[1].paragraphs[0]; q.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    q.add_run(f"({EQ_N[0]})")
    for c in t.rows[0].cells:
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    return EQ_N[0]


def caption(text, before=False):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(4 if before else 2); p.paragraph_format.space_after = Pt(10 if not before else 3)
    p.paragraph_format.keep_with_next = before
    m = re.match(r"^((?:Fig|Table)\.? \d+\.)(.*)$", text, flags=re.S)
    label, rest = m.group(1), m.group(2)
    r = p.add_run(label); r.bold = True; r.font.size = Pt(9.5)
    add_runs(p, rest, size=Pt(9.5))
    return p


def figure(path, cap, width_frac=1.0, width=None):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(path), width=width or int(TEXT_W * width_frac))
    caption(cap)


def landscape_figure(path, cap):
    pw, ph = sec.page_width, sec.page_height
    s1 = doc.add_section(WD_SECTION.NEW_PAGE); s1.orientation = WD_ORIENT.LANDSCAPE
    s1.page_width, s1.page_height = ph, pw
    figure(path, cap, width=ph - s1.left_margin - s1.right_margin)
    s2 = doc.add_section(WD_SECTION.NEW_PAGE); s2.orientation = WD_ORIENT.PORTRAIT
    s2.page_width, s2.page_height = pw, ph


def set_cell_border(cell, **kw):
    tcPr = cell._tc.get_or_add_tcPr()
    b = tcPr.find(qn("w:tcBorders"))
    if b is None:
        b = OxmlElement("w:tcBorders"); tcPr.append(b)
    for edge, val in kw.items():
        e = OxmlElement(f"w:{edge}")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(val)); e.set(qn("w:color"), "000000")
        b.append(e)


def table(df, cap, col_w=None, fs=8.5, notes=None):
    caption(cap, before=True)
    t = doc.add_table(rows=len(df) + 1, cols=len(df.columns)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.autofit = False
    tblPr = t._tbl.tblPr; lay = OxmlElement("w:tblLayout"); lay.set(qn("w:type"), "fixed"); tblPr.append(lay)
    ws = col_w or [1.0] * len(df.columns)
    ws = [int(TEXT_W * w / sum(ws)) for w in ws]
    for j, c in enumerate(df.columns):
        cell = t.rows[0].cells[j]; cell.width = ws[j]
        p = cell.paragraphs[0]; r = p.add_run(str(c)); r.bold = True; r.font.size = Pt(fs)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
        set_cell_border(cell, top=12, bottom=6)
    for i, row in enumerate(df.itertuples(index=False), start=1):
        for j, v in enumerate(row):
            cell = t.rows[i].cells[j]; cell.width = ws[j]
            p = cell.paragraphs[0]; p.paragraph_format.space_after = Pt(0)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            add_runs(p, "" if pd.isna(v) else str(v), size=Pt(fs))
            if i == len(df):
                set_cell_border(cell, bottom=12)
    for i, row in enumerate(t.rows):
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1); p.paragraph_format.space_before = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.keep_with_next = i < len(t.rows) - 1
    if notes:
        p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(10)
        add_runs(p, notes, size=Pt(8.5))
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(4)


# ------------------------------------------------------------------ numbers used in the text
tr = FOLDS[FOLDS.role == "inner_train"]; va = FOLDS[FOLDS.role == "inner_val"]; te = FOLDS[FOLDS.role == "test"]
rng = lambda s, f=fmt: f(s.min()) if s.min() == s.max() else f"{f(s.min())}–{f(s.max())}"
fhr_mu = [t["fhr_mu"] for t in TF]; fhr_sd = [t["fhr_sd"] for t in TF]
uc_mu = [t["uc_mu"] for t in TF]; uc_sd = [t["uc_sd"] for t in TF]
lo = np.array([t["clin_clip_lo"] for t in TF]); hi = np.array([t["clin_clip_hi"] for t in TF])
pw = [w["pos_weight"] for w in WB]
miss_target_pts = int(FLOW.iloc[1].hasta - FLOW.iloc[2].hasta)
miss_target_rec = int(FLOW.iloc[1].kayit - FLOW.iloc[2].kayit)
no_fhr_rec = int(FLOW.iloc[2].kayit - FLOW.iloc[3].kayit)
CREV = pd.read_csv(RUN / "tables" / "clinical_review.csv").set_index("değişken")
bmi_miss_rec = int(CREV.loc["bmi", "eksik_kayit"])
assert all(CREV.loc[c, "eksik_%"] < 0.1 for c in ["maternal_age", "gravidity", "parity"])
multi_rec_pct = 100 * (RMAP.groupby("patient_id").size() > 1).mean()
r1 = lambda a: f"{min(a):.1f}" if f"{min(a):.1f}" == f"{max(a):.1f}" else f"{min(a):.1f}–{max(a):.1f}"

# ================================================================== 3. Materials and Methods
h2("3. Materials and Methods")
para("This was a retrospective modelling study on a public dataset. We trained five deep learning architectures to predict "
     "neonatal asphyxia from a single 30-minute antepartum cardiotocography (CTG) recording and, within each architecture, "
     "compared three class-imbalance strategies—weighted binary cross-entropy (WBCE), focal loss and patient-balanced "
     "sampling—with standard binary cross-entropy (BCE). Models were developed and evaluated with patient-level, stratified "
     "five-fold cross-validation; within every fold, preprocessing statistics, hyperparameters, early stopping and the decision "
     "threshold were derived only from the training patients of that fold, and the held-out fold was used once for testing. "
     "The complete protocol (all settings in Tables 4–7) was fixed in code before training started. Fig. 1 summarises the workflow.")
landscape_figure(FIG / "fig1_workflow.png",
       "Fig. 1. Study workflow. Data flow from left to right. Steps inside the dashed frame were repeated independently for each "
       "of the five outer folds using only that fold's development patients; the outer test fold (red) was accessed only after the "
       "model, preprocessing statistics and threshold had been frozen. Out-of-fold predictions of all folds were then pooled so that "
       "each patient was evaluated exactly once. BCE, binary cross-entropy; AP, average precision; TPE, tree-structured Parzen estimator.")

# ------------------------------------------------------------------ 3.1
h3("3.1 Dataset")
para("We used the JNU-CTG dataset, version 1.0.0, released by the First Affiliated Hospital of Jinan University, Guangzhou, "
     "China, under the Creative Commons Attribution 4.0 (CC BY 4.0) licence [[DOI / access URL to be completed: the README of the "
     "release contains a placeholder; an earlier protocol listed 10.5281/zenodo.21800730]]. The dataset contains 20,769 CTG "
     "recordings from 12,606 pregnancies (one anonymised `patient_id` per pregnancy), acquired during routine antepartum "
     "monitoring, typically 1–2 weeks before delivery, with commercial fetal monitors (LM-F0, LM-F1B, LM-F3, LM-F5). Fetal heart "
     "rate (FHR) was recorded with external Doppler ultrasound and uterine contractions (UC) with external tocodynamometry. Each "
     "recording is a continuous 30-minute segment sampled at 4 Hz (7,200 samples per channel; FHR in beats per minute, UC in "
     "arbitrary units), provided as one CSV file per recording (`waveforms/csv_raw_7200/`), with missing or invalid samples "
     "encoded as 0. Clinical and outcome variables are provided in `metadata.csv` (one row per recording). The data collection "
     "period is not reported in the dataset documentation.")
para("The outcome was the binary variable `neonatal_asphyxia`, used exactly as provided. According to the data descriptor, "
     "neonatal asphyxia was diagnosed after birth following the Chinese Medical Association Perinatal Medicine Branch guidelines: "
     "a 1- or 5-minute Apgar score ≤ 7 accompanied by clinical signs of respiratory depression or the need for positive-pressure "
     "ventilation. Because every input was recorded before delivery and the outcome was determined after birth, no model input "
     "could contain information about the outcome. The unit of analysis was the patient (pregnancy); a patient could have several "
     "recordings, all of which carry the same outcome label.")
para(f"Recordings were included if their waveform file could be read and contained the header `FHR,UC`, exactly 7,200 rows and "
     f"only finite values. Recordings were excluded if (i) the outcome label was missing ({miss_target_rec} recordings, "
     f"{miss_target_pts} patients) or (ii) the FHR channel contained no valid sample ({no_fhr_rec} recordings). The final cohort "
     f"comprised {fmt(N_REC)} recordings from {fmt(N_PT)} patients, of whom {N_POSPT} ({100 * N_POSPT / N_PT:.2f}%) had neonatal "
     f"asphyxia ({N_POSREC} positive recordings). Table 1 shows the number of recordings and patients after each step and "
     "Table 2 the patient characteristics by outcome.")
para("Before modelling, we verified that record identifiers were unique, that every metadata row matched exactly one waveform "
     "file, and that no patient had conflicting outcome labels across recordings (all three held). The dataset README states that "
     "waveform file names begin with the `patient_id`; this was not the case in the release used (0% agreement). Patients were "
     "therefore identified exclusively by the `patient_id` column of `metadata.csv`, and we confirmed that each file-name prefix "
     "belonged to a single patient, so that grouping by patient could not be broken by the file naming.")
para("The data descriptor reports approval by the Institutional Review Board of the First Affiliated Hospital of Jinan University "
     "(approval no. JNUKY-2022-018) with a waiver of informed consent owing to the retrospective use of fully de-identified records. "
     "This secondary analysis used only the public, de-identified release [[confirm whether your institution requires an exemption "
     "statement]].")
flow_tab = pd.DataFrame({
    "Step": ["1. All rows in metadata.csv", "2. Matched to a readable waveform file",
             "3. Outcome label available", "4. FHR channel not entirely missing (final cohort)"],
    "Recordings": [fmt(v) for v in FLOW.kayit], "Patients": [fmt(v) for v in FLOW.hasta],
    "Positive recordings": [fmt(v) for v in FLOW.pozitif_kayit], "Positive patients": [fmt(v) for v in FLOW.pozitif_hasta]})
table(flow_tab, "Table 1. Cohort selection. Counts remaining after each inclusion or exclusion step.", col_w=[3.2, 1, 1, 1.1, 1.1])
table(DESC, "Table 2. Characteristics of the final cohort by outcome.", col_w=[2.6, 1.4, 1.4, 1.4],
      notes="Values are median [interquartile range] unless stated otherwise. Clinical variables are taken from each patient's first "
            "recording; signal-quality variables are computed over all recordings. BMI contained implausible entries "
            "(maximum > 1,000 kg/m²), which is why medians are reported. Gestational age is not shown as a predictor because it is "
            "recorded at delivery (Section 3.2).")

# ------------------------------------------------------------------ 3.2
h3("3.2 Data Preprocessing")
para("Preprocessing was applied in the order below. Steps 1–3 act on each recording on its own and use no information from other "
     "recordings or from the outcome; steps 4–5 estimate statistics and were therefore fitted separately in every outer fold on the "
     "inner-training recordings only (Section 3.3), then applied unchanged to the inner-validation and outer-test recordings. "
     "Fig. 2 illustrates steps 1–3 on one recording.")
bullets([
    f"**Step 1 – Missing FHR samples.** FHR values equal to 0 bpm are physiologically impossible and were treated as missing. A binary "
    f"mask $m_t$ (1 = missing) was stored before any imputation. Recordings with no valid FHR sample were excluded "
    f"({no_fhr_rec} recordings; Table 1). No minimum signal-quality threshold was applied to the remaining recordings, so that "
    f"the cohort was not altered by an unvalidated quality rule; instead, the missingness information was given to the models (step 3).",
    "**Step 2 – Interpolation.** Missing FHR samples were filled by linear interpolation between the nearest observed samples on "
    "the sample index; missing samples at the beginning or end of a recording took the value of the nearest observed sample. No "
    "maximum gap length was imposed. Interpolation keeps the fixed length of 7,200 samples required by the networks without "
    "discarding recordings.",
    "**Step 3 – Input tensor.** Each recording was represented as a 3 × 7,200 array: interpolated FHR, UC and the missingness mask. "
    "UC values of 0 were kept as values, because the data descriptor states that a UC of 0 may be a true zero-amplitude reading "
    "and no rule separates the two cases. No filtering, artefact removal, resampling or signal-level outlier removal was performed; "
    "temporal down-sampling occurred only inside the networks (Section 3.4).",
    f"**Step 4 – Signal scaling (fitted on inner-training recordings).** FHR was standardised as in Eq. (1) using the mean and "
    f"standard deviation of the *observed* (non-interpolated) FHR samples of the inner-training recordings; UC was standardised "
    f"with the mean and standard deviation of all UC samples of the same recordings; the mask was not scaled. Across the five "
    f"folds the fitted means (standard deviations) were {r1(fhr_mu)} ({r1(fhr_sd)}) bpm for FHR and {r1(uc_mu)} ({r1(uc_sd)}) a.u. for UC.",
])
equation(r"\tilde{x}_t=\frac{x_t-\mu_{\text{train}}}{\sigma_{\text{train}}}")
bullets([
    f"**Step 5 – Clinical variables (multimodal model only; fitted on inner-training recordings).** Four variables known at the "
    f"time of the antepartum recording were used: maternal age, gravidity, parity and body-mass index (BMI). Missing values were "
    f"rare except for BMI ({100 * bmi_miss_rec / N_REC:.1f}% of recordings; < 0.1% for the others). Each variable was (a) clipped "
    f"to its 0.5th and 99.5th inner-training percentiles to limit the influence of data-entry errors, (b) imputed with the "
    f"inner-training median, (c) accompanied by a binary missingness indicator and (d) standardised with the inner-training mean "
    f"and standard deviation, giving 8 clinical inputs. The fitted clipping bounds were maternal age {lo[:,0].min():.0f}–{hi[:,0].max():.0f} "
    f"years, gravidity {lo[:,1].min():.0f}–{hi[:,1].max():.0f}, parity {lo[:,2].min():.0f}–{hi[:,2].max():.0f} and BMI "
    f"{lo[:,3].min():.1f}–{lo[:,3].max():.1f} (lower) to {hi[:,3].min():.0f}–{hi[:,3].max():.0f} kg/m² (upper); implausible BMI "
    f"values below these upper bounds were therefore retained, and no manual correction was made.",
    "**Excluded variables.** Gestational age was not used because the data descriptor defines it as gestational age at delivery, "
    "which is unknown at the time of the recording. Apgar scores, FIGO classifications, birth weight, mode of delivery, labour, "
    "placental, perineal and neonatal variables, and the pre-computed feature sets of the release (`F_*`, `U_*`, `FU_*`, `NetFea_*`) "
    "were not used because they are measured at or after delivery or their derivation could not be verified.",
    "**Duplicates and encoding.** There were no duplicate record identifiers and no categorical inputs, so no encoding was required.",
    "**Class imbalance.** The dataset itself was not resampled, and no synthetic samples (e.g., SMOTE or ADASYN) were generated: with "
    f"only {N_POSPT} positive patients, synthetic CTG signals could be unrealistic and would complicate patient-level separation. "
    "Imbalance was handled only during training, on inner-training data (Section 3.4); validation and test sets always kept their "
    "natural prevalence.",
])
figure(FIG / "fig2_preprocessing.png",
       "Fig. 2. Signal preprocessing for one recording from the cohort (record 10003_1_210208000001, 22.7% FHR missing). (a) Raw FHR "
       "with missing samples stored as 0. (b) FHR after linear interpolation; shaded areas were interpolated. (c) Missingness mask "
       "supplied as a separate input channel. (d) Raw UC. Channels (b) and (d) were z-scored with fold-specific inner-training "
       "statistics before entering the networks.")

# ------------------------------------------------------------------ 3.3
h3("3.3 Data Splitting and Validation")
para("We used nested, patient-grouped, stratified cross-validation (Fig. 3). Three properties of the data motivated this design. "
     f"First, {multi_rec_pct:.1f}% of patients had more than one recording; splitting by recording would place recordings of the same pregnancy in "
     f"both training and test sets. Second, with only {N_POSPT} positive patients, a single hold-out test set would contain about 18 "
     "positives and its estimate would depend strongly on which patients happened to fall into it; cross-validation instead tests "
     "every patient exactly once. Third, a separate inner validation set was needed for early stopping, hyperparameter search and "
     "threshold selection so that none of these choices could use the outer test patients.")
para("**Outer loop.** We built a patient table (one row per patient, label = the patient's outcome), sorted it by `patient_id` and "
     "assigned patients to five folds with scikit-learn `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`, stratified on "
     "the patient label. All recordings of a patient followed the patient. In outer iteration k, fold k was the test set and the "
     "other four folds formed the development set.")
para("**Inner split.** The development patients of iteration k were divided once into inner-training (80%) and inner-validation (20%) "
     "sets by taking the first split of `StratifiedKFold(n_splits=5, shuffle=True, random_state=42 + k)` on the same patient table, "
     "again stratified and at patient level. A single inner split (rather than repeated inner cross-validation) was used to keep the "
     "computational cost of 230 network trainings feasible.")
para("**Use of each partition.** Inner-training recordings were used to fit network weights, preprocessing statistics (Section 3.2) "
     "and the class weight of WBCE. Inner-validation patients were used for early stopping, as the Optuna objective and to choose the "
     "decision threshold. The outer test fold was used only once, after the model, preprocessing statistics and threshold were frozen; "
     "it was never used for model selection, early stopping, threshold selection or preprocessing.")
para("**Checks.** For every outer fold we verified programmatically that the three partitions were disjoint at patient level, that "
     "together they covered all patients, that each contained both classes, and that the five test folds partitioned the cohort "
     "exactly. The patient-to-partition assignment was saved to a file (SHA-1 prefix `" + MAN["split_hash"] + "`) and reused for "
     "every architecture and training arm, so all comparisons were made on identical patients. Table 3 gives the composition of "
     "each partition.")
ft = []
for k in range(5):
    row = [f"{k + 1}"]
    for role in ["inner_train", "inner_val", "test"]:
        r = FOLDS[(FOLDS.outer_fold == k) & (FOLDS.role == role)].iloc[0]
        row += [f"{fmt(r.hasta)} / {int(r.pozitif_hasta)}", fmt(r.kayit)]
    ft.append(row)
ft = pd.DataFrame(ft, columns=["Outer fold", "Inner-train patients / positives", "Inner-train recordings",
                               "Inner-val patients / positives", "Inner-val recordings",
                               "Test patients / positives", "Test recordings"])
table(ft, "Table 3. Composition of the partitions in each outer fold.", col_w=[0.8, 1.4, 1.1, 1.4, 1.1, 1.4, 1.1])
figure(FIG / "fig3_splitting.png",
       "Fig. 3. Patient-level nested cross-validation. Each row is one outer iteration: one fold (red) is the test set and the four "
       "remaining folds are split once into inner-training (green, 80%) and inner-validation (orange, 20%) patients. Numbers give "
       "patients / positive patients. The figure is schematic: patients were assigned to folds at random within outcome strata.")

# ------------------------------------------------------------------ 3.4
h3("3.4 Models and Baselines")
para("All networks were implemented in PyTorch, took the 3 × 7,200 input of Section 3.2, and produced one logit per recording; the "
     "predicted probability was $p=\\sigma(\\text{logit})$. The architectures (Fig. 4) were chosen to cover the main ways of modelling "
     "a long physiological time series:")
bullets([
    "**1D convolutional neural network (1D-CNN)** – captures local waveform patterns (e.g., accelerations, decelerations, "
    "short-term variability) independent of their position. Four blocks of Conv1d (kernel k, 'same' padding) → batch normalisation "
    "→ ReLU → max-pooling (factor 4) with F, F, 2F, 2F channels reduce 7,200 samples to 28 steps; global average and global max "
    "pooling are concatenated and passed through dropout and a linear layer.",
    "**Unidirectional LSTM** – models temporal dependencies by reading the recording in time order. The input is first "
    "average-pooled by a factor of 8 (0.5 Hz, 900 steps) to make recurrent training over 30 minutes tractable; the LSTM has H units "
    "and L layers (dropout between layers when L = 2). The final hidden state is concatenated with the mean of all hidden states and "
    "passed through dropout and a linear layer.",
    "**Bidirectional LSTM (BiLSTM)** – identical to the LSTM but reads the sequence in both directions, which is possible because the "
    "whole recording is available at prediction time; the final forward and backward states and the mean of all states are concatenated.",
    "**Transformer encoder** – models long-range dependencies with self-attention. A strided convolution (kernel = stride = 16 samples, "
    "i.e., 4 s) embeds the signal into 450 tokens of width d, sinusoidal positional encodings are added, and two pre-layer-normalised "
    "encoder layers (h heads, feed-forward width 2d, dropout) are followed by mean pooling, layer normalisation, dropout and a linear layer.",
    "**Multimodal CNN–LSTM–Transformer (proposed model)** – combines the three mechanisms and the clinical variables. Two convolutional "
    "blocks (F filters, kernel k, max-pooling 4) reduce the signal to 450 steps; a unidirectional LSTM (H units, L layers) models the "
    "sequence; a linear projection to width d with sinusoidal positional encoding feeds two Transformer encoder layers (h heads); mean "
    "pooling and layer normalisation give the signal embedding. The 8 clinical inputs pass through a multilayer perceptron "
    "(8 → 32 → 32, ReLU, dropout). Both embeddings are concatenated (late fusion) and passed through a head of 64 ReLU units, dropout "
    "and a linear output layer.",
])
para("Clinical variables were given only to the multimodal model; the other four architectures used the signals alone. Three "
     "reference models were defined: (i) a **prevalence baseline**, which assigns every test patient a constant score equal to the "
     "patient-level prevalence of the inner-training set and therefore represents a model without discrimination; (ii) for each "
     "architecture, its **own BCE model**, against which the imbalance strategies were compared; and (iii) a **clinical ablation**, "
     "the multimodal model trained with BCE in the same folds with the clinical branch removed, to isolate the contribution of the "
     "clinical inputs. [[Strongest published method: to be completed — name, reference and whether it was re-implemented on the same "
     "splits. No published CTG model was re-implemented in the present experiment.]]")
landscape_figure(FIG / "fig4_architectures.png",
       "Fig. 4. Network architectures. (a–d) Signal-only models; (e) proposed multimodal model with late fusion of the clinical "
       "branch. Tensor sizes are given as channels × time steps or tokens × width. Tuned quantities (F, k, H, L, d, h, dropout) are "
       "listed per fold in Table 6.")

para("**Class-imbalance strategies (training arms).** Each architecture was trained four times per outer fold, once per arm. The arms "
     "differed *only* in the loss function or the order in which training recordings were presented; the architecture, "
     "hyperparameters, data split, initial weights (same random seed), optimiser and early-stopping rule were identical. With "
     "$p_i$ the predicted probability and $y_i\\in\\{0,1\\}$ the label of recording i in a mini-batch of size B:")
bullets(["**BCE (reference)** – standard binary cross-entropy, Eq. (2)."])
equation(r"\mathcal{L}_{\text{BCE}}=-\frac{1}{B}\sum_{i=1}^{B}\left[y_i\log(p_i)+(1-y_i)\log(1-p_i)\right]")
bullets([f"**Weighted BCE (WBCE)** – positive recordings receive the weight $w_{{+}}=N_{{-}}/N_{{+}}$, the ratio of negative to "
         f"positive recordings in the inner-training set (Eq. 3); this ranged from {min(pw):.1f} to {max(pw):.1f} across folds."])
equation(r"\mathcal{L}_{\text{WBCE}}=-\frac{1}{B}\sum_{i=1}^{B}\left[w_{+}y_i\log(p_i)+(1-y_i)\log(1-p_i)\right]")
bullets(["**Focal loss** – down-weights easy, well-classified recordings so that training concentrates on hard ones (Eq. 4), with "
         "the focusing parameter $\\gamma=2$, the default recommended by Lin et al. (2017), where $p_{t,i}=y_i p_i+(1-y_i)(1-p_i)$ is the "
         "probability assigned to the true class. The class-balancing factor α was not used, "
         "so that the effect of focusing was not mixed with class weighting, which is tested separately by WBCE."])
equation(r"\mathcal{L}_{\text{FL}}=-\frac{1}{B}\sum_{i=1}^{B}\left(1-p_{t,i}\right)^{\gamma}\log(p_{t,i})")
bullets(["**Balanced sampling + BCE** – the loss is Eq. (2), but in each epoch the training recordings were drawn with replacement "
         "(as many draws as inner-training recordings) with probability given by Eq. (5), where $n_{j}$ is the number of recordings "
         "of patient j and $\\mathcal{C}(y_i)$ the set of training recordings of the same class. Each class therefore made up half of "
         "the draws in expectation, and within a class every patient had the same total probability regardless of how many "
         "recordings they had."])
equation(r"\pi_i=\frac{1}{2}\cdot\frac{1/n_{j(i)}}{\sum_{l\in\mathcal{C}(y_i)}1/n_{j(l)}}")
arms = pd.DataFrame([
    ["BCE", "–", "Eq. (2)", "–", "Reference"],
    ["Weighted BCE", "Loss", "Eq. (3)", f"w₊ = N₋/N₊ ({min(pw):.1f}–{max(pw):.1f})", "Inverse-frequency class weight"],
    ["Focal loss", "Loss", "Eq. (4)", "γ = 2, no α", "Emphasises hard examples"],
    ["Balanced sampling", "Sampling", "Eqs. (2), (5)", "50% per class; equal weight per patient", "Rebalances without changing the loss"],
], columns=["Arm", "What changes", "Definition", "Parameters", "Rationale"])
table(arms, "Table 4. Training arms compared within each architecture.", col_w=[1.2, 0.9, 1.0, 2.0, 2.0],
      notes="All arms share the hyperparameters selected with BCE (Section 3.5), the same data, the same initial weights and the same "
            "early-stopping rule. Validation and test data were never reweighted or resampled.")

# ------------------------------------------------------------------ 3.5
h3("3.5 Hyperparameter Optimization")
para(f"Hyperparameters were tuned separately for each outer fold and architecture with Optuna ({ENV['optuna']}) using the "
     f"tree-structured Parzen estimator (TPE) sampler. Every architecture received the same budget of {P['n_trials']} trials per fold "
     f"({P['n_trials'] * 25} trials in total); the first {P['tpe_startup']} trials of each study were sampled at random and the "
     f"remaining ones by TPE (sampler seed 42 + 100k + a, where a = 0–4 indexes the architecture). Each trial trained the network on the "
     f"inner-training recordings with BCE and was scored by the highest patient-level average precision (AP; Section 3.6) reached on "
     f"the inner-validation patients during training; Optuna maximised this score. The search used BCE only, so that it did not favour "
     f"any imbalance strategy; the best configuration of each fold and architecture was then frozen and reused for all four arms and "
     f"for the clinical ablation. Outer test data were never accessed during the search. Trials ending with a non-finite loss would "
     f"have been marked as failed and replaced; {N_FAILED_TRIALS} such trials occurred. Table 5 lists the search space and the fixed "
     f"training settings, and Table 6 the selected values.")
para(f"All trainings (search and final) used the same procedure. Parameters were optimised with AdamW (weight decay "
     f"{P['weight_decay']}) at the tuned learning rate and batch size, with gradient-norm clipping at {P['grad_clip']} and "
     f"automatic mixed precision (float16 with dynamic loss scaling). One epoch was one pass over a random permutation of the "
     f"inner-training recordings (or, for balanced sampling, over the sampled indices of Eq. 5); a final mini-batch with fewer than "
     f"two recordings was skipped. After each epoch, patient-level AP was computed on the inner-validation patients; training stopped "
     f"when it had not improved for {P['patience']} consecutive epochs (after at least {P['min_epochs']} epochs) or after "
     f"{P['max_epochs']} epochs, and the weights of the best epoch were restored.")
ss = pd.DataFrame([
    ["Learning rate", "1×10⁻⁴ – 3×10⁻³ (log-uniform)", "all"],
    ["Batch size", "{32, 64, 128}", "all"],
    ["Dropout", "0.1 – 0.5 (uniform)", "all"],
    ["Filters F", "{32, 64, 128}", "1D-CNN, multimodal"],
    ["Kernel size k", "{3, 5, 7}", "1D-CNN, multimodal"],
    ["LSTM hidden units H", "{32, 64, 128}", "LSTM, BiLSTM, multimodal"],
    ["LSTM layers L", "{1, 2}", "LSTM, BiLSTM, multimodal"],
    ["Model width d", "{64, 128}", "Transformer, multimodal"],
    ["Attention heads h", "{2, 4, 8}", "Transformer, multimodal"],
    ["*Fixed settings*", "", ""],
    ["Optimiser", f"AdamW, weight decay {P['weight_decay']}", "all"],
    ["Gradient clipping", f"max norm {P['grad_clip']}", "all"],
    ["Epochs / early stopping", f"max {P['max_epochs']}; patience {P['patience']} (min {P['min_epochs']} epochs) on inner-val patient AP", "all"],
    ["Precision", "mixed (float16 autocast + gradient scaling)", "all"],
    ["Convolutional blocks / pooling", f"{P['cnn_blocks']} blocks (CNN), {P['hybrid_cnn_blocks']} blocks (multimodal); max-pool {P['cnn_pool']}", "1D-CNN, multimodal"],
    ["Recurrent input pooling", f"average pool {P['rnn_pool']} (900 steps)", "LSTM, BiLSTM"],
    ["Transformer", f"{P['transformer_layers']} pre-LN layers, feed-forward {P['transformer_ff_mult']}d, patch {P['transformer_patch']} samples", "Transformer, multimodal"],
    ["Clinical MLP / fusion head", f"{P['hybrid_clin_hidden']} units / {P['fusion_hidden']} units", "multimodal"],
], columns=["Hyperparameter", "Search space or value", "Applies to"])
table(ss, "Table 5. Hyperparameter search space and fixed training settings.", col_w=[1.8, 3.0, 1.6],
      notes=f"d must be divisible by h; every combination in the search space satisfies this. "
            f"Search budget: {P['n_trials']} trials per fold and architecture, TPE with {P['tpe_startup']} random start-up trials.")
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci(v):
    m, e = f"{v:.2e}".split("e")
    return f"{float(m):.2f}×10{str(int(e)).translate(SUP)}"


arch_name = {"cnn": "1D-CNN", "lstm": "LSTM", "transformer": "Transformer", "bilstm": "BiLSTM", "hybrid": "Multimodal"}
sel = SEL.copy()
sel_tab = pd.DataFrame({
    "Fold": sel.kat + 1, "Architecture": sel.mimari.map(arch_name),
    "LR": sel.lr.map(sci), "Batch": sel.batch_size.astype(int), "Dropout": sel.dropout.map(lambda v: f"{v:.2f}"),
    "F": sel.filters.map(lambda v: "–" if pd.isna(v) else int(v)), "k": sel.kernel.map(lambda v: "–" if pd.isna(v) else int(v)),
    "H": sel.hidden.map(lambda v: "–" if pd.isna(v) else int(v)), "L": sel.layers.map(lambda v: "–" if pd.isna(v) else int(v)),
    "d": sel.d_model.map(lambda v: "–" if pd.isna(v) else int(v)), "h": sel.heads.map(lambda v: "–" if pd.isna(v) else int(v)),
})
table(sel_tab, "Table 6. Hyperparameters selected on the inner-validation set for each outer fold and architecture and used by all "
               "four training arms.", col_w=[0.6, 1.4, 1.1, 0.8, 0.9, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5], fs=8,
      notes="LR, learning rate; F, filters; k, kernel size; H, LSTM hidden units; L, LSTM layers; d, model width; h, attention heads; "
            "–, not applicable to the architecture.")

# ------------------------------------------------------------------ 3.6
h3("3.6 Evaluation Metrics")
para("Each network produced a probability for each recording. Because the outcome is defined per patient, recording probabilities "
     "were averaged to a patient-level score (Eq. 6), where $n_j$ is the number of recordings of patient j. All metrics were computed "
     "at patient level.")
equation(r"\hat{p}_j=\frac{1}{n_j}\sum_{r=1}^{n_j}p_{j,r}")
para("**Primary metric – average precision (AP).** AP summarises the precision–recall curve as the precision $P_k$ at each threshold "
     "weighted by the increase in recall $R_k$ (Eq. 7), computed with scikit-learn `average_precision_score` (step-wise sum, not "
     "trapezoidal interpolation). AP was chosen because it focuses on how well the rare positive patients are ranked above negatives "
     f"and its no-skill value equals the prevalence (about {100 * N_POSPT / N_PT:.2f}% here), so small gains are visible; ROC-AUC, in "
     "contrast, is dominated by the very large number of negatives and can look favourable even when few positives are found.")
equation(r"\text{AP}=\sum_{k}\left(R_k-R_{k-1}\right)P_k")
para("**Secondary metrics.** The area under the ROC curve (ROC-AUC, Eq. 8) was reported for comparability with the literature; it is "
     "the probability that a randomly chosen positive patient receives a higher score than a randomly chosen negative one (0.5 = no "
     "discrimination). The Brier score (Eq. 9) measures the overall accuracy of the predicted probabilities and thus reflects both "
     "discrimination and calibration.")
equation(r"\text{ROC-AUC}=\frac{1}{N_{+}N_{-}}\sum_{a\in\mathcal{P}}\sum_{b\in\mathcal{N}}\left[I\left(\hat{p}_a>\hat{p}_b\right)+\frac{1}{2}I\left(\hat{p}_a=\hat{p}_b\right)\right]")
equation(r"\text{BS}=\frac{1}{N}\sum_{j=1}^{N}\left(\hat{p}_j-y_j\right)^{2}")
para("**Threshold-dependent metrics.** A patient was classified as positive if $\\hat{p}_j\\ge\\tau$. For every fold, architecture and "
     "arm, the threshold τ was chosen on the inner-validation patients as the value that maximised F1 over all distinct score values "
     "(ties resolved by taking the highest threshold, i.e., the fewest alarms), and was then applied unchanged to the outer test "
     "fold. Precision, recall (sensitivity), F1 (Eq. 10) and the number of false alarms per 1,000 negative patients (Eq. 11) were "
     "computed from the resulting confusion matrix; the last expresses the alarm burden in clinically interpretable terms. "
     "Accuracy was not used because a model that predicts 'no asphyxia' for everyone would exceed 99% accuracy.")
equation(r"\text{Precision}=\frac{TP}{TP+FP},\text{      Recall}=\frac{TP}{TP+FN},\text{      }F_1=\frac{2TP}{2TP+FP+FN}")
equation(r"\text{FA}_{1000}=1000\cdot\frac{FP}{FP+TN}")
para("**Pooling.** The primary estimates were computed on the pooled out-of-fold predictions: each of the "
     f"{fmt(N_PT)} patients appeared exactly once, scored by the model (and threshold) of the fold in which the patient was a test "
     "patient. Per-fold values (mean ± standard deviation over the five folds) were also computed as a secondary summary. The "
     "prevalence baseline was evaluated in the same way.")
para("**Calibration.** No post-hoc calibration (e.g., Platt scaling or isotonic regression) was applied, for three reasons. (i) These "
     "methods are monotone and do not change the ranking of patients, so AP and ROC-AUC would be unaffected. (ii) Each "
     f"inner-validation set contained only {rng(va.pozitif_hasta)} positive patients, too few to estimate a stable calibration mapping, and holding out a "
     "further calibration set would have removed positives from training. (iii) Classification decisions used a threshold chosen "
     "directly on validation data, which does not require calibrated probabilities. Brier scores therefore refer to uncalibrated "
     "model outputs; WBCE, focal loss and balanced sampling are expected to shift probabilities upwards by design.")

# ------------------------------------------------------------------ 3.7
h3("3.7 Statistical Analysis")
para("Each configuration (architecture × arm) was trained once per outer fold with a fixed seed, giving five test evaluations per "
     "configuration; the cross-validation was not repeated with different partitions because of its computational cost. Results "
     "were summarised by the pooled out-of-fold point estimate with a 95% bootstrap confidence interval and by the per-fold mean ± "
     "standard deviation. The five outer folds were not treated as independent replicates (they share training patients), so no "
     "test was applied across folds.")
para("**Pre-specified comparisons.** The comparison family was written to a file before any test was run: within each of the five "
     "architectures, WBCE, focal loss and balanced sampling were each compared with BCE, giving 15 primary comparisons. The primary "
     "endpoint was the difference in AP (Eq. 12), which also served as the effect-size measure (absolute AP difference); the "
     "difference in false alarms per 1,000 negatives was reported with a confidence interval only, without a hypothesis test. The "
     "clinical ablation (multimodal model with vs. without clinical inputs, both BCE) was analysed as a separate single comparison "
     "and was not part of the corrected family.")
equation(r"\Delta\text{AP}=\text{AP}_{\text{arm}}-\text{AP}_{\text{BCE}}")
para(f"**Confidence intervals.** We used a paired, stratified bootstrap with {P['n_boot']:,} resamples: patients were resampled with "
     "replacement within each stratum formed by outer fold × outcome class (which keeps the number of positive patients per fold "
     "fixed), the same resampled patients were used for both arms, and ΔAP and the false-alarm difference were recomputed. The 2.5th "
     "and 97.5th percentiles formed the 95% interval.")
para(f"**Hypothesis test.** ΔAP was tested with a paired permutation test ({P['n_perm']:,} permutations). Because the two arms may "
     "produce scores on different scales, each arm's patient scores were first converted to percentile ranks within each outer fold. "
     "Under the null hypothesis of no difference between arms, the two ranks of a patient are exchangeable; in each permutation they "
     "were swapped with probability 0.5 independently for every patient and ΔAP was recomputed on the rank scale. The two-sided "
     "p-value was computed with Eq. (13), where B is the number of permutations.")
equation(r"p=\frac{1+\sum_{b=1}^{B}I\left(\left|\Delta^{*}_{b}\right|\ge\left|\Delta_{\text{obs}}\right|\right)}{1+B}")
para("**Multiple comparisons.** The 15 primary p-values were adjusted with the Holm step-down procedure (Eq. 14, with ordered p-values "
     "$p_{(1)}\\le\\dots\\le p_{(m)}$, m = 15), which controls the family-wise error rate. A comparison was considered significant if "
     "its Holm-adjusted p-value was below α = 0.05 (two-sided). All resampling used one NumPy random generator initialised with seed 42.")
equation(r"p^{\text{Holm}}_{(i)}=\text{min}\left\{1,\text{ }\underset{l\le i}{\text{max}}\left(m-l+1\right)p_{(l)}\right\}")

# ------------------------------------------------------------------ 3.8
h3("3.8 Explainability and Implementation")
para("**Explainability.** To examine which parts of the signal influenced the proposed model, we computed Integrated Gradients (IG) "
     "for the multimodal BCE model of each outer fold. IG attributes the difference between the model output for an input x and for a "
     "baseline x′ to the individual input samples (Eq. 15); the integral was approximated with a right Riemann sum of m = 64 steps. "
     "The output F was the logit. The baseline was zero in the standardised input space, i.e., an FHR and UC trace equal to the "
     "inner-training means with no missing samples, while the clinical inputs were kept at the patient's values. IG was computed for "
     f"all {N_POSPT} positive patients in the outer test folds, using each patient's recording with the highest predicted probability, "
     "in 32-bit precision with cuDNN disabled (required for gradients through the LSTM). FHR attributions were summed over 30 "
     "non-overlapping 60-second windows and the three windows with the largest absolute attribution were recorded; completeness was "
     "checked by comparing the sum of attributions with $F(x)-F(x^{\\prime})$. Attributions were used descriptively and were not "
     "interpreted causally.")
equation(r"\text{IG}_i(x)=\left(x_i-x_i^{\prime}\right)\int_{0}^{1}\frac{\partial F\left(x^{\prime}+\alpha\left(x-x^{\prime}\right)\right)}{\partial x_i}d\alpha\approx\left(x_i-x_i^{\prime}\right)\frac{1}{m}\sum_{s=1}^{m}\frac{\partial F\left(x^{\prime}+\frac{s}{m}\left(x-x^{\prime}\right)\right)}{\partial x_i}")
cudnn = ENV["cudnn"]; cudnn_s = f"{cudnn // 10000}.{(cudnn // 100) % 100}"
para(f"**Software and hardware.** Experiments were implemented in Python {ENV['python']} with PyTorch {ENV['torch'].split('+')[0]} "
     f"(CUDA {ENV['cuda']}, cuDNN {cudnn_s}), Optuna {ENV['optuna']}, scikit-learn {ENV['sklearn']}, NumPy {ENV['numpy']}, pandas "
     f"{ENV['pandas']} and Matplotlib {ENV['matplotlib']}, and run on a laptop with an NVIDIA GeForce RTX 3060 Laptop GPU "
     f"({ENV['gpu_mem_gb']:.0f} GB) under Windows 11. The experiment comprised {N_TRAIN_RUNS} network trainings "
     f"({P['n_trials'] * 25} search trials and 105 final models: 5 folds × 5 architectures × 4 arms + 5 ablation models) and "
     f"{TOTAL_H:.1f} GPU-hours of training.")
para("**Reproducibility.** The whole pipeline—data checks, preprocessing, splitting, search, training, evaluation, statistics, IG and "
     "figures—is contained in a single Jupyter notebook that runs top to bottom. Random seeds were fixed for Python, NumPy and "
     "PyTorch (Table 7). The frozen protocol, the data (SHA-1 fingerprint of the waveform array, prefix "
     f"`{MAN['data_fingerprint'][:12]}`) and the split file (`{MAN['split_hash']}`) were hashed, and every saved model checkpoint "
     "carries these hashes so that results from a different protocol, data version or split cannot be mixed. cuDNN autotuning was "
     "enabled for speed, so repeated runs on other hardware can differ slightly at the numerical level. All patient-level and "
     "recording-level test predictions were saved. Code: https://github.com/atillamrcmk/jnu_ctg_working; data: JNU-CTG public release "
     "[[DOI to be completed]].")
seeds = pd.DataFrame([
    ["Outer fold assignment", "StratifiedKFold, random_state = 42"],
    ["Inner split of outer fold k (k = 0–4)", "StratifiedKFold, random_state = 42 + k"],
    ["Optuna TPE sampler, fold k, architecture a (a = 0–4)", "42 + 100k + a"],
    ["Network initialisation and data order, search trial t", "42 + 1000k + t"],
    ["Network initialisation and data order, final models (all arms)", "42 + 1000k + 777"],
    ["Mini-batch order in epoch e of a run with seed s", "torch.Generator seeded with 1000s + e"],
    ["Bootstrap and permutation tests", "numpy.random.default_rng(42)"],
], columns=["Random process", "Seed"])
table(seeds, "Table 7. Random seeds.", col_w=[3.2, 2.6])

doc.save(OUT)
print("saved", OUT)
