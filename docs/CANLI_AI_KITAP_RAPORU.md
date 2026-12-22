# CANLI AI ve kitap kaynakları

## Bulgular

- PDF tabanlı vaka üretimi, konu seçilmediğinde her kitaptan çoğunlukla ilk 25 sayfayı kullanıyordu. Sözlü ve pratik sınavlarda da aynı yüksek puanlı bölümler seçiliyordu.
- API anahtarı eksik veya sağlayıcı kotası dolu olduğunda sabit demo vakaları gerçek üretim gibi sunulabiliyordu.
- Sözlü ve pratik sınavların kaynak seçimi tek kitapla sınırlıydı.

## Değişiklikler

- Vaka üretiminde kitap başına bölüm ve sayfa örneklemesi yapılıyor. Konu ve yetkinlik eşleşmesi seçimde ağırlık taşıyor. Son kullanılan sayfalar geçici olarak daha düşük öncelik alıyor.
- Birden fazla kitap aynı istekte kaynak olarak kullanılıyor. Vaka ekranında kullanılan bölüm ve sayfa aralıkları gösteriliyor. Seçilen tek konu varsa o bölümle sınırlandırılıyor.
- Sözlü ve pratik sınavlarda beş kitaba kadar seçim yapılabiliyor. Kaynakların kullanıcıya ait olması sunucuda doğrulanıyor.
- Üretim istemine klinik açıdan uygun çeşitlilik talimatı ve rastgele değişkenler ekleniyor. Benzer hasta öyküleri süreç içindeki son 12 öyküyle karşılaştırılıyor. Çok benzer sonuç 409 ile reddediliyor.
- Eksik anahtar ve sağlayıcı hataları açıkça bildiriliyor. Yeni vaka üretimi sessizce demo şablonuna dönmüyor.
- PDF kütüphanesinde çoklu yükleme ve dosya başına 100 MB sınırı eklendi.

## Yerel kitap incelemesi

Yerel kitap klasöründe 8 PDF bulundu. Toplam 3.431 sayfanın 3.417'sinden 30 karakterden fazla metin çıkarılabildi. Yerel içe aktarma 1.096 konu kaydı oluşturdu ve kitapları yerel yönetici kütüphanesine ekledi. Görseller PDF olarak içe aktarılmadı. İnceleme metin çıkarma, sayfa ve başlık yapısını kapsıyor. Tüm kitapların klinik doğruluğu uzman tarafından doğrulanmadı. OCR gerektiren sayfalar olabilir.

Kitapların kendisi ve kullanıcı verileri Git'e eklenmedi. Canlı Render hesabının kütüphanesine yükleme yapılmadı. Canlı kullanım için PDF'leri ilgili hesapta kütüphaneye yükleyin. Render'da kalıcı depolama yapılandırılmalıdır. Ücretsiz geçici dosya sistemi yeniden başlatmada verileri kaybedebilir.

## Doğrulama

- Python derleme kontrolü ve 20 otomatik test başarılı.
- Ön yüz üretim derlemesi başarılı.
- Yeni testler çoklu kaynak, sahiplik, benzer öykü ve sağlayıcı hata davranışını kapsıyor.
- Gerçek sağlayıcıyla klinik kalite ve canlı Render üzerinde uçtan uca üretim doğrulanmadı. Sağlayıcı anahtarı, kota ve model desteği gereklidir.

Kaynak araması metin ve başlık tabanlıdır. Her seçilen kitabın tüm içeriği tek seferde modele gönderilmez. Üretilen sınavlar eğitim amaçlıdır ve klinik uzman kontrolü gerektirir.
