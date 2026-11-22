from pathlib import Path

_src = (Path(__file__).parent / "_build_methods_docx.py").read_text(encoding="utf-8")
_header = _src.split("# ================================================================== 3. Materials and Methods")[0]
for _a, _b in [
    ('FIG = RUN / "figures" / "methods"', 'FIG = RUN / "figures" / "methods_tr"'),
    ('OUT = HERE / "Yontem_Bolumu_JNU_CTG.docx"', 'OUT = HERE / "Yontem_Bolumu_JNU_CTG_TR.docx"'),
    ('(?:Fig|Table)', '(?:Şekil|Tablo)'),
]:
    assert _a in _header, _a
    _header = _header.replace(_a, _b)
exec(compile(_header, "_build_methods_docx.py", "exec"))

REPO = "https://github.com/atillamrcmk/jnu_ctg_working"


def fmt(v):
    return f"{int(v):,}".replace(",", ".")


def dc(x, n=1):
    return f"{x:.{n}f}".replace(".", ",")


def tr_num(s):
    return str(s).replace(",", "§").replace(".", ",").replace("§", ".")


rng = lambda s: fmt(s.min()) if s.min() == s.max() else f"{fmt(s.min())}–{fmt(s.max())}"
r1 = lambda a: dc(min(a)) if dc(min(a)) == dc(max(a)) else f"{dc(min(a))}–{dc(max(a))}"
prev_pct = dc(100 * N_POSPT / N_PT, 2)

# ================================================================== 3. Materyal ve Yöntem
h2("3. Materyal ve Yöntem")
para("Bu çalışma, kamuya açık bir veri seti üzerinde yürütülen geriye dönük bir modelleme çalışmasıdır. Tek bir 30 dakikalık doğum "
     "öncesi kardiyotokografi (KTG) kaydından neonatal asfiksiyi tahmin etmek için beş derin öğrenme mimarisi eğitildi ve her "
     "mimarinin içinde üç sınıf dengesizliği stratejisi—ağırlıklı ikili çapraz entropi (WBCE), odak kaybı (focal loss) ve hasta "
     "düzeyinde dengeli örnekleme—standart ikili çapraz entropi (BCE) ile karşılaştırıldı. Modeller hasta düzeyinde, tabakalı beş "
     "katlı çapraz doğrulama ile geliştirildi ve değerlendirildi; her katta ön işleme istatistikleri, hiperparametreler, erken "
     "durdurma ve karar eşiği yalnızca o katın eğitim hastalarından belirlendi, dışarıda tutulan kat ise test için bir kez kullanıldı. "
     "Protokolün tamamı (Tablo 4–7'deki tüm ayarlar) eğitim başlamadan önce kod içinde sabitlendi. İş akışı Şekil 1'de özetlenmiştir.")
landscape_figure(FIG / "fig1_workflow.png",
       "Şekil 1. Çalışmanın iş akışı. Veri soldan sağa akar. Kesikli çerçeve içindeki adımlar beş dış katın her biri için yalnızca o "
       "katın geliştirme hastaları kullanılarak bağımsız biçimde tekrarlandı; dış test katına (kırmızı) ancak model, ön işleme "
       "istatistikleri ve eşik dondurulduktan sonra erişildi. Ardından tüm katların kat dışı tahminleri birleştirildi; böylece her "
       "hasta tam olarak bir kez değerlendirildi. BCE, ikili çapraz entropi; AP, ortalama kesinlik; TPE, ağaç yapılı Parzen kestiricisi.")

# ------------------------------------------------------------------ 3.1
h3("3.1 Veri Seti")
para("Çalışmada Jinan Üniversitesi Birinci Bağlı Hastanesi (Guangzhou, Çin) tarafından Creative Commons Atıf 4.0 (CC BY 4.0) lisansıyla "
     "yayımlanan JNU-CTG veri setinin 1.0.0 sürümü kullanıldı [[DOI / erişim adresi eklenecek: sürümün README dosyasında yer tutucu "
     "bulunmaktadır; önceki protokolde 10.5281/zenodo.21800730 kaydedilmişti]]. Veri seti, rutin doğum öncesi izlem sırasında, tipik "
     "olarak doğumdan 1–2 hafta önce, ticari fetal monitörlerle (LM-F0, LM-F1B, LM-F3, LM-F5) alınmış 12.606 gebeliğe (gebelik başına "
     "bir anonim `patient_id`) ait 20.769 KTG kaydı içerir. Fetal kalp hızı (FHR) harici Doppler ultrasonla, uterus kasılmaları (UC) "
     "harici tokodinamometriyle kaydedilmiştir. Her kayıt 4 Hz'de örneklenmiş kesintisiz 30 dakikalık bir bölümdür (kanal başına 7.200 "
     "örnek; FHR dakikada atım, UC keyfî birim cinsinden) ve kayıt başına bir CSV dosyası olarak (`waveforms/csv_raw_7200/`) sunulur; "
     "eksik ya da geçersiz örnekler 0 olarak kodlanmıştır. Klinik ve sonuç değişkenleri `metadata.csv` dosyasında (kayıt başına bir "
     "satır) yer alır. Veri toplama dönemi veri setinin belgelerinde belirtilmemiştir.")
para("Sonuç değişkeni, sağlandığı biçimiyle kullanılan ikili `neonatal_asphyxia` değişkeniydi. Veri tanımına göre neonatal asfiksi, "
     "doğumdan sonra Çin Tıp Birliği Perinatal Tıp Şubesi kılavuzuna göre tanılanmıştır: 1. ya da 5. dakika Apgar skorunun ≤ 7 olması "
     "ve buna solunum depresyonunun klinik bulgularının ya da pozitif basınçlı ventilasyon gereksiniminin eşlik etmesi. Tüm girdiler "
     "doğumdan önce kaydedildiği ve sonuç doğumdan sonra belirlendiği için hiçbir model girdisi sonuca ilişkin bilgi içeremezdi. "
     "Analiz birimi hasta (gebelik) idi; bir hastanın birden fazla kaydı olabiliyordu ve bu kayıtların hepsi aynı sonuç etiketini "
     "taşıyordu.")
para(f"Dalga biçimi dosyası okunabilen, `FHR,UC` başlığını, tam 7.200 satırı ve yalnızca sonlu değerleri içeren kayıtlar çalışmaya "
     f"alındı. Şu kayıtlar dışlandı: (i) sonuç etiketi eksik olanlar ({miss_target_rec} kayıt, {miss_target_pts} hasta) ve (ii) FHR "
     f"kanalında hiç geçerli örnek bulunmayanlar ({no_fhr_rec} kayıt). Nihai kohort {fmt(N_PT)} hastaya ait {fmt(N_REC)} kayıttan "
     f"oluştu; bu hastaların {N_POSPT}'inde (%{prev_pct}) neonatal asfiksi vardı ({N_POSREC} pozitif kayıt). Tablo 1 her adımdan "
     f"sonra kalan kayıt ve hasta sayılarını, Tablo 2 ise sonuca göre hasta özelliklerini göstermektedir.")
para("Modellemeden önce kayıt kimliklerinin benzersiz olduğu, her metadata satırının tam olarak bir dalga biçimi dosyasıyla eşleştiği ve "
     "hiçbir hastanın kayıtları arasında çelişen sonuç etiketi bulunmadığı doğrulandı (üçü de sağlandı). Veri setinin README dosyası "
     "dalga biçimi dosya adlarının `patient_id` ile başladığını belirtmektedir; kullanılan sürümde durum böyle değildi (%0 uyum). Bu "
     "nedenle hastalar yalnızca `metadata.csv` dosyasındaki `patient_id` sütunuyla tanımlandı ve her dosya adı önekinin tek bir hastaya "
     "ait olduğu doğrulandı; böylece hasta düzeyinde gruplama dosya adlandırması nedeniyle bozulamazdı.")
para("Veri tanımı, Jinan Üniversitesi Birinci Bağlı Hastanesi Kurumsal İnceleme Kurulu onayını (onay no. JNUKY-2022-018) ve tamamen "
     "anonimleştirilmiş kayıtların geriye dönük kullanımı nedeniyle bilgilendirilmiş onamdan feragat edildiğini bildirmektedir. Bu "
     "ikincil analizde yalnızca kamuya açık, anonimleştirilmiş sürüm kullanıldı [[kurumunuzun etik muafiyet beyanı isteyip istemediğini "
     "doğrulayın]].")
flow_tab = pd.DataFrame({
    "Adım": ["1. metadata.csv içindeki tüm satırlar", "2. Okunabilir bir dalga biçimi dosyasıyla eşleşen",
             "3. Sonuç etiketi mevcut", "4. FHR kanalı tamamen eksik olmayan (nihai kohort)"],
    "Kayıt": [fmt(v) for v in FLOW.kayit], "Hasta": [fmt(v) for v in FLOW.hasta],
    "Pozitif kayıt": [fmt(v) for v in FLOW.pozitif_kayit], "Pozitif hasta": [fmt(v) for v in FLOW.pozitif_hasta]})
table(flow_tab, "Tablo 1. Kohort seçimi. Her dahil etme ya da dışlama adımından sonra kalan sayılar.", col_w=[3.2, 1, 1, 1.1, 1.1])
desc_rows = {"Patients, n": "Hasta, n", "Recordings, n": "Kayıt, n", "Recordings per patient": "Hasta başına kayıt",
             "Maternal age, years": "Anne yaşı, yıl", "Gravidity": "Gravida", "Parity": "Parite", "BMI, kg/m²": "BKİ, kg/m²",
             "BMI missing, % of patients": "BKİ eksik, hastaların %'si",
             "FHR samples missing, % per recording": "Eksik FHR örneği, kayıt başına %",
             "UC samples equal to 0, % per recording": "0'a eşit UC örneği, kayıt başına %"}
desc_tr = DESC.copy()
desc_tr["Characteristic"] = desc_tr["Characteristic"].map(desc_rows)
for c in ["All", "Asphyxia", "No asphyxia"]:
    desc_tr[c] = desc_tr[c].map(tr_num)
desc_tr.columns = ["Özellik", "Tümü", "Asfiksi", "Asfiksi yok"]
table(desc_tr, "Tablo 2. Nihai kohortun sonuca göre özellikleri.", col_w=[2.6, 1.4, 1.4, 1.4],
      notes="Aksi belirtilmedikçe değerler ortanca [çeyrekler arası aralık] olarak verilmiştir. Klinik değişkenler her hastanın ilk "
            "kaydından alınmış, sinyal kalitesi değişkenleri tüm kayıtlar üzerinden hesaplanmıştır. BKİ akla yatkın olmayan değerler "
            "içerdiği için (en büyük değer > 1.000 kg/m²) ortanca raporlanmıştır. Gebelik haftası doğumda kaydedildiği için yordayıcı "
            "olarak gösterilmemiştir (Bölüm 3.2).")

# ------------------------------------------------------------------ 3.2
h3("3.2 Veri Ön İşleme")
para("Ön işleme aşağıdaki sırayla uygulandı. 1–3. adımlar her kayda tek başına uygulanır ve diğer kayıtlardan ya da sonuçtan bilgi "
     "kullanmaz; 4–5. adımlar istatistik kestirdiği için her dış katta yalnızca iç eğitim kayıtları üzerinde ayrı ayrı öğrenildi "
     "(Bölüm 3.3) ve iç doğrulama ile dış test kayıtlarına değiştirilmeden uygulandı. Şekil 2, 1–3. adımları tek bir kayıt üzerinde "
     "göstermektedir.")
bullets([
    f"**Adım 1 – Eksik FHR örnekleri.** 0 bpm'ye eşit FHR değerleri fizyolojik olarak olanaksız olduğundan eksik kabul edildi. Herhangi "
    f"bir tamamlama yapılmadan önce ikili bir maske $m_t$ (1 = eksik) saklandı. Hiç geçerli FHR örneği olmayan kayıtlar dışlandı "
    f"({no_fhr_rec} kayıt; Tablo 1). Kalan kayıtlara asgari bir sinyal kalitesi eşiği uygulanmadı; böylece kohort doğrulanmamış bir "
    f"kalite kuralıyla değiştirilmedi, bunun yerine eksiklik bilgisi modellere verildi (adım 3).",
    "**Adım 2 – İnterpolasyon.** Eksik FHR örnekleri, örnek indeksi üzerinde en yakın gözlenen örnekler arasında doğrusal interpolasyonla "
    "dolduruldu; kaydın başındaki ya da sonundaki eksik örnekler en yakın gözlenen örneğin değerini aldı. En uzun boşluk süresi için "
    "bir sınır konmadı. İnterpolasyon, ağların gerektirdiği 7.200 örneklik sabit uzunluğu kayıt atmadan korur.",
    "**Adım 3 – Girdi tensörü.** Her kayıt 3 × 7.200 boyutlu bir dizi olarak temsil edildi: interpolasyonlu FHR, UC ve eksiklik maskesi. "
    "Veri tanımı 0 değerindeki bir UC'nin gerçek sıfır genlikli bir okuma olabileceğini belirttiği ve iki durumu ayıran bir kural "
    "bulunmadığı için UC'deki 0 değerleri değer olarak korundu. Filtreleme, artefakt giderme, yeniden örnekleme ya da sinyal düzeyinde "
    "aykırı değer temizliği yapılmadı; zamansal alt örnekleme yalnızca ağların içinde gerçekleşti (Bölüm 3.4).",
    f"**Adım 4 – Sinyal ölçekleme (iç eğitim kayıtlarında öğrenildi).** FHR, iç eğitim kayıtlarının *gözlenen* (interpolasyonla "
    f"doldurulmamış) FHR örneklerinin ortalaması ve standart sapması kullanılarak Denklem (1)'deki gibi standartlaştırıldı; UC aynı "
    f"kayıtların tüm UC örneklerinin ortalaması ve standart sapmasıyla standartlaştırıldı; maske ölçeklenmedi. Beş kat boyunca öğrenilen "
    f"ortalamalar (standart sapmalar) FHR için {r1(fhr_mu)} ({r1(fhr_sd)}) bpm, UC için {r1(uc_mu)} ({r1(uc_sd)}) keyfî birimdi.",
])
equation(r"\tilde{x}_t=\frac{x_t-\mu_{\text{eğitim}}}{\sigma_{\text{eğitim}}}")
bullets([
    f"**Adım 5 – Klinik değişkenler (yalnızca çok modlu model; iç eğitim kayıtlarında öğrenildi).** Doğum öncesi kayıt anında bilinen dört "
    f"değişken kullanıldı: anne yaşı, gravida, parite ve beden kitle indeksi (BKİ). Eksik değerler BKİ dışında nadirdi (BKİ için "
    f"kayıtların %{dc(100 * bmi_miss_rec / N_REC)}'i; diğerleri için < %0,1). Her değişken (a) veri girişi hatalarının etkisini "
    f"sınırlamak için iç eğitim verisinin 0,5. ve 99,5. yüzdeliklerine kırpıldı, (b) iç eğitim ortancasıyla tamamlandı, (c) ikili bir "
    f"eksiklik göstergesiyle birlikte verildi ve (d) iç eğitim ortalaması ve standart sapmasıyla standartlaştırıldı; böylece 8 klinik "
    f"girdi elde edildi. Öğrenilen kırpma sınırları anne yaşı için {lo[:,0].min():.0f}–{hi[:,0].max():.0f} yıl, gravida için "
    f"{lo[:,1].min():.0f}–{hi[:,1].max():.0f}, parite için {lo[:,2].min():.0f}–{hi[:,2].max():.0f} ve BKİ için alt sınır "
    f"{dc(lo[:,3].min())}–{dc(lo[:,3].max())}, üst sınır {hi[:,3].min():.0f}–{hi[:,3].max():.0f} kg/m² idi; dolayısıyla bu üst "
    f"sınırların altında kalan akla yatkın olmayan BKİ değerleri veride kaldı ve elle düzeltme yapılmadı.",
    "**Dışlanan değişkenler.** Veri tanımı gebelik haftasını doğumdaki gebelik haftası olarak tanımladığından ve bu bilgi kayıt anında "
    "bilinmediğinden gebelik haftası kullanılmadı. Apgar skorları, FIGO sınıflamaları, doğum ağırlığı, doğum şekli, travay, plasenta, "
    "perine ve yenidoğan değişkenleri ile sürümle birlikte gelen hazır öznitelik kümeleri (`F_*`, `U_*`, `FU_*`, `NetFea_*`) doğumda "
    "ya da doğumdan sonra ölçüldükleri ya da nasıl türetildikleri doğrulanamadığı için kullanılmadı.",
    "**Yinelenen kayıtlar ve kodlama.** Yinelenen kayıt kimliği ve kategorik girdi bulunmadığından kodlama gerekmedi.",
    "**Sınıf dengesizliği.** Veri setinin kendisi yeniden örneklenmedi ve sentetik örnek (ör. SMOTE ya da ADASYN) üretilmedi: yalnızca "
    f"{N_POSPT} pozitif hasta varken sentetik KTG sinyalleri gerçekçi olmayabilir ve hasta düzeyinde ayrımı zorlaştırırdı. Dengesizlik "
    "yalnızca eğitim sırasında, iç eğitim verisi üzerinde ele alındı (Bölüm 3.4); doğrulama ve test kümeleri her zaman doğal "
    "prevalanslarını korudu.",
])
figure(FIG / "fig2_preprocessing.png",
       "Şekil 2. Kohorttan bir kayıt için sinyal ön işleme (kayıt 10003_1_210208000001, FHR'nin %22,7'si eksik). (a) Eksik örnekleri 0 "
       "olarak saklanmış ham FHR. (b) Doğrusal interpolasyon sonrası FHR; gölgeli alanlar interpolasyonla dolduruldu. (c) Ayrı bir girdi "
       "kanalı olarak verilen eksiklik maskesi. (d) Ham UC. (b) ve (d) kanalları ağlara girmeden önce kata özgü iç eğitim istatistikleriyle "
       "z-skora dönüştürüldü.")

# ------------------------------------------------------------------ 3.3
h3("3.3 Veri Bölme ve Doğrulama")
para(f"İç içe, hasta düzeyinde gruplanmış, tabakalı çapraz doğrulama kullanıldı (Şekil 3). Bu tasarımı verinin üç özelliği belirledi. "
     f"Birincisi, hastaların %{dc(multi_rec_pct)}'inin birden fazla kaydı vardı; kayıt düzeyinde bölme, aynı gebeliğin kayıtlarını hem "
     f"eğitim hem test kümesine yerleştirirdi. İkincisi, yalnızca {N_POSPT} pozitif hasta varken tek bir ayrık test kümesi yaklaşık 18 "
     "pozitif içerirdi ve kestirimi o kümeye hangi hastaların düştüğüne güçlü biçimde bağlı olurdu; çapraz doğrulama ise her hastayı tam "
     "olarak bir kez test eder. Üçüncüsü, erken durdurma, hiperparametre araması ve eşik seçimi için ayrı bir iç doğrulama kümesi gerekiyordu; "
     "böylece bu kararların hiçbiri dış test hastalarını kullanamazdı.")
para("**Dış döngü.** Bir hasta tablosu oluşturuldu (hasta başına bir satır, etiket = hastanın sonucu), `patient_id`'ye göre sıralandı ve "
     "hastalar scikit-learn `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` ile hasta etiketine göre tabakalanarak beş kata "
     "atandı. Bir hastanın tüm kayıtları hastayla birlikte hareket etti. k. dış yinelemede k. kat test kümesi, diğer dört kat ise "
     "geliştirme kümesi oldu.")
para("**İç bölme.** k. yinelemenin geliştirme hastaları, aynı hasta tablosu üzerinde `StratifiedKFold(n_splits=5, shuffle=True, "
     "random_state=42 + k)` yönteminin ilk bölmesi alınarak bir kez iç eğitim (%80) ve iç doğrulama (%20) kümelerine ayrıldı; bu bölme de "
     "tabakalı ve hasta düzeyindeydi. 230 ağ eğitiminin hesaplama maliyetini makul tutmak için tekrarlı iç çapraz doğrulama yerine tek bir "
     "iç bölme kullanıldı.")
para("**Her bölümün kullanımı.** İç eğitim kayıtları ağ ağırlıklarını, ön işleme istatistiklerini (Bölüm 3.2) ve WBCE'nin sınıf ağırlığını "
     "öğrenmek için kullanıldı. İç doğrulama hastaları erken durdurma, Optuna amaç fonksiyonu ve karar eşiğinin seçimi için kullanıldı. Dış "
     "test katı yalnızca bir kez, model, ön işleme istatistikleri ve eşik dondurulduktan sonra kullanıldı; model seçimi, erken durdurma, "
     "eşik seçimi ya da ön işleme için hiç kullanılmadı.")
para("**Denetimler.** Her dış kat için üç bölümün hasta düzeyinde ayrık olduğu, birlikte tüm hastaları kapsadığı, her birinin iki sınıfı da "
     "içerdiği ve beş test katının kohortu tam olarak paylaştırdığı programla doğrulandı. Hasta–bölüm ataması bir dosyaya kaydedildi "
     "(SHA-1 öneki `" + MAN["split_hash"] + "`) ve her mimari ile eğitim kolu için yeniden kullanıldı; böylece tüm karşılaştırmalar aynı "
     "hastalar üzerinde yapıldı. Tablo 3 her bölümün bileşimini vermektedir.")
ft = []
for k in range(5):
    row = [f"{k + 1}"]
    for role in ["inner_train", "inner_val", "test"]:
        r = FOLDS[(FOLDS.outer_fold == k) & (FOLDS.role == role)].iloc[0]
        row += [f"{fmt(r.hasta)} / {int(r.pozitif_hasta)}", fmt(r.kayit)]
    ft.append(row)
ft = pd.DataFrame(ft, columns=["Dış kat", "İç eğitim hasta / pozitif", "İç eğitim kayıt", "İç doğrulama hasta / pozitif",
                               "İç doğrulama kayıt", "Test hasta / pozitif", "Test kayıt"])
table(ft, "Tablo 3. Her dış kattaki bölümlerin bileşimi.", col_w=[0.8, 1.4, 1.1, 1.4, 1.1, 1.4, 1.1])
figure(FIG / "fig3_splitting.png",
       "Şekil 3. Hasta düzeyinde iç içe çapraz doğrulama. Her satır bir dış yinelemedir: bir kat (kırmızı) test kümesidir, kalan dört kat "
       "bir kez iç eğitim (yeşil, %80) ve iç doğrulama (turuncu, %20) hastalarına ayrılır. Sayılar hasta / pozitif hasta sayısını verir. "
       "Şekil şematiktir: hastalar katlara sonuç tabakaları içinde rastgele atanmıştır.")

# ------------------------------------------------------------------ 3.4
h3("3.4 Modeller ve Karşılaştırma Modelleri")
para("Tüm ağlar PyTorch ile gerçekleştirildi, Bölüm 3.2'deki 3 × 7.200 boyutlu girdiyi aldı ve kayıt başına bir logit üretti; tahmin "
     "edilen olasılık $p=\\sigma(\\text{logit})$ idi. Mimariler (Şekil 4), uzun bir fizyolojik zaman serisini modellemenin başlıca "
     "yollarını kapsayacak biçimde seçildi:")
bullets([
    "**Tek boyutlu evrişimli sinir ağı (1B-CNN)** – yerel dalga biçimi örüntülerini (ör. akselerasyonlar, deselerasyonlar, kısa dönem "
    "değişkenlik) konumlarından bağımsız olarak yakalar. Conv1d (çekirdek k, 'same' dolgu) → toplu normalleştirme → ReLU → maksimum "
    "havuzlama (4 kat) dizilişindeki F, F, 2F, 2F kanallı dört blok 7.200 örneği 28 adıma indirir; global ortalama ve global maksimum "
    "havuzlama birleştirilerek dropout ve doğrusal bir katmandan geçirilir.",
    "**Tek yönlü LSTM** – kaydı zaman sırasıyla okuyarak zamansal bağımlılıkları modeller. 30 dakikalık yinelemeli eğitimi uygulanabilir "
    "kılmak için girdi önce 8 kat ortalama havuzlanır (0,5 Hz, 900 adım); LSTM H birim ve L katmana sahiptir (L = 2 olduğunda katmanlar "
    "arası dropout). Son gizli durum, tüm gizli durumların ortalamasıyla birleştirilerek dropout ve doğrusal bir katmandan geçirilir.",
    "**Çift yönlü LSTM (BiLSTM)** – LSTM ile aynıdır ancak diziyi iki yönde okur; kaydın tamamı tahmin anında mevcut olduğu için bu "
    "mümkündür. Son ileri ve geri durumlar ile tüm durumların ortalaması birleştirilir.",
    "**Transformer kodlayıcı** – öz-dikkat ile uzun menzilli bağımlılıkları modeller. Adımlı bir evrişim (çekirdek = adım = 16 örnek, "
    "yani 4 sn) sinyali d genişliğinde 450 tokene gömer, sinüzoidal konum kodlamaları eklenir ve ön katman normalleştirmeli iki kodlayıcı "
    "katmanını (h başlık, ileri besleme genişliği 2d, dropout) ortalama havuzlama, katman normalleştirme, dropout ve doğrusal bir katman "
    "izler.",
    "**Çok modlu CNN–LSTM–Transformer (önerilen model)** – üç mekanizmayı ve klinik değişkenleri birleştirir. İki evrişim bloğu (F filtre, "
    "çekirdek k, 4 kat maksimum havuzlama) sinyali 450 adıma indirir; tek yönlü bir LSTM (H birim, L katman) diziyi modeller; d genişliğine "
    "doğrusal izdüşüm ve sinüzoidal konum kodlaması iki Transformer kodlayıcı katmanını (h başlık) besler; ortalama havuzlama ve katman "
    "normalleştirme sinyal gömmesini verir. 8 klinik girdi çok katmanlı bir algılayıcıdan (8 → 32 → 32, ReLU, dropout) geçer. İki gömme "
    "birleştirilir (geç füzyon) ve 64 ReLU birimli bir çıkış katmanı, dropout ve doğrusal çıkış katmanından geçirilir.",
])
para("Klinik değişkenler yalnızca çok modlu modele verildi; diğer dört mimari yalnızca sinyalleri kullandı. Üç referans model tanımlandı: "
     "(i) her test hastasına iç eğitim kümesinin hasta düzeyi prevalansına eşit sabit bir skor atayan ve dolayısıyla ayırt edicilik "
     "içermeyen bir **prevalans tabanı**; (ii) her mimari için, dengesizlik stratejilerinin kendisiyle karşılaştırıldığı **kendi BCE "
     "modeli**; ve (iii) klinik girdilerin katkısını ayırmak için aynı katlarda klinik dalı çıkarılarak BCE ile eğitilen çok modlu model "
     "olan **klinik ablasyon**. [[Literatürdeki en güçlü yöntem: eklenecek — adı, kaynağı ve aynı bölmeler üzerinde yeniden uygulanıp "
     "uygulanmadığı. Bu deneyde yayımlanmış bir KTG modeli yeniden uygulanmamıştır.]]")
landscape_figure(FIG / "fig4_architectures.png",
       "Şekil 4. Ağ mimarileri. (a–d) Yalnızca sinyal kullanan modeller; (e) klinik dalın geç füzyonla eklendiği önerilen çok modlu model. "
       "Tensör boyutları kanal × zaman adımı ya da token × genişlik olarak verilmiştir. Ayarlanan büyüklükler (F, k, H, L, d, h, dropout) "
       "her kat için Tablo 6'da listelenmiştir.")

para("**Sınıf dengesizliği stratejileri (eğitim kolları).** Her mimari her dış katta her kol için bir kez olmak üzere dört kez eğitildi. "
     "Kollar *yalnızca* kayıp fonksiyonunda ya da eğitim kayıtlarının sunulma sırasında farklıydı; mimari, hiperparametreler, veri bölmesi, "
     "başlangıç ağırlıkları (aynı rastgele tohum), optimize edici ve erken durdurma kuralı aynıydı. $p_i$ tahmin edilen olasılık ve "
     "$y_i\\in\\{0,1\\}$, B boyutlu bir mini toplu işteki i. kaydın etiketi olmak üzere:")
bullets(["**BCE (referans)** – standart ikili çapraz entropi, Denklem (2)."])
equation(r"\mathcal{L}_{\text{BCE}}=-\frac{1}{B}\sum_{i=1}^{B}\left[y_i\log(p_i)+(1-y_i)\log(1-p_i)\right]")
bullets([f"**Ağırlıklı BCE (WBCE)** – pozitif kayıtlar, iç eğitim kümesindeki negatif kayıtların pozitif kayıtlara oranı olan "
         f"$w_{{+}}=N_{{-}}/N_{{+}}$ ağırlığını alır (Denklem 3); bu oran katlar arasında {dc(min(pw))} ile {dc(max(pw))} arasında değişti."])
equation(r"\mathcal{L}_{\text{WBCE}}=-\frac{1}{B}\sum_{i=1}^{B}\left[w_{+}y_i\log(p_i)+(1-y_i)\log(1-p_i)\right]")
bullets(["**Odak kaybı (focal loss)** – kolay, doğru sınıflanmış kayıtların ağırlığını azaltarak eğitimin zor kayıtlara odaklanmasını sağlar "
         "(Denklem 4); odaklama parametresi Lin ve ark. (2017) tarafından önerilen varsayılan değer olan $\\gamma=2$'dir ve "
         "$p_{t,i}=y_i p_i+(1-y_i)(1-p_i)$ doğru sınıfa atanan olasılıktır. Odaklama etkisinin, WBCE ile ayrıca sınanan sınıf "
         "ağırlıklandırmasıyla karışmaması için sınıf dengeleme katsayısı α kullanılmadı."])
equation(r"\mathcal{L}_{\text{FL}}=-\frac{1}{B}\sum_{i=1}^{B}\left(1-p_{t,i}\right)^{\gamma}\log(p_{t,i})")
bullets(["**Dengeli örnekleme + BCE** – kayıp Denklem (2)'dir, ancak her epokta eğitim kayıtları Denklem (5)'teki olasılıkla iadeli olarak "
         "çekildi (iç eğitim kaydı sayısı kadar çekiliş); burada $n_{j}$ j. hastanın kayıt sayısı, $\\mathcal{C}(y_i)$ ise aynı sınıftaki "
         "eğitim kayıtlarının kümesidir. Böylece beklenen değerde her sınıf çekilişlerin yarısını oluşturdu ve bir sınıf içinde her hasta, "
         "kayıt sayısından bağımsız olarak aynı toplam olasılığa sahip oldu."])
equation(r"\pi_i=\frac{1}{2}\cdot\frac{1/n_{j(i)}}{\sum_{l\in\mathcal{C}(y_i)}1/n_{j(l)}}")
arms = pd.DataFrame([
    ["BCE", "–", "Denklem (2)", "–", "Referans"],
    ["Ağırlıklı BCE", "Kayıp", "Denklem (3)", f"w₊ = N₋/N₊ ({dc(min(pw))}–{dc(max(pw))})", "Ters frekanslı sınıf ağırlığı"],
    ["Odak kaybı", "Kayıp", "Denklem (4)", "γ = 2, α yok", "Zor örnekleri vurgular"],
    ["Dengeli örnekleme", "Örnekleme", "Denklem (2), (5)", "sınıf başına %50; hasta başına eşit ağırlık", "Kaybı değiştirmeden dengeler"],
], columns=["Kol", "Ne değişir", "Tanım", "Parametreler", "Gerekçe"])
table(arms, "Tablo 4. Her mimari içinde karşılaştırılan eğitim kolları.", col_w=[1.2, 0.9, 1.1, 2.0, 1.9],
      notes="Tüm kollar BCE ile seçilen hiperparametreleri (Bölüm 3.5), aynı veriyi, aynı başlangıç ağırlıklarını ve aynı erken durdurma "
            "kuralını paylaşır. Doğrulama ve test verileri hiçbir zaman yeniden ağırlıklandırılmadı ya da yeniden örneklenmedi.")

# ------------------------------------------------------------------ 3.5
h3("3.5 Hiperparametre Optimizasyonu")
para(f"Hiperparametreler her dış kat ve mimari için ayrı ayrı, ağaç yapılı Parzen kestiricisi (TPE) örnekleyicisiyle Optuna "
     f"({ENV['optuna']}) kullanılarak ayarlandı. Her mimariye kat başına aynı bütçe olan {P['n_trials']} deneme verildi (toplam "
     f"{P['n_trials'] * 25} deneme); her çalışmanın ilk {P['tpe_startup']} denemesi rastgele, kalanları TPE ile örneklendi (örnekleyici "
     f"tohumu 42 + 100k + a; a = 0–4 mimarinin sırasıdır). Her deneme ağı iç eğitim kayıtları üzerinde BCE ile eğitti ve eğitim sırasında "
     f"iç doğrulama hastalarında ulaşılan en yüksek hasta düzeyi ortalama kesinlikle (AP; Bölüm 3.6) puanlandı; Optuna bu skoru "
     f"enbüyükledi. Arama herhangi bir dengesizlik stratejisini kayırmaması için yalnızca BCE kullandı; her kat ve mimari için en iyi "
     f"yapılandırma daha sonra donduruldu ve dört kolun tamamı ile klinik ablasyon için yeniden kullanıldı. Arama sırasında dış test "
     f"verisine hiç erişilmedi. Sonlu olmayan bir kayıpla biten denemeler başarısız olarak işaretlenip yenileriyle değiştirilecekti; böyle "
     f"{N_FAILED_TRIALS} deneme oldu. Tablo 5 arama uzayını ve sabit eğitim ayarlarını, Tablo 6 ise seçilen değerleri listeler.")
para(f"Tüm eğitimler (arama ve nihai) aynı prosedürü izledi. Parametreler, ayarlanan öğrenme hızı ve toplu iş boyutuyla AdamW (ağırlık "
     f"azaltma {tr_num(P['weight_decay'])}) kullanılarak, {tr_num(P['grad_clip'])} değerinde gradyan normu kırpma ve otomatik karma "
     f"duyarlıkla (dinamik kayıp ölçeklemeli float16) optimize edildi. Bir epok, iç eğitim kayıtlarının rastgele bir permütasyonu "
     f"(dengeli örneklemede ise Denklem 5'le örneklenen indeksler) üzerinden bir geçişti; ikiden az kayıt içeren son mini toplu iş atlandı. "
     f"Her epoktan sonra iç doğrulama hastalarında hasta düzeyi AP hesaplandı; eğitim, AP art arda {P['patience']} epok boyunca iyileşmediğinde "
     f"(en az {P['min_epochs']} epoktan sonra) ya da {P['max_epochs']} epokta durduruldu ve en iyi epokun ağırlıkları geri yüklendi.")
ss = pd.DataFrame([
    ["Öğrenme hızı", "1×10⁻⁴ – 3×10⁻³ (log-düzgün)", "tümü"],
    ["Toplu iş boyutu", "{32, 64, 128}", "tümü"],
    ["Dropout", "0,1 – 0,5 (düzgün)", "tümü"],
    ["Filtre sayısı F", "{32, 64, 128}", "1B-CNN, çok modlu"],
    ["Çekirdek boyutu k", "{3, 5, 7}", "1B-CNN, çok modlu"],
    ["LSTM gizli birim H", "{32, 64, 128}", "LSTM, BiLSTM, çok modlu"],
    ["LSTM katman sayısı L", "{1, 2}", "LSTM, BiLSTM, çok modlu"],
    ["Model genişliği d", "{64, 128}", "Transformer, çok modlu"],
    ["Dikkat başlığı h", "{2, 4, 8}", "Transformer, çok modlu"],
    ["*Sabit ayarlar*", "", ""],
    ["Optimize edici", f"AdamW, ağırlık azaltma {tr_num(P['weight_decay'])}", "tümü"],
    ["Gradyan kırpma", f"en büyük norm {tr_num(P['grad_clip'])}", "tümü"],
    ["Epok / erken durdurma", f"en fazla {P['max_epochs']}; iç doğrulama AP'sinde sabır {P['patience']} (en az {P['min_epochs']} epok)", "tümü"],
    ["Duyarlık", "karma (float16 autocast + gradyan ölçekleme)", "tümü"],
    ["Evrişim blokları / havuzlama", f"{P['cnn_blocks']} blok (CNN), {P['hybrid_cnn_blocks']} blok (çok modlu); maks. havuz {P['cnn_pool']}", "1B-CNN, çok modlu"],
    ["Yinelemeli girdi havuzlama", f"ortalama havuz {P['rnn_pool']} (900 adım)", "LSTM, BiLSTM"],
    ["Transformer", f"{P['transformer_layers']} ön-LN katman, ileri besleme {P['transformer_ff_mult']}d, yama {P['transformer_patch']} örnek", "Transformer, çok modlu"],
    ["Klinik MLP / füzyon çıkışı", f"{P['hybrid_clin_hidden']} birim / {P['fusion_hidden']} birim", "çok modlu"],
], columns=["Hiperparametre", "Arama uzayı ya da değer", "Uygulandığı model"])
table(ss, "Tablo 5. Hiperparametre arama uzayı ve sabit eğitim ayarları.", col_w=[1.8, 3.0, 1.6],
      notes=f"d, h'ye bölünebilmelidir; arama uzayındaki her kombinasyon bunu sağlar. Arama bütçesi: kat ve mimari başına {P['n_trials']} "
            f"deneme, {P['tpe_startup']} rastgele başlangıç denemeli TPE.")


SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci_tr(v):
    m, e = f"{v:.2e}".split("e")
    return f"{dc(float(m), 2)}×10{str(int(e)).translate(SUP)}"


arch_tr = {"cnn": "1B-CNN", "lstm": "LSTM", "transformer": "Transformer", "bilstm": "BiLSTM", "hybrid": "Çok modlu"}
sel = SEL.copy()
na = lambda v: "–" if pd.isna(v) else int(v)
sel_tab = pd.DataFrame({
    "Kat": sel.kat + 1, "Mimari": sel.mimari.map(arch_tr),
    "ÖH": sel.lr.map(sci_tr), "Toplu iş": sel.batch_size.astype(int), "Dropout": sel.dropout.map(lambda v: dc(v, 2)),
    "F": sel.filters.map(na), "k": sel.kernel.map(na), "H": sel.hidden.map(na), "L": sel.layers.map(na),
    "d": sel.d_model.map(na), "h": sel.heads.map(na),
})
table(sel_tab, "Tablo 6. Her dış kat ve mimari için iç doğrulama kümesinde seçilen ve dört eğitim kolunun tamamında kullanılan "
               "hiperparametreler.", col_w=[0.6, 1.4, 1.1, 0.8, 0.9, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5], fs=8,
      notes="ÖH, öğrenme hızı; F, filtre; k, çekirdek boyutu; H, LSTM gizli birim; L, LSTM katmanı; d, model genişliği; h, dikkat başlığı; "
            "–, mimari için geçerli değil.")

# ------------------------------------------------------------------ 3.6
h3("3.6 Değerlendirme Metrikleri")
para("Her ağ her kayıt için bir olasılık üretti. Sonuç hasta başına tanımlandığından kayıt olasılıklarının ortalaması alınarak hasta "
     "düzeyinde bir skor elde edildi (Denklem 6; $n_j$, j. hastanın kayıt sayısıdır). Tüm metrikler hasta düzeyinde hesaplandı.")
equation(r"\hat{p}_j=\frac{1}{n_j}\sum_{r=1}^{n_j}p_{j,r}")
para("**Birincil metrik – ortalama kesinlik (AP).** AP, kesinlik–duyarlılık eğrisini her eşikteki kesinliğin ($P_k$) duyarlılıktaki "
     "artışla ($R_k$) ağırlıklandırılmasıyla özetler (Denklem 7) ve scikit-learn `average_precision_score` ile hesaplandı (basamaklı "
     "toplam; yamuk interpolasyonu değil). AP seçildi, çünkü nadir pozitif hastaların negatiflerin üzerinde ne kadar iyi sıralandığına "
     f"odaklanır ve şans düzeyi değeri prevalansa eşittir (burada yaklaşık %{prev_pct}); bu nedenle küçük kazançlar görünür olur. ROC-AUC "
     "ise çok sayıdaki negatif hasta tarafından baskılanır ve az sayıda pozitif bulunduğunda bile olumlu görünebilir.")
equation(r"\text{AP}=\sum_{k}\left(R_k-R_{k-1}\right)P_k")
para("**İkincil metrikler.** ROC eğrisi altındaki alan (ROC-AUC, Denklem 8) literatürle karşılaştırılabilirlik için raporlandı; rastgele "
     "seçilen bir pozitif hastanın rastgele seçilen bir negatif hastadan daha yüksek skor alma olasılığıdır (0,5 = ayırt edicilik yok). "
     "Brier skoru (Denklem 9) tahmin edilen olasılıkların genel doğruluğunu ölçer ve dolayısıyla hem ayırt ediciliği hem kalibrasyonu "
     "yansıtır.")
equation(r"\text{ROC-AUC}=\frac{1}{N_{+}N_{-}}\sum_{a\in\mathcal{P}}\sum_{b\in\mathcal{N}}\left[I\left(\hat{p}_a>\hat{p}_b\right)+\frac{1}{2}I\left(\hat{p}_a=\hat{p}_b\right)\right]")
equation(r"\text{BS}=\frac{1}{N}\sum_{j=1}^{N}\left(\hat{p}_j-y_j\right)^{2}")
para("**Eşiğe bağlı metrikler.** $\\hat{p}_j\\ge\\tau$ olduğunda hasta pozitif olarak sınıflandı. Her kat, mimari ve kol için τ eşiği iç "
     "doğrulama hastalarında tüm farklı skor değerleri arasından F1'i enbüyükleyen değer olarak seçildi (eşitlikte en yüksek eşik, yani en "
     "az alarm alındı) ve dış test katına değiştirilmeden uygulandı. Kesinlik, duyarlılık, F1 (Denklem 10) ve 1.000 negatif hasta başına "
     "yanlış alarm sayısı (Denklem 11) ortaya çıkan karışıklık matrisinden hesaplandı; sonuncusu alarm yükünü klinik olarak yorumlanabilir "
     "biçimde ifade eder. Herkese 'asfiksi yok' diyen bir model %99'un üzerinde doğruluk elde edeceğinden doğruluk (accuracy) kullanılmadı.")
equation(r"\text{Kesinlik}=\frac{TP}{TP+FP},\text{      Duyarlılık}=\frac{TP}{TP+FN},\text{      }F_1=\frac{2TP}{2TP+FP+FN}")
equation(r"\text{YA}_{1000}=1000\cdot\frac{FP}{FP+TN}")
para(f"**Birleştirme.** Birincil kestirimler birleştirilmiş kat dışı tahminler üzerinde hesaplandı: {fmt(N_PT)} hastanın her biri, test "
     "hastası olduğu katın modeli (ve eşiği) ile puanlanarak tam olarak bir kez yer aldı. Kat bazındaki değerler (beş kat üzerinde "
     "ortalama ± standart sapma) ikincil bir özet olarak ayrıca hesaplandı. Prevalans tabanı da aynı biçimde değerlendirildi.")
para("**Kalibrasyon.** Üç nedenle sonradan kalibrasyon (ör. Platt ölçekleme ya da izotonik regresyon) uygulanmadı. (i) Bu yöntemler "
     "monotondur ve hastaların sırasını değiştirmez; dolayısıyla AP ve ROC-AUC etkilenmezdi. (ii) Her iç doğrulama kümesi yalnızca "
     f"{rng(va.pozitif_hasta)} pozitif hasta içeriyordu; bu, kararlı bir kalibrasyon eşlemesi kestirmek için çok azdır ve ayrı bir "
     "kalibrasyon kümesi ayırmak eğitimden pozitif hasta eksiltirdi. (iii) Sınıflandırma kararları doğrudan doğrulama verisinde seçilen "
     "bir eşikle verildi ve bu kalibre edilmiş olasılık gerektirmez. Bu nedenle Brier skorları kalibre edilmemiş model çıktılarına aittir; "
     "WBCE, odak kaybı ve dengeli örneklemenin olasılıkları tasarımları gereği yukarı kaydırması beklenir.")

# ------------------------------------------------------------------ 3.7
h3("3.7 İstatistiksel Analiz")
para("Her yapılandırma (mimari × kol) her dış katta sabit bir tohumla bir kez eğitildi; bu da yapılandırma başına beş test değerlendirmesi "
     "verdi. Hesaplama maliyeti nedeniyle çapraz doğrulama farklı bölmelerle tekrarlanmadı. Sonuçlar birleştirilmiş kat dışı nokta kestirimi "
     "ve %95 bootstrap güven aralığıyla ve kat bazında ortalama ± standart sapmayla özetlendi. Beş dış kat bağımsız tekrarlar olarak ele "
     "alınmadı (eğitim hastalarını paylaşırlar); bu nedenle katlar arasında test uygulanmadı.")
para("**Önceden belirlenmiş karşılaştırmalar.** Karşılaştırma ailesi herhangi bir test çalıştırılmadan önce bir dosyaya yazıldı: beş "
     "mimarinin her birinde WBCE, odak kaybı ve dengeli örnekleme ayrı ayrı BCE ile karşılaştırıldı; böylece 15 birincil karşılaştırma "
     "elde edildi. Birincil sonlanım AP farkıydı (Denklem 12) ve bu fark aynı zamanda etki büyüklüğü ölçüsü (mutlak AP farkı) olarak "
     "kullanıldı; 1.000 negatif başına yanlış alarm farkı hipotez testi yapılmadan yalnızca güven aralığıyla raporlandı. Klinik ablasyon "
     "(klinik girdili ve girdisiz çok modlu model, ikisi de BCE) ayrı ve tek bir karşılaştırma olarak analiz edildi ve düzeltilen aileye "
     "dahil edilmedi.")
equation(r"\Delta\text{AP}=\text{AP}_{\text{kol}}-\text{AP}_{\text{BCE}}")
para(f"**Güven aralıkları.** {fmt(P['n_boot'])} yeniden örneklemeli eşli, tabakalı bootstrap kullanıldı: hastalar dış kat × sonuç sınıfı "
     "tabakalarının her birinde iadeli olarak yeniden örneklendi (bu, kat başına pozitif hasta sayısını sabit tutar), aynı yeniden "
     "örneklenmiş hastalar iki kol için de kullanıldı ve ΔAP ile yanlış alarm farkı yeniden hesaplandı. 2,5. ve 97,5. yüzdelikler %95 "
     "aralığı oluşturdu.")
para(f"**Hipotez testi.** ΔAP, eşli permütasyon testiyle ({fmt(P['n_perm'])} permütasyon) sınandı. İki kol farklı ölçeklerde skor "
     "üretebileceğinden, her kolun hasta skorları önce her dış kat içinde yüzdelik sıralara dönüştürüldü. Kollar arasında fark olmadığı "
     "sıfır hipotezi altında bir hastanın iki sırası yer değiştirebilir; her permütasyonda bu sıralar her hasta için bağımsız olarak 0,5 "
     "olasılıkla yer değiştirildi ve ΔAP sıra ölçeğinde yeniden hesaplandı. İki yönlü p değeri Denklem (13) ile hesaplandı; B permütasyon "
     "sayısıdır.")
equation(r"p=\frac{1+\sum_{b=1}^{B}I\left(\left|\Delta^{*}_{b}\right|\ge\left|\Delta_{\text{göz}}\right|\right)}{1+B}")
para("**Çoklu karşılaştırmalar.** 15 birincil p değeri, aile bazında hata oranını kontrol eden Holm adımsal düzeltmesiyle düzeltildi "
     "(Denklem 14; sıralı p değerleri $p_{(1)}\\le\\dots\\le p_{(m)}$, m = 15). Holm düzeltmeli p değeri α = 0,05'in (iki yönlü) altında "
     "olan karşılaştırmalar anlamlı kabul edildi. Tüm yeniden örneklemelerde 42 tohumuyla başlatılan tek bir NumPy rastgele sayı üreteci "
     "kullanıldı.")
equation(r"p^{\text{Holm}}_{(i)}=\text{min}\left\{1,\text{ }\underset{l\le i}{\text{max}}\left(m-l+1\right)p_{(l)}\right\}")

# ------------------------------------------------------------------ 3.8
h3("3.8 Açıklanabilirlik ve Uygulama")
para("**Açıklanabilirlik.** Önerilen modeli sinyalin hangi kısımlarının etkilediğini incelemek için her dış katın çok modlu BCE modelinde "
     "Integrated Gradients (IG) hesaplandı. IG, bir x girdisi ile bir x′ referans girdisi için model çıktıları arasındaki farkı tek tek "
     "girdi örneklerine paylaştırır (Denklem 15); integral m = 64 adımlı sağ Riemann toplamıyla yaklaşıklandı. F çıktısı logit idi. "
     "Referans, standartlaştırılmış girdi uzayında sıfırdı; yani iç eğitim ortalamalarına eşit, eksik örneği olmayan bir FHR ve UC izi; "
     f"klinik girdiler ise hastanın kendi değerlerinde tutuldu. IG, dış test katlarındaki {N_POSPT} pozitif hastanın tamamı için, her "
     "hastanın tahmin edilen olasılığı en yüksek kaydı kullanılarak, 32 bit duyarlıkta ve cuDNN kapalıyken (LSTM üzerinden gradyan "
     "almak için gerekli) hesaplandı. FHR atıfları örtüşmeyen 30 adet 60 saniyelik pencerede toplandı ve mutlak atfı en büyük üç pencere "
     "kaydedildi; atıfların toplamı $F(x)-F(x^{\\prime})$ ile karşılaştırılarak bütünlük denetlendi. Atıflar betimsel olarak kullanıldı "
     "ve nedensel olarak yorumlanmadı.")
equation(r"\text{IG}_i(x)=\left(x_i-x_i^{\prime}\right)\int_{0}^{1}\frac{\partial F\left(x^{\prime}+\alpha\left(x-x^{\prime}\right)\right)}{\partial x_i}d\alpha\approx\left(x_i-x_i^{\prime}\right)\frac{1}{m}\sum_{s=1}^{m}\frac{\partial F\left(x^{\prime}+\frac{s}{m}\left(x-x^{\prime}\right)\right)}{\partial x_i}")
cudnn = ENV["cudnn"]; cudnn_s = f"{cudnn // 10000}.{(cudnn // 100) % 100}"
para(f"**Yazılım ve donanım.** Deneyler Python {ENV['python']}, PyTorch {ENV['torch'].split('+')[0]} (CUDA {ENV['cuda']}, cuDNN "
     f"{cudnn_s}), Optuna {ENV['optuna']}, scikit-learn {ENV['sklearn']}, NumPy {ENV['numpy']}, pandas {ENV['pandas']} ve Matplotlib "
     f"{ENV['matplotlib']} ile gerçekleştirildi ve Windows 11 altında NVIDIA GeForce RTX 3060 Laptop GPU'lu ({ENV['gpu_mem_gb']:.0f} GB) "
     f"bir dizüstü bilgisayarda çalıştırıldı. Deney {N_TRAIN_RUNS} ağ eğitiminden ({P['n_trials'] * 25} arama denemesi ve 105 nihai model: "
     f"5 kat × 5 mimari × 4 kol + 5 ablasyon modeli) ve {dc(TOTAL_H)} GPU-saatlik eğitimden oluştu.")
para("**Tekrarlanabilirlik.** Veri denetimleri, ön işleme, bölme, arama, eğitim, değerlendirme, istatistik, IG ve şekillerden oluşan "
     "işlem hattının tamamı baştan sona çalışan tek bir Jupyter defterinde yer almaktadır. Python, NumPy ve PyTorch için rastgele tohumlar "
     "sabitlendi (Tablo 7). Dondurulmuş protokolün, verinin (dalga biçimi dizisinin SHA-1 parmak izi, önek "
     f"`{MAN['data_fingerprint'][:12]}`) ve bölme dosyasının (`{MAN['split_hash']}`) özetleri alındı ve kaydedilen her model checkpoint'i "
     "bu özetleri taşır; böylece farklı bir protokol, veri sürümü ya da bölmeden gelen sonuçlar karıştırılamaz. Hız için cuDNN otomatik "
     "ayarı açıktı; bu nedenle başka donanımlarda yapılan tekrarlar sayısal düzeyde çok küçük farklılıklar gösterebilir. Hasta ve kayıt "
     f"düzeyindeki tüm test tahminleri kaydedildi. Kod: {REPO}; veri: JNU-CTG kamuya açık sürüm [[DOI eklenecek]].")
seeds = pd.DataFrame([
    ["Dış kat ataması", "StratifiedKFold, random_state = 42"],
    ["k. dış katın iç bölmesi (k = 0–4)", "StratifiedKFold, random_state = 42 + k"],
    ["Optuna TPE örnekleyicisi, k. kat, a. mimari (a = 0–4)", "42 + 100k + a"],
    ["Ağ başlatma ve veri sırası, t. arama denemesi", "42 + 1000k + t"],
    ["Ağ başlatma ve veri sırası, nihai modeller (tüm kollar)", "42 + 1000k + 777"],
    ["s tohumlu bir koşunun e. epokundaki mini toplu iş sırası", "1000s + e tohumlu torch.Generator"],
    ["Bootstrap ve permütasyon testleri", "numpy.random.default_rng(42)"],
], columns=["Rastgele süreç", "Tohum"])
table(seeds, "Tablo 7. Rastgele tohumlar.", col_w=[3.2, 2.6])

doc.save(OUT)
print("saved", OUT)
