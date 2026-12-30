# CDC BRFSS 2025 · Yıllık veri dosyası

[LLCP2025_XPT.zip](LLCP2025_XPT.zip) yalnızca `LLCP2025.XPT` dosyasını içerir. Kaynak, CDC’nin [2025 BRFSS yıllık veri sayfasındaki](https://www.cdc.gov/brfss/annual_data/annual_2025.html) [SAS Transport arşividir](https://www.cdc.gov/brfss/annual_data/2025/files/LLCP2025XPT.zip). Birleşik sabit hat ve cep telefonu anketi 356.158 kayıt içerir.

Proje arşivi DEFLATE ile yeniden sıkıştırıldı. CDC arşivinde dosya adının sonundaki boşluk kaldırıldı. Açılan XPT’nin baytları CDC kaynağıyla ve [proje kontrol kaydıyla](../docs/bolme_kontrol.json) eşleşir.

| XPT denetimi | Değer |
|---|---|
| Boyut | 799971280 bayt |
| SHA-256 | `D99262F8854F018A600C3538EE78E4308569AF700ABE6B92B36180336C24DEC2` |
| CRC-32 | `E721ED40` |

## Yerel kullanım

Depo kökünden bakıldığında beklenen konum `../him-verse/LLCP2025.XPT` yoludur. XPT zaten varsa dosyayı koruyun ve özetini karşılaştırın. PowerShell’de aşağıdaki komutlar yalnızca dosya yoksa arşivi açar.

~~~powershell
if (-not (Test-Path -LiteralPath '../him-verse/LLCP2025.XPT')) {
    Expand-Archive -LiteralPath './data/LLCP2025_XPT.zip' -DestinationPath '../him-verse'
}
Get-FileHash -LiteralPath '../him-verse/LLCP2025.XPT' -Algorithm SHA256
~~~

Çıktıdaki SHA-256 değerini yukarıdaki tabloyla karşılaştırın. Defterlerin tek kaynak bulabilmesi için ikinci bir XPT kopyası oluşturmayın.

## Atıf

[CDC BRFSS SSS, soru 14](https://www.cdc.gov/brfss/about/brfss_faq.htm) uyarınca veriden üretilen çalışmalarda özgün kaynak olarak CDC BRFSS belirtilmelidir.

Centers for Disease Control and Prevention (CDC). *Behavioral Risk Factor Surveillance System Survey Data*. Atlanta, Georgia. U.S. Department of Health and Human Services, Centers for Disease Control and Prevention, 2025.
