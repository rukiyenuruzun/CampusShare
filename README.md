# CampusShare

CampusShare, AGÜ öğrencilerinin kısa süre kullanacağı ürünleri kampüs içinde ödünç almasını, takas etmesini, ücretsiz edinmesini veya uygun fiyatla satın almasını kolaylaştıran bir başlangıç web uygulamasıdır.

İlan arama ve filtreleme, çoklu paylaşım seçeneğiyle ilan oluşturma, ürün fotoğrafı, isteğe bağlı satış fiyatı, kullanıcı profili, değerlendirme ve teslim noktası seçerek talep gönderme akışları çalışır.

## Yerel kurulum

PowerShell içinde:

```powershell
cd "C:\Users\Rükiye\Documents\GLB\CampusShare"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Tarayıcıda `http://127.0.0.1:5000` adresini açın. Yerel geliştirmede SQLite ve `instance/uploads` klasörü kullanılır.

## Ücretsiz Vercel + Firebase dağıtımı

Vercel ortamında aşağıdaki değişkenler tanımlandığında veriler Firestore'a, fotoğraflar Vercel Blob'a kaydedilir:

- `SECRET_KEY`: Uzun ve rastgele bir Flask anahtarı
- `DATA_BACKEND`: `firestore`
- `FIREBASE_SERVICE_ACCOUNT_JSON`: Firebase servis hesabı JSON dosyasının tamamı
- `BLOB_READ_WRITE_TOKEN`: Blob deposu projeye bağlanınca Vercel tarafından eklenir

### Firebase

1. Firebase Console'da Spark planında bir proje oluşturun.
2. Firestore Database bölümünden Standard sürümünde bir veritabanı oluşturun.
3. Project Settings > Service accounts bölümünden yeni bir private key üretin.
4. JSON dosyasını repoya eklemeyin. İçeriğinin tamamını Vercel Environment Variables alanına `FIREBASE_SERVICE_ACCOUNT_JSON` adıyla ekleyin.

### Vercel Blob

1. Vercel projesinde Storage > Create Database > Blob yolunu açın.
2. Herkese açık bir Blob deposu oluşturup projeye bağlayın.
3. `BLOB_READ_WRITE_TOKEN` değişkeninin projeye otomatik eklendiğini kontrol edin.

### Deploy

GitHub deposunu Vercel'e import edin. Flask uygulaması kökteki `app.py` üzerinden otomatik algılanır. İlk çalışmada örnek kullanıcılar ve ilanlar boş Firestore veritabanına bir kez eklenir.

## Proje yapısı

- `campusshare/routes.py`: Sayfalar ve form akışları
- `campusshare/repository.py`: SQLite ve Firestore veri erişimi
- `campusshare/db.py`: Yerel SQLite bağlantısı ve geçişler
- `campusshare/schema.sql`: Yerel veritabanı şeması
- `campusshare/templates/`: HTML ekranları
- `campusshare/static/`: Arayüz stilleri ve JavaScript
- `PROJECT_NOTES.md`: Proje kapsamı ve yol haritası

## Sonraki geliştirme adayları

1. Firebase Authentication ile AGÜ e-posta girişi
2. Kullanıcıya özel yönetim işlemleri
3. Talep kabulü ve teslim durumu
4. ReUse Passport Lite ayrıntılarının genişletilmesi
5. Yönetim ve moderasyon ekranı
