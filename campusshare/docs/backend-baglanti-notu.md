# CampusShare · Sosyal Özellikler Backend Bağlantı Notu

Bu 3 özellik arayüz ve prototip olarak ana kodu bozmadan ayrı branch'lerde hazırlandı:
- `feat/favoriler` → Şimdilik `localStorage` kullanır.
- `feat/bildirimler` → Şimdilik örnek liste ve `localStorage` okundu bilgisi kullanır.
- `feat/mesajlasma-pazarlik` → `prototypes/mesajlasma-pazarlik.html` altında bağımsız demoyu içerir.

## Ortak Ön Koşul
- Gerçek kullanıcı oturumu (authentication / `current_user.id`) aktif olmalıdır.

## Önerilen Veritabanı Tabloları
1. **favorites**: `id`, `user_id`, `listing_id`, `created_at`
2. **conversations**: `id`, `listing_id`, `buyer_id`, `seller_id`, `created_at`
3. **messages**: `id`, `conversation_id`, `sender_id`, `message_type` (`text` | `offer`), `body`, `offer_amount`, `offer_status` (`pending` | `accepted` | `rejected` | `countered`), `created_at`
4. **notifications**: `id`, `user_id`, `type`, `title`, `body`, `target_url`, `is_read`, `created_at`

## İş Kuralı ve Güvenlik Notu
- Fiyat teklifi (`offer`) yalnızca ilanda `Satış` modu seçiliyse ve `price` doluysa izin verilmelidir.
- Bildirim ve mesaj sorguları mutlaka sunucu tarafında giriş yapan `user_id` ile filtrelenmelidir.
- Tüm Python tarafı mevcut `main` dosyalarına dokunmadan ayrı bir Flask Blueprint (`social.py`) olarak bağlanabilir.
