# CampusShare

CampusShare, AGÜ öğrencilerinin kısa süre kullanacağı ürünleri kampüs içinde ödünç almasını, takas etmesini veya ücretsiz edinmesini kolaylaştıran bir başlangıç web uygulamasıdır.

Bu depo şu an ilk geliştirme iskeletidir. İlan arama ve filtreleme, çoklu paylaşım seçeneğiyle ilan oluşturma, isteğe bağlı satış fiyatı, ürün ayrıntısı, kullanıcı profili, değerlendirme ve teslim noktası seçerek talep gönderme akışları çalışır. Gerçek e-posta doğrulama, oturum açma, yönetim paneli ve etki hesaplama sonraki sürümlere bırakılmıştır.

## Kurulum

PowerShell içinde:

```powershell
cd "C:\Users\Rükiye\Documents\GLB\CampusShare"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Tarayıcıda `http://127.0.0.1:5000` adresini açın.

## Mevcut yapı

- `campusshare/routes.py`: Sayfalar ve form akışları
- `campusshare/db.py`: SQLite bağlantısı ve başlangıç verisi
- `campusshare/schema.sql`: Kullanıcı, ilan ve talep tabloları
- `campusshare/templates/`: HTML ekranları
- `campusshare/static/style.css`: Arayüz tasarımı
- `PROJECT_NOTES.md`: Proje teklifinden çıkarılan kapsam ve yol haritası

## Sonraki geliştirme adayları

1. AGÜ e-posta adresiyle kayıt ve giriş
2. Kullanıcı profili ve gizlilik kuralları
3. Değişim sonrası üç soruluk değerlendirme
4. ReUse Passport Lite ayrıntılarının genişletilmesi
5. Yönetim ve moderasyon ekranı
6. Pilot verilerinden tasarruf ve yeniden kullanım özeti
