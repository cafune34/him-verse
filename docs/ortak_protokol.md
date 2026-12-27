# HİM-VERSE · FET445 | Ortak veri protokolü

**Faz 2B · BRFSS 2025 LLCP · Çalıştırılmış ara sürüm**

356.158 katılımcıdan 349.174 kişi için hedef belirli. Bunların 26.758 kişisi (%7,66) en az iki hastalık grubunu bildirdi. Bütün sayımlar ağırlıksızdır. Yıllık telefon anketi kesitsel öz bildirimlere dayanır. Sonuçlar klinik tanı, nüfus tahmini veya nedensellik göstermez.

## 1. Dosya ve kapsam

- [CDC yıllık sayfası](https://www.cdc.gov/brfss/annual_data/annual_2025.html) · 9 Eylül 2026. Birleşik yıllık LLCP dosyasının özetinde 284 değişken bildiriliyor.
- [Variable Layout](https://www.cdc.gov/brfss/annual_data/2025/llcp_varlayout_25_onecolumn.html) · 27 Ağustos 2026. Faz 2A denetiminde yerel XPT ile aynı sırada 283 ad bulundu. Bir değişkenlik farkın nedeni bilinmiyor.
- [LLCP kod kitabı V2](https://www.cdc.gov/brfss/annual_data/2025/zip/codebook25_llcp-v2-508.zip) · 20 Ağustos 2026. 282 benzersiz alan açıklanıyor. Açıklaması bulunmayan `ICFQSTVR` kullanılmıyor.
- [Hesaplanan değişkenler](https://www.cdc.gov/brfss/annual_data/2025/pdf/2025-calculated-variables-version4-508.pdf) · kapakta sürüm 5, 26 Haziran 2026. Bağlantı adında sürüm 4 yazıyor.

Erişim 27 Aralık 2026. Analiz sözlüğü `veri_sozlugu.csv` 25 kaynak alanını ve altı proje türevini kapsar. K, kod kitabındaki başlangıç sütunu veya aralığıdır. H, hesaplama PDF’sinin sayfasıdır. CSV UTF-8 kodlu, virgülle ayrılmış ve yüzdeleri dört ondalık basamaklıdır. Tam sürümler, yerel dosya kimliği ve sıra özetleri `bolme_kontrol.json` içindedir. Yerel özet CDC onayı anlamına gelmez.

## 2. Hedefi ayrımdan önce belirleme

Her satır bir kişidir. Benzer yanıtlar korunur. 7, 9 ve boş hedef sorusu düzeyinde belirsizdir. Başka tanımsız kod hata verir.

- **DIABETES** · DIABETE4 için 1 pozitif, 2/3/4 negatif. Yalnız gebelikte bildirilen diyabet ve prediyabet bu proje tanımında negatiftir.
- **HEART** · CVDINFR4 veya CVDCRHD4 sorularından en az birinde 1 varsa pozitif, ikisi de 2 ise negatif. Kalanlar belirsizdir. İki evet tek gruptur.
- **COPD** ve **KIDNEY** · CHCCOPD3 ve CHCKDNY2 ayrı ayrı değerlendirilir. 1 pozitif, 2 negatif.
- **POSITIVE_GROUPS** yalnız dört belirli grup için hesaplanır. **MULTI_CHRONIC** toplam en az iki ise 1, diğer belirli toplamlar için 0 olur. İki pozitif bilinse bile belirsiz grup varsa kayıt dışlanır.

| Grup | Pozitif | Negatif | Belirsiz |
| --- | --- | --- | --- |
| DIABETES | 51.827 | 303.549 | 782 |
| HEART | 31.687 | 320.458 | 4.013 |
| COPD | 28.533 | 326.003 | 1.622 |
| KIDNEY | 19.215 | 335.462 | 1.481 |

Birden çok grupta belirsizlik olan 587 kişi bulundu. Benzersiz dışlama 6.984 kişidir. Bu işlem ayrımdan öncedir. Eksik girdiler yüzünden kayıt silinmedi.

| Pozitif grup sayısı | 0 | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- | --- |
| Kişi | 255.331 | 67.085 | 20.559 | 5.329 | 870 |

Sınıf 0 toplamı 322.416 (%92,34), sınıf 1 toplamı 26.758 (%7,66). Bağımsız skaler ve toplu hesaplar 4.375 sentetik yanıt birleşiminde dört grubun ve hedefin eksiklik maskeleriyle birlikte eşleşti. Altı özel örnek ile eksik sütun ve kod hataları ayrıca sınandı.

## 3. Ortak sırayı yeniden üretme

1. Proje kökünde Python 3.12.10 x64 çekirdeğini ve sabitlenmiş bağımlılıkları kullanın. pandas 3.1.2, NumPy 2.5.5 ve scikit-learn 1.10.0 ile çalıştırıldı.
2. Tek bir kaynak bulundurun. Defter `data/raw/LLCP2025.XPT` veya `../him-verse/LLCP2025.XPT` arar. Başka dosya seçmez. Defteri baştan sona çalıştırın. Önceden üretilmiş belgeler gerekmez.
3. Geçerli satırların kaynak sırasını koruyun. Ham dosyanın konumu, geçerli tablonun konumu ve eğitim içi kat konumu sıfırdan başlar. Dönen dizileri sıralamayın. Aşağıdaki kısa örnek defterdeki `valid_src` ve `y` dizilerini kullanır.

```python
import numpy as np
from hashlib import sha256
from sklearn.model_selection import train_test_split, StratifiedKFold

def digest(ids):
    return sha256(np.asarray(ids, dtype="<i8").tobytes(order="C")).hexdigest()

tr, te = train_test_split(np.arange(len(y)), test_size=0.20, shuffle=True,
                          stratify=y, random_state=42)
train_ids = valid_src[tr]
checks = dict(gecerli=digest(valid_src), egitim=digest(train_ids), test=digest(valid_src[te]))
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
for i, (learn, val) in enumerate(cv.split(np.arange(len(tr)), y[tr]), 1):
    checks[f"kat_{i}_ogrenme"] = digest(train_ids[learn])
    checks[f"kat_{i}_dogrulama"] = digest(train_ids[val])
assert checks == control["sira_sha256"]
```

Karşılaştırmada JSON’daki 13 özeti kullanın. Özetler kaynak konumlarının küçük uçlu işaretli 64 bit tam sayılar olarak C düzenindeki baytlarına aittir. Katılımcı dizilerini paylaşmayın.

**Eğitim 279.339 · Test 69.835**. İki bölüm ayrık ve birleşimleri bütün geçerli kayıtları kapsıyor. Test girdileri Faz 5’e kadar kapalıdır.

| Kat | Öğrenme | Öğr. 0 | Öğr. 1 | Doğrulama | Doğ. 0 | Doğ. 1 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 223.471 | 206.346 | 17.125 | 55.868 | 51.587 | 4.281 |
| 2 | 223.471 | 206.346 | 17.125 | 55.868 | 51.587 | 4.281 |
| 3 | 223.471 | 206.346 | 17.125 | 55.868 | 51.587 | 4.281 |
| 4 | 223.471 | 206.347 | 17.124 | 55.868 | 51.586 | 4.282 |
| 5 | 223.472 | 206.347 | 17.125 | 55.867 | 51.586 | 4.281 |

Kat içinde ve testle kesişim sıfırdır. Her eğitim satırı bir defa doğrulamada, dört defa öğrenmede yer alır. Ayrım ve katlar yeniden oluşturulduğunda konum dizileri aynı sırada eşleşti.

## 4. Yalnız eğitimde sabit kod dönüşümleri

- Sayısal (3) · `_BMI5`, `SLEPTIM1`, `CHILDREN`
- Kategorik (13) · `_AGEG5YR`, `SEXVAR`, `_RACE`, `EDUCA`, `INCOME3`, `EMPLOY1`, `MARITAL`, `RENTHOM1`, `_SMOKER3`, `ECIGNOW3`, `PRIMINS2`, `PERSDOC3`, `CHECKUP1`
- İkili (4) · `VETERAN3`, `EXERANY2`, `DRNKANY6`, `MEDCOST1`

Yalnız bu sıradaki 20 alan girdi olabilir. Hedef soruları, dört grup, grup toplamı, hedef ve satır konumları dışarıda kalır. CDC türevleri olduğu gibi alınır. BKİ 100’e bölünür. CHILDREN için 88 sıfırdır. PRIMINS2 için 88 ve CHECKUP1 için 8 geçerli kategoridir. Her sütun kendi yanıt kümesiyle denetlenir.

**En çok eksik yanıt bulunan beş girdi** · Payda 279.339 eğitim kaydıdır.

| Girdi | Ham boş | Özel eksik | Toplam eksik | Yüzde |
| --- | --- | --- | --- | --- |
| INCOME3 | 5.567 | 49.209 | 54.776 | 19,61 |
| _BMI5 | 25.150 | 0 | 25.150 | 9,00 |
| SLEPTIM1 | 17.736 | 3.320 | 21.056 | 7,54 |
| DRNKANY6 | 0 | 20.988 | 20.988 | 7,51 |
| ECIGNOW3 | 15.600 | 1.229 | 16.829 | 6,02 |

Her ham alanda önceden boş olanlar ve özel eksik kodlar ayrı sayıldı. Toplamları dönüşüm sonrası eksik sayısına eşittir. CVDINFR4 için 235, CVDCRHD4 için 797 belirsiz eğitim yanıtı vardır. Diğer kalp yanıtı pozitif olduğunda grup belirli kalır. Eğitimde türetilmiş hedef eksikliği sıfırdır.

Medyan, eksik kategorisi, one-hot kodlama, ölçekleme, seçim ve sınıf dengesi yalnız ilgili öğrenme katında ele alınacak. Birincil ölçüt AP (Average Precision), diğerleri precision, recall ve F1. Henüz model, pilot, eşik ayarı veya performans ölçümü yapılmadı.

## 5. Dışlama listesi · 258 kaynak alanı

283 alanın 25’i kullanıldı. Aşağıdaki adlar gerçek XPT şemasından alındı. `_MICHD` doğrudan CVDINFR4 ve CVDCRHD4 yanıtlarından üretilir, dolayısıyla kalp hedefini açığa çıkarır. Diğer alanlar izin listesi dışında kalır. Her biri için sızıntı iddiası yoktur. Kullanılmayan alanlar profillenmedi.

### Doğrudan kalp hedefi türevi (1)

- `_MICHD`

### Kayıt ve örnekleme birimi (2)

- `SEQNO`, `_PSU`

### Tabaka ve ağırlık alanları (8)

- `_STSTR`, `_STRWT`, `_RAWRAKE`, `_WT2RAKE`, `_CLLCPWT`, `_DUALCOR`, `_LLCPWT2`
- `_LLCPWT`

### Tanı veya tedaviyle ilişkili örnekler (6)

- `DIABAGE4`, `PREDIAB2`, `DIABTYPE`, `INSULIN1`, `DIABEYE1`, `DIABEDU1`

### Diğer kullanılmayan alanlar, kaynak sırasıyla (241)

- `_STATE`, `FMONTH`, `IDATE`, `IMONTH`, `IDAY`, `IYEAR`, `DISPCODE`
- `CTELENM1`, `PVTRESD1`, `COLGHOUS`, `STATERE1`, `CELPHON1`, `LADULT1`, `NUMADULT`
- `RESPSLC1`, `LANDSEX4`, `SAFETIME`, `CTELNUM1`, `CELLFON5`, `CADULT1`, `CELLSEX4`
- `PVTRESD3`, `CCLGHOUS`, `CSTATE1`, `LANDLINE`, `HHADULT`, `GENHLTH`, `PHYSHLTH`
- `MENTHLTH`, `POORHLTH`, `BPHIGH6`, `BPMEDS1`, `CHOLCHK3`, `TOLDHI3`, `CHOLMED3`
- `CVDSTRK3`, `ASTHMA3`, `ASTHNOW`, `CHCSCNC1`, `CHCOCNC1`, `ADDEPEV3`, `HAVARTH4`
- `NUMHHOL4`, `NUMPHON4`, `CPDEMO1C`, `PREGNANT`, `WEIGHT2`, `HEIGHT3`, `DEAF`
- `BLIND`, `DECIDE`, `DIFFWALK`, `DIFFDRES`, `DIFFALON`, `SMOKE100`, `SMOKDAY2`
- `USENOW3`, `ALCDAY4`, `AVEDRNK4`, `DRNK3GE5`, `MAXDRNKS`, `FLUSHOT7`, `FLSHTMY3`
- `PNEUVAC4`, `TETANUS1`, `FRUIT2`, `FRUITJU2`, `FVGREEN1`, `FRENCHF1`, `POTATOE1`
- `VEGETAB2`, `HIVTST7`, `HIVTSTD3`, `PDIABTS1`, `CHKHEMO3`, `EYEEXAM1`, `FEETSORE`
- `ARTHEXER`, `ARTHEDU`, `LMTJOIN3`, `ARTHDIS2`, `JOINPAI2`, `PSATEST1`, `PSATIME1`
- `PCPSARS2`, `PSASUGS1`, `PCSTALK2`, `CNCRDIFF`, `CNCRAGE`, `CNCRTYP2`, `CSRVTRT3`
- `CSRVDOC1`, `CSRVSUM`, `CSRVRTRN`, `CSRVINST`, `CSRVINSR`, `CSRVDEIN`, `CSRVCLIN`
- `CSRVPAIN`, `CSRVCTL2`, `CIMEMLO1`, `CDWORRY`, `CDDISCU1`, `CDHOUS1`, `CDSOCIA1`
- `CAREGIV1`, `CRGVREL5`, `CRGVPRB4`, `CRGVALZD`, `CRGVNURS`, `CRGVPER2`, `CRGVHOU2`
- `CRGVHRS2`, `CRGVLNG2`, `LASTSMK2`, `STOPSMK2`, `MENTCIGS`, `MENTECIG`, `HEATTBCO`
- `FIREARM5`, `GUNLOAD`, `LOADULK2`, `HOMBPCHK`, `HOMRGCHK`, `WHEREBP`, `SHAREBP`
- `WTCHSALT`, `DRADVISE`, `SOMALE`, `SOFEMALE`, `MARIJAN1`, `MARJSMOK`, `MARJEAT`
- `MARJVAPE`, `MARJDAB`, `MARJOTHR`, `USEMRJN4`, `ACEDEPRS`, `ACEDRINK`, `ACEDRUGS`
- `ACEPRISN`, `ACEDIVRC`, `ACEPUNCH`, `ACEHURT1`, `ACESWEAR`, `ACETOUCH`, `ACETTHEM`
- `ACEHVSEX`, `ACEADSAF`, `ACEADNED`, `HADSEX`, `PFPPRVN4`, `TYPCNT10`, `NOBCUSE9`
- `HPVADVC4`, `HPVADSHT`, `SHINGLE2`, `COVIDVA1`, `COVIDWHN`, `LSATISFY`, `EMTSUPRT`
- `SDLONELY`, `SDHEMPLY`, `FOODSTMP`, `SDHFOOD1`, `SDHBILLS`, `SDHUTILS`, `SDHTRNSP`
- `HOWSAFE1`, `RCSBORG1`, `RCSRLTN2`, `CASTHDX2`, `CASTHNO2`, `QSTVER`, `QSTLANG`
- `ICFQSTVR`, `_METSTAT`, `_URBSTAT`, `MSCODE`, `_IMPRACE`, `_CHISPNC`, `_CRACE1`
- `CAGEG`, `_DUALUSE`, `_RFHLTH`, `_PHYS14D`, `_MENT14D`, `_HLTHPL2`, `_HCVU654`
- `_TOTINDA`, `_RFHYPE6`, `_CHOLCH3`, `_RFCHOL3`, `_LTASTH1`, `_CASTHM1`, `_ASTHMS1`
- `_DRDXAR2`, `_MRACE1`, `_HISPANC`, `_RACEG21`, `_RACEGR3`, `_RACEPRV`, `_SEX`
- `_AGE65YR`, `_AGE80`, `_AGE_G`, `HTIN4`, `HTM4`, `WTKG3`, `_BMI5CAT`
- `_RFBMI5`, `_CHLDCNT`, `_EDUCAG`, `_INCOMG1`, `_RFSMOK3`, `_CURECI3`, `DROCDY4_`
- `_RFBING6`, `_DRNKWK3`, `_RFDRHV9`, `_FLSHOT7`, `_PNEUMO3`, `FTJUDA2_`, `FRUTDA2_`
- `GRENDA1_`, `FRNCHDA_`, `POTADA1_`, `VEGEDA2_`, `_MISFRT1`, `_MISVEG1`, `_FRTRES1`
- `_VEGRES1`, `_FRUTSU1`, `_VEGESU1`, `_FRTLT1A`, `_VEGLT1A`, `_FRT16A`, `_VEG23A`
- `_FRUITE1`, `_VEGETE1`, `_AIDTST4`
