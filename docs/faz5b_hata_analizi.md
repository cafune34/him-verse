# HİM-VERSE · Faz 5B | Genel hata analizi

**Önceden seçilen LR + L1, üç aday arasında hem en az yanlış alarmı hem en az kaçan pozitifi verdi.** Bu karşılaştırma [Faz 5A genel sonuçlarına](faz5a_sonuc.json) dayanır. 69.835 kaydın 5.352’si pozitif, 64.483’ü negatiftir. Sınıf 1 en az iki kronik hastalık grubunun bildirilmesidir. Modeller, eşikler ve tercih değişmedi.

## Hataların sayısı ve paydası

| Aday | FP | FN | TP | TN | FPR | FNR | Yanlış alarm payı | Duyarlılık | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| LR+L1 | 10358 | 1883 | 3469 | 54125 | %16,06 | %35,18 | %74,91 | %64,82 | 0.361750 |
| RF+ANOVA | 11263 | 1939 | 3413 | 53220 | %17,47 | %36,23 | %76,74 | %63,77 | 0.340823 |
| ET+RFE | 12273 | 1929 | 3423 | 52210 | %19,03 | %36,04 | %78,19 | %63,96 | 0.325257 |

FP yanlış alarmı, FN kaçan pozitifi, TP ve TN doğru pozitif ve negatif kararları gösterir. FPR = FP / (FP + TN) gerçek negatifleri, FNR = FN / (TP + FN) gerçek pozitifleri temel alır. Yanlış alarm payı FP / (TP + FP) ile yalnız pozitif tahminler içinde hesaplanır. Duyarlılık 1 − FNR, F1 ise 2TP / (2TP + FP + FN) olarak hesaplanır.

LR + L1 ile 13827 pozitif tahminin 10358 tanesi yanlış alarmdır. Pozitif tahminler içinde yanlış alarm payı %74,91 oldu. Gerçek negatifler içinde aynı hataların oranı %16,06 düzeyindedir. Fark, kullanılan paydalardan kaynaklanır.

- RF+ANOVA ile karşılaştırıldığında LR + L1 için yanlış alarm sayısı 905, kaçan pozitif sayısı 56 daha düşüktür.
- ET+RFE ile karşılaştırıldığında LR + L1 için yanlış alarm sayısı 1915, kaçan pozitif sayısı 46 daha düşüktür.

Üç aday da 0,65 duyarlılık hedefinin altında kaldı. Genel sayımlar modellerin aynı kişilerde hata yapıp yapmadığını göstermez.

## Yöntem ve sınırlar

Her alan kendi içinde ayrı değerlendirildi. Alanlar toplanmadı, kesişim kurulmadı. Eksik yanıtlar ayrı tutuldu ve doldurulmadı. Sıfır paydada ölçüt tanımsızdır. Tanımlı sıfırlar korunur. Duyarlılık için %95 Wilson aralığının paydası gerçek pozitif sayısıdır. Bu sayı 30’un altındaysa küçük destek uyarısı yalnız betimseldir.

Kesitsel öz bildirimler ağırlıksızdır. Wilson aralığı basit binom yaklaşımına dayanır ve anket tasarımına göre düzeltilmemiştir. Küçük farklar tek başına üstünlük, neden veya gruplar arasında adalet hakkında kesin bir sonuç göstermez.

## Yazmasız doğrulama

Codex desteğiyle hazırlanan [betik](../scripts/faz5b.py) yalnız standart Python kütüphanesini kullanır. Depo kökünde aşağıdaki komut yapay sınamaları çalıştırır, yayımlanmış 5A JSON’unu ve bu raporu doğrular. Özel girdiye erişmez, eğitim veya test çalıştırmaz.

~~~powershell
python -B scripts\faz5b.py --verify
~~~
