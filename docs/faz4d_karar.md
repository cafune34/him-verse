# HİM-VERSE · Faz 4D | Test öncesi ekip kararı

**Genel tercih LR + L1.** Hakan için LR + L1, Mert için RF + ANOVA ve İrem için ET + RFE sabitlendi. Nihai test kapalı tutuldu. Bu kayıt ortak kod ve Codex desteğiyle hazırlandı.

## Seçimin dayanağı

Her seçim yönteminden bir finalist ayırmak ekibin 4D kapsam kararıdır. Tam gösterimler ortak referanstır. Her yöntemde dış kat ortalama AP’si kuklanın en az 0,05 üzerinde (alt sınır 0.126630904) ve ortalama duyarlılığı en az 0,65 olanlar arasından AP’si en yüksek olan seçildi. Eşitlikte önce F1, ardından LR, DT, RF, ET sırası kullanıldı. Aynı sıralama üç finaliste uygulandı. Karar aşağıdaki ayarlama çalışmasından önce verildi.

17 yolun AP lideri tam LR’dir. LR + L1 için tam LR’ye göre AP farkı -0.000288834, F1 farkı +0.000590964. Bu küçük farklar kesin üstünlük göstermez. Yöntem içi AP liderleri LR + ANOVA (0.648416 duyarlılık) ve RF + RFE (0.648837) duyarlılık hedefini kaçırdı. RFE’de 775 eleme turunun tümünde sınırda sıfır önemli sütunlar eşitti. Kararlı sıralama nedeniyle başlangıç sütun sırası kalan kümeyi etkileyebilir.

## İç içe çapraz doğrulama · Faz 4A–4C

Ortak beş dış katın her birinde üç iç kat kullanıldı. Üç defterin 135 dış kaydı ve 27 özeti doğrulandı. 25 ortak dış kayıt ile 20 ortak arama sekiz ondalıkta eşleşti. Kukla ve dört tam yol birer kez sayıldı. Sütun sayısı kodlamadan sonradır. Tabloda beş dış katın aritmetik ortalaması ± örnek standart sapması yer alır. AP, defterlerdeki sekiz ondalıklı kat değerlerinden, diğer ölçüler TP, FP, FN ve TN sayılarından hesaplandı. Karar gösterim için yuvarlamadan önce verildi.

| Yol | Sütun | AP | Kesinlik | Duyarlılık | F1 | İki hedef |
|---|---:|---:|---:|---:|---:|:---:|
| Dummy+Tam | 111 | 0.076631 ± 0.000008 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | Hayır |
| LR+Tam | 111 | 0.305626 ± 0.004362 | 0.252072 ± 0.003207 | 0.651032 ± 0.009835 | 0.363424 ± 0.004665 | Evet |
| **LR+L1** | 78–83 | 0.305338 ± 0.004311 | 0.252416 ± 0.002670 | 0.652527 ± 0.010856 | 0.364015 ± 0.004387 | Evet |
| DT+Tam | 111 | 0.253456 ± 0.002785 | 0.214534 ± 0.004443 | 0.662198 ± 0.011642 | 0.324015 ± 0.004172 | Evet |
| DT+L1 | 78–83 | 0.253776 ± 0.003164 | 0.214341 ± 0.004250 | 0.663506 ± 0.010012 | 0.323962 ± 0.004151 | Evet |
| RF+Tam | 111 | 0.292746 ± 0.004112 | 0.243054 ± 0.001257 | 0.649023 ± 0.009159 | 0.353657 ± 0.002480 | Hayır |
| RF+L1 | 78–83 | 0.294085 ± 0.003384 | 0.244355 ± 0.001411 | 0.651499 ± 0.006323 | 0.355402 ± 0.001843 | Evet |
| ET+Tam | 111 | 0.285530 ± 0.002176 | 0.237791 ± 0.001821 | 0.651452 ± 0.010032 | 0.348390 ± 0.002374 | Evet |
| ET+L1 | 78–83 | 0.284800 ± 0.001823 | 0.236890 ± 0.001078 | 0.651966 ± 0.006179 | 0.347505 ± 0.001193 | Evet |
| LR+ANOVA | 30 | 0.282862 ± 0.005094 | 0.238008 ± 0.002450 | 0.648416 ± 0.008045 | 0.348202 ± 0.003682 | Hayır |
| DT+ANOVA | 30 | 0.254727 ± 0.003918 | 0.214069 ± 0.005669 | 0.668178 ± 0.017101 | 0.324131 ± 0.004631 | Evet |
| **RF+ANOVA** | 30 | 0.280814 ± 0.004543 | 0.236930 ± 0.002951 | 0.652808 ± 0.006075 | 0.347661 ± 0.003246 | Evet |
| ET+ANOVA | 30 | 0.274191 ± 0.003753 | 0.228771 ± 0.001432 | 0.649817 ± 0.006109 | 0.338401 ± 0.002001 | Hayır |
| LR+RFE | 20 | 0.267576 ± 0.005637 | 0.219964 ± 0.003778 | 0.648743 ± 0.004971 | 0.328525 ± 0.004617 | Hayır |
| DT+RFE | 20 | 0.257216 ± 0.001732 | 0.212747 ± 0.005735 | 0.663645 ± 0.016685 | 0.322082 ± 0.004946 | Evet |
| RF+RFE | 20 | 0.274670 ± 0.004425 | 0.230926 ± 0.001858 | 0.648837 ± 0.009454 | 0.340605 ± 0.002191 | Hayır |
| **ET+RFE** | 20 | 0.267339 ± 0.002885 | 0.217968 ± 0.001677 | 0.667430 ± 0.015210 | 0.328575 ± 0.001123 | Evet |

## Eğitimde son ayarlar · Faz 4D

279.339 eğitim kaydında (21.406 pozitif) her ağırlık ayrı ayrı beş ortak katta denendi. Ön işlem, seçim ve model yalnız katın öğrenme bölümünde uyarlandı. Kat AP ortalaması yüksek olan ağırlık seçildi. Eşitlikte None önceliklidir. Kazanan tek ağırlığın kat dışı olasılıkları birleştirildi. Duyarlılık ≥ 0,65 koşulunda en yüksek F1, eşitlikte en büyük eşik seçildi. Sınıf 1 için p ≥ eşik kullanılır. Tüm eğitimde yeniden uyarlama bu kararı değiştirmedi.

| Aday | AP None | AP balanced | Ağırlık | Sabit eşik | Sütun | Süre (s) |
|---|---:|---:|---|---:|---:|---:|
| LR+L1 | 0.305337611 | 0.304367633 | None | 0.12911850732156824 | 81 | 57.97 |
| RF+ANOVA | 0.280814125 | 0.279483426 | None | 0.12913401683655026 | 30 | 43.59 |
| ET+RFE | 0.267494321 | 0.266524351 | None | 0.12746086210912144 | 20 | 87.35 |

### Birleştirilmiş kat dışı tahminler (OOF)

Bu sayılar ağırlık ve eşik seçiminde kullanılan eğitim kayıtlarından geldiği için iyimser olabilir. Bağımsız performans değerlendirmesi yukarıdaki dış katlarda yapıldı. Finalistlerin aynı dış sonuçlara bakılarak seçilmesi de bir seçim yanlılığı kaynağıdır.

| Aday | TP | FP | FN | TN | AP | Kesinlik | Duyarlılık | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| LR+L1 | 13916 | 41092 | 7490 | 216841 | 0.30485243 | 0.25298138 | 0.65009810 | 0.36422645 |
| RF+ANOVA | 13922 | 44704 | 7484 | 213229 | 0.28042362 | 0.23747143 | 0.65037840 | 0.34791084 |
| ET+RFE | 13916 | 48620 | 7490 | 209313 | 0.26696087 | 0.22252782 | 0.65009810 | 0.33156227 |

## Tekrar üretim ve Faz 5A sınırı

Kaynak sürümü `18680f0eec1d96fceb395641f32cd3d65d922114`. Ortak protokol, sözlük, bölme dosyası ve üç defterin özetleri doğrulanır. Python 3.12.10 x64, scikit-learn 1.10.0, tohum 42, BLAS tek iş parçacığı ve ormanlar altı işçi kullanır. İşçilerin toplama sırası son basamağı değiştirebilir. Olasılıklar ayrıca sabit ağaç sırasıyla hesaplanır ve mutlak farkın 2 × 10⁻¹⁵ değerini aşmadığı denetlenir. Eşikler için sabit sıra kullanılır. Tam hassasiyetli kararlar ve yeniden eğitim sütun sırası [JSON dosyasındadır](faz4d_karar.json).

Depo kökünden PowerShell ile çalıştırılır. Betik ekip içi doğrulama aracıdır. İlk komut yalnız iki karar dosyası da yokken oluşturur. İkinci komut kayıtları değiştirmeden hesaplamaları tekrarlar. Süreler ilk koşuya aittir ve dosya okuma hariç aday başına on kat uyarlamasını, OOF denetimini ve tam eğitim uyarlamasını kapsar.

```powershell
.\.venv\Scripts\python.exe -B -I scripts\faz4d.py --create
.\.venv\Scripts\python.exe -B -I scripts\faz4d.py --verify
```

Faz 5A’da sadece bu üç sabit aday tek test açılışında değerlendirilir. Ağırlık, sütun seçimi yöntemi, eşik ve genel tercih test sonucuna göre değiştirilmez. Ağırlıksız kesitsel öz bildirimlerden klinik veya nedensel sonuç çıkarılamaz.
