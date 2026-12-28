# §9 · HİM-VERSE ekip karşılaştırması

**Tam lojistik regresyon, 17 yol arasında en yüksek dış çapraz doğrulama AP’sini verdi.** Ekip, her özellik seçimi yönteminden bir finalist belirledi. Bu üç aday arasında testten önce seçilen **LR + L1**, tek test değerlendirmesinde 0.299290 AP ve 0.648169 duyarlılık elde etti. Tercih ve eşikler korundu.

## Ekip tablosu

ÇD hücreleri beş dış katın aritmetik ortalamasını ve örnek standart sapmasını (n−1) gösterir. TEST sütunları aynı 69.835 kayıttaki tek değerlendirmeye aittir. AP ortalama kesinliktir. Eğitim süresi, ilgili defterdeki beş dış yeniden eğitim (refit) süresinin saniye cinsinden toplamıdır. İç arama, tahmin ve tüm eğitimde son uyarlama bu süreye girmez. Nihai sütun sayısı, 279.339 eğitim kaydında yeniden öğrenilen kodlanmış sütun sayısıdır.

| Üye | Yöntem | Nihai sütun | Model | AP ÇD | AP TEST | Kesinlik ÇD | Kesinlik TEST | Duyarlılık ÇD | Duyarlılık TEST | F1 ÇD | F1 TEST | ROC-AUC TEST | Eğitim ∑ refit (s) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Hakan Dolay | L1 | 81 | LR | 0.305338 ± 0.004311 | 0.299290 | 0.252416 ± 0.002670 | 0.250886 | 0.652527 ± 0.010856 | 0.648169 | 0.364015 ± 0.004387 | 0.361750 | 0.845639 | 18.200 |
| Mert Bilge | ANOVA | 30 | RF | 0.280814 ± 0.004543 | 0.278171 | 0.236930 ± 0.002951 | 0.232557 | 0.652808 ± 0.006075 | 0.637706 | 0.347661 ± 0.003246 | 0.340823 | 0.829108 | 15.877 |
| İrem Altuntaş | RFE | 20 | ET | 0.267339 ± 0.002885 | 0.262590 | 0.217968 ± 0.001677 | 0.218081 | 0.667430 ± 0.015210 | 0.639574 | 0.328575 ± 0.001123 | 0.325257 | 0.816901 | 32.530 |

LR lojistik regresyonu, DT karar ağacını, RF Random Forest’ı, ET Extra Trees’i belirtir. L1 katsayı büyüklüğüne göre seçim, ANOVA tek değişkenli F filtresi, RFE sığ karar ağacıyla özyinelemeli elemedir. Tam gösterimde 20 girdi 111 sütuna açılır.

## 17 benzersiz yol

Üç defterdeki 135 dış kat kaydı 27 özet verir. Aynı 25 dış kayıt ve 20 iç arama üç defterde eşleşti. Kukla ve dört tam yol birer kez sayıldı. ÇD sütun sayıları katlardaki aralığı gösterir. AP farkı, aynı dış katlarda eğitim AP’si eksi doğrulama AP’sinin ortalamasıdır.

**Hedefler yalnız ÇD için değerlendirildi.** Ortalama AP ≥ 0.126630904 (kukla + 0,05) ve ortalama duyarlılık ≥ 0,65. Karar yuvarlamadan önce verildi. Son sütundaki TEST sırası AP, kesinlik, duyarlılık, F1’dir. — o yol için test yapılmadığını gösterir.

| Yol | ÇD sütun | AP ÇD | Kesinlik ÇD | Duyarlılık ÇD | F1 ÇD | AP farkı | ÇD hedefleri | TEST (AP / P / R / F1) |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Dummy+Tam | 111 | 0.076631 ± 0.000008 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | 0.000000 ± 0.000000 | +0.000000 | Eksik AP ve duyarlılık | — |
| LR+Tam | 111 | 0.305626 ± 0.004362 | 0.252072 ± 0.003207 | 0.651032 ± 0.009835 | 0.363424 ± 0.004665 | +0.001217 | İkisi de | — |
| DT+Tam | 111 | 0.253456 ± 0.002785 | 0.214534 ± 0.004443 | 0.662198 ± 0.011642 | 0.324015 ± 0.004172 | +0.031757 | İkisi de | — |
| RF+Tam | 111 | 0.292746 ± 0.004112 | 0.243054 ± 0.001257 | 0.649023 ± 0.009159 | 0.353657 ± 0.002480 | +0.060469 | Eksik duyarlılık | — |
| ET+Tam | 111 | 0.285530 ± 0.002176 | 0.237791 ± 0.001821 | 0.651452 ± 0.010032 | 0.348390 ± 0.002374 | +0.058557 | İkisi de | — |
| **LR+L1** | 78–83 | 0.305338 ± 0.004311 | 0.252416 ± 0.002670 | 0.652527 ± 0.010856 | 0.364015 ± 0.004387 | +0.001311 | İkisi de | 0.299290 / 0.250886 / 0.648169 / 0.361750 |
| DT+L1 | 78–83 | 0.253776 ± 0.003164 | 0.214341 ± 0.004250 | 0.663506 ± 0.010012 | 0.323962 ± 0.004151 | +0.031061 | İkisi de | — |
| RF+L1 | 78–83 | 0.294085 ± 0.003384 | 0.244355 ± 0.001411 | 0.651499 ± 0.006323 | 0.355402 ± 0.001843 | +0.057798 | İkisi de | — |
| ET+L1 | 78–83 | 0.284800 ± 0.001823 | 0.236890 ± 0.001078 | 0.651966 ± 0.006179 | 0.347505 ± 0.001193 | +0.055149 | İkisi de | — |
| LR+ANOVA | 30 | 0.282862 ± 0.005094 | 0.238008 ± 0.002450 | 0.648416 ± 0.008045 | 0.348202 ± 0.003682 | +0.000599 | Eksik duyarlılık | — |
| DT+ANOVA | 30 | 0.254727 ± 0.003918 | 0.214069 ± 0.005669 | 0.668178 ± 0.017101 | 0.324131 ± 0.004631 | +0.027766 | İkisi de | — |
| **RF+ANOVA** | 30 | 0.280814 ± 0.004543 | 0.236930 ± 0.002951 | 0.652808 ± 0.006075 | 0.347661 ± 0.003246 | +0.048766 | İkisi de | 0.278171 / 0.232557 / 0.637706 / 0.340823 |
| ET+ANOVA | 30 | 0.274191 ± 0.003753 | 0.228771 ± 0.001432 | 0.649817 ± 0.006109 | 0.338401 ± 0.002001 | +0.035289 | Eksik duyarlılık | — |
| LR+RFE | 20 | 0.267576 ± 0.005637 | 0.219964 ± 0.003778 | 0.648743 ± 0.004971 | 0.328525 ± 0.004617 | -0.000031 | Eksik duyarlılık | — |
| DT+RFE | 20 | 0.257216 ± 0.001732 | 0.212747 ± 0.005735 | 0.663645 ± 0.016685 | 0.322082 ± 0.004946 | +0.023819 | İkisi de | — |
| RF+RFE | 20 | 0.274670 ± 0.004425 | 0.230926 ± 0.001858 | 0.648837 ± 0.009454 | 0.340605 ± 0.002191 | +0.049878 | Eksik duyarlılık | — |
| **ET+RFE** | 20 | 0.267339 ± 0.002885 | 0.217968 ± 0.001677 | 0.667430 ± 0.015210 | 0.328575 ± 0.001123 | +0.022998 | İkisi de | 0.262590 / 0.218081 / 0.639574 / 0.325257 |

## Seçim, başarısız denemeler ve hata yorumu

İçte üç kat ile sınıf ağırlığı arandı. Eşik yalnız iç kat dışı tahminlerden seçildi. 4D’de tam yollar referans alındı. Her yöntemde iki ÇD hedefini sağlayanlar arasında önce AP, eşitlikte F1 ve ardından LR, DT, RF, ET sırası uygulandı. Üç finalist aynı kuralla karşılaştırıldı. Son ağırlık ve eşik için eğitimde yapılan ayrı beş katlı ayarlamanın puanları tabloda dış doğrulama olarak kullanılmadı.

- **Tam ve L1.** Tam LR’nin ÇD AP’si 0.305626. LR + L1’in tam LR’ye göre AP farkı -0.000289, F1 farkı +0.000591. Küçük farklar kesin üstünlük göstermez. Tam LR için test sonucu yoktur.
- **Elenen yollar.** ANOVA’da LR ve RFE’de RF kendi yöntemlerinde en yüksek AP’yi verdi. ÇD duyarlılıkları sırasıyla 0.648416 ve 0.648837 kaldığı için finalist olamadılar. Çoğunluk kuklası hiçbir pozitif kayıt yakalamadı.
- **Aşırı uyum.** Eğitim ile dış doğrulama arasındaki en büyük ortalama AP farkı RF Tam’da 0.060469, LR + L1’de 0.001311. RF’nin eğitim başarısının dış katlara aynı ölçüde taşınmaması aşırı uyum riskine işaret eder.
- **Test hataları.** LR + L1’in test AP’si ÇD ortalamasından 0.006047 düşük çıktı. 5352 gerçek pozitifin 1883’i kaçtı. 13827 pozitif tahminin 10358’i yanlış alarmdı. Yanlış alarmların pozitif tahminlerdeki payı %74.91, gerçek negatiflerdeki oranı %16.06. Bu oranların paydaları farklıdır.

Dış katlar aynı eğitim örneklerini kısmen paylaşır. Standart sapma katlar arası değişimi betimler. Tek test ayrımı ve aynı ÇD sonuçlarıyla finalist belirlenmesi genelleme yorumunu sınırlar. RFE’de eşit sıfır önemleri sütun sırasına duyarlıdır. Ağırlıksız, kesitsel öz bildirimler klinik tanı veya nedensellik göstermez.

## Kaynaklar ve doğrulama

Codex desteğiyle hazırlanan bu özet kayıtlı genel sonuçları birleştirir. Defterlerdeki sekiz ondalıklı AP’ler ve karışıklık matrisi sayımları kullanıldı. Test AP ve ROC-AUC değerleri 5A kaydından gelir. Tek bir hata matrisi bu iki ölçüyü yeniden hesaplamaya yetmez.

- [Hakan Dolay · L1 defteri](../HakanDolay_23040301075_HIM-VERSE_FET445_1.ipynb)
- [Mert Bilge · ANOVA defteri](../MertBilge_23040301097_HIM-VERSE_FET445_2.ipynb)
- [İrem Altuntaş · RFE defteri](../IremAltuntas_23040301098_HIM-VERSE_FET445_3.ipynb)
- [Ortak protokol](ortak_protokol.md) ve [bölme denetimi](bolme_kontrol.json)
- [ÇD ve karar kaydı](faz4d_karar.json) ile [seçim gerekçesi](faz4d_karar.md)
- [Test sonuçları](faz5a_sonuc.json) ve [genel hata analizi](faz5b_hata_analizi.md)
- [Yazmasız denetim](../scripts/faz6a.py) · Depo kökünde `python -B scripts/faz6a.py --verify`
