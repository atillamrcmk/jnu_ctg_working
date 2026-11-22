import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).parent
RUN = HERE / "JNU_CTG_Tez" / "runs" / "full_7b2fd30341"
TAB = RUN / "tables"
FIG_TR = RUN / "figures" / "methods_tr"
OUTD = RUN / "figures" / "sunum"; OUTD.mkdir(exist_ok=True)
OUT = HERE / "Danisman_Sunumu_JNU_CTG.pptx"

M = pd.read_csv(TAB / "metrics_pooled_oof.csv")
PC = pd.read_csv(TAB / "paired_comparisons.csv")
FS = pd.read_csv(TAB / "metrics_fold_mean_sd.csv", header=[0, 1], index_col=[0, 1])
IG = pd.read_csv(RUN / "explain" / "integrated_gradients_summary.csv")
OPT = pd.read_csv(TAB / "optuna_trials_all.csv")
FOLDS = pd.read_csv(TAB / "fold_summary.csv")
VAL_POS = FOLDS[FOLDS.role == "inner_val"].pozitif_hasta.astype(int)
VAL_POS_S = str(VAL_POS.min()) if VAL_POS.min() == VAL_POS.max() else f"{VAL_POS.min()}–{VAL_POS.max()}"
IG_TOP = IG.top_fhr_windows_min.str.split(";").str[0].str.split("-").str[0].astype(int)
FLOW = pd.read_csv(TAB / "cohort_flow.csv")
P = json.load(open(RUN / "protocol.json", encoding="utf-8"))["protocol"]
N_TRAIN = len(list(RUN.glob("**/done_train.json")))
GPU_H = sum(json.load(open(p, encoding="utf-8"))["total_sec"] for p in RUN.glob("**/done_train.json")) / 3600

ARCH = ["cnn", "lstm", "transformer", "bilstm", "hybrid"]
ARCH_TR = {"cnn": "1B-CNN", "lstm": "LSTM", "transformer": "Transformer", "bilstm": "BiLSTM", "hybrid": "Hibrit\n(+ klinik)"}
ARMS = ["bce", "wbce", "focal", "balanced"]
ARM_TR = {"bce": "BCE", "wbce": "Ağırlıklı BCE", "focal": "Odak kaybı", "balanced": "Dengeli örnekleme"}
ARM_C = {"bce": "#4C72B0", "wbce": "#DD8452", "focal": "#55A868", "balanced": "#8172B3"}

fin = FLOW.iloc[-1]
N_PT, N_POS, N_REC = int(fin.hasta), int(fin.pozitif_hasta), int(fin.kayit)
PREV = float(M.loc[M.arch == "prevalence_baseline", "AP"].iloc[0])
PREV_RATE = N_POS / N_PT
g = lambda a, r, c: float(M[(M.arch == a) & (M.arm == r)][c].iloc[0])
best = M[~M.arch.isin(["prevalence_baseline", "hybrid_noclin"])].sort_values("AP", ascending=False).iloc[0]
abl = PC[PC.family == "clinical_ablation"].iloc[0]
prim = PC[PC.family == "primary"].copy()
prim["arm"] = prim.comparison.str.split(" ").str[0]
n_sig = int(prim["significant_holm_0.05"].sum())
auc = M[~M.arch.isin(["prevalence_baseline"])].ROC_AUC

tr = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")
th = lambda v: f"{int(round(v)):,}".replace(",", ".")

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False, "axes.spines.right": False})


def fmt_axis_tr(ax, axis="y", d=3):
    f = matplotlib.ticker.FuncFormatter(lambda v, _: tr(v, d))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(f)


# ------------------------------------------------------------------ figures
def fig_ap():
    fig, ax = plt.subplots(figsize=(12, 5.6))
    w = 0.2; x = np.arange(len(ARCH))
    for i, r in enumerate(ARMS):
        v = [g(a, r, "AP") for a in ARCH]
        b = ax.bar(x + (i - 1.5) * w, v, w, color=ARM_C[r], label=ARM_TR[r])
        for xi, vi in zip(x + (i - 1.5) * w, v):
            ax.text(xi, vi + 0.0002, tr(vi, 4), ha="center", va="bottom", fontsize=9, rotation=90)
    ax.axhline(PREV, color="crimson", ls="--", lw=2)
    ax.text(-0.55, PREV + 0.0003, f"şans düzeyi (prevalans) = {tr(PREV, 4)}", color="crimson", ha="left", va="bottom", fontsize=12,
            bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.set_xlim(-0.6, len(ARCH) - 0.4)
    ax.set_xticks(x); ax.set_xticklabels([ARCH_TR[a] for a in ARCH])
    ax.set_ylabel("Ortalama kesinlik (AP)"); fmt_axis_tr(ax, d=3)
    ax.set_ylim(0, 0.0155)
    ax.legend(ncol=4, loc="upper left", frameon=False, fontsize=11)
    fig.tight_layout(); fig.savefig(OUTD / "s_ap.png", dpi=200); plt.close(fig)


def fig_auc():
    fig, ax = plt.subplots(figsize=(12, 5.2))
    for j, r in enumerate(ARMS):
        v = [g(a, r, "ROC_AUC") for a in ARCH]
        ax.scatter(np.arange(len(ARCH)) + (j - 1.5) * 0.14, v, s=110, color=ARM_C[r], label=ARM_TR[r], zorder=3)
    ax.axhline(0.5, color="crimson", ls="--", lw=2)
    ax.text(len(ARCH) - 0.5, 0.501, "0,5 = rastgele tahmin", color="crimson", ha="right", va="bottom", fontsize=12)
    ax.set_xticks(range(len(ARCH))); ax.set_xticklabels([ARCH_TR[a] for a in ARCH])
    ax.set_ylim(0.44, 0.58); ax.set_ylabel("ROC-AUC"); fmt_axis_tr(ax, d=2)
    ax.legend(ncol=4, loc="upper left", frameon=False, fontsize=11)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout(); fig.savefig(OUTD / "s_auc.png", dpi=200); plt.close(fig)


def fig_forest():
    d = prim.copy()
    d["lab"] = d.arch.map(lambda a: ARCH_TR[a].replace("\n", " ")) + " · " + d.arm.map(ARM_TR) + " − BCE"
    fig, ax = plt.subplots(figsize=(10, 6.6))
    y = np.arange(len(d))[::-1]
    for yi, (_, r) in zip(y, d.iterrows()):
        c = ARM_C[r.arm]
        ax.plot([r.dAP_ci_low, r.dAP_ci_high], [yi, yi], color=c, lw=2.5)
        ax.scatter(r.dAP, yi, color=c, s=70, zorder=3)
        ax.text(0.027, yi, f"p(Holm) = {tr(r.p_holm, 2)}", va="center", fontsize=10)
    ax.axvline(0, color="k", lw=1)
    ax.set_yticks(y); ax.set_yticklabels(d.lab, fontsize=10.5)
    ax.set_xlim(-0.024, 0.039); fmt_axis_tr(ax, "x", 2)
    ax.set_xlabel("ΔAP (dengeleme kolu − BCE), %95 bootstrap GA")
    ax.text(-0.0235, len(d) - 0.2, "← BCE daha iyi", fontsize=11, color="gray")
    ax.text(0.0005, len(d) - 0.2, "dengeleme daha iyi →", fontsize=11, color="gray")
    for k in range(1, 5):
        ax.axhline(len(d) - 3 * k - 0.5, color="lightgray", lw=0.8)
    fig.tight_layout(); fig.savefig(OUTD / "s_forest.png", dpi=200); plt.close(fig)


def fig_alarm():
    fig, ax = plt.subplots(figsize=(12, 5.6))
    mk = {"cnn": "o", "lstm": "s", "transformer": "^", "bilstm": "D", "hybrid": "*"}
    for a in ARCH:
        for r in ARMS:
            ax.scatter(g(a, r, "FA_per_1000_neg"), 100 * g(a, r, "recall"), marker=mk[a], color=ARM_C[r],
                       s=220 if a == "hybrid" else 90, edgecolor="k", lw=0.5, zorder=3)
    fa = np.linspace(0, 460, 50)
    ax.plot(fa, fa / 10, color="crimson", ls="--", lw=2)
    ax.text(330, 22, "rastgele alarm çizgisi\n(duyarlılık = alarm oranı)", color="crimson", fontsize=11)
    h1 = [plt.Line2D([], [], marker=mk[a], ls="", color="gray", markersize=10, label=ARCH_TR[a].replace("\n", " ")) for a in ARCH]
    h2 = [plt.Line2D([], [], marker="o", ls="", color=ARM_C[r], markersize=10, label=ARM_TR[r]) for r in ARMS]
    l1 = ax.legend(handles=h1, loc="upper left", frameon=False, fontsize=10.5, title="Mimari")
    ax.add_artist(l1); ax.legend(handles=h2, loc="upper center", frameon=False, fontsize=10.5, title="Kol")
    ax.set_xlabel("1.000 sağlıklı (negatif) hasta başına yanlış alarm"); ax.set_ylabel("Duyarlılık (%)")
    ax.set_xlim(0, 470); ax.set_ylim(0, 50); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(OUTD / "s_alarm.png", dpi=200); plt.close(fig)


def fig_ablation():
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8))
    labs = ["Klinik girdili\n(hibrit, BCE)", "Klinik girdisiz\n(aynı model)"]
    ap = [g("hybrid", "bce", "AP"), g("hybrid_noclin", "bce", "AP")]
    au = [g("hybrid", "bce", "ROC_AUC"), g("hybrid_noclin", "bce", "ROC_AUC")]
    for ax, v, ref, yl, d, top in [(axs[0], ap, PREV, "AP", 4, 0.016), (axs[1], au, 0.5, "ROC-AUC", 3, 0.6)]:
        ax.bar(labs, v, color=["#C44E52", "#8C8C8C"], width=0.55)
        for i, vi in enumerate(v):
            ax.text(i, vi, tr(vi, d), ha="center", va="bottom", fontsize=13, fontweight="bold")
        ax.axhline(ref, color="crimson", ls="--", lw=2)
        ax.set_ylabel(yl); ax.set_ylim(0 if yl == "AP" else 0.4, top); fmt_axis_tr(ax, d=3 if yl == "AP" else 2)
    for ax in axs:
        ax.set_xlim(-0.9, 1.4)
    axs[0].text(-0.88, PREV, "şans\ndüzeyi", color="crimson", ha="left", va="bottom", fontsize=11)
    axs[1].text(-0.88, 0.5, "rastgele", color="crimson", ha="left", va="bottom", fontsize=11)
    fig.tight_layout(); fig.savefig(OUTD / "s_ablation.png", dpi=200); plt.close(fig)


def fig_cohort():
    fig, ax = plt.subplots(figsize=(12, 2.0))
    ax.barh([0], [N_PT - N_POS], color="#B0C4DE"); ax.barh([0], [N_POS * 8], left=N_PT - N_POS, color="#C44E52")
    ax.text((N_PT - N_POS) / 2, 0, f"asfiksi yok: {th(N_PT - N_POS)} hasta", ha="center", va="center", fontsize=15)
    ax.annotate(f"asfiksi: {N_POS} hasta (%{tr(100 * PREV_RATE, 2)})", xy=(N_PT - N_POS + N_POS * 4, 0.35), xytext=(N_PT * 0.62, 0.95),
                fontsize=15, color="#C44E52", arrowprops=dict(arrowstyle="->", color="#C44E52"), ha="center")
    ax.set_xlim(0, N_PT - N_POS + N_POS * 8); ax.set_ylim(-0.6, 1.3); ax.axis("off")
    fig.tight_layout(); fig.savefig(OUTD / "s_cohort.png", dpi=200); plt.close(fig)


for f in (fig_ap, fig_auc, fig_forest, fig_alarm, fig_ablation, fig_cohort):
    f()

# ------------------------------------------------------------------ slides
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
SW, SH = prs.slide_width, prs.slide_height
BLANK = prs.slide_layouts[6]
NAVY = RGBColor(0x1F, 0x3A, 0x5F); GRAY = RGBColor(0x55, 0x55, 0x55); RED = RGBColor(0xC4, 0x4E, 0x52)


def tb(s, x, y, w, h, text, size=18, bold=False, color=None, align=PP_ALIGN.LEFT):
    box = s.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    for i, line in enumerate(text if isinstance(text, list) else [text]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.bold = bold; r.font.name = "Calibri"
        if color is not None:
            r.font.color.rgb = color
    return box


def bullets(s, x, y, w, h, items, size=18):
    box = s.shapes.add_textbox(x, y, w, h); tf = box.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        sub = it.startswith("  ")
        p.space_after = Pt(6 if not sub else 2); p.level = 1 if sub else 0
        r = p.add_run(); r.text = ("–  " if sub else "•  ") + it.strip()
        r.font.size = Pt(size - 3 if sub else size); r.font.name = "Calibri"
        r.font.color.rgb = GRAY if sub else RGBColor(0x22, 0x22, 0x22)
    return box


def slide(title, notes, num=True):
    s = prs.slides.add_slide(BLANK)
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, Inches(0.95)); bar.fill.solid(); bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    tb(s, Inches(0.5), Inches(0.14), Inches(12.3), Inches(0.7), title, size=28, bold=True, color=RGBColor(255, 255, 255))
    if num:
        tb(s, SW - Inches(1.2), SH - Inches(0.45), Inches(1), Inches(0.35), str(len(prs.slides)), size=11, color=GRAY, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def pic(s, path, x, y, w=None, h=None):
    return s.shapes.add_picture(str(path), x, y, width=w, height=h)


def callout(s, x, y, w, h, text, size=17, fill=RGBColor(0xFF, 0xF4, 0xE5), color=RGBColor(0x7A, 0x4A, 0x00)):
    b = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h); b.fill.solid(); b.fill.fore_color.rgb = fill
    b.line.color.rgb = color; tf = b.text_frame; tf.word_wrap = True
    for i, line in enumerate(text if isinstance(text, list) else [text]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.color.rgb = color; r.font.name = "Calibri"
    return b


# 1 title
s = prs.slides.add_slide(BLANK)
bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, SW, SH); bg.fill.solid(); bg.fill.fore_color.rgb = NAVY; bg.line.fill.background()
tb(s, Inches(0.8), Inches(2.0), Inches(11.7), Inches(2), "Sınıf Dengesizliği Altında CTG Sinyallerinden Neonatal Asfiksi Tahmini "
   "ve Farklı Dengeleme Yöntemlerinin Karşılaştırılması", size=36, bold=True, color=RGBColor(255, 255, 255))
tb(s, Inches(0.8), Inches(4.4), Inches(11.7), Inches(1), "Deney tasarımı ve sonuçlar — danışman toplantısı", size=22,
   color=RGBColor(0xD0, 0xDC, 0xEA))
tb(s, Inches(0.8), Inches(5.6), Inches(11.7), Inches(0.6), "[Ad Soyad]  ·  [Tarih]", size=18, color=RGBColor(0xD0, 0xDC, 0xEA))
s.notes_slide.notes_text_frame.text = ("Açılış: 'Hocam, yöntemini birlikte belirlediğimiz deneyi baştan sona çalıştırdım. Önce ne "
                                       "yaptığımı 3-4 slaytta, sonra sonuçları, en sonda da sizin onayınız gereken kararları göstereceğim.'")

# 2 question
s = slide("Araştırma sorusu", "Soruyu tek cümleyle söyleyin, ardından iki alt soruyu. Hocanın aklında 'neyi test ettik' net kalsın.")
bullets(s, Inches(0.6), Inches(1.3), Inches(12), Inches(5), [
    "Doğum öncesi tek bir 30 dakikalık KTG kaydından (FHR + UC) neonatal asfiksi tahmin edilebilir mi?",
    "Asfiksi çok nadir (%0,72) — bu dengesizlik eğitimde nasıl ele alınmalı?",
    "  Karşılaştırılan stratejiler: Ağırlıklı BCE, Odak kaybı (focal loss), Dengeli örnekleme — hepsi standart BCE'ye karşı",
    "  Sentetik veri (SMOTE/ADASYN) kullanılmadı",
    "Bu karşılaştırma 5 farklı derin öğrenme mimarisinde tekrarlandı",
    "  1B-CNN, LSTM, BiLSTM, Transformer ve klinik değişkenli hibrit CNN–LSTM–Transformer (önerilen model)",
    "Ek soru: klinik değişkenler (yaş, gravida, parite, BKİ) modele katkı sağlıyor mu? (ablasyon)",
], size=21)

# 3 data
s = slide("Veri: JNU-CTG v1.0.0 (kamuya açık)",
          f"Vurgulanacak nokta: {N_POS} pozitif hastaya karşılık {th(N_PT - N_POS)} negatif hasta var. Her 138 hastadan yalnızca 1'i pozitif. "
          "Bu yüzden doğruluk (accuracy) anlamsız: herkese 'sağlıklı' diyen model %99,3 doğru olur. Etiketsiz 58 kayıt ve FHR'si tamamen "
          "boş 2 kayıt çıkarıldı.")
bullets(s, Inches(0.6), Inches(1.2), Inches(6.3), Inches(4), [
    f"{th(N_REC)} kayıt, {th(N_PT)} hasta (gebelik)",
    "Her kayıt: 30 dk, 4 Hz, 7.200 örnek; FHR + UC",
    "Sonuç: neonatal asfiksi (Apgar ≤ 7 + klinik bulgu)",
    "Hastaların %40,6'sının birden fazla kaydı var",
    "  → bölme hasta düzeyinde yapılmalı",
    "Klinik: anne yaşı, gravida, parite, BKİ",
    "  Gebelik haftası kullanılmadı (doğumda ölçülüyor)",
], size=19)
callout(s, Inches(7.2), Inches(1.4), Inches(5.6), Inches(2.6), [
    "Sınıf dengesizliği", f"{N_POS} asfiksi / {th(N_PT)} hasta", f"prevalans = %{tr(100 * PREV_RATE, 2)}  (≈ 1/138)"], size=24,
    fill=RGBColor(0xFB, 0xE9, 0xE9), color=RED)
pic(s, OUTD / "s_cohort.png", Inches(0.6), Inches(5.3), w=Inches(12.1))

# 4 workflow
s = slide("Deney tasarımı — iş akışı",
          "Bu slayt tüm yöntemin özeti. Soldan sağa anlatın: veri → ön işleme → hasta düzeyinde 5 kat → her katın içinde iç bölme, "
          "Optuna, eğitim, eşik → en son dış test. Kilit cümle: 'Test hastaları hiçbir karar için kullanılmadı; her hasta tam bir kez "
          "test edildi.'")
pic(s, FIG_TR / "fig1_workflow.png", Inches(0.4), Inches(1.15), w=Inches(12.5))
tb(s, Inches(0.5), Inches(6.75), Inches(12.3), Inches(0.5),
   f"Toplam {N_TRAIN} ağ eğitimi (125 Optuna denemesi + 105 nihai model) · {tr(GPU_H, 1)} GPU-saat · RTX 3060 Laptop", size=15, color=GRAY)

# 5 splitting
s = slide("Veri bölme: hasta düzeyinde iç içe çapraz doğrulama",
          "Neden: (1) aynı gebeliğin kayıtları hem eğitimde hem testte olursa sonuç şişer; (2) 91 pozitifle tek bir test kümesi ~18 pozitif "
          "içerir, çok oynak olur; (3) eşik ve hiperparametre seçimi test verisine dokunmamalı. Bölme tüm mimari ve kollar için aynı dosyadan "
          "okundu, yani karşılaştırmalar aynı hastalar üzerinde.")
pic(s, FIG_TR / "fig3_splitting.png", Inches(0.9), Inches(1.15), w=Inches(11.5))
tb(s, Inches(0.6), Inches(6.45), Inches(12.2), Inches(0.9),
   "İç eğitim: ağırlıklar, ön işleme istatistikleri  ·  İç doğrulama: erken durdurma, Optuna, eşik  ·  Dış test: yalnızca bir kez, en sonda",
   size=15, color=GRAY)

# 6 models + arms
s = slide("Modeller ve dengeleme kolları",
          "Önemli tasarım ilkesi: kollar arasında YALNIZCA kayıp fonksiyonu ya da örnekleme değişiyor. Hiperparametreler, başlangıç "
          "ağırlıkları, veri bölmesi aynı. Böylece fark çıkarsa dengeleme yöntemine atfedilebilir. Hiperparametreler BCE ile arandı ki hiçbir "
          "kol kayırılmasın.")
pic(s, FIG_TR / "fig4_architectures.png", Inches(0.3), Inches(1.1), w=Inches(8.4))
bullets(s, Inches(8.85), Inches(1.15), Inches(4.3), Inches(5.8), [
    "BCE — referans",
    "Ağırlıklı BCE",
    "  pozitife w₊ = N₋/N₊ ≈ 131–143",
    "Odak kaybı",
    "  γ = 2, zor örneklere odak",
    "Dengeli örnekleme",
    "  her epokta sınıflar %50–%50",
    "Her mimari × kol × kat için aynı hiperparametre, aynı tohum",
    "Hiperparametre: Optuna TPE, kat × mimari başına 5 deneme",
], size=17)

# 7 evaluation
s = slide("Nasıl değerlendirdik?",
          f"AP'nin şans düzeyi prevalanstır (%{tr(100 * PREV_RATE, 2)}), yani rastgele bir model AP ≈ {tr(PREV, 4)} alır. ROC-AUC'da ise şans "
          "düzeyi 0,5. Sonuçları okurken hep bu iki çizgiye göre okuyacağız. Prevalans tabanı: herkese aynı skoru veren 'bilgisiz' model.")
bullets(s, Inches(0.6), Inches(1.25), Inches(12.2), Inches(5.6), [
    "Birincil metrik: ortalama kesinlik (AP) — hasta düzeyinde",
    f"  nadir pozitiflere odaklanır; şans düzeyi = prevalans ≈ {tr(PREV, 4)}",
    "İkincil: ROC-AUC (şans = 0,5), Brier, kesinlik, duyarlılık, F1, 1.000 negatif başına yanlış alarm",
    "Eşik: iç doğrulamada F1'i en büyük yapan değer → test katına aynen uygulandı",
    "Kayıt olasılıkları hasta başına ortalandı; 5 katın tahminleri birleştirildi (her hasta bir kez)",
    "İstatistik: 15 önceden belirlenmiş karşılaştırma (5 mimari × 3 kol vs BCE)",
    f"  eşli tabakalı bootstrap ({th(P['n_boot'])}) ile %95 GA; eşli permütasyon testi ({th(P['n_perm'])}); Holm düzeltmesi",
    f"Kalibrasyon yapılmadı: sıralamayı (AP, AUC) değiştirmez; iç doğrulamada {VAL_POS_S} pozitif kalibrasyon için çok az",
], size=23)

# 8 main AP
s = slide("Ana sonuç: AP şans düzeyine çok yakın",
          f"En yüksek AP {ARCH_TR[best.arch].replace(chr(10), ' ')} + {ARM_TR[best.arm]}: {tr(best.AP, 4)}; şans düzeyi {tr(PREV, 4)}, yani "
          f"yaklaşık {tr(best.AP / PREV, 1)} kat. Diğer modellerin çoğu şans düzeyiyle aynı. Mutlak değer olarak bakınca 100 alarmda 1'den az "
          "doğru pozitif demek; klinik olarak kullanılabilir değil. Bunu açıkça söyleyin, saklamayın.")
pic(s, OUTD / "s_ap.png", Inches(0.4), Inches(1.1), w=Inches(8.6))
callout(s, Inches(9.2), Inches(1.4), Inches(3.8), Inches(4.6), [
    "Okuma", "",
    f"En iyi: hibrit + BCE", f"AP = {tr(best.AP, 4)}", f"≈ {tr(best.AP / PREV, 1)} × şans düzeyi", "",
    "Yalnızca sinyal kullanan 4 mimari şans düzeyine çok yakın"], size=17)

# 9 AUC
s = slide("ROC-AUC: hiçbir model rastgele tahminden belirgin biçimde ayrılmıyor",
          f"ROC-AUC değerleri {tr(auc.min(), 2)}–{tr(auc.max(), 2)} aralığında. Hoca 'model hiç öğrenmedi mi' diye sorarsa: Optuna "
          f"denemelerinde iç doğrulama AP'si (en iyi epokta) ortanca {tr(OPT.value.median(), 4)} idi; iç doğrulamada yalnızca "
          f"{VAL_POS_S} pozitif olduğu ve en iyi epok seçildiği için bu değer iyimser. Dış testte bu küçük üstünlük kayboldu; yani "
          "genellenebilir bir sinyal bulunamadı.")
pic(s, OUTD / "s_auc.png", Inches(0.6), Inches(1.15), w=Inches(12))
tb(s, Inches(0.6), Inches(6.7), Inches(12), Inches(0.5),
   f"Tüm 21 model: ROC-AUC {tr(auc.min(), 2)} – {tr(auc.max(), 2)}  ·  prevalans tabanı {tr(g('prevalence_baseline', '-', 'ROC_AUC'), 2)}",
   size=16, color=GRAY)

# 10 forest
s = slide("Dengeleme yöntemleri BCE'den farklı mı? (15 karşılaştırma)",
          f"Her satır bir karşılaştırma: nokta ΔAP, çizgi %95 GA. Hemen hepsinin GA'sı 0'ı kesiyor. Holm düzeltmesinden sonra anlamlı "
          f"karşılaştırma sayısı: {n_sig}/15. Yorum: bu veride hiçbir dengeleme yöntemi AP'yi BCE'ye göre güvenilir biçimde iyileştirmedi. "
          "Bu bir 'null' sonuç ve yöntemsel olarak sağlam elde edildiği için raporlanabilir.")
pic(s, OUTD / "s_forest.png", Inches(0.3), Inches(1.05), h=Inches(6.2))
callout(s, Inches(9.9), Inches(1.5), Inches(3.2), Inches(3.4), [
    "Sonuç", "", f"Holm sonrası anlamlı: {n_sig} / 15", "", "Dengeleme, ayırt ediciliği iyileştirmedi"], size=18)

# 11 alarms
s = slide("Asıl etki: dengeleme alarm sayısını değiştiriyor, isabeti değil",
          "Dengeleme yöntemleri eşiği ve olasılık ölçeğini kaydırıyor: bazı kollar daha çok alarm verip daha çok pozitif yakalıyor (ör. odak "
          "kaybıyla LSTM), bazıları az alarm verip az yakalıyor. Ama noktalar kırmızı rastgele alarm çizgisinin çevresinde: alarm "
          "artınca yakalanan pozitif de aynı oranda artıyor. Bu da ayırt edicilik olmadığının başka bir göstergesi.")
pic(s, OUTD / "s_alarm.png", Inches(0.4), Inches(1.1), w=Inches(9.0))
bullets(s, Inches(9.6), Inches(1.4), Inches(3.5), Inches(5.3), [
    f"LSTM + odak kaybı: %{tr(100 * g('lstm', 'focal', 'recall'), 0)} duyarlılık, {th(g('lstm', 'focal', 'FA_per_1000_neg'))} yanlış alarm / 1.000",
    f"Hibrit + BCE: %{tr(100 * g('hybrid', 'bce', 'recall'), 0)} duyarlılık, {th(g('hybrid', 'bce', 'FA_per_1000_neg'))} yanlış alarm / 1.000",
    "Noktalar rastgele alarm çizgisinin yakınında",
], size=16)

# 12 ablation
s = slide("Klinik değişkenlerin katkısı (ablasyon)",
          f"Aynı hibrit model, aynı katlar, ikisi de BCE; tek fark klinik dal. ΔAP = {tr(abl.dAP, 4)}, %95 GA [{tr(abl.dAP_ci_low, 4)}; "
          f"{tr(abl.dAP_ci_high, 4)}], permütasyon p = {tr(abl.p_perm, 3)}. GA 0'ı kesmiyor ama permütasyon p'si sınırda (0,05'in hemen "
          "üstü). Dürüst ifade: 'klinik değişkenler lehine zayıf bir eğilim var; kesin bir kanıt değil.' En iyi modelin üstünlüğü büyük "
          "ölçüde klinik değişkenlerden geliyor gibi görünüyor, sinyalden değil.")
pic(s, OUTD / "s_ablation.png", Inches(0.4), Inches(1.15), w=Inches(8.6))
callout(s, Inches(9.2), Inches(1.4), Inches(3.9), Inches(4.4), [
    "Klinik girdi ekleyince", "", f"ΔAP = +{tr(abl.dAP, 4)}", f"%95 GA [{tr(abl.dAP_ci_low, 4)}; {tr(abl.dAP_ci_high, 4)}]",
    f"p = {tr(abl.p_perm, 3)} (sınırda)", "", "Zayıf eğilim; kesin kanıt değil"], size=17)

# 13 IG
share = IG.fhr_attr_share
s = slide("Açıklanabilirlik (Integrated Gradients)",
          f"{len(IG)} pozitif hastanın her biri için hibrit BCE modelinde IG hesaplandı. FHR kanalının toplam atıftaki payı ortanca "
          f"%{tr(100 * share.median(), 0)}. Model ayırt edici olmadığı için bu atıflar klinik bir örüntü olarak yorumlanmamalı; yalnızca "
          "betimsel. Hocaya: 'IG altyapısı hazır; ileride ayırt edici bir model elde edilirse aynı analiz anlamlı hale gelir.'")
pic(s, RUN / "figures" / "integrated_gradients.png", Inches(0.4), Inches(1.1), h=Inches(6.1))
bullets(s, Inches(6.9), Inches(1.4), Inches(6.1), Inches(5.3), [
    f"{len(IG)} pozitif hasta, hibrit + BCE modeli",
    f"FHR'nin toplam atıftaki payı: ortanca %{tr(100 * share.median(), 0)} (ÇAA %{tr(100 * share.quantile(.25), 0)}–%{tr(100 * share.quantile(.75), 0)})",
    "Kırmızı: logit'i artıran, mavi: azaltan örnekler",
    f"En etkili 1 dakikalık pencere 30 dakikaya dağılmış ({IG_TOP.nunique()} farklı dakika); tutarlı bir bölge yok",
    "Model ayırt edici olmadığından atıflar betimseldir",
], size=17)

# 14 conclusion
s = slide("Sonuç ve yorum",
          "Bu slaytta sonucun 'başarısızlık' değil, iyi tasarlanmış bir deneyin olumsuz bulgusu olduğunu vurgulayın. Sızıntı olmadan, hasta "
          "düzeyinde, önceden belirlenmiş istatistikle elde edildi. Literatürdeki çalışmalarla karşılaştırırken bölmenin kayıt mı hasta "
          "düzeyinde mi yapıldığına ve doğum öncesi mi doğum sırası KTG kullanıldığına bakmak tartışma bölümü için önemli olacak.")
bullets(s, Inches(0.6), Inches(1.25), Inches(12.2), Inches(5.6), [
    "Doğum öncesi tek bir 30 dk KTG kaydı, bu veri setinde neonatal asfiksiyi ayırt etmek için yeterli sinyal içermiyor",
    f"  ROC-AUC {tr(auc.min(), 2)}–{tr(auc.max(), 2)}; AP şans düzeyine yakın",
    f"Dengeleme yöntemleri (ağırlıklı BCE, odak kaybı, dengeli örnekleme) AP'yi iyileştirmedi — Holm sonrası {n_sig}/15 anlamlı",
    "  Esas etkileri eşik/alarm sayısını kaydırmak; ayırt ediciliği değiştirmiyorlar",
    "Klinik değişkenler lehine zayıf, sınırda bir eğilim var",
    "Bulgu yöntemsel olarak sağlam: hasta düzeyinde bölme, sızıntı yok, önceden belirlenmiş testler",
    f"Olası açıklamalar (hipotez): kayıtlar doğumdan 1–2 hafta önce alınmış; asfiksiye yol açan olaylar sonradan gelişmiş olabilir; çok az pozitif ({N_POS})",
], size=23)

# 15 limitations
s = slide("Sınırlılıklar",
          "Sınırlılıkları kendiniz söyleyin; hoca sormadan söylemek güven verir.")
bullets(s, Inches(0.6), Inches(1.25), Inches(12.2), Inches(5.6), [
    "Tek merkez, tek veri seti; dış doğrulama yok",
    "Yalnızca 91 pozitif hasta → güven aralıkları geniş",
    "Optuna bütçesi düşük (kat × mimari başına 5 deneme); çapraz doğrulama tek kez (tek tohum)",
    "Literatürdeki en güçlü yöntem aynı bölmelerde yeniden uygulanmadı",
    "BKİ'de akla yatkın olmayan değerler (> 1.000 kg/m²) kırpmadan sonra kısmen kaldı",
    "Veri setinin README'sindeki dosya adı açıklaması veriyle uyuşmuyor (hasta kimliği metadata'dan alındı)",
], size=23)

# 16 decisions
s = slide("Onayınızı istediğim kararlar",
          "Bunlar kodda sabitlenmiş ama tez/makale için hocanın onayını alması gereken tasarım kararları. Her biri için 'neden böyle "
          "seçtim' cevabı hazır olsun (yöntem belgesinde yazıyor).")
bullets(s, Inches(0.6), Inches(1.25), Inches(12.2), Inches(5.6), [
    "İç bölme: tekrarlı iç çapraz doğrulama yerine tek 80/20 bölme (hesaplama maliyeti)",
    "FHR boşlukları: üst sınırsız doğrusal interpolasyon + ayrı eksiklik maskesi kanalı",
    "Odak kaybında γ = 2 (literatür varsayılanı), α kullanılmadı",
    "Klinik değişkenlerde %0,5–%99,5 yüzdelik kırpma",
    "En fazla 30 epok, sabır 5 (iç doğrulama AP'si)",
    "Birincil metrik AP; kalibrasyon uygulanmaması",
    "Sonucun 'null result' olarak raporlanması",
], size=23)

# 17 next steps
s = slide("Önerilen sonraki adımlar",
          "Hocaya seçenek sunun, karar onda olsun. Hangisini seçerse yöntem belgesi ve kod buna göre güncellenebilir.")
bullets(s, Inches(0.6), Inches(1.25), Inches(12.2), Inches(5.6), [
    "Literatürdeki en güçlü KTG yöntemini aynı bölmelerde yeniden uygulamak (karşılaştırma tabanı)",
    "Optuna bütçesini artırmak ve çapraz doğrulamayı farklı tohumlarla tekrarlamak",
    "Doğuma en yakın kaydı kullanmak / hastanın tüm kayıtlarını birlikte modellemek",
    "Klinik değişkenlerle klasik bir model (lojistik regresyon) kurmak: klinik katkının sağlamasını yapmak",
    "Sonucu makalede 'olumsuz bulgu' olarak, yöntemsel titizliği öne çıkararak yazmak",
    "Yöntem bölümü hazır: Yontem_Bolumu_JNU_CTG_TR.docx (Türkçe) ve İngilizcesi",
], size=23)

prs.save(OUT)
print("saved", OUT, len(prs.slides), "slides; sig =", n_sig, "best", best.arch, best.arm, best.AP)
