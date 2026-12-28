# HİM-VERSE · Faz 5A | BRFSS 2025 genel test sonuçları

**Testten önce belirlenen tercih LR + L1 olarak kaldı.** Üç adayın tamamı AP hedefini geçti. Hiçbiri 0,65 duyarlılık hedefine ulaşmadı. LR + L1 bu hedefi yaklaşık 0,18 yüzde puanla kaçırdı.

Üç aday aynı 69.835 kişilik test kümesinde birer kez değerlendirildi. Pozitif sınıfta 5.352, negatif sınıfta 64.483 kişi vardı. Sınıf 1, en az iki kronik hastalık grubunu bildiren katılımcıları gösterir. Ayarlar ve eşikler [Faz 4D kararında](faz4d_karar.md) sabitlendi. Teste göre değiştirilmedi.

## Test ölçütleri

AP, sınıf 1 için ortalama kesinliktir. ROC-AUC ve AP olasılık sıralamasına dayanır. Kesinlik, duyarlılık ve F1 için sınıf 1 olasılığı eşiğe eşit veya büyükse pozitif karar verildi.

| Aday | Eşik | AP | Kesinlik | Duyarlılık | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| LR+L1 | 0.12911850732156824 | 0.29929030 | 0.25088595 | 0.64816891 | 0.36174983 | 0.84563880 |
| RF+ANOVA | 0.12913401683655026 | 0.27817095 | 0.23255655 | 0.63770553 | 0.34082285 | 0.82910821 |
| ET+RFE | 0.12746086210912144 | 0.26258966 | 0.21808104 | 0.63957399 | 0.32525656 | 0.81690116 |

## Genel hata matrisleri

Satırlar gerçek, sütunlar tahmin edilen sınıflardır. Her iki eksen 0, 1 sırasındadır.

| Aday | TN | FP | FN | TP | Matris |
|---|---:|---:|---:|---:|---|
| LR+L1 | 54125 | 10358 | 1883 | 3469 | `[[54125, 10358], [1883, 3469]]` |
| RF+ANOVA | 53220 | 11263 | 1939 | 3413 | `[[53220, 11263], [1939, 3413]]` |
| ET+RFE | 52210 | 12273 | 1929 | 3423 | `[[52210, 12273], [1929, 3423]]` |

## Eğitimdeki dış doğrulama ile kıyas

AP alt sınırı 0.126630904 olarak korundu (4D kukla ortalaması + 0,05). CV sütunları beş dış katın ortalamalarını, farklar test eksi CV değerlerini gösterir.

| Aday | CV AP | CV kesinlik | CV duyarlılık | CV F1 | AP farkı | Duyarlılık farkı |
|---|---:|---:|---:|---:|---:|---:|
| LR+L1 | 0.30533761 | 0.25241595 | 0.65252723 | 0.36401541 | -0.00604731 | -0.00435832 |
| RF+ANOVA | 0.28081412 | 0.23692967 | 0.65280756 | 0.34766086 | -0.00264317 | -0.01510203 |
| ET+RFE | 0.26733917 | 0.21796753 | 0.66742962 | 0.32857484 | -0.00474951 | -0.02785562 |

## Yorum sınırları ve doğrulama

Tek test ayrımında gözlenen farklar kesin üstünlük göstermez. Ağırlıksız kesitsel öz bildirimler hatırlama ve yanıt yanlılığından etkilenebilir. Bu sonuçlar klinik tanı veya nedensellik göstermez.

Codex desteğiyle hazırlanan [genel doğrulama betiği](../scripts/faz5a.py) sentetik örneği, [genel JSON](faz5a_sonuc.json) özetini, matrisleri, destekleri ve raporu yazmadan denetler. AP ve ROC-AUC tek eşikteki matristen yeniden hesaplanamaz. Bu iki ölçüt için yayımlanan değerlerin bütünlüğü kontrol edilir. Komut gerçek testi tekrarlamaz.

```powershell
python -B scripts\faz5a.py --verify
```
