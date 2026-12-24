import json
from datetime import datetime, timezone

from flask import current_app

from .db import get_db
from .firebase_service import firestore_client
from .i18n import gettext as _
from .passport import parse_json_field, record_buyer_feedback_state


def uses_firestore():
    return current_app.config.get("DATA_BACKEND") == "firestore"


def _firestore_client():
    return firestore_client()


def remove_non_agu_listings():
    if uses_firestore():
        client = _firestore_client()
        users = {
            document.id: (document.to_dict() or {}).get("email", "").casefold()
            for document in client.collection("users").stream()
        }
        for document in client.collection("listings").stream():
            owner_id = str((document.to_dict() or {}).get("owner_id", ""))
            if not users.get(owner_id, "").endswith("@agu.edu.tr"):
                document.reference.delete()
        return
    database = get_db()
    listing_ids = [
        row["id"] for row in database.execute(
            """
            SELECT listings.id FROM listings
            JOIN users ON users.id = listings.owner_id
            WHERE lower(users.email) NOT LIKE '%@agu.edu.tr'
            """
        ).fetchall()
    ]
    if listing_ids:
        placeholders = ",".join("?" for _ in listing_ids)
        for table in ("exchange_requests", "reviews", "listing_questions"):
            database.execute(f"DELETE FROM {table} WHERE listing_id IN ({placeholders})", listing_ids)
        database.execute(f"DELETE FROM listings WHERE id IN ({placeholders})", listing_ids)
    database.commit()


EDITABLE_COLUMNS = {
    "title", "brand", "description", "exchange_type", "material_tip",
    "handover_point", "defect_notes", "price", "price_explanation", "price_status",
    "price_governance_explanation", "price_reason_code", "reference_price",
    "price_ceiling", "status",
}

DEMO_LISTING_TITLES = {
    "hesap makinesi",
    "bilimsel hesap makinesi",
    "termodinamik ders kitabı",
    "mini tost makinesi",
    "çizim seti",
}


def remove_demo_listings():
    if current_app.config.get("TESTING"):
        return
    if uses_firestore():
        client = _firestore_client()
        for document in client.collection("listings").stream():
            data = document.to_dict() or {}
            title = str(data.get("title", "")).strip().casefold()
            if document.id in {"1", "2", "3", "4"} or title in DEMO_LISTING_TITLES:
                document.reference.delete()
        return

    database = get_db()
    placeholders = ",".join("?" for _ in DEMO_LISTING_TITLES)
    listing_ids = [
        row["id"] for row in database.execute(
            f"SELECT id FROM listings WHERE lower(trim(title)) IN ({placeholders})",
            tuple(DEMO_LISTING_TITLES),
        ).fetchall()
    ]
    if listing_ids:
        id_placeholders = ",".join("?" for _ in listing_ids)
        for table in ("exchange_requests", "reviews", "listing_questions"):
            database.execute(f"DELETE FROM {table} WHERE listing_id IN ({id_placeholders})", listing_ids)
        database.execute(f"DELETE FROM listings WHERE id IN ({id_placeholders})", listing_ids)
        database.commit()


def _document_data(document):
    data = document.to_dict() or {}
    data["id"] = document.id
    modes = data.get("exchange_modes", [])
    if isinstance(modes, list):
        data["exchange_modes"] = "|".join(modes)
    return data


def _timestamp_value(item):
    value = item.get("created_at")
    return value.timestamp() if hasattr(value, "timestamp") else 0


def _firestore_listings():
    client = _firestore_client()
    listings = [_document_data(doc) for doc in client.collection("listings").stream()]
    users = {
        doc.id: _document_data(doc)
        for doc in client.collection("users").stream()
    }
    for listing in listings:
        owner = users.get(str(listing.get("owner_id")), {})
        categories = listing.get("categories") or listing.get("category") or []
        listing["categories"] = _categories_for_listing(
            listing.get("category"), json.dumps(categories, ensure_ascii=False), listing.get("title")
        )
        listing["owner_email"] = owner.get("email", "")
        listing["display_name"] = owner.get("display_name", _("CampusShare kullanıcısı"))
        listing["is_verified"] = owner.get("is_verified", False)
    return [
        listing for listing in listings
        if listing.get("owner_email", "").casefold().endswith("@agu.edu.tr")
    ]


def featured_listings(limit=4):
    if uses_firestore():
        listings = [item for item in _firestore_listings() if item.get("status") == "Aktif"]
        listings.sort(key=_timestamp_value, reverse=True)
        return listings[:limit]

    return get_db().execute(
        """
        SELECT listings.*, users.display_name,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
            AND lower(users.email) LIKE '%@agu.edu.tr'
        WHERE listings.status = 'Aktif'
        ORDER BY listings.created_at DESC, listings.id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def listing_stats():
    if uses_firestore():
        listings = _firestore_listings()
        active = [item for item in listings if item.get("status") == "Aktif"]
        return {
            "listing_count": len(active),
            "reuse_count": sum(item.get("reuse_count", 0) for item in listings),
            "category_count": len({category for item in listings for category in item.get("categories", [])}),
        }

    database = get_db()
    return {
        "listing_count": database.execute(
            "SELECT COUNT(*) FROM listings WHERE status = 'Aktif'"
        ).fetchone()[0],
        "reuse_count": database.execute(
            "SELECT COALESCE(SUM(reuse_count), 0) FROM listings"
        ).fetchone()[0],
        "category_count": database.execute(
            "SELECT COUNT(DISTINCT value) FROM listings, json_each(COALESCE(categories_json, json_array(category)))"
        ).fetchone()[0],
    }


def find_listings(search="", category="", exchange_type=""):
    categories = [category] if isinstance(category, str) and category else list(category or [])
    if uses_firestore():
        search_lower = search.casefold()
        results = []
        for listing in _firestore_listings():
            modes = listing.get("exchange_modes", "").split("|")
            haystack = f"{listing.get('title', '')} {listing.get('description', '')}".casefold()
            if listing.get("status") != "Aktif":
                continue
            if search_lower and search_lower not in haystack:
                continue
            listing_categories = listing.get("categories") or [listing.get("category")]
            if categories and not set(categories).intersection(listing_categories):
                continue
            if exchange_type and exchange_type not in modes:
                continue
            results.append(listing)
        results.sort(key=_timestamp_value, reverse=True)
        return results

    query = """
        SELECT listings.*, users.display_name,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
            AND lower(users.email) LIKE '%@agu.edu.tr'
        WHERE listings.status = 'Aktif'
    """
    parameters = []
    if search:
        query += " AND (listings.title LIKE ? OR listings.description LIKE ?)"
        parameters.extend([f"%{search}%", f"%{search}%"])
    if categories:
        category_conditions = " OR ".join(
            "EXISTS (SELECT 1 FROM json_each(COALESCE(listings.categories_json, json_array(listings.category))) WHERE value = ?)"
            for _category in categories
        )
        query += f" AND ({category_conditions})"
        parameters.extend(categories)
    if exchange_type:
        query += " AND EXISTS (SELECT 1 FROM listing_modes WHERE listing_modes.listing_id = listings.id AND listing_modes.mode = ?)"
        parameters.append(exchange_type)
    query += " ORDER BY listings.created_at DESC, listings.id DESC"
    return _with_categories(get_db().execute(query, parameters).fetchall())


# Eski ilanlarda kullanılan kategori adları güncel karşılıklarıyla gösterilir.
CATEGORY_ALIASES = {"Kitap": "Kitaplar", "Yurt Eşyası": "Ev ve Yurt Eşyaları"}


def guess_legacy_categories(category, title=""):
    """Kategori listesi hiç kaydedilmemiş eski ilanlar için tahmin yapar."""
    title_lower = (title or "").casefold()
    if "redbull" in title_lower or "red bull" in title_lower:
        return ["Mutfak"]
    if "koltuk" in title_lower:
        return ["Ev ve Yurt Eşyaları"]
    if any(term in title_lower for term in ("lab önlüğ", "laboratuvar önlüğ", "lab gözlüğ", "laboratuvar gözlüğ")):
        return ["Akademik ve Teknik Malzemeler"]
    if category == "Kitap" or ("kitap" in title_lower and "kitaplık" not in title_lower):
        return ["Kitaplar", "Akademik ve Teknik Malzemeler"]
    return [CATEGORY_ALIASES.get(category, category)]


def _categories_for_listing(category, categories_json=None, title=""):
    try:
        categories = json.loads(categories_json or "[]")
    except (TypeError, json.JSONDecodeError):
        categories = []
    if not isinstance(categories, list) or not categories:
        return guess_legacy_categories(category, title)
    # Satıcının seçtiği kategoriler başlığa bakılarak değiştirilmez.
    return list(dict.fromkeys(CATEGORY_ALIASES.get(item, item) for item in categories))


def _listing_categories(data):
    categories = data.get("categories") or [data.get("category")]
    return list(dict.fromkeys(category for category in categories if category))


def _with_categories(rows):
    items = []
    for row in rows:
        item = dict(row)
        item["categories"] = _categories_for_listing(
            item.get("category"), item.get("categories_json"), item.get("title")
        )
        items.append(item)
    return items


def create_listing(data):
    if uses_firestore():
        from firebase_admin import firestore

        client = _firestore_client()
        reference = client.collection("listings").document()
        payload = dict(data)
        payload["owner_id"] = str(payload.get("owner_id", "1"))
        payload["created_at"] = firestore.SERVER_TIMESTAMP
        reference.set(payload)
        return reference.id

    database = get_db()
    cursor = database.execute(
        """
        INSERT INTO listings
            (owner_id, title, description, category, categories_json, exchange_type,
             condition_grade, material_tip, handover_point, image_filename, image_url,
             price, currency, reference_price, price_ceiling, price_status,
             price_explanation, price_governance_explanation, price_reason_code,
             brand, condition_answers_json, passport_grade, condition_source,
             listing_safety, publication_status, reason_codes_json, defect_notes,
             exchange_verification, disputed_count, dispute_history_json, dispute_notes,
             status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'TRY', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["owner_id"], data["title"], data["description"], data["category"],
            json.dumps(_listing_categories(data), ensure_ascii=False),
            data["exchange_type"], data["condition_grade"], data["material_tip"],
            data["handover_point"], data.get("image_filename"), data.get("image_url"),
            data.get("price"), data.get("reference_price"), data.get("price_ceiling"),
            data["price_status"], data.get("price_explanation"),
            data.get("price_governance_explanation"), data.get("price_reason_code"),
            data.get("brand"),
            json.dumps(data.get("condition_answers") or {}, ensure_ascii=False),
            data.get("passport_grade"),
            data.get("condition_source", "Seller Reported"),
            data.get("listing_safety", "Clear"),
            data.get("publication_status", "Published"),
            json.dumps(data.get("reason_codes") or [], ensure_ascii=False),
            data.get("defect_notes") or "",
            data.get("exchange_verification", "Seller Reported"),
            int(data.get("disputed_count", 0)),
            json.dumps(data.get("dispute_history") or [], ensure_ascii=False),
            data.get("dispute_notes"),
            data.get("status", "Aktif"),
        ),
    )
    database.executemany(
        "INSERT INTO listing_modes (listing_id, mode) VALUES (?, ?)",
        [(cursor.lastrowid, mode) for mode in data["exchange_modes"]],
    )
    database.executemany(
        """
        INSERT INTO listing_images
            (listing_id, image_filename, image_url, sort_order)
        VALUES (?, ?, ?, ?)
        """,
        [
            (cursor.lastrowid, image.get("filename"), image.get("url"), position)
            for position, image in enumerate(data.get("images") or [])
        ],
    )
    database.commit()
    return cursor.lastrowid


def get_listing(listing_id):
    if uses_firestore():
        document = _firestore_client().collection("listings").document(str(listing_id)).get()
        if not document.exists:
            return None
        listing = _document_data(document)
        owner = get_user(listing.get("owner_id")) or {}
        categories = listing.get("categories") or listing.get("category") or []
        listing["categories"] = _categories_for_listing(
            listing.get("category"), json.dumps(categories, ensure_ascii=False), listing.get("title")
        )
        listing["display_name"] = owner.get("display_name", _("CampusShare kullanıcısı"))
        listing["is_verified"] = owner.get("is_verified", False)
        if not listing.get("images") and (listing.get("image_url") or listing.get("image_filename")):
            listing["images"] = [{
                "url": listing.get("image_url"),
                "filename": listing.get("image_filename"),
            }]
        return listing

    database = get_db()
    row = database.execute(
        """
        SELECT listings.*, users.display_name, users.is_verified,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
        WHERE listings.id = ?
        """,
        (listing_id,),
    ).fetchone()
    if row is None:
        return None
    listing = dict(row)
    listing["categories"] = _categories_for_listing(
        listing.get("category"), listing.get("categories_json"), listing.get("title")
    )
    images = database.execute(
        """
        SELECT image_filename AS filename, image_url AS url
        FROM listing_images WHERE listing_id = ? ORDER BY sort_order, id
        """,
        (listing_id,),
    ).fetchall()
    listing["images"] = [dict(image) for image in images]
    if not listing["images"] and (listing.get("image_url") or listing.get("image_filename")):
        listing["images"] = [{
            "url": listing.get("image_url"),
            "filename": listing.get("image_filename"),
        }]
    return listing


def update_listing(listing_id, changes):
    """İlanın verilen alanlarını günceller (düzenleme ve durum değişikliği)."""
    if uses_firestore():
        _firestore_client().collection("listings").document(str(listing_id)).update(changes)
        return

    columns = dict(changes)
    modes = columns.pop("exchange_modes", None)
    unknown = set(columns) - EDITABLE_COLUMNS
    if unknown:
        raise ValueError(f"Güncellenemeyen alanlar: {sorted(unknown)}")
    database = get_db()
    if columns:
        assignments = ", ".join(f"{name} = ?" for name in columns)
        database.execute(
            f"UPDATE listings SET {assignments} WHERE id = ?",
            (*columns.values(), listing_id),
        )
    if modes is not None:
        database.execute("DELETE FROM listing_modes WHERE listing_id = ?", (listing_id,))
        database.executemany(
            "INSERT INTO listing_modes (listing_id, mode) VALUES (?, ?)",
            [(listing_id, mode) for mode in modes],
        )
    database.commit()


def get_user(user_id):
    if user_id is None:
        return None
    if uses_firestore():
        document = _firestore_client().collection("users").document(str(user_id)).get()
        return _document_data(document) if document.exists else None
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def upsert_authenticated_user(firebase_uid, email, display_name):
    if uses_firestore():
        from firebase_admin import firestore

        reference = _firestore_client().collection("users").document(firebase_uid)
        document = reference.get()
        if document.exists:
            reference.update({
                "display_name": display_name,
                "email": email,
                "is_verified": True,
                "last_login_at": firestore.SERVER_TIMESTAMP,
            })
        else:
            reference.set({
                "firebase_uid": firebase_uid,
                "display_name": display_name,
                "email": email,
                "is_verified": True,
                "created_at": firestore.SERVER_TIMESTAMP,
                "last_login_at": firestore.SERVER_TIMESTAMP,
            })
        return get_user(firebase_uid)

    database = get_db()
    existing = database.execute(
        "SELECT * FROM users WHERE firebase_uid = ? OR email = ?",
        (firebase_uid, email),
    ).fetchone()
    if existing:
        database.execute(
            "UPDATE users SET firebase_uid = ?, display_name = ?, is_verified = 1 WHERE id = ?",
            (firebase_uid, display_name, existing["id"]),
        )
        user_id = existing["id"]
    else:
        cursor = database.execute(
            "INSERT INTO users (firebase_uid, display_name, email, is_verified) VALUES (?, ?, ?, 1)",
            (firebase_uid, display_name, email),
        )
        user_id = cursor.lastrowid
    database.commit()
    return get_user(user_id)


def listing_questions(listing_id):
    if uses_firestore():
        documents = _firestore_client().collection("listing_questions").where(
            "listing_id", "==", str(listing_id)
        ).stream()
        questions = [_document_data(document) for document in documents]
        questions.sort(key=_timestamp_value, reverse=True)
        return questions

    return get_db().execute(
        """
        SELECT * FROM listing_questions
        WHERE listing_id = ? ORDER BY created_at DESC, id DESC
        """,
        (listing_id,),
    ).fetchall()


def add_listing_question(listing_id, asker_id, asker_name, question):
    if uses_firestore():
        from firebase_admin import firestore

        reference = _firestore_client().collection("listing_questions").document()
        reference.set({
            "listing_id": str(listing_id),
            "asker_id": str(asker_id),
            "asker_name": asker_name,
            "question": question,
            "answer": None,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        return reference.id

    database = get_db()
    cursor = database.execute(
        """
        INSERT INTO listing_questions (listing_id, asker_id, asker_name, question)
        VALUES (?, ?, ?, ?)
        """,
        (listing_id, asker_id, asker_name, question),
    )
    database.commit()
    return cursor.lastrowid


def get_listing_question(question_id):
    if uses_firestore():
        document = _firestore_client().collection("listing_questions").document(
            str(question_id)
        ).get()
        return _document_data(document) if document.exists else None
    return get_db().execute(
        "SELECT * FROM listing_questions WHERE id = ?", (question_id,)
    ).fetchone()


def answer_listing_question(question_id, answer):
    if uses_firestore():
        from firebase_admin import firestore

        _firestore_client().collection("listing_questions").document(
            str(question_id)
        ).update({"answer": answer, "answered_at": firestore.SERVER_TIMESTAMP})
        return
    database = get_db()
    database.execute(
        """
        UPDATE listing_questions
        SET answer = ?, answered_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (answer, question_id),
    )
    database.commit()


def profile_data(user_id):
    user = get_user(user_id)
    if user is None:
        return None, [], [], {}

    if uses_firestore():
        client = _firestore_client()
        listings = [
            _document_data(doc)
            for doc in client.collection("listings").where("owner_id", "==", str(user_id)).stream()
        ]
        listings.sort(key=_timestamp_value, reverse=True)
        reviews = [
            _document_data(doc)
            for doc in client.collection("reviews").where("reviewed_user_id", "==", str(user_id)).stream()
        ]
        titles = {str(item["id"]): item["title"] for item in listings}
        for review in reviews:
            review["listing_title"] = titles.get(str(review.get("listing_id")))
        reviews.sort(key=_timestamp_value, reverse=True)
        ratings = [review.get("rating", 0) for review in reviews]
        stats = {
            "review_count": len(reviews),
            "average_rating": sum(ratings) / len(ratings) if ratings else 0,
            "negative_count": sum(rating <= 2 for rating in ratings),
            "disputed_count": sum(int(item.get("disputed_count") or 0) for item in listings),
            "latest_verification": next(
                (
                    item.get("exchange_verification")
                    for item in listings
                    if item.get("exchange_verification") in ("Disputed", "Buyer Confirmed")
                ),
                "Seller Reported",
            ),
        }
        return user, listings, reviews, stats

    database = get_db()
    listings = database.execute(
        """
        SELECT listings.*,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings WHERE owner_id = ? ORDER BY created_at DESC, id DESC
        """,
        (user_id,),
    ).fetchall()
    reviews = database.execute(
        """
        SELECT reviews.*, listings.title AS listing_title
        FROM reviews LEFT JOIN listings ON listings.id = reviews.listing_id
        WHERE reviews.reviewed_user_id = ? ORDER BY reviews.created_at DESC, reviews.id DESC
        """,
        (user_id,),
    ).fetchall()
    raw_stats = database.execute(
        """
        SELECT COUNT(*) AS review_count, COALESCE(AVG(rating), 0) AS average_rating,
               COALESCE(SUM(CASE WHEN rating <= 2 THEN 1 ELSE 0 END), 0) AS negative_count
        FROM reviews WHERE reviewed_user_id = ?
        """,
        (user_id,),
    ).fetchone()
    disputed_total = sum(int(item["disputed_count"] or 0) for item in listings)
    latest_verification = next(
        (
            item["exchange_verification"]
            for item in listings
            if item["exchange_verification"] in ("Disputed", "Buyer Confirmed")
        ),
        "Seller Reported",
    )
    stats = {
        "review_count": raw_stats["review_count"],
        "average_rating": raw_stats["average_rating"],
        "negative_count": raw_stats["negative_count"],
        "disputed_count": disputed_total,
        "latest_verification": latest_verification,
    }
    return user, listings, reviews, stats


def record_listing_buyer_feedback(listing_id, feedback_type, note=""):
    listing = get_listing(listing_id)
    if listing is None:
        return None

    if uses_firestore():
        existing_history = listing.get("dispute_history") or []
        updated = record_buyer_feedback_state(existing_history, feedback_type, note)
        _firestore_client().collection("listings").document(str(listing_id)).update({
            "exchange_verification": updated["exchange_verification"],
            "disputed_count": updated["disputed_count"],
            "dispute_history": updated["dispute_history"],
            "dispute_notes": updated["dispute_notes"] or listing.get("dispute_notes"),
        })
        return updated

    existing_history = parse_json_field(listing["dispute_history_json"], [])
    updated = record_buyer_feedback_state(existing_history, feedback_type, note)
    database = get_db()
    database.execute(
        """
        UPDATE listings
        SET exchange_verification = ?,
            disputed_count = ?,
            dispute_history_json = ?,
            dispute_notes = ?
        WHERE id = ?
        """,
        (
            updated["exchange_verification"],
            updated["disputed_count"],
            json.dumps(updated["dispute_history"], ensure_ascii=False),
            updated["dispute_notes"] or listing["dispute_notes"],
            listing_id,
        ),
    )
    database.commit()
    return updated


def add_user_review(user_id, listing_id, reviewer_name, rating, comment):
    if uses_firestore():
        from firebase_admin import firestore

        reference = _firestore_client().collection("reviews").document()
        reference.set({
            "reviewed_user_id": str(user_id),
            "listing_id": str(listing_id) if listing_id else None,
            "reviewer_name": reviewer_name,
            "rating": rating,
            "comment": comment,
            "seller_reply": None,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        return

    database = get_db()
    database.execute(
        """INSERT INTO reviews
           (reviewed_user_id, listing_id, reviewer_name, rating, comment)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, int(listing_id) if listing_id else None, reviewer_name, rating, comment),
    )
    database.commit()


def get_review(review_id):
    if uses_firestore():
        document = _firestore_client().collection("reviews").document(str(review_id)).get()
        return _document_data(document) if document.exists else None
    return get_db().execute(
        "SELECT id, reviewed_user_id FROM reviews WHERE id = ?", (review_id,)
    ).fetchone()


def reply_user_review(review_id, seller_reply):
    if uses_firestore():
        from firebase_admin import firestore

        _firestore_client().collection("reviews").document(str(review_id)).update({
            "seller_reply": seller_reply,
            "replied_at": firestore.SERVER_TIMESTAMP,
        })
        return
    database = get_db()
    database.execute(
        "UPDATE reviews SET seller_reply = ?, replied_at = CURRENT_TIMESTAMP WHERE id = ?",
        (seller_reply, review_id),
    )
    database.commit()


def create_exchange_request(data):
    if uses_firestore():
        from firebase_admin import firestore

        payload = dict(data)
        payload["listing_id"] = str(payload["listing_id"])
        payload["status"] = "Bekliyor"
        payload["created_at"] = firestore.SERVER_TIMESTAMP
        _firestore_client().collection("exchange_requests").document().set(payload)
        return

    database = get_db()
    database.execute(
        """
        INSERT INTO exchange_requests
            (listing_id, receiver_name, receiver_email, request_type, duration,
             handover_point, handover_date, handover_time, note)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["listing_id"], data["receiver_name"], data["receiver_email"],
            data["request_type"], data["duration"], data["handover_point"],
            data["handover_date"], data["handover_time"], data["note"],
        ),
    )
    database.commit()


def create_notification(user_id, notification_type, title, body, target_url):
    if uses_firestore():
        from firebase_admin import firestore

        reference = _firestore_client().collection("notifications").document()
        reference.set({
            "user_id": str(user_id),
            "notification_type": notification_type,
            "title": title,
            "body": body,
            "target_url": target_url,
            "is_read": False,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        return reference.id

    database = get_db()
    cursor = database.execute(
        """
        INSERT INTO notifications
            (user_id, notification_type, title, body, target_url)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, notification_type, title, body, target_url),
    )
    database.commit()
    return cursor.lastrowid


def user_notifications(user_id, limit=12):
    if uses_firestore():
        items = [
            _document_data(document)
            for document in _firestore_client().collection("notifications").stream()
            if str((document.to_dict() or {}).get("user_id")) == str(user_id)
        ]
        items.sort(key=_timestamp_value, reverse=True)
        return items[:limit]
    return _with_categories(get_db().execute(
        """
        SELECT * FROM notifications WHERE user_id = ?
        ORDER BY created_at DESC, id DESC LIMIT ?
        """,
        (user_id, limit),
    ).fetchall())


def mark_notification_read(notification_id, user_id):
    if uses_firestore():
        reference = _firestore_client().collection("notifications").document(str(notification_id))
        document = reference.get()
        if document.exists and str((document.to_dict() or {}).get("user_id")) == str(user_id):
            reference.update({"is_read": True})
            return True
        return False
    database = get_db()
    cursor = database.execute(
        "UPDATE notifications SET is_read = 1 WHERE id = ? AND user_id = ?",
        (notification_id, user_id),
    )
    database.commit()
    return cursor.rowcount > 0


def mark_all_notifications_read(user_id):
    if uses_firestore():
        client = _firestore_client()
        batch = client.batch()
        found = False
        for document in client.collection("notifications").stream():
            data = document.to_dict() or {}
            if str(data.get("user_id")) == str(user_id) and not data.get("is_read"):
                batch.update(document.reference, {"is_read": True})
                found = True
        if found:
            batch.commit()
        return
    database = get_db()
    database.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
    database.commit()


def get_or_create_conversation(listing_id, buyer_id, seller_id):
    if uses_firestore():
        from firebase_admin import firestore

        client = _firestore_client()
        for document in client.collection("conversations").stream():
            data = document.to_dict() or {}
            if (
                str(data.get("listing_id")) == str(listing_id)
                and str(data.get("buyer_id")) == str(buyer_id)
                and str(data.get("seller_id")) == str(seller_id)
            ):
                return document.id
        reference = client.collection("conversations").document()
        reference.set({
            "listing_id": str(listing_id),
            "buyer_id": str(buyer_id),
            "seller_id": str(seller_id),
            "participant_ids": [str(buyer_id), str(seller_id)],
            "created_at": firestore.SERVER_TIMESTAMP,
            "updated_at": firestore.SERVER_TIMESTAMP,
        })
        return reference.id

    database = get_db()
    existing = database.execute(
        """
        SELECT id FROM conversations
        WHERE listing_id = ? AND buyer_id = ? AND seller_id = ?
        """,
        (listing_id, buyer_id, seller_id),
    ).fetchone()
    if existing:
        return existing["id"]
    cursor = database.execute(
        "INSERT INTO conversations (listing_id, buyer_id, seller_id) VALUES (?, ?, ?)",
        (listing_id, buyer_id, seller_id),
    )
    database.commit()
    return cursor.lastrowid


def _enrich_conversation(conversation):
    item = dict(conversation)
    listing = get_listing(item.get("listing_id")) or {}
    buyer_record = get_user(item.get("buyer_id"))
    seller_record = get_user(item.get("seller_id"))
    buyer = dict(buyer_record) if buyer_record else {}
    seller = dict(seller_record) if seller_record else {}
    item.update({
        "listing_title": listing.get("title", _("İlan")),
        "listing_price": listing.get("price"),
        "listing_status": listing.get("status"),
        "listing_category": listing.get("category"),
        "exchange_modes": listing.get("exchange_modes", ""),
        "buyer_name": buyer.get("display_name", _("Kullanıcı")),
        "seller_name": seller.get("display_name", _("Kullanıcı")),
    })
    return item


def get_conversation(conversation_id, user_id=None):
    if uses_firestore():
        document = _firestore_client().collection("conversations").document(str(conversation_id)).get()
        if not document.exists:
            return None
        conversation = _document_data(document)
    else:
        row = get_db().execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
        conversation = dict(row) if row else None
    if conversation is None:
        return None
    if user_id is not None and str(user_id) not in {
        str(conversation.get("buyer_id")), str(conversation.get("seller_id"))
    }:
        return None
    return _enrich_conversation(conversation)


def list_conversations(user_id):
    if uses_firestore():
        conversations = [
            _document_data(document)
            for document in _firestore_client().collection("conversations").stream()
            if str(user_id) in {
                str((document.to_dict() or {}).get("buyer_id")),
                str((document.to_dict() or {}).get("seller_id")),
            }
        ]
        conversations.sort(
            key=lambda item: (
                item.get("updated_at").timestamp()
                if hasattr(item.get("updated_at"), "timestamp") else 0
            ),
            reverse=True,
        )
    else:
        conversations = [
            dict(row) for row in get_db().execute(
                """
                SELECT * FROM conversations WHERE buyer_id = ? OR seller_id = ?
                ORDER BY updated_at DESC, id DESC
                """,
                (user_id, user_id),
            ).fetchall()
        ]
    results = []
    for conversation in conversations:
        item = _enrich_conversation(conversation)
        messages = conversation_messages(item["id"])
        item["last_message"] = messages[-1]["body"] if messages else _("Konuşma başladı")
        item["last_message_type"] = messages[-1]["message_type"] if messages else "text"
        results.append(item)
    return results


def conversation_messages(conversation_id):
    if uses_firestore():
        messages = [
            _document_data(document)
            for document in _firestore_client().collection("messages").stream()
            if str((document.to_dict() or {}).get("conversation_id")) == str(conversation_id)
        ]
        messages.sort(key=_timestamp_value)
        for message in messages:
            sender = get_user(message.get("sender_id")) or {}
            message["sender_name"] = sender.get("display_name", _("Kullanıcı"))
        return messages
    return get_db().execute(
        """
        SELECT messages.*, users.display_name AS sender_name
        FROM messages JOIN users ON users.id = messages.sender_id
        WHERE conversation_id = ? ORDER BY messages.created_at, messages.id
        """,
        (conversation_id,),
    ).fetchall()


def add_conversation_message(
    conversation_id, sender_id, body, message_type="text",
    offer_amount=None, offer_status=None,
):
    if uses_firestore():
        from firebase_admin import firestore

        client = _firestore_client()
        reference = client.collection("messages").document()
        reference.set({
            "conversation_id": str(conversation_id),
            "sender_id": str(sender_id),
            "message_type": message_type,
            "body": body,
            "offer_amount": offer_amount,
            "offer_status": offer_status,
            "created_at": firestore.SERVER_TIMESTAMP,
        })
        client.collection("conversations").document(str(conversation_id)).update({
            "updated_at": firestore.SERVER_TIMESTAMP,
        })
        return reference.id
    database = get_db()
    cursor = database.execute(
        """
        INSERT INTO messages
            (conversation_id, sender_id, message_type, body, offer_amount, offer_status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (conversation_id, sender_id, message_type, body, offer_amount, offer_status),
    )
    database.execute(
        "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (conversation_id,),
    )
    database.commit()
    return cursor.lastrowid


def get_message(message_id):
    if uses_firestore():
        document = _firestore_client().collection("messages").document(str(message_id)).get()
        return _document_data(document) if document.exists else None
    row = get_db().execute("SELECT * FROM messages WHERE id = ?", (message_id,)).fetchone()
    return dict(row) if row else None


def update_offer_status(message_id, status):
    if uses_firestore():
        _firestore_client().collection("messages").document(str(message_id)).update({
            "offer_status": status,
        })
        return
    database = get_db()
    database.execute(
        "UPDATE messages SET offer_status = ? WHERE id = ?", (status, message_id)
    )
    database.commit()


def seed_firestore():
    if not uses_firestore():
        return False

    client = _firestore_client()
    if list(client.collection("users").limit(1).stream()):
        return False

    now = datetime.now(timezone.utc)
    batch = client.batch()
    users = {
        "1": {"display_name": "Deniz A.", "email": "deniz@agu.edu.tr", "is_verified": True},
        "2": {"display_name": "Ece K.", "email": "ece@agu.edu.tr", "is_verified": True},
        "3": {"display_name": "Mert Y.", "email": "mert@agu.edu.tr", "is_verified": True},
    }
    for user_id, user in users.items():
        batch.set(client.collection("users").document(user_id), {**user, "created_at": now})

    samples = [
        ("1", "1", "Bilimsel Hesap Makinesi", "Ders dönemi boyunca kullanılabilir. Pili yeni değiştirildi.", "Elektronik", ["Ödünç", "Takas"], "İyi", 3, "Kütüphane Girişi"),
        ("2", "2", "Termodinamik Ders Kitabı", "Not alınmamış, temiz durumda ders kitabı.", "Kitap", ["Ücretsiz", "Satış"], "Yeni gibi", 1, "Mühendislik Fakültesi"),
        ("3", "3", "Mini Tost Makinesi", "Yurt odası için küçük boy; çalışır durumda.", "Mutfak", ["Takas"], "İyi", 2, "Yurt Lobisi"),
        ("4", "1", "Çizim Seti", "Pergel, cetvel ve gönye seti eksiksizdir.", "Kırtasiye", ["Ödünç", "Ücretsiz"], "İyi", 4, "Kütüphane Girişi"),
    ]
    for listing_id, owner_id, title, description, category, modes, condition, reuse_count, handover in samples:
        batch.set(client.collection("listings").document(listing_id), {
            "owner_id": owner_id, "title": title, "description": description,
            "category": category, "exchange_type": modes[0], "exchange_modes": modes,
            "condition_grade": condition, "reuse_count": reuse_count,
            "material_tip": "Ürünü mümkün olduğunca uzun süre kullanın ve kullanım ömrü sonunda uygun geri dönüşüm noktasına teslim edin.",
            "handover_point": handover, "image_filename": None, "image_url": None,
            "price": 180 if listing_id == "2" else None, "currency": "TRY",
            "price_status": "Manuel inceleme" if listing_id == "2" else "Fiyat yok",
            "price_explanation": None, "status": "Aktif", "created_at": now,
        })
    batch.commit()
    return True
