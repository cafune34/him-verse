# HİM-VERSE | FET445 Veri Madenciliği

**BRFSS 2025 verisinde çoklu kronik hastalık bildiriminin sınıflandırılması**

Demografi, yaşam tarzı ve sağlık hizmetlerine erişimle ilgili 20 anket alanı, dört kronik hastalık grubundan en az ikisini bildiren kişileri ne ölçüde ayırt edebiliyor?

[§9 ekip tablosu ve 17 yolun karşılaştırması](docs/faz6a_ekip_tablosu.md) · [Test sonuçları](docs/faz5a_sonuc.md) · [Hata analizi](docs/faz5b_hata_analizi.md)

## Final teslimi

[Proje raporu (PDF)](HakanDolay_23040301075_HIM-VERSE_FET445_ProjectReport.pdf) · [PowerPoint sunumu](HakanDolay_23040301075_HIM-VERSE_FET445_Presentation.pptx) · [YouTube sunumu](https://youtu.be/hwpKDz5cGGg) · [MP4 dosyası](HakanDolay_23040301075_HIM-VERSE_FET445_Presentation.mp4)

[BRFSS 2025 veri seti (ZIP)](data/LLCP2025_XPT.zip) · [Veri kaynağı ve dosya doğrulama](data/README.md)

**ALMS son teslimi 30 Aralık 2026, 23.59** · HİM-VERSE · Hakan Dolay, Mert Bilge ve İrem Altuntaş

| Başlangıç | Sunumu yapan | Konu |
|---|---|---|
| [00:00](https://youtu.be/hwpKDz5cGGg?t=0) | Hakan | Araştırma sorusu, dört hastalık grubu, ortak bölme ve L1 |
| [01:54](https://youtu.be/hwpKDz5cGGg?t=114) | Mert | Eksik yanıtlar, sınıf dengesi, yaş ve ANOVA |
| [04:47](https://youtu.be/hwpKDz5cGGg?t=287) | İrem | RFE, üç modelin karşılaştırılması ve hata matrisi |
| [06:44](https://youtu.be/hwpKDz5cGGg?t=404) | Hakan | Duyarlılık hedefi ve çalışmanın sınırları |

[İlk proje önerisi](docs/HIM-VERSE_FET445_ProjectOutline.pdf) başlangıç planını belgeliyor.

## Temel sonuç

Beş dış çapraz doğrulama katında AP lideri, tüm sütunları kullanan lojistik regresyondu (0,305626). Ekip her özellik seçim yönteminden bir finalist belirledi. Test öncesi tercih **L1 ile seçilmiş 81 sütunda lojistik regresyon** oldu. Bu aday tek testte 0,299290 AP, 0,648169 duyarlılık ve 0,845639 ROC-AUC elde etti. Testten sonra tercih, ağırlıklar ve eşikler değiştirilmedi.

356.158 yanıttan hedefi belirsiz 6.984 kayıt çıkarıldı. Kalan 349.174 kaydın 279.339’u eğitime, 69.835’i teste ayrıldı. Diyabet, kalp hastalığı, KOAH ve böbrek hastalığı dört grubu oluşturur. Kalp krizi ve koroner kalp hastalığı aynı gruptadır. Gebelik diyabeti ve prediyabet pozitif sayılmaz. Hedefi kuran sorular ve türevleri girdilerden çıkarıldı.

## Kayıtlı sonuçları doğrulama

Depo kökünde Python 3.12 ile çalıştırın. Bu üç komut birbirinden bağımsızdır ve yalnız standart kütüphaneyi kullanır. Dosya yazmaz, ham veri okumaz, defter çalıştırmaz ve model eğitmez. Faz 4D’yi tekrar çalıştırmak gerekmez.

~~~powershell
python -B scripts/faz5a.py --verify
python -B scripts/faz5b.py --verify
python -B scripts/faz6a.py --verify
~~~

- [5A](scripts/faz5a.py) genel test kaydını, matrisleri ve raporu denetler.
- [5B](scripts/faz5b.py) genel matrislerden hata oranlarını hesaplayıp raporla karşılaştırır.
- [6A](scripts/faz6a.py) üç defterin kayıtlı tablolarını [4D kararı](docs/faz4d_karar.json) ve [5A genel sonuçları](docs/faz5a_sonuc.json) ile karşılaştırır. Her teslim defterinin son tablosunda yalnız ilgili finalistin **tek testten** alınmış beş ölçümü vardır. Çizgi, o adayın teste girmediğini gösterir.

[Deney arşivi](docs/deney) test açılmadan önce kaydedilmiş üç defterin değişmeden saklanan JSON kopyalarını içerir. Bu kopyalar çalıştırılmaz. 4D özgün dosya özetlerini bu arşivden doğrular. 6A ayrıca teslim defterlerindeki deney hücrelerini ve son test sütununu kontrol eder. Kaydedilmiş sonuçları denetlerken dosyaları yeniden kaydetmeyin.

## Eğitim çalışmasını yeniden üretme

Aşağıdaki adımlar yalnız eğitimi yeniden üretmek isteyenler içindir. Kayıtlı sonuçları korumak için defterlerin deneme kopyalarını kullanın. Ortak kaynak, depo klasörünün yanında bulunan `../him-verse/LLCP2025.XPT` dosyasıdır. Depodaki [veri arşivini](data/LLCP2025_XPT.zip) açarak bu konuma tek bir XPT kopyası yerleştirin. [CDC yıllık veri sayfası](https://www.cdc.gov/brfss/annual_data/annual_2025.html) belgeleri ve özgün kaynağı içerir.

1. [Veri protokolünü](docs/ortak_protokol.md), [31 alanlık sözlüğü](docs/veri_sozlugu.csv) ve [ortak ayrımı](docs/bolme_kontrol.json) inceleyin.
2. Windows x64, Python 3.12.10 ve [sabit paket sürümlerini](requirements.txt) kullanın. Kayıtlı ortam NumPy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0 ve JupyterLab 4.7.0 içerir. İlk kurulum için depo kökünde şu komutları kullanın.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m jupyterlab
~~~

3. [Teknik pilotun](docs/faz3_pilot.md) kapsamını inceleyin. Aşağıdaki defterleri proje çekirdeğinde, depo kökünden ve her biri için temiz bir çekirdekle baştan sona çalıştırın. Her defter ayrımı kendisi üretir. Tohum 42, beş dış kat ve her dış öğrenme bölümünde üç iç kat kullanılır.

| Sıra | Defter | Kapsam | 45 deneyin kayıtlı toplam süresi |
|---|---|---|---:|
| 4A | [Hakan Dolay](HakanDolay_23040301075_HIM-VERSE_FET445_1.ipynb) | Ortak hedef, ayrım ve L1 | 973,48 s |
| 4B | [Mert Bilge](MertBilge_23040301097_HIM-VERSE_FET445_2.ipynb) | Eğitim verisinin keşfi ve ANOVA | 834,33 s |
| 4C | [İrem Altuntaş](IremAltuntas_23040301098_HIM-VERSE_FET445_3.ipynb) | Özyinelemeli özellik eleme (RFE) | 1.087,21 s |

Süreler arama, eşik belirleme, dış yeniden eğitim ve puanlamayı kapsar. Veri okuma ve ilk hazırlık hariçtir. Donanıma göre değişir. §9 ekip tablosundaki süre yalnız finalistin beş dış yeniden eğitimini kapsar.

4. [4D karar kaydı](docs/faz4d_karar.md) seçim kuralını ve eşikleri açıklar. Özgün kayıtlı defterler ve XPT mevcutsa `.\.venv\Scripts\python.exe -B -I scripts\faz4d.py --verify` eğitimdeki ayarlamayı yeniden hesaplar. Bu işlem zaman alır. Testi tekrar çalıştırmaz. Sonuç denetimi için yukarıdaki 5A–6A komutları yeterlidir.

## Kaynak ve atıf

Centers for Disease Control and Prevention (CDC). *Behavioral Risk Factor Surveillance System Survey Data*, 2025, birleşik yıllık LLCP dosyası. [CDC veri sayfası](https://www.cdc.gov/brfss/annual_data/annual_2025.html) · [Kod kitabı V2](https://www.cdc.gov/brfss/annual_data/2025/zip/codebook25_llcp-v2-508.zip) · [Değişken yerleşimi](https://www.cdc.gov/brfss/annual_data/2025/llcp_varlayout_25_onecolumn.html). Kodlama kararları ve belge sürümleri [ortak protokolde](docs/ortak_protokol.md) yer alır.

Analiz ağırlıksız, kesitsel öz bildirimlere dayanır. Bulgular klinik tanı, nedensellik veya nüfus tahmini için kullanılamaz. Ortak kodun uyarlanması, denetimler ve raporlama Codex desteğiyle yapıldı.
