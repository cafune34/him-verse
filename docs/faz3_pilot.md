# HİM-VERSE · FET445 | Faz 3B ortak teknik pilotu

**17 küçük pilot ve 8 tam kat provası tamamlandı.** Aynı 20 girdi her iki ölçekte de 111 sütunluk seyrek bir matris üretti. İlk katın sekiz işinde toplam eğitim ve tahmin süresi **91,94 saniye** oldu. Aynı işleri beş kez yürütmenin kaba karşılığı **7,66 dakika**. Deneme sırasında gözlenen en yüksek toplam RSS **518,13 MiB** oldu.

Bu rapor işlem hattının çalışabilirliğini ve kaynak ihtiyacını belgeler. Yalnız 4.000 kişilik iç pilot doğrulamasında skor üretildi. Sonuçlar ağırlıksızdır. Model sıralaması, hiperparametre araması, kişi bazlı deney veya nihai değerlendirme yapılmadı.

## 1. Ortak verinin doğrulanması

[Ortak protokol](ortak_protokol.md) ve [bölme kontrol kaydı](bolme_kontrol.json) esas alındı. Faz 2B hazırlığı yeni bir proje çekirdeğinde kaynak dosyadan yeniden çalıştırıldı. Önceki defterin kayıtlı çıktıları kullanılmadı. 799.971.280 baytlık yerel XPT’nin SHA-256 özeti kontrol kaydındaki kaynak özetiyle eşleşti. Bu özet, aşağıdaki sıra özetlerinden ayrıdır.

| Kapsam | Doğrulanan sonuç |
| --- | --- |
| Kaynak | 356.158 satır ve 283 sütun |
| Belirsiz hedef nedeniyle ayrım öncesi dışlama | 6.984 kişi |
| Geçerli hedef | 349.174 kişi, sınıf 0 için 322.416 ve sınıf 1 için 26.758 |
| Ortak eğitim | 279.339 kişi, 257.933 negatif ve 21.406 pozitif |
| Ayrı tutulan nihai test | 69.835 satır, yalnız boyut, sıra ve ayrıklık kontrolü |
| Birinci kat öğrenme | 223.471 kişi, 206.346 negatif ve 17.125 pozitif |
| Birinci kat dış doğrulama | 55.868 kişi, 51.587 negatif ve 4.281 pozitif. Yalnız ayrım kontrolü ve maliyet ölçümü |

Geçerli tablodaki konumlar, ham kaynak satır konumları ve eğitim içindeki kat konumları ayrı tutuldu. 80/20 tabakalı ayrım ve eğitim içindeki beş karıştırılmış tabakalı kat, 42 tohumu ile aynı sırada yeniden üretildi. Geçerli, eğitim, test ve beş katın ikişer kaynak dizisi için **13/13 SHA-256** eşleşti. Kontrol sözlüğünün tamamı JSON ile aynı çıktı. Kat içi kesişimler ve testle kesişim sıfırdır. Her eğitim satırı dört kez öğrenmede, bir kez doğrulamada yer aldı.

[Sözlükteki](veri_sozlugu.csv) 31 alan, eğitim paydaları ve eksik sayıları doğrulandı. Eğitimde dönüşüm sonrası eksikler INCOME3 için 54.776, _BMI5 için 25.150, SLEPTIM1 için 21.056, DRNKANY6 için 20.988 ve ECIGNOW3 için 16.829 kişidir. Eksik girdiler nedeniyle kimse çıkarılmadı. BKİ yalnız ortak hazırlıkta 100’e bölündü.

## 2. Örnekleme ve yeniden üretme

**Ortam** · Python 3.12.10, platform Windows x64, numpy 2.5.5, pandas 3.1.2, scikit-learn 1.10.0, ipykernel 7.4.0, nbformat 5.11.1, nbclient 0.11.0, psutil 7.2.2, threadpoolctl 3.8.0, scipy 1.18.1, joblib 1.6.0. Bağımlılıklar [requirements.txt](../requirements.txt) ile sabittir. Aşağıdaki kodda `y` ortak eğitim etiketleri, `src` aynı sıradaki ham kaynak konumları ve `folds` eğitim içi konum çiftleridir. Modelleme bölümüne bunlarla birlikte yalnız eğitim girdileri aktarıldı. Konumlar modele girmedi.

```python
import numpy as np
from hashlib import sha256
from sklearn.model_selection import StratifiedShuffleSplit, train_test_split

learn, outer = folds[0]
sampler = StratifiedShuffleSplit(n_splits=1, train_size=20000, random_state=42)
local, _ = next(sampler.split(np.arange(len(learn)), y[learn]))
sample = learn[local]
fit, valid = train_test_split(sample, train_size=16000, test_size=4000,
                              shuffle=True, stratify=y[sample], random_state=42)

def order_hash(pos):
    return sha256(np.asarray(src[pos], dtype="<i8").tobytes(order="C")).hexdigest()
```

| Bölüm | Toplam | Sınıf 0 | Sınıf 1 | Kaynak sırası SHA-256 |
| --- | --- | --- | --- | --- |
| Örneklem | 20.000 | 18.467 | 1.533 | `e33f753dc4c2c6e381fd1b13b46850616527412b1382d7858a9b183985df3601` |
| Pilot öğrenme | 16.000 | 14.774 | 1.226 | `a1aaded738ff8a7f465251367484bf3cc31f904edb913868d43edf6b45b40370` |
| Pilot doğrulama | 4.000 | 3.693 | 307 | `9f34c5cfd49595b98978a4459a32fb44be058a5dd343713ab4c2036a95981896` |

Diziler döndükleri sırada kullanıldı. Aynı çağrılar tekrarlandığında hem eğitim konumları hem bunlara karşılık gelen kaynak konumları birebir eşleşti. Örneklem tekrarsızdır. İki parça ayrıktır ve birleşimleri 20.000 kişinin tamamıdır. Üç dizi de dış doğrulama ile kesişmez. Küçük pilotun 17 işinde aynı parçalar kullanıldı.

## 3. İşlem hattı ve sabit ayarlar

Her satır için yeni bir `Pipeline` kuruldu. Sıra ön işleme, gerekirse sıfır varyans filtresi, seçici ve sınıflandırıcıdır. Önbellek kullanılmadı. Öğrenen adımlar yalnız ilgili öğrenme bölümünde uyarlandı. Doğrulamada yalnız dönüşüm ve olasılık üretimi yapıldı.

- **Sayısal 3 alan** · `_BMI5`, `SLEPTIM1`, `CHILDREN`. Sütun medyanı ile `SimpleImputer`, ardından varsayılan merkezleme ve birim varyansla `StandardScaler`.
- **Kategorik 13 alan** · `_AGEG5YR`, `SEXVAR`, `_RACE`, `EDUCA`, `INCOME3`, `EMPLOY1`, `MARITAL`, `RENTHOM1`, `_SMOKER3`, `ECIGNOW3`, `PRIMINS2`, `PERSDOC3`, `CHECKUP1`.
- **İkili 4 alan** · `VETERAN3`, `EXERANY2`, `DRNKANY6`, `MEDCOST1`. Bu dört alan da kategorik koldan geçti.
- **Kategorik kol** · Kodlar float64 olarak taşındı. Önceden tanımlı kategori listeleri aktarılmadı. Geçerli kodlarla çakışmayan −1,0 yalnız eksikler için kullanıldı. `SimpleImputer(strategy="constant", fill_value=-1.0)` ardından `OneHotEncoder(categories="auto", handle_unknown="ignore", drop=None, sparse_output=True)` uygulandı.
- **Birleşim** · `ColumnTransformer(remainder="drop", sparse_threshold=1.0)`. Ham hedef soruları, tanı ve tedavi türevleri, dört grup, toplam, hedef, `_MICHD`, kimlik, konum, ağırlık ve tasarım alanları izin listesinin dışındadır.

Öğrenme medyanları, ölçek varyansları ve her alanın gözlenen kategorileri öğrenme girdileriyle karşılaştırıldı. Her iki öğrenme bölümünde eksik görülmeyen tek kategorik alan SEXVAR oldu. Bu alanda yeni bir eksik, öğrenilmemiş −1 düzeyine dönüşür ve yalnız o alanın gösterge bloğu sıfır olur. Öğrenmede eksik görülen alanlarda ilgili −1 göstergesi açılır. Görülmemiş kod ve tümü eksik iki sentetik satırla bu davranış ve sonlu çıktı doğrulandı.

### Kodlama maliyeti

| Ölçek | Bölüm | Satır | Sütun | Biçim | Yoğunluk (%) | MiB |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot | Öğrenme | 16.000 | 111 | CSR | 18,0180 | 3,723 |
| Pilot | Doğrulama | 4.000 | 111 | CSR | 18,0180 | 0,931 |
| Tam kat | Öğrenme | 223.471 | 111 | CSR | 18,0180 | 52,001 |
| Tam kat | Doğrulama | 55.868 | 111 | CSR | 18,0180 | 13,000 |

Her iki ölçekte adlar benzersiz, değerler sonlu ve öğrenme ile doğrulama genişlikleri eşitti. MiB hesabı CSR matrisinin veri, sütun indisi ve satır sınırı dizilerinin toplam baytını 2²⁰’ye böler. Bu değer süreç RSS’sinden ayrıdır. Öğrenmede sıfır varyanslı sütun yoktu. `VarianceThreshold(0)` gerekmedi. Çıkarılan sütun sayısı sıfırdır.

### Sınıflandırıcılar

Bütün rastgele adımlarda tohum 42’dir. Dört öğrenen model ve seçicilerin taban modellerinde `class_weight=None`. Dengeleme, SMOTE ve eşik ayarı yapılmadı. Aşağıdaki ayarlar dışında sabitlenmiş sürümün varsayılanları korundu.

| Kısaltma | Sınıf ve ayar |
| --- | --- |
| Dummy | DummyClassifier, strategy=most_frequent, ölçek başına bir kez |
| LR | LogisticRegression, L2, alpha=1 (C=1), l1_ratio=0, solver=lbfgs, max_iter=1000, tol=0,0001, fit_intercept=True |
| DT | DecisionTreeClassifier, max_depth=8, min_samples_leaf=20, criterion=gini, splitter=best, max_features=None |
| RF | RandomForestClassifier, 50 ağaç, max_depth=12, min_samples_leaf=10, max_features=sqrt, n_jobs=2, criterion=gini, bootstrap=True |
| ET | ExtraTreesClassifier, RF ile aynı sabit sayısal ayarlar, criterion=gini, bootstrap=False |

Kurulu scikit-learn 1.10.0 imzasında lojistik regresyonun varsayılanları `alpha=1.0`, `l1_ratio=0.0`, `solver="auto"`, `max_iter=100`. Yerel uygulamanın belgelediği `alpha=1/C` eşdeğerliği kullanıldı. Eski C parametresi varsayılanında bırakıldı ve çözücüler açıkça seçildi.

### Seçiciler

- **A** · Kodlanmış sütunların tamamı.
- **B** · `SelectFromModel` içinde LogisticRegression, solver=liblinear, alpha=10 (C=0,1), l1_ratio=1, max_iter=2000, tol=0,0001, fit_intercept=True. Eşik mutlak katsayı için 0,00001. Her uyarlamada L1 ayarı, tam sıfır katsayıların varlığı ve maskenin doğrudan katsayı eşiğiyle eşleşmesi doğrulandı.
- **C** · `SelectKBest(f_classif, k=30)`. ANOVA skorlarının sonlu olduğu denetlendi.
- **D** · RFE, n_features_to_select=20, step=0,20. Taban DecisionTreeClassifier, max_depth=5, min_samples_leaf=20, criterion=gini, splitter=best, max_features=None.

| Ölçek | Yol | Sütun | Örnek kodlanmış adlar |
| --- | --- | --- | --- |
| Pilot | A | 111 | `num___BMI5`, `cat___AGEG5YR_-1.0`, `cat__MEDCOST1_1.0` |
| Pilot | B | 49 | `num___BMI5`, `num__SLEPTIM1`, `num__CHILDREN` |
| Pilot | C | 30 | `num___BMI5`, `num__CHILDREN`, `cat___AGEG5YR_1.0` |
| Pilot | D | 20 | `num___BMI5`, `num__SLEPTIM1`, `cat___AGEG5YR_8.0` |
| Tam kat | A | 111 | `num___BMI5`, `cat___AGEG5YR_-1.0`, `cat__MEDCOST1_1.0` |
| Tam kat | B | 80 | `num___BMI5`, `num__SLEPTIM1`, `num__CHILDREN` |
| Tam kat | C | 30 | `num___BMI5`, `num__CHILDREN`, `cat___AGEG5YR_1.0` |
| Tam kat | D | 20 | `num___BMI5`, `num__SLEPTIM1`, `cat___AGEG5YR_4.0` |

Her maske ön işlemciden gelen gerçek sütun adlarına uygulandı. Pilotun dört öğrenen modeli aynı yol için aynı maskeyi verdi. Boş, geçersiz veya birbirinin aynısı seçim kümeleri oluşmadı. B’nin genişliği öğrenme örneklemine bağlı olarak değişti. Tam katta B, C ve D yalnız LR ile ölçüldü.

| Ölçek | A ∩ B | A ∩ C | A ∩ D | B ∩ C | B ∩ D | C ∩ D |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot | 49 | 30 | 20 | 24 | 12 | 10 |
| Tam kat | 80 | 30 | 20 | 27 | 17 | 12 |

## 4. Ölçüm yöntemi

Deneyler sırayla yürütüldü. Dış paralellik yoktu. BLAS bir iş parçacığıyla sınırlandı. RF ve ET için model içi iki işçi kullanıldı. Her deneme öncesinde çöp toplayıcı çalıştırıldı. `perf_counter` ile `Pipeline.fit` ve `predict_proba` süreleri ayrı ölçüldü. RFE sütunu, seçicinin `fit_transform` süresidir ve fit süresine dahildir. XPT okuma, hazırlık, ilk kontroller, metrik hesabı ve son denetimler bu sürelerin dışındadır.

**Bellek sütunları MiB cinsindendir.** psutil ile çekirdek ve o anda mevcut alt süreçlerin RSS toplamı, her iş başında, 20 ms beklemeli örnekleyicide ve iş sonunda kaydedildi. En büyük fiilî örnek aralığı 57,84 ms oldu. Örnek sütunu ölçüm adedidir. Tepe, o işin gözlenen en yüksek değeri, fark ise tepe eksi başlangıçtır. Kısa sıçramalar kaçabilir. Paylaşılan bellek çift sayılabilir ve aynı çekirdeğin önceki bellek tahsisleri başlangıç düzeyini etkileyebilir.

## 5. Küçük pilot · 16.000 öğrenme ve 4.000 doğrulama

Pozitif olasılık sütunu her işlem hattının `classes_` dizisinde 1 bulunarak seçildi. AP, `average_precision_score` ile hesaplandı. Precision, recall ve F1 için kural p ≥ 0,50, pozitif sınıf 1 ve `zero_division=0`. Pozitif sütunu pozitif tahmin adedidir. Sunum sırası sabit deney planını izler.

| Model | Yol | Sütun | Pozitif | AP | Precision | Recall | F1 | Fit (s) | Tahmin (s) | RFE (s) | İlk RSS | Tepe | Fark | Örnek |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dummy | A | 111 | 0 | 0,076750 | 0,000000 | 0,000000 | 0,000000 | 0,02594 | 0,01891 | — | 241,13 | 241,16 | 0,03 | 3 |
| LR | A | 111 | 35 | 0,292065 | 0,457143 | 0,052117 | 0,093567 | 0,08012 | 0,01604 | — | 241,16 | 247,95 | 6,80 | 5 |
| LR | B | 49 | 26 | 0,293039 | 0,423077 | 0,035831 | 0,066066 | 0,23132 | 0,00873 | — | 241,41 | 255,68 | 14,27 | 8 |
| LR | C | 30 | 16 | 0,276146 | 0,500000 | 0,026059 | 0,049536 | 0,09566 | 0,00789 | — | 242,42 | 246,31 | 3,89 | 5 |
| LR | D | 20 | 15 | 0,251493 | 0,533333 | 0,026059 | 0,049689 | 0,28016 | 0,02295 | 0,21260 | 242,79 | 256,42 | 13,64 | 11 |
| DT | A | 111 | 43 | 0,206208 | 0,348837 | 0,048860 | 0,085714 | 0,13693 | 0,00868 | — | 243,13 | 249,26 | 6,13 | 6 |
| DT | B | 49 | 15 | 0,194632 | 0,266667 | 0,013029 | 0,024845 | 0,22208 | 0,00747 | — | 243,14 | 257,33 | 14,19 | 8 |
| DT | C | 30 | 38 | 0,220467 | 0,342105 | 0,042345 | 0,075362 | 0,08915 | 0,00743 | — | 243,15 | 244,63 | 1,48 | 4 |
| DT | D | 20 | 38 | 0,184328 | 0,342105 | 0,042345 | 0,075362 | 0,24990 | 0,00776 | 0,18820 | 243,15 | 256,62 | 13,47 | 9 |
| RF | A | 111 | 0 | 0,260629 | 0,000000 | 0,000000 | 0,000000 | 0,76168 | 0,04095 | — | 244,12 | 250,58 | 6,45 | 26 |
| RF | B | 49 | 0 | 0,253235 | 0,000000 | 0,000000 | 0,000000 | 0,92069 | 0,05220 | — | 238,34 | 255,62 | 17,28 | 30 |
| RF | C | 30 | 0 | 0,243964 | 0,000000 | 0,000000 | 0,000000 | 0,68234 | 0,04166 | — | 238,52 | 246,68 | 8,16 | 24 |
| RF | D | 20 | 0 | 0,232481 | 0,000000 | 0,000000 | 0,000000 | 0,70773 | 0,04476 | 0,18308 | 239,27 | 255,17 | 15,89 | 25 |
| ET | A | 111 | 0 | 0,255803 | 0,000000 | 0,000000 | 0,000000 | 0,79360 | 0,04542 | — | 239,54 | 249,66 | 10,13 | 26 |
| ET | B | 49 | 0 | 0,246553 | 0,000000 | 0,000000 | 0,000000 | 0,98712 | 0,04546 | — | 238,86 | 255,88 | 17,02 | 33 |
| ET | C | 30 | 0 | 0,240125 | 0,000000 | 0,000000 | 0,000000 | 0,75230 | 0,04072 | — | 240,25 | 246,23 | 5,99 | 24 |
| ET | D | 20 | 0 | 0,230352 | 0,000000 | 0,000000 | 0,000000 | 0,73862 | 0,05244 | 0,21860 | 239,44 | 255,30 | 15,86 | 25 |

Kukla sabit skor verdi. AP değeri 307 / 4.000 = 0,076750 ile eşleşti. Kukla ve RF ile ET’nin dört yolunun her biri 0,50 eşiğinde sıfır pozitif tahmin üretti. Bu dokuz satırda precision, recall ve F1 sıfırdır. Eşikten bağımsız AP yine hesaplanabilir. Bu gözlem teknik hata sayılmadı ve eşiği değiştirmek için kullanılmadı. On yedi işte toplam fit ve tahmin **8,225 saniye** sürdü.

## 6. Tam birinci kat · yalnız kaynak ölçümü

Küçük pilot nesneleri yeniden kullanılmadı. Her işlem hattı 223.471 kişiyle sıfırdan uyarlandı. 55.868 dış doğrulama satırının her birinde iki sınıf olasılığı sonlu, [0, 1] aralığında ve satır toplamı 1’e yakın çıktı. Olasılıklar kontrol sonrası bırakıldı. Dış doğrulama etiketleriyle skor hesaplanmadı.

| Model | Yol | Sütun | Olasılık satırı | Fit (s) | Tahmin (s) | RFE (s) | İlk RSS | Tepe | Fark | Örnek |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dummy | A | 111 | 55.868 | 0,54225 | 0,12983 | — | 288,62 | 456,64 | 168,02 | 18 |
| LR | A | 111 | 55.868 | 1,77690 | 0,13554 | — | 288,35 | 451,05 | 162,70 | 43 |
| DT | A | 111 | 55.868 | 4,78584 | 0,13325 | — | 288,35 | 408,98 | 120,62 | 108 |
| RF | A | 111 | 55.868 | 25,82607 | 0,36002 | — | 288,42 | 446,49 | 158,07 | 654 |
| ET | A | 111 | 55.868 | 22,29963 | 0,33998 | — | 281,95 | 453,38 | 171,43 | 633 |
| LR | B | 80 | 55.868 | 30,51495 | 0,08192 | — | 282,64 | 518,13 | 235,49 | 730 |
| LR | C | 30 | 55.868 | 1,16340 | 0,06969 | — | 288,27 | 456,23 | 167,97 | 41 |
| LR | D | 20 | 55.868 | 3,70365 | 0,07783 | 2,59026 | 289,14 | 483,56 | 194,42 | 114 |

En yüksek gözlenen RSS 518,13 MiB ve en büyük başlangıca göre artış 235,49 MiB oldu. Tam kat RFE adımı tek başına 2,5903 saniye sürdü.

### Uyarılar ve sınırlar

B yolunda dört küçük pilot ve bir tam kat çalışmasında toplam beş `FutureWarning` kaydedildi. Kurulu sürüm `liblinear` çözücüsünün 1.10’da kullanımdan kaldırılmaya başlandığını ve 1.12’de kaldırılacağını bildiriyor. Sabit prova ayarı korundu. Yakınsama uyarısı, başarısız uyarlama veya kaynak nedeniyle durma olmadı. Çıktılar yalnız toplu sonuçlardır. Model, kişi tahmini ve satır konum dizileri kaydedilmedi.

## 7. Beş kat için kaba kapasite hesabı

| Model | Yol | Fit + tahmin (s) | 5 kat yaklaşık (s) |
| --- | --- | --- | --- |
| Dummy | A | 0,6721 | 3,360 |
| LR | A | 1,9124 | 9,562 |
| DT | A | 4,9191 | 24,595 |
| RF | A | 26,1861 | 130,930 |
| ET | A | 22,6396 | 113,198 |
| LR | B | 30,5969 | 152,984 |
| LR | C | 1,2331 | 6,165 |
| LR | D | 3,7815 | 18,907 |

Aynı sekiz işin bir katlık toplamı **91,941 saniye**. Beş benzer kat için doğrusal tahmin **459,704 saniye**. Bu yalnız ilk katın tek ölçümünden türetilen bir kapasite hesabıdır. İç çapraz doğrulama, arama, son yeniden eğitim, hazırlık ve ölçülmeyen seçici–model birleşimleri dahil değildir. Bellek değerleri beşle çarpılmaz. Nihai test kapalıdır.
