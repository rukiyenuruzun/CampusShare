DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS conversations;
DROP TABLE IF EXISTS listing_images;
DROP TABLE IF EXISTS exchange_requests;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS listing_questions;
DROP TABLE IF EXISTS listing_modes;
DROP TABLE IF EXISTS listings;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    firebase_uid TEXT UNIQUE,
    display_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    is_verified INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    categories_json TEXT,
    exchange_type TEXT NOT NULL CHECK (exchange_type IN ('Ödünç', 'Takas', 'Ücretsiz')),
    condition_grade TEXT NOT NULL CHECK (condition_grade IN ('Yeni gibi', 'İyi', 'Yıpranmış')),
    reuse_count INTEGER NOT NULL DEFAULT 0,
    material_tip TEXT NOT NULL,
    handover_point TEXT NOT NULL,
    image_filename TEXT,
    image_url TEXT,
    price REAL,
    currency TEXT NOT NULL DEFAULT 'TRY',
    reference_price REAL,
    price_ceiling REAL,
    price_status TEXT NOT NULL DEFAULT 'Fiyat yok',
    price_explanation TEXT,
    price_governance_explanation TEXT,
    price_reason_code TEXT,
    brand TEXT,
    condition_answers_json TEXT,
    passport_grade TEXT,
    condition_source TEXT NOT NULL DEFAULT 'Seller Reported',
    listing_safety TEXT NOT NULL DEFAULT 'Clear',
    publication_status TEXT NOT NULL DEFAULT 'Published',
    reason_codes_json TEXT,
    defect_notes TEXT,
    exchange_verification TEXT NOT NULL DEFAULT 'Seller Reported',
    disputed_count INTEGER NOT NULL DEFAULT 0,
    dispute_history_json TEXT,
    dispute_notes TEXT,
    status TEXT NOT NULL DEFAULT 'Aktif',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (owner_id) REFERENCES users (id)
);

CREATE TABLE listing_modes (
    listing_id INTEGER NOT NULL,
    mode TEXT NOT NULL CHECK (mode IN ('Ödünç', 'Takas', 'Ücretsiz', 'Satış')),
    PRIMARY KEY (listing_id, mode),
    FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
);

CREATE TABLE listing_images (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    image_filename TEXT,
    image_url TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
);

CREATE TABLE exchange_requests (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    receiver_name TEXT NOT NULL,
    receiver_email TEXT NOT NULL,
    request_type TEXT,
    duration TEXT,
    handover_point TEXT NOT NULL,
    handover_date TEXT,
    handover_time TEXT,
    note TEXT,
    status TEXT NOT NULL DEFAULT 'Bekliyor',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (listing_id) REFERENCES listings (id)
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reviewed_user_id INTEGER NOT NULL,
    listing_id INTEGER,
    reviewer_name TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment TEXT NOT NULL,
    seller_reply TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    replied_at TIMESTAMP,
    FOREIGN KEY (reviewed_user_id) REFERENCES users (id),
    FOREIGN KEY (listing_id) REFERENCES listings (id)
);

CREATE TABLE listing_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    asker_id INTEGER NOT NULL,
    asker_name TEXT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    answered_at TIMESTAMP,
    FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    FOREIGN KEY (asker_id) REFERENCES users (id)
);

CREATE TABLE conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    buyer_id INTEGER NOT NULL,
    seller_id INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (listing_id, buyer_id, seller_id),
    FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id) REFERENCES users (id),
    FOREIGN KEY (seller_id) REFERENCES users (id)
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'text',
    body TEXT NOT NULL,
    offer_amount REAL,
    offer_status TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users (id)
);

CREATE TABLE notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    notification_type TEXT NOT NULL,
    title TEXT NOT NULL,
    body TEXT NOT NULL,
    target_url TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

INSERT INTO users (display_name, email, is_verified) VALUES
    ('Deniz A.', 'deniz@agu.edu.tr', 1),
    ('Ece K.', 'ece@agu.edu.tr', 1),
    ('Mert Y.', 'mert@agu.edu.tr', 1);

INSERT INTO listings
    (owner_id, title, description, category, exchange_type, condition_grade, reuse_count, material_tip, handover_point)
VALUES
    (1, 'Bilimsel Hesap Makinesi', 'Ders dönemi boyunca kullanılabilir. Pili yeni değiştirildi.', 'Elektronik', 'Ödünç', 'İyi', 3, 'Plastik gövde ve elektronik bileşenler içerir. Kullanım sonunda e-atık toplama noktasına teslim edilmelidir.', 'Kütüphane Girişi'),
    (2, 'Termodinamik Ders Kitabı', 'Not alınmamış, temiz durumda ders kitabı.', 'Kitap', 'Ücretsiz', 'Yeni gibi', 1, 'Kağıt ürünüdür. Kullanılamaz hale gelirse kağıt geri dönüşümüne ayrılabilir.', 'Mühendislik Fakültesi'),
    (3, 'Mini Tost Makinesi', 'Yurt odası için küçük boy; çalışır durumda.', 'Mutfak', 'Takas', 'İyi', 2, 'Metal, plastik ve elektronik parçalardan oluşur. Arızalandığında e-atık olarak değerlendirilmelidir.', 'Yurt Lobisi'),
    (1, 'Çizim Seti', 'Pergel, cetvel ve gönye seti eksiksizdir.', 'Kırtasiye', 'Ödünç', 'İyi', 4, 'Uzun süre kullanılabilir. Kırılan plastik parçalar yerel geri dönüşüm kurallarına göre ayrılmalıdır.', 'Kütüphane Girişi'),
    (2, 'Masa Lambası', 'USB bağlantılı, üç parlaklık seviyeli.', 'Yurt Eşyası', 'Ücretsiz', 'Yıpranmış', 2, 'Elektronik bileşen içerir; evsel çöpe atılmamalıdır.', 'Öğrenci Merkezi'),
    (3, 'Arduino Başlangıç Seti', 'Temel sensörler ve bağlantı kabloları dahildir.', 'Elektronik', 'Ödünç', 'İyi', 5, 'Parçaları ayrı kutularda saklayın. Kullanım ömrü sonunda e-atık toplama noktasını kullanın.', 'Mühendislik Fakültesi');

INSERT INTO listing_modes (listing_id, mode) VALUES
    (1, 'Ödünç'), (1, 'Takas'),
    (2, 'Ücretsiz'), (2, 'Satış'),
    (3, 'Takas'),
    (4, 'Ödünç'), (4, 'Ücretsiz'),
    (5, 'Ücretsiz'),
    (6, 'Ödünç'), (6, 'Takas');

UPDATE listings
SET price = 180, price_status = 'Manuel inceleme'
WHERE id = 2;
