# Yönetici kurulumu

## İlk yönetici

Sunucuda güçlü, rastgele bir `ALTUG_ADMIN_BOOTSTRAP_TOKEN` ve seçtiğiniz
`ALTUG_ADMIN_USERNAME` tanımlayın. Token en az 32 karakter olmalıdır.
Kayıt ekranında bu kullanıcı adıyla kayıt olurken **İlk yönetici kurulumu**
alanına tokenı girin. Kurulum yalnızca henüz yönetici yokken çalışır.
Başarılı girişten sonra bootstrap tokenını sunucu ayarlarından kaldırın.
Mevcut bir hesabı yönetici yapmak için sunucuda, uygulamanın aynı
`ALTUG_DATA_DIR` dizinini kullanarak önce
`python backend/promote_admin.py --username HESAP` ile önizleyin.
Doğru hesabı doğruladıktan sonra `--apply` ekleyin.

Boş bir kurulumda sunucuda `python backend/create_admin.py --username altug`
komutu ilk yöneticiyi oluşturur ve parolayı gizli olarak iki kez ister.
Uygulamanın kullandığı `ALTUG_DATA_DIR` diziniyle çalıştırın. Bu komut
mevcut yönetici varsa çalışmaz. Parola Git'e eklenmez.

## Üyelik yönetimi

Yönetici girişinde menüde Admin görünür. Üyeleri onaylayabilir, engelleyebilir,
ücretsiz veya premium olarak işaretleyebilir ve süre/kullanım sınırı olan
davetler oluşturup iptal edebilirsiniz. Davet kodu yalnızca oluşturulduğu
anda gösterilir. Davetle kayıt olan kullanıcı yönetici onayından sonra giriş
yapabilir. Engellenen hesabın mevcut oturumu da API erişimini kaybeder.

Üretimde kayıt varsayılan olarak kapalıdır. Yönetici tarafından oluşturulan
davetler bu modda çalışır. Yerel açık kayıt da yönetici onayı gerektirir.
`ALTUG_REGISTRATION_MODE=open` herkese kayıt olanağı verir.
Eski `invite` modu ve `ALTUG_INVITE_CODE` yapılandırması da desteklenir.

Premium alanı yönetim amaçlı plan etiketidir. Ödeme, abonelik yenileme veya
premium özellik kotası henüz uygulanmamıştır.

## Dağıtım

Kalıcı SQLite ve yüklemeler için `ALTUG_DATA_DIR` kalıcı diske işaret etmelidir.
Kalıcı, güçlü `AUTH_SECRET` yapılandırın ve HTTPS kullanın. Birden fazla
sunucu çalıştırılacaksa SQLite ve süreç içi hız sınırı yerine ortak veri ve
hız sınırlama altyapısı gerekir. Yönetici işlemleri `admin_audit` tablosuna
kaydedilir. Kullanıcıların parola veya sağlayıcı anahtarları panelde gösterilmez.

## Test

Yönetici panelinden parola değiştirildiğinde eski oturumların tamamı geçersiz olur.

`python -m unittest discover -s tests -v` ve
`python -m unittest discover -s backend -p test_auth_isolation.py -v`
komutlarını bağımlılıklar kurulduktan sonra çalıştırın. Frontend için
`npm ci` ve `npm run build` komutlarını frontend dizininde çalıştırın.

## Üyeliksiz giriş (geçici)

Giriş ekranı şimdilik kapalıdır. Her tarayıcı `POST /api/auth/guest` ile kendi misafir oturumunu alır ve yalnızca kendi verisini görür.

- Üyeliği geri açmak için ortam değişkeni olarak `ALTUG_MEMBERSHIP=on` tanımlayın.
- Mevcut hesaplar adresin sonuna `#giris` ekleyerek giriş yapabilir.
- Hesaplar ve hesap verileri silinmedi.

## V2 yapay zeka anahtarları

- Sağlayıcı anahtarları kullanıcı ayarlarında, sunucudaki SQLite içinde şifrelenmeden saklanır.
- **Bu cihazda hatırla** varsayılan olarak kapalıdır. İşaretlenirse anahtar ayrıca tarayıcının localStorage alanına yazılır ve sunucu verisi silinince otomatik geri yüklenir. O tarayıcıyı kullanan herkes anahtara ulaşabilir.
- Üye hesaplarının cihaz kayıtları ayrıdır. Aynı tarayıcıdaki misafir oturumları ortak kaydı kullanır.
- **Sil** hem sunucudaki hem cihazdaki kaydı kaldırır.
- Gemini dışındaki sağlayıcılarda 12 soruluk vaka iki istekle hazırlanır: önce Almanca, sonra Türkçe.

## Kitapların saklanması

- Sunucu yüklenen PDF'in yalnızca metnini ve konu başlıklarını tutar (`*.book.json.gz`); PDF işlendikten sonra silinir. Eski PDF kayıtları çalışmaya devam eder.
- Misafir oturumlarında aynı metin tarayıcının IndexedDB alanında (`altug_ai_books`) da saklanır ve sunucu verisi silinince kendiliğinden geri yüklenir. O tarayıcıyı kullanan herkes kitaplara ulaşabilir.
- Üye hesaplarının kitapları tarayıcıda saklanmaz; onlar için kalıcı disk gerekir.
- Taranmış (yalnızca resim) kitaplarda metin çıkmaz; yükleme sırasında uyarı verilir.
