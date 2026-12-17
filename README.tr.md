# Silicon Lottery - işlemci çekirdek kalitesi ölçümü

*English: [README.md](README.md)*

Her işlemci biraz farklıdır. Aynı işlemcinin içinde bile bazı çekirdekler, aynı hızda çalışmak için diğerlerinden daha az voltaj ister. Bu küçük Windows aracı bunu çekirdek çekirdek ölçer ve hangi çekirdeklerinizin en iyi, hangisinin en zayıf olduğunu gösterir.

Araç **yalnızca okur**: sensör değerlerini okur ve her çekirdekte birkaç saniye normal bir tek çekirdek yükü çalıştırır. BIOS, sürücü ya da Windows ayarlarında hiçbir şeyi değiştirmez.

> **Beta.** Erken aşamada bir araştırma projesi, test için paylaşılıyor. **Desteklenen yol AMD Ryzen'dir. Intel desteği deneyseldir ve henüz gerçek Intel donanımında denenmedi: Intel işlemciniz varsa sonucunuzu ve geri bildiriminizi özellikle isteriz.** Ryzen'de yöntem Ryzen 5 5600X'te tekrarlanabilir, 5700X3D'de daha zayıf, 7600X'te ilk veri geldi ve gerçek overclock/undervolt payıyla ilişkisi **henüz doğrulanmadı**. Bkz. [Sınırlar](#sınırlar).

## İndirme

**[SiliconLottery.exe dosyasını indir (v0.4.1-beta)](https://github.com/emreduman-tools/silicon-lottery/releases/tag/v0.4.1-beta)**. Açılan sayfada aşağı inip *Assets* bölümündeki `SiliconLottery.exe` dosyasına tıklayın (yaklaşık 20 MB). Kurulum ya da hesap gerekmez. Exe henüz kod imzalı olmadığı için Windows SmartScreen uyarı verebilir: *Daha fazla bilgi > Yine de çalıştır* deyin ya da önce sürüm sayfasındaki SHA-256 değerini karşılaştırın. Kaynak kod incelemeniz için burada yayımlanmıştır.

## Nasıl çalışır

1. Araç, kısa bir tek iş parçacıklı yükü her seferinde tek bir çekirdeğe sabitler (çekirdek 0, 1, 2, ... sonra ters sırayla bir tur daha).
2. Çekirdek yüklüyken, AMD'nin resmî *Ryzen Master Monitoring SDK*'sı (Ryzen) ya da HWiNFO sensör okumaları (Intel, deneysel; Ryzen için de kullanılabilir) ile işlemcinin istediği tepe çekirdek voltajını kaydeder.
3. Aynı frekansta **daha düşük voltajla** çalışan çekirdek daha iyi çekirdektir ("fabrika kalite sıralaması"). Bu bir kararlılık sınırı **değildir** ve ne kadar overclock yapılabileceğini söylemez.
4. Her çekirdek iki kez ölçülür. İki tur arasındaki fark ölçüm gürültüsüdür. Çekirdekler arasındaki fark gürültüden çok büyükse sıralama güvenilirdir. Araç hangi durumda olduğunuzu söyler.

## Gerekenler

- Windows 10 veya 11, AMD Ryzen işlemci (masaüstü) ya da Intel işlemci (deneysel).
- Yönetici izni (araç izni Windows'tan kendisi ister).
- Ryzen için: AMD'nin ücretsiz **Ryzen Master Monitoring SDK**'sı: <https://www.amd.com/en/developer/ryzen-master-monitoring-sdk.html>. SDK kurulu değilse araç bu sayfayı açar ve adımları anlatır. SDK'yı biz dağıtamayız; siz kurarsınız ve AMD'nin lisansını kendiniz kabul edersiniz.
- Intel için (deneysel): ücretsiz **HWiNFO**; *Shared Memory Support* açık ve sensör penceresi çalışır durumda olmalı. Ölçüm boyunca HWiNFO açık kalmalıdır; araç adımları anlatır.

## Kullanım

1. `SiliconLottery.exe` dosyasını **Masaüstü**'ne kopyalayın (ZIP'in içinden çalıştırmayın).
2. Oyun, tarayıcı, Discord ve Ryzen Master'ı kapatın. HWiNFO'yu da kapatın; yalnızca HWiNFO ile ölçüyorsanız (Intel) açık kalmalıdır.
3. .exe'ye çift tıklayın, Windows yönetici penceresine **Evet** deyin.
4. Dilinizi seçin, kısa soruları yanıtlayın (ya da Enter'a basın).
5. Bilgisayara dokunmadan bekleyin: yaklaşık 6 dakika, ilk sonucu kararsız görünen çekirdekler yeniden test edilirse daha uzun (15 dakika civarına kadar).
6. Sonucunuzu okuyun. Bize göndermek isteğe bağlıdır (bkz. Gizlilik).

## Sonucu okumak

```
 Cekirdek  Puan     Voltaj     Ortancaya gore
 0         [#####]   1.270 V    -42 mV
 2         [#####]   1.285 V    -27 mV
 ...
 5         [#....]   1.355 V    +44 mV
```

- Çekirdekler en iyiden en zayıfa sıralanır. `[#####]` en iyi, `[#....]` en zayıftır, ama **yalnızca kendi işlemcinizin çekirdekleri arasında**. Çekirdek puanları sizi başka işlemcilerle kıyaslamaz. Sonucunuzu paylaşırsanız, aynı modelde ve aynı Curve Optimizer ayarındaki en az 10 farklı çip toplandığında topluluk yüzdeliğiniz de gösterilir (çipinizin aynı gruptaki diğer çiplere göre durumu); o zamana kadar grubunuzda şu an kaç çip olduğunu söyler.
- *Güvenilirlik*, sıralamaya ne kadar güveneceğinizi söyler. DÜŞÜK, farkların gürültüye yakın olduğu anlamına gelir.
- Araç ölçüm başında sistemin boşta olmadığını söylerse arka plandaki programları kapatıp yeniden deneyin.

## Gizlilik

Gönderim isteğe bağlıdır. Pencere sürümünde "Sonucu anonim paylaş" anahtarı başlangıç ekranında **varsayılan olarak açıktır**; başlamadan önce kapatabilirsiniz. Metin sürümünde varsayılan cevap "Hayır"dır. Paylaşım açıksa araç şunları gönderir:

- işlemci, anakart ve BIOS adı, RAM miktarı, türü ve hızı,
- Curve Optimizer ve PBO cevaplarınız ve yazdığınız takma ad,
- çekirdek başına voltaj ve frekans ölçümleri, Windows çekirdek sınıfı, program sürümü,
- rastgele bir gönderim kodu ve bu kurulumun rastgele kimliği (sonuç klasöründeki `kurulum_id.txt` dosyasında saklanır; aynı bilgisayardan gelen ölçümleri birbirine bağlar, dosyayı silerseniz yenisi oluşur).

Adınızı, seri numaralarını, Windows kullanıcı adını ve bilgisayar adını **göndermez**. Bağlantı sırasında IP adresiniz karşı sunucuya teknik olarak görünür. Lütfen takma ad olarak gerçek adınızı yazmayın.

Veriler özel bir Google E-Tablosu'nda toplanır ve yalnızca işlemciler arasında çekirdek kalitesini incelemek için kullanılır. Toplu istatistikler yayımlanabilir; tek tek satırlar yayımlanmaz. Gönderimler, siz silinmesini istemedikçe süresiz saklanır (belirli bir saklama süresi yoktur); silme için aşağıya bakın.

Gönderiminizin silinmesi için, gönderimden sonra ekranda görünen gönderim kodunu bize iletin. İletişim: bu projenin GitHub sayfasında bir konu (issue) açın ve yalnızca gönderim kodunu yazın (kişisel bilgi yazmayın).

## Sorun giderme

| Sorun | Ne yapmalı |
|---|---|
| Windows SmartScreen / antivirüs .exe için uyarı veriyor | .exe henüz kod imzalı değil. *Ek bilgi > Yine de çalıştır* deyin, aşağıdaki SHA-256 ile doğrulayın ya da kaynaktan kendiniz derleyin. |
| SDK kurulumu "Access Denied" diyor | Kurulum dosyasına sağ tık > *Yönetici olarak çalıştır*. |
| "AMD'nin ölçüm programı hemen kapandı" | İşlemciniz büyük olasılıkla AMD SDK'sı tarafından desteklenmiyor (özellikle Ryzen 1000/2000). Bu bilgiyi yine de gönderebilirsiniz. |
| Sonuçlar Temp klasörüne kaydedildi | .exe'yi ZIP'in içinden çalıştırdınız. Önce Masaüstü'ne kopyalayın. |
| "Sistem boşta görünmüyor" uyarısı ya da çok sayıda çekirdeğin "yeniden test" edilmesi | Arka plandaki programlar (oyun, tarayıcı, video) ölçümü bozar. Kapatın, bir dakika bekleyin, yeniden çalıştırın. |
| Gönderim başarısız (internet yok / erişim engelli) | Sonuç dosyasının bir kopyası Masaüstü'ne bırakılır; bize elle gönderebilirsiniz. |

## Sınırlar

- Yalnızca tek CCD'li Zen 3 (5600X, 5700X3D) ve bir Zen 4 sonucu (7600X) üzerinde denendi. Diğer modeller "deneysel" olarak işaretlenir.
- Voltaj yayılımı düşük işlemcilerde (5700X3D) yalnızca en iyi iki çekirdek güvenilir biçimde ayırt edilebildi.
- Sıralama voltaja dayanır. Gerçek overclock ya da undervolt sonuçlarını öngörüp öngörmediğini **henüz test etmedik**.
- Ryzen 1000/2000, AMD'nin SDK'sı tarafından büyük olasılıkla desteklenmiyor.
- Intel desteği deneyseldir (HWiNFO tabanlı) ve henüz gerçek Intel donanımında değil, yalnızca sentetik veriyle denendi.
- Yüklü bir bilgisayardaki sonuç güvenilir değildir. Araç sizi uyarır ama sisteminizi sizin yerinize temizleyemez.
- Topluluk yüzdeliği ("çipim başkalarına göre ne kadar şanslı") yalnızca sonucunuzu paylaşırsanız ve aynı işlemci modeli ile Curve Optimizer ayarında en az 10 farklı çip paylaşılmışsa görünür. O zamana kadar yalnızca kendi çekirdeklerinizin sıralamasını ve grubunuzdaki çip sayısını görürsünüz.

## Kaynaktan derleme

Yalnızca kendi kişisel, ticari olmayan kullanımınız içindir (bkz. `LICENSE`).

```
python -m pip install pyinstaller
build_exe.bat
```

`build_exe.bat`, `dist\SiliconLottery.exe` dosyasını oluşturur ve SHA-256 değerini yazar. Resmî beta sürüm özeti: `959bb16e30517a8a7b80004026acdfddbbda3ac09b66fe5b6994408d9d86d8cd`

Ölçüm mantığı `ryzen_cekirdek_deney.py` içindedir (tek başına da kullanılabilir); `silikon_piyango.py` ise kullanıcı dostu kabuktur (diller, sonuç ekranı, gönderim).

## Yasal uyarı

Bu, bağımsız bir hobi projesidir. Önceden ayıklanmış işlemci satan ve 2021'de kapanan ABD'li Silicon Lottery şirketiyle ilgisi yoktur; "silicon lottery" (silikon piyangosu) çipler arası kalite farkı için meraklıların kullandığı yaygın bir terimdir. AMD ile bağlantılı değildir ve AMD tarafından onaylanmamıştır. "AMD", "Ryzen" ve "Ryzen Master", Advanced Micro Devices, Inc.'in ticari markalarıdır. "Intel", Intel Corporation'ın ticari markasıdır; HWiNFO kendi yazarının ürünüdür. Araç olduğu gibi, garantisiz sunulur. Lisans: tüm hakları saklıdır, bkz. `LICENSE` dosyası. Kişisel, ticari olmayan amaçla ücretsiz kullanılabilir; kopyalama, değiştirme, yeniden dağıtma ve ticari kullanım yazılı izne bağlıdır. Kaynak kod yalnızca incelenebilsin diye yayımlanmıştır (açık kaynak değildir). .exe içindeki üçüncü taraf bileşenler ve lisansları için `THIRD_PARTY_NOTICES.md` dosyasına bakın.
