import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

LANG = sys.argv[1] if len(sys.argv) > 1 else "en"
assert LANG in ("en", "tr")
HERE = Path(__file__).parent
RUN = HERE / "JNU_CTG_Tez" / "runs" / "full_7b2fd30341"
CACHE = HERE / "JNU_CTG_Tez" / "cache"
OUT = RUN / "figures" / ("methods" if LANG == "en" else "methods_tr")
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "savefig.dpi": 300})

C_DATA = ("#e8eef7", "#2f4f7f")
C_PREP = ("#e9f4ec", "#2e6b3f")
C_TUNE = ("#fff3df", "#9a6400")
C_TEST = ("#fbe6e4", "#9b2c22")
C_EVAL = ("#efe9f7", "#5a3a8a")

TR = {
    # Fig. 1
    "JNU-CTG v1.0.0\n20,769 recordings\n12,606 patients\nFHR + UC, 4 Hz, 30 min\n+ clinical metadata":
        "JNU-CTG v1.0.0\n20.769 kayıt\n12.606 hasta\nFHR + UC, 4 Hz, 30 dk\n+ klinik üst veri",
    "Preprocessing\nexclude: no label (58),\nno FHR signal (2)\nFHR 0 → missing\nlinear interpolation\n+ missingness mask\n→ input 3 × 7,200":
        "Ön işleme\ndışla: etiketsiz (58),\nFHR sinyali yok (2)\nFHR 0 → eksik\ndoğrusal interpolasyon\n+ eksiklik maskesi\n→ girdi 3 × 7.200",
    "Outer split\npatient-level,\nstratified 5-fold\n(seed 42)\n12,568 patients\n91 positive":
        "Dış bölme\nhasta düzeyinde,\ntabakalı 5 kat\n(tohum 42)\n12.568 hasta\n91 pozitif",
    "Repeated for each outer fold k = 1 … 5": "Her dış kat için tekrarlandı (k = 1 … 5)",
    "development patients (4 folds)": "geliştirme hastaları (4 kat)",
    "Inner split\n80 % inner-train\n20 % inner-val\npatient-level,\nstratified":
        "İç bölme\n%80 iç eğitim\n%20 iç doğrulama\nhasta düzeyinde,\ntabakalı",
    "Fit transforms\non inner-train only:\nFHR/UC z-score,\nclinical clip,\nimpute, z-score":
        "Dönüşümler\nyalnızca iç eğitimde:\nFHR/UC z-skor,\nklinik kırpma,\ntamamlama, z-skor",
    "Optuna TPE\n5 trials, BCE\nmaximise\ninner-val\npatient AP":
        "Optuna TPE\n5 deneme, BCE\niç doğrulama\nhasta AP'sini\nenbüyükle",
    "Final training\nfrozen hyperparameters\n5 architectures × 4 training arms:\nBCE | weighted BCE | focal | balanced\n+ hybrid without clinical inputs (BCE)\nearly stopping on inner-val patient AP":
        "Nihai eğitim\ndondurulmuş hiperparametreler\n5 mimari × 4 eğitim kolu:\nBCE | ağırlıklı BCE | focal | dengeli\n+ klinik girdisiz hibrit (BCE)\niç doğrulama AP'si ile erken durdurma",
    "freeze": "dondur",
    "Threshold\nmax F1 on\ninner-val patients\n(frozen)": "Eşik\niç doğrulama\nhastalarında\nen yüksek F1\n(dondurulur)",
    "Outer test fold (untouched until here)\nfrozen model, transforms and threshold applied once;\nrecording probabilities → patient mean → class":
        "Dış test katı (bu adıma kadar dokunulmadı)\ndondurulmuş model, dönüşümler ve eşik bir kez uygulanır;\nkayıt olasılıkları → hasta ortalaması → sınıf",
    "Evaluation\nout-of-fold, 12,568\npatients, each once\nAP (primary),\nROC-AUC, Brier,\nprecision, recall, F1,\nfalse alarms / 1,000":
        "Değerlendirme\nkat dışı, 12.568 hasta\n(her biri bir kez)\nAP (birincil),\nROC-AUC, Brier,\nkesinlik, duyarlılık, F1,\nyanlış alarm / 1.000",
    "Statistics\npaired bootstrap\npaired permutation\nHolm, α = 0.05": "İstatistik\neşli bootstrap\neşli permütasyon\nHolm, α = 0,05",
    "Explainability\nIntegrated Gradients\n(hybrid, BCE)": "Açıklanabilirlik\nIntegrated Gradients\n(hibrit, BCE)",
    "data": "veri", "preprocessing / training": "ön işleme / eğitim", "inner-validation decisions": "iç doğrulama kararları",
    "outer test": "dış test", "evaluation": "değerlendirme",
    # Fig. 3 splitting
    "Outer fold": "Dış kat", "test": "test", "pts": "hasta", "pos": "poz.",
    "12,568 patients (91 positive), 5 stratified patient-level folds": "12.568 hasta (91 pozitif), 5 tabakalı hasta düzeyi kat",
    "all recordings of a patient stay in the same fold": "bir hastanın tüm kayıtları aynı katta kalır",
    "development part": "geliştirme kısmı",
    "inner-train | inner-val\n(patients / positives)": "iç eğitim | iç doğrulama\n(hasta / pozitif)",
    "outer test fold (final evaluation only)": "dış test katı (yalnızca nihai değerlendirme)",
    "development folds": "geliştirme katları",
    "inner-train (weights, preprocessing statistics)": "iç eğitim (ağırlıklar, ön işleme istatistikleri)",
    "inner-validation (early stopping, Optuna, threshold)": "iç doğrulama (erken durdurma, Optuna, eşik)",
    # Fig. 2 preprocessing
    "(a) Raw FHR — missing samples are stored as 0 ({p}% of this recording)": "(a) Ham FHR — eksik örnekler 0 olarak saklanır (bu kayıtta %{p})",
    "interpolated samples": "interpolasyonla doldurulan örnekler",
    "(b) Channel 1: FHR after linear interpolation (z-scored with inner-train statistics before modelling)":
        "(b) Kanal 1: doğrusal interpolasyon sonrası FHR (modele girmeden önce iç eğitim istatistikleriyle z-skor)",
    "mask": "maske", "(c) Channel 3: missingness mask (1 = originally missing)": "(c) Kanal 3: eksiklik maskesi (1 = başlangıçta eksik)",
    "time (min)": "zaman (dk)",
    "(d) Channel 2: UC, zeros kept as values (z-scored with inner-train statistics)":
        "(d) Kanal 2: UC, sıfırlar değer olarak korunur (iç eğitim istatistikleriyle z-skor)",
    # Fig. 4 architectures
    "(a) 1D-CNN": "(a) 1B-CNN", "Input": "Girdi", "4 × conv block": "4 × evrişim bloğu",
    "Conv1d(k) → BN → ReLU\n→ MaxPool(4)\nchannels F, F, 2F, 2F": "Conv1d(k) → BN → ReLU\n→ MaxPool(4)\nkanallar F, F, 2F, 2F",
    "Feature map": "Öznitelik haritası", "Global pooling": "Global havuzlama", "mean ‖ max → 4F": "ortalama ‖ maks → 4F",
    "Head": "Çıkış", "Dropout → Linear → logit": "Dropout → Doğrusal → logit",
    "Average pooling": "Ortalama havuzlama", "factor 8 → 3 × 900\n(0.5 Hz)": "8 kat → 3 × 900\n(0,5 Hz)",
    "LSTM, unidirectional": "LSTM, tek yönlü", "H units, L layers": "H birim, L katman",
    "Sequence summary": "Dizi özeti", "last state ‖ mean of states\n→ 2H": "son durum ‖ durumların\nortalaması → 2H",
    "LSTM, bidirectional": "LSTM, çift yönlü", "H units per direction,\nL layers": "yön başına H birim,\nL katman",
    "fwd ‖ bwd last states ‖\nmean of states → 4H": "ileri ‖ geri son durumlar ‖\ndurumların ortalaması → 4H",
    "Patch embedding": "Yama gömme", "Conv1d(kernel 16, stride 16)\n→ 450 tokens × d (4 s each)": "Conv1d(çekirdek 16, adım 16)\n→ 450 token × d (4 sn)",
    "+ sinusoidal position": "+ sinüzoidal konum", "2 × encoder layer": "2 × kodlayıcı katmanı",
    "pre-LN, h heads,\nfeed-forward 2d": "ön-LN, h başlık,\nileri besleme 2d",
    "mean pool → LayerNorm\n→ Dropout → Linear → logit": "ortalama havuz → LayerNorm\n→ Dropout → Doğrusal → logit",
    "(e) Multimodal model\n(CNN–LSTM–Transformer)": "(e) Çok modlu model\n(CNN–LSTM–Transformer)",
    "2 × conv block": "2 × evrişim bloğu", "Conv1d(k) → BN → ReLU\n→ MaxPool(4) → F × 450": "Conv1d(k) → BN → ReLU\n→ MaxPool(4) → F × 450",
    "H units, L layers → 450 × H": "H birim, L katman → 450 × H",
    "Linear H→d + position": "Doğrusal H→d + konum", "2 × encoder layer (h heads)": "2 × kodlayıcı (h başlık)",
    "Signal embedding": "Sinyal gömmesi", "mean pool → LayerNorm → d": "ort. havuz → LayerNorm → d",
    "Clinical\nage, gravidity,\nparity, BMI\n+ 4 missing\nindicators\n(8 inputs)": "Klinik\nyaş, gravida,\nparite, BKİ\n+ 4 eksiklik\ngöstergesi\n(8 girdi)",
    "MLP\n8 → 32 → 32\nReLU, Dropout": "MLP\n8 → 32 → 32\nReLU, Dropout",
    "Late fusion head\nconcat (d + 32) → Linear 64\n→ ReLU → Dropout → Linear → logit":
        "Geç füzyon çıkışı\nbirleştir (d + 32) → Doğrusal 64\n→ ReLU → Dropout\n→ Doğrusal → logit",
    "Ablation: same model without the clinical branch": "Ablasyon: klinik dal olmadan aynı model",
    "F = filters, k = kernel size, H = hidden units, L = LSTM layers, d = model width, h = attention heads "
    "(tuned per fold, Table 6). ‖ = concatenation. All models output one logit; p = sigmoid(logit).":
        "F = filtre, k = çekirdek boyutu, H = gizli birim, L = LSTM katmanı, d = model genişliği, h = dikkat başlığı "
        "(her katta ayarlandı, Tablo 6). ‖ = birleştirme. Tüm modeller tek bir logit üretir; p = sigmoid(logit).",
}
MISSING = set()


def T(s):
    if LANG == "en":
        return s
    if s not in TR:
        MISSING.add(s)
    return TR.get(s, s)


def num(v):
    s = f"{int(v):,}"
    return s.replace(",", ".") if LANG == "tr" else s


FS = [1.0]


def box(ax, x, y, w, h, text, col, fs=8.2, bold_first=True, lw=1.2):
    fc, ec = col
    fs = fs * FS[0]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.015,rounding_size=0.06",
                                fc=fc, ec=ec, lw=lw))
    lines = text.split("\n")
    if bold_first:
        ax.text(x + w / 2, y + h - 0.13, lines[0], ha="center", va="top", fontsize=fs + 0.6,
                weight="bold", color=ec)
        ax.text(x + w / 2, y + (h - 0.3) / 2, "\n".join(lines[1:]), ha="center", va="center",
                fontsize=fs, linespacing=1.35)
    else:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, color="#444444", lw=1.3, style="-|>"):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle=style, color=color, lw=lw, shrinkA=0, shrinkB=0))


# ---------------------------------------------------------------- Fig. 1 workflow
def fig_workflow():
    FS[0] = 1.15
    fig, ax = plt.subplots(figsize=(16, 7.2))
    ax.set_xlim(0, 16); ax.set_ylim(0, 7.2); ax.axis("off")

    box(ax, 0.1, 2.75, 2.0, 1.9, T("JNU-CTG v1.0.0\n20,769 recordings\n12,606 patients\nFHR + UC, 4 Hz, 30 min\n+ clinical metadata"), C_DATA)
    box(ax, 2.45, 2.55, 2.25, 2.3, T("Preprocessing\nexclude: no label (58),\nno FHR signal (2)\nFHR 0 → missing\nlinear interpolation\n+ missingness mask\n→ input 3 × 7,200"), C_PREP)
    box(ax, 5.05, 2.75, 2.0, 1.9, T("Outer split\npatient-level,\nstratified 5-fold\n(seed 42)\n12,568 patients\n91 positive"), C_DATA)
    arrow(ax, 2.1, 3.7, 2.45, 3.7); arrow(ax, 4.7, 3.7, 5.05, 3.7); arrow(ax, 7.05, 3.7, 7.45, 3.7)

    ax.add_patch(FancyBboxPatch((7.45, 0.25), 5.95, 6.55, boxstyle="round,pad=0.02,rounding_size=0.12",
                                fc="#fcfcf6", ec="#8a7a2a", lw=1.6, ls=(0, (5, 3))))
    ax.text(10.42, 6.55, T("Repeated for each outer fold k = 1 … 5"), ha="center", fontsize=13, weight="bold", color="#6b5d1a")
    ax.text(10.42, 6.22, T("development patients (4 folds)"), ha="center", fontsize=10.5, color="#6b5d1a", style="italic")

    box(ax, 7.65, 4.6, 1.75, 1.4, T("Inner split\n80 % inner-train\n20 % inner-val\npatient-level,\nstratified"), C_TUNE, fs=7.6)
    box(ax, 9.6, 4.6, 1.75, 1.4, T("Fit transforms\non inner-train only:\nFHR/UC z-score,\nclinical clip,\nimpute, z-score"), C_PREP, fs=7.6)
    box(ax, 11.55, 4.6, 1.7, 1.4, T("Optuna TPE\n5 trials, BCE\nmaximise\ninner-val\npatient AP"), C_TUNE, fs=7.6)
    arrow(ax, 9.4, 5.3, 9.6, 5.3); arrow(ax, 11.35, 5.3, 11.55, 5.3)

    box(ax, 9.6, 2.4, 3.65, 1.75, T("Final training\nfrozen hyperparameters\n5 architectures × 4 training arms:\nBCE | weighted BCE | focal | balanced\n+ hybrid without clinical inputs (BCE)\nearly stopping on inner-val patient AP"), C_PREP, fs=7.6)
    arrow(ax, 12.4, 4.6, 12.4, 4.15)
    ax.text(12.48, 4.33, T("freeze"), fontsize=9.5, color="#9a6400", style="italic")
    box(ax, 7.65, 2.4, 1.75, 1.75, T("Threshold\nmax F1 on\ninner-val patients\n(frozen)"), C_TUNE, fs=7.6)
    arrow(ax, 9.6, 3.27, 9.4, 3.27)

    box(ax, 7.65, 0.45, 5.6, 1.45, T("Outer test fold (untouched until here)\nfrozen model, transforms and threshold applied once;\nrecording probabilities → patient mean → class"), C_TEST, fs=7.8)
    arrow(ax, 8.52, 2.4, 8.52, 1.9); arrow(ax, 11.4, 2.4, 11.4, 1.9)

    box(ax, 13.75, 3.95, 2.15, 2.2, T("Evaluation\nout-of-fold, 12,568\npatients, each once\nAP (primary),\nROC-AUC, Brier,\nprecision, recall, F1,\nfalse alarms / 1,000"), C_EVAL, fs=7.6)
    box(ax, 13.75, 1.95, 2.15, 1.65, T("Statistics\npaired bootstrap\npaired permutation\nHolm, α = 0.05"), C_EVAL, fs=7.6)
    box(ax, 13.75, 0.45, 2.15, 1.15, T("Explainability\nIntegrated Gradients\n(hybrid, BCE)"), C_EVAL, fs=7.6)
    ax.plot([13.25, 13.5, 13.5], [1.17, 1.17, 5.05], color="#444444", lw=1.3)
    arrow(ax, 13.5, 5.05, 13.75, 5.05)
    arrow(ax, 14.82, 3.95, 14.82, 3.6); arrow(ax, 14.82, 1.95, 14.82, 1.6)

    handles = [Rectangle((0, 0), 1, 1, fc=c[0], ec=c[1]) for c in (C_DATA, C_PREP, C_TUNE, C_TEST, C_EVAL)]
    ax.legend(handles, [T(s) for s in ["data", "preprocessing / training", "inner-validation decisions", "outer test", "evaluation"]],
              loc="lower left", bbox_to_anchor=(0.0, 0.0), ncol=1, fontsize=9.5, frameon=False)
    fig.savefig(OUT / "fig1_workflow.png", bbox_inches="tight")
    fig.savefig(OUT / "fig1_workflow.pdf", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig. 3 splitting
def fig_splitting():
    FS[0] = 1.0
    fs = pd.read_csv(RUN / "tables" / "fold_summary.csv")
    fig, ax = plt.subplots(figsize=(10, 4.4))
    ax.set_xlim(-1.9, 11.4); ax.set_ylim(-1.25, 5.9); ax.axis("off")
    seg = 2.0
    for k in range(5):
        y = 4.4 - k * 1.0
        ax.text(-0.15, y + 0.3, f"{T('Outer fold')} {k + 1}", ha="right", va="center", fontsize=9, weight="bold")
        for j in range(5):
            x = j * seg
            if j == k:
                ax.add_patch(Rectangle((x, y), seg, 0.6, fc=C_TEST[0], ec=C_TEST[1], lw=1.1))
                r = fs[(fs.outer_fold == k) & (fs.role == "test")].iloc[0]
                ax.text(x + seg / 2, y + 0.3, f"{T('test')}\n{num(r.hasta)} {T('pts')} / {int(r.pozitif_hasta)} {T('pos')}",
                        ha="center", va="center", fontsize=7.2)
            else:
                ax.add_patch(Rectangle((x, y), seg, 0.6, fc="#f4f4f4", ec="#9a9a9a", lw=0.8))
        tr = fs[(fs.outer_fold == k) & (fs.role == "inner_train")].iloc[0]
        va = fs[(fs.outer_fold == k) & (fs.role == "inner_val")].iloc[0]
        xs = 10.25
        ax.add_patch(Rectangle((xs, y + 0.05), 0.8 * 0.95, 0.5, fc=C_PREP[0], ec=C_PREP[1], lw=0.9))
        ax.add_patch(Rectangle((xs + 0.8 * 0.95, y + 0.05), 0.2 * 0.95, 0.5, fc=C_TUNE[0], ec=C_TUNE[1], lw=0.9))
        ax.text(xs + 0.48, y - 0.13, f"{num(tr.hasta)}/{int(tr.pozitif_hasta)} | {num(va.hasta)}/{int(va.pozitif_hasta)}",
                ha="center", va="center", fontsize=6.6)
        ax.annotate("", xy=(xs - 0.05, y + 0.3), xytext=(10.02, y + 0.3),
                    arrowprops=dict(arrowstyle="-|>", color="#777", lw=0.9))
    ax.text(5.0, 5.6, T("12,568 patients (91 positive), 5 stratified patient-level folds"), ha="center", fontsize=10, weight="bold")
    ax.text(5.0, 5.25, T("all recordings of a patient stay in the same fold"), ha="center", fontsize=8.5, style="italic")
    ax.text(10.72, 5.6, T("development part"), ha="center", fontsize=8.5, weight="bold")
    ax.text(10.72, 5.22, T("inner-train | inner-val\n(patients / positives)"), ha="center", va="center", fontsize=7)
    handles = [Rectangle((0, 0), 1, 1, fc=C_TEST[0], ec=C_TEST[1]),
               Rectangle((0, 0), 1, 1, fc="#f4f4f4", ec="#9a9a9a"),
               Rectangle((0, 0), 1, 1, fc=C_PREP[0], ec=C_PREP[1]),
               Rectangle((0, 0), 1, 1, fc=C_TUNE[0], ec=C_TUNE[1])]
    ax.legend(handles, [T(s) for s in ["outer test fold (final evaluation only)", "development folds",
                                       "inner-train (weights, preprocessing statistics)",
                                       "inner-validation (early stopping, Optuna, threshold)"]],
              loc="lower center", bbox_to_anchor=(0.5, -0.02), ncol=2, fontsize=7.8, frameon=False)
    fig.savefig(OUT / "fig3_splitting.png", bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- Fig. 2 preprocessing example
def fig_preprocessing():
    raw = np.load(CACHE / "raw_7200.npy", mmap_mode="r")
    ids = json.load(open(CACHE / "raw_7200_ids.json", encoding="utf-8"))
    pos = {r: i for i, r in enumerate(ids)}
    cohort_ids = sorted(pd.read_csv(RUN / "record_patient_fold_map.csv").record_id.astype(str))
    rid = None
    for r in cohort_ids:
        f = np.asarray(raw[pos[r], 0], dtype=np.float32)
        if 0.05 <= (f == 0).mean() <= 0.3:
            rid = r; break
    f = np.asarray(raw[pos[rid], 0], dtype=np.float32); u = np.asarray(raw[pos[rid], 1], dtype=np.float32)
    m = f == 0; t = np.arange(7200)
    fi = f.copy(); fi[m] = np.interp(t[m], t[~m], f[~m])
    tm = t / 4 / 60
    pct = f"{100 * m.mean():.1f}"
    if LANG == "tr":
        pct = pct.replace(".", ",")
    fig, axes = plt.subplots(4, 1, figsize=(9, 6.6), sharex=True, gridspec_kw=dict(height_ratios=[2.2, 2.2, 0.6, 1.6]))
    axes[0].plot(tm, f, lw=0.6, color="#555"); axes[0].set_ylabel("FHR (bpm)")
    axes[0].set_title(T("(a) Raw FHR — missing samples are stored as 0 ({p}% of this recording)").format(p=pct), loc="left", fontsize=9)
    axes[1].plot(tm, fi, lw=0.6, color="#2f4f7f")
    axes[1].fill_between(tm, 50, 210, where=m, color="#d9534f", alpha=0.18, lw=0, label=T("interpolated samples"))
    axes[1].set_ylim(50, 210); axes[1].set_ylabel("FHR (bpm)"); axes[1].legend(loc="upper right", fontsize=7.5, frameon=False)
    axes[1].set_title(T("(b) Channel 1: FHR after linear interpolation (z-scored with inner-train statistics before modelling)"), loc="left", fontsize=9)
    axes[2].fill_between(tm, 0, m.astype(float), step="mid", color="#d9534f", lw=0); axes[2].set_yticks([0, 1]); axes[2].set_ylim(-0.1, 1.1)
    axes[2].set_ylabel(T("mask")); axes[2].set_title(T("(c) Channel 3: missingness mask (1 = originally missing)"), loc="left", fontsize=9)
    axes[3].plot(tm, u, lw=0.6, color="#2e6b3f"); axes[3].set_ylabel("UC (a.u.)"); axes[3].set_xlabel(T("time (min)"))
    axes[3].set_title(T("(d) Channel 2: UC, zeros kept as values (z-scored with inner-train statistics)"), loc="left", fontsize=9)
    for a in axes: a.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); fig.savefig(OUT / "fig2_preprocessing.png", bbox_inches="tight"); plt.close(fig)
    return rid


# ---------------------------------------------------------------- Fig. 4 architectures
def fig_architectures():
    FS[0] = 1.35
    fig, ax = plt.subplots(figsize=(17, 8.6))
    ax.set_xlim(0, 17); ax.set_ylim(-0.3, 8.9); ax.axis("off")
    cols = [
        ("(a) 1D-CNN", 0.15, [
            ("Input", "3 × 7,200"),
            ("4 × conv block", "Conv1d(k) → BN → ReLU\n→ MaxPool(4)\nchannels F, F, 2F, 2F"),
            ("Feature map", "2F × 28"),
            ("Global pooling", "mean ‖ max → 4F"),
            ("Head", "Dropout → Linear → logit"),
        ]),
        ("(b) LSTM", 3.25, [
            ("Input", "3 × 7,200"),
            ("Average pooling", "factor 8 → 3 × 900\n(0.5 Hz)"),
            ("LSTM, unidirectional", "H units, L layers"),
            ("Sequence summary", "last state ‖ mean of states\n→ 2H"),
            ("Head", "Dropout → Linear → logit"),
        ]),
        ("(c) BiLSTM", 6.35, [
            ("Input", "3 × 7,200"),
            ("Average pooling", "factor 8 → 3 × 900\n(0.5 Hz)"),
            ("LSTM, bidirectional", "H units per direction,\nL layers"),
            ("Sequence summary", "fwd ‖ bwd last states ‖\nmean of states → 4H"),
            ("Head", "Dropout → Linear → logit"),
        ]),
        ("(d) Transformer", 9.45, [
            ("Input", "3 × 7,200"),
            ("Patch embedding", "Conv1d(kernel 16, stride 16)\n→ 450 tokens × d (4 s each)"),
            ("+ sinusoidal position", "Dropout"),
            ("2 × encoder layer", "pre-LN, h heads,\nfeed-forward 2d"),
            ("Head", "mean pool → LayerNorm\n→ Dropout → Linear → logit"),
        ]),
    ]
    fixed = {"3 × 7,200": "3 × 7.200" if LANG == "tr" else "3 × 7,200", "2F × 28": "2F × 28", "Dropout": "Dropout",
             "(b) LSTM": "(b) LSTM", "(c) BiLSTM": "(c) BiLSTM", "(d) Transformer": "(d) Transformer"}
    tt = lambda s: fixed.get(s) or T(s)
    bw, bh, gap = 2.85, 1.12, 0.42
    for title, x0, blocks in cols:
        ax.text(x0 + bw / 2, 7.8, tt(title), ha="center", va="bottom", fontsize=12.5, weight="bold")
        for i, (h1, h2) in enumerate(blocks):
            y = 6.55 - i * (bh + gap)
            col = C_DATA if i == 0 else (C_EVAL if i == len(blocks) - 1 else C_PREP)
            box(ax, x0, y, bw, bh, f"{tt(h1)}\n{tt(h2)}", col, fs=7.6)
            if i: arrow(ax, x0 + bw / 2, y + bh + gap, x0 + bw / 2, y + bh)

    x0 = 12.55; sw = 2.6; bw2 = 4.3
    ax.text(x0 + bw2 / 2, 7.8, T("(e) Multimodal model\n(CNN–LSTM–Transformer)"), ha="center", va="bottom", fontsize=12.5, weight="bold")
    sig = [("Input", "3 × 7,200"),
           ("2 × conv block", "Conv1d(k) → BN → ReLU\n→ MaxPool(4) → F × 450"),
           ("LSTM, unidirectional", "H units, L layers → 450 × H"),
           ("Linear H→d + position", "2 × encoder layer (h heads)"),
           ("Signal embedding", "mean pool → LayerNorm → d")]
    bh2, gap2 = 0.88, 0.24
    for i, (h1, h2) in enumerate(sig):
        y = 6.85 - i * (bh2 + gap2)
        box(ax, x0, y, sw, bh2, f"{tt(h1)}\n{tt(h2)}", C_DATA if i == 0 else C_PREP, fs=6.9)
        if i: arrow(ax, x0 + sw / 2, y + bh2 + gap2, x0 + sw / 2, y + bh2)
    y_last = 6.85 - 4 * (bh2 + gap2)
    cx = x0 + sw + 0.2
    box(ax, cx, 5.0, 1.5, 1.73, T("Clinical\nage, gravidity,\nparity, BMI\n+ 4 missing\nindicators\n(8 inputs)"), C_DATA, fs=6.7)
    box(ax, cx, 3.2, 1.5, 1.4, T("MLP\n8 → 32 → 32\nReLU, Dropout"), C_PREP, fs=6.9)
    arrow(ax, cx + 0.75, 5.0, cx + 0.75, 4.6)
    box(ax, x0 + 0.5, 0.75, 3.1, 1.3, T("Late fusion head\nconcat (d + 32) → Linear 64\n→ ReLU → Dropout → Linear → logit"), C_EVAL, fs=7.0)
    arrow(ax, x0 + sw / 2, y_last, x0 + sw / 2, 2.05)
    arrow(ax, cx + 0.75, 3.2, cx + 0.3, 2.05)
    ax.text(x0 + 2.05, 0.45, T("Ablation: same model without the clinical branch"), ha="center", fontsize=9.5, style="italic", color="#555")

    ax.text(0.15, -0.15, T("F = filters, k = kernel size, H = hidden units, L = LSTM layers, d = model width, h = attention heads "
                           "(tuned per fold, Table 6). ‖ = concatenation. All models output one logit; p = sigmoid(logit)."),
            fontsize=10.5, color="#333")
    fig.savefig(OUT / "fig4_architectures.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    fig_workflow(); fig_splitting(); rid = fig_preprocessing(); fig_architectures()
    print("example record:", rid)
    print("figures in", OUT)
    if MISSING:
        print("UNTRANSLATED:", sorted(MISSING))
