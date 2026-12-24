import json
import sqlite3

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    database = g.pop("db", None)
    if database is not None:
        database.close()


def init_db():
    database = get_db()
    with current_app.open_resource("schema.sql") as schema_file:
        database.executescript(schema_file.read().decode("utf-8"))


def ensure_database():
    database = get_db()
    table = database.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'listings'"
    ).fetchone()
    if table is None:
        init_db()

    user_columns = {
        row["name"] for row in database.execute("PRAGMA table_info(users)").fetchall()
    }
    if "firebase_uid" not in user_columns:
        database.execute("ALTER TABLE users ADD COLUMN firebase_uid TEXT")
        database.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS users_firebase_uid_idx ON users(firebase_uid)"
        )

    listing_columns = {
        row["name"]
        for row in database.execute("PRAGMA table_info(listings)").fetchall()
    }
    listing_new_columns = {
        "image_filename": "TEXT",
        "image_url": "TEXT",
        "categories_json": "TEXT",
        "price": "REAL",
        "currency": "TEXT NOT NULL DEFAULT 'TRY'",
        "reference_price": "REAL",
        "price_ceiling": "REAL",
        "price_status": "TEXT NOT NULL DEFAULT 'Fiyat yok'",
        "price_explanation": "TEXT",
        "price_governance_explanation": "TEXT",
        "price_reason_code": "TEXT",
        "brand": "TEXT",
        "condition_answers_json": "TEXT",
        "passport_grade": "TEXT",
        "condition_source": "TEXT NOT NULL DEFAULT 'Seller Reported'",
        "listing_safety": "TEXT NOT NULL DEFAULT 'Clear'",
        "publication_status": "TEXT NOT NULL DEFAULT 'Published'",
        "reason_codes_json": "TEXT",
        "defect_notes": "TEXT",
        "exchange_verification": "TEXT NOT NULL DEFAULT 'Seller Reported'",
        "disputed_count": "INTEGER NOT NULL DEFAULT 0",
        "dispute_history_json": "TEXT",
        "dispute_notes": "TEXT",
    }
    for column_name, column_type in listing_new_columns.items():
        if column_name not in listing_columns:
            database.execute(
                f"ALTER TABLE listings ADD COLUMN {column_name} {column_type}"
            )

    for row in database.execute("SELECT id, category, categories_json, title FROM listings").fetchall():
        title = (row["title"] or "").casefold()
        categories = [row["category"]]
        if "redbull" in title or "red bull" in title:
            categories = ["Mutfak"]
        elif "koltuk" in title:
            categories = ["Ev ve Yurt Eşyaları"]
        elif any(term in title for term in ("lab önlüğ", "laboratuvar önlüğ", "lab gözlüğ", "laboratuvar gözlüğ")):
            categories = ["Akademik ve Teknik Malzemeler"]
        elif "kitap" in title or row["category"] == "Kitap":
            categories = ["Kitaplar", "Akademik ve Teknik Malzemeler"]
        elif row["category"] == "Yurt Eşyası":
            categories = ["Ev ve Yurt Eşyaları"]
        else:
            try:
                existing_categories = json.loads(row["categories_json"] or "[]")
                if isinstance(existing_categories, list) and existing_categories:
                    categories = existing_categories
            except json.JSONDecodeError:
                pass
        database.execute(
            "UPDATE listings SET categories_json = ? WHERE id = ?",
            (json.dumps(list(dict.fromkeys(categories)), ensure_ascii=False), row["id"]),
        )

    database.execute(
        """
        CREATE TABLE IF NOT EXISTS listing_modes (
            listing_id INTEGER NOT NULL,
            mode TEXT NOT NULL CHECK (mode IN ('Ödünç', 'Takas', 'Ücretsiz', 'Satış')),
            PRIMARY KEY (listing_id, mode),
            FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
        )
        """
    )
    mode_count = database.execute("SELECT COUNT(*) FROM listing_modes").fetchone()[0]
    if mode_count == 0:
        database.execute(
            """
            INSERT OR IGNORE INTO listing_modes (listing_id, mode)
            SELECT id, exchange_type FROM listings
            """
        )
        database.execute(
            "INSERT OR IGNORE INTO listing_modes (listing_id, mode) SELECT 1, 'Takas' WHERE EXISTS (SELECT 1 FROM listings WHERE id = 1)"
        )
        database.execute(
            "INSERT OR IGNORE INTO listing_modes (listing_id, mode) SELECT 2, 'Satış' WHERE EXISTS (SELECT 1 FROM listings WHERE id = 2)"
        )
        database.execute(
            """
            UPDATE listings
            SET price = 180, price_status = 'Manuel inceleme'
            WHERE id = 2 AND price IS NULL
            """
        )

    request_columns = {
        row["name"]
        for row in database.execute("PRAGMA table_info(exchange_requests)").fetchall()
    }
    new_columns = {
        "request_type": "TEXT",
        "duration": "TEXT",
        "handover_date": "TEXT",
        "handover_time": "TEXT",
    }
    for column_name, column_type in new_columns.items():
        if column_name not in request_columns:
            database.execute(
                f"ALTER TABLE exchange_requests ADD COLUMN {column_name} {column_type}"
            )

    database.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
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
        )
        """
    )

    database.execute(
        """
        CREATE TABLE IF NOT EXISTS listing_questions (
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
        )
        """
    )

    database.executescript(
        """
        CREATE TABLE IF NOT EXISTS listing_images (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            listing_id INTEGER NOT NULL,
            image_filename TEXT,
            image_url TEXT,
            sort_order INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (listing_id) REFERENCES listings (id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS conversations (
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
        CREATE TABLE IF NOT EXISTS messages (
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
        CREATE TABLE IF NOT EXISTS notifications (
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
        CREATE INDEX IF NOT EXISTS notifications_user_idx
            ON notifications (user_id, is_read, created_at);
        CREATE INDEX IF NOT EXISTS messages_conversation_idx
            ON messages (conversation_id, created_at);
        """
    )

    non_agu_listing_ids = [
        row["id"] for row in database.execute(
            """
            SELECT listings.id FROM listings
            JOIN users ON users.id = listings.owner_id
            WHERE lower(users.email) NOT LIKE '%@agu.edu.tr'
            """
        ).fetchall()
    ]
    if non_agu_listing_ids:
        placeholders = ",".join("?" for _ in non_agu_listing_ids)
        for table in ("exchange_requests", "reviews", "listing_questions"):
            database.execute(f"DELETE FROM {table} WHERE listing_id IN ({placeholders})", non_agu_listing_ids)
        database.execute(f"DELETE FROM listings WHERE id IN ({placeholders})", non_agu_listing_ids)

    review_count = database.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    listing_count = database.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    if review_count == 0 and listing_count > 0:
        database.executemany(
            """
            INSERT INTO reviews
                (reviewed_user_id, listing_id, reviewer_name, rating, comment, seller_reply)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [
                (1, 1, "Ada", 2, "Ürünün durumu ilandaki açıklamadan daha yıpranmıştı.", "Geri bildirimin için teşekkür ederim. Ürün durumunu güncelledim."),
                (1, 1, "Berk", 1, "Teslim saatine oldukça geç gelindi.", None),
                (1, 4, "Ceren", 2, "Sette bir parça eksikti ve önceden belirtilmemişti.", None),
                (1, 1, "Doruk", 2, "Hesap makinesinin pili teslimden kısa süre sonra bitti.", None),
                (1, 4, "Elif", 1, "Teslim noktası son anda değiştirildi.", None),
                (1, 1, "Fırat", 2, "Ürün temizliği beklediğim seviyede değildi.", None),
            ],
        )
    database.commit()


@click.command("init-db")
def init_db_command():
    init_db()
    click.echo("CampusShare veritabanı hazırlandı.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
