import os
from uuid import uuid4

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

from .db import get_db


bp = Blueprint("main", __name__)

CATEGORIES = ["Elektronik", "Kitap", "Mutfak", "Kırtasiye", "Yurt Eşyası"]
EXCHANGE_TYPES = ["Ödünç", "Takas", "Ücretsiz", "Satış"]
NON_SALE_TYPES = ["Ödünç", "Takas", "Ücretsiz"]
CONDITION_GRADES = ["Yeni gibi", "İyi", "Yıpranmış"]
HANDOVER_POINTS = [
    "Kütüphane Girişi",
    "Mühendislik Fakültesi",
    "Öğrenci Merkezi",
    "Yurt Lobisi",
]
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def prepare_listing_image(upload):
    if upload is None or not upload.filename:
        return None, None

    safe_name = secure_filename(upload.filename)
    extension = os.path.splitext(safe_name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return None, "Fotoğraf JPG, PNG veya WebP formatında olmalıdır."

    header = upload.stream.read(12)
    upload.stream.seek(0)
    is_jpeg = header.startswith(b"\xff\xd8\xff")
    is_png = header.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    if not (is_jpeg or is_png or is_webp):
        return None, "Seçilen dosya geçerli bir görsel değil."

    return f"{uuid4().hex}{extension}", None


@bp.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@bp.get("/")
def index():
    database = get_db()
    featured = database.execute(
        """
        SELECT listings.*, users.display_name,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
        WHERE listings.status = 'Aktif'
        ORDER BY listings.created_at DESC, listings.id DESC
        LIMIT 4
        """
    ).fetchall()
    stats = {
        "listing_count": database.execute(
            "SELECT COUNT(*) FROM listings WHERE status = 'Aktif'"
        ).fetchone()[0],
        "reuse_count": database.execute(
            "SELECT COALESCE(SUM(reuse_count), 0) FROM listings"
        ).fetchone()[0],
        "category_count": database.execute(
            "SELECT COUNT(DISTINCT category) FROM listings"
        ).fetchone()[0],
    }
    return render_template("index.html", featured=featured, stats=stats)


@bp.get("/ilanlar")
def listings():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    exchange_type = request.args.get("exchange_type", "").strip()

    query = """
        SELECT listings.*, users.display_name,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
        WHERE listings.status = 'Aktif'
    """
    parameters = []
    if search:
        query += " AND (listings.title LIKE ? OR listings.description LIKE ?)"
        parameters.extend([f"%{search}%", f"%{search}%"])
    if category:
        query += " AND listings.category = ?"
        parameters.append(category)
    if exchange_type:
        query += " AND EXISTS (SELECT 1 FROM listing_modes WHERE listing_modes.listing_id = listings.id AND listing_modes.mode = ?)"
        parameters.append(exchange_type)
    query += " ORDER BY listings.created_at DESC, listings.id DESC"

    results = get_db().execute(query, parameters).fetchall()
    return render_template(
        "listings.html",
        listings=results,
        categories=CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        selected_category=category,
        selected_exchange_type=exchange_type,
        search=search,
    )


@bp.route("/ilan/yeni", methods=("GET", "POST"))
def new_listing():
    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in (
            "title", "description", "category", "condition_grade",
            "material_tip", "handover_point", "price", "price_explanation"
        )}
        exchange_modes = list(dict.fromkeys(request.form.getlist("exchange_modes")))
        image_upload = request.files.get("image")
        image_filename, image_error = prepare_listing_image(image_upload)
        error = None
        required_fields = [
            form["title"], form["description"], form["category"],
            form["condition_grade"], form["material_tip"], form["handover_point"],
        ]
        try:
            price = float(form["price"].replace(",", ".")) if form["price"] else None
        except ValueError:
            price = None
            error = "Fiyatı geçerli bir sayı olarak girin."

        if image_error:
            error = image_error
        elif not error and not all(required_fields):
            error = "Lütfen zorunlu alanları doldurun."
        elif form["category"] not in CATEGORIES:
            error = "Geçerli bir kategori seçin."
        elif not exchange_modes or any(mode not in EXCHANGE_TYPES for mode in exchange_modes):
            error = "En az bir geçerli paylaşım seçeneği belirleyin."
        elif form["condition_grade"] not in CONDITION_GRADES:
            error = "Geçerli bir ürün durumu seçin."
        elif "Satış" in exchange_modes and (price is None or price <= 0):
            error = "Satış seçeneği için geçerli bir fiyat girin."

        if "Satış" not in exchange_modes:
            price = None
            form["price_explanation"] = ""

        if error:
            flash(error, "error")
        else:
            database = get_db()
            legacy_mode = next(
                (mode for mode in exchange_modes if mode in NON_SALE_TYPES),
                "Ücretsiz",
            )
            price_status = "Manuel inceleme" if "Satış" in exchange_modes else "Fiyat yok"
            cursor = database.execute(
                """
                INSERT INTO listings
                    (owner_id, title, description, category, exchange_type,
                     condition_grade, material_tip, handover_point, image_filename, price,
                     currency, price_status, price_explanation)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'TRY', ?, ?)
                """,
                (
                    form["title"], form["description"], form["category"],
                    legacy_mode, form["condition_grade"], form["material_tip"],
                    form["handover_point"], image_filename, price, price_status,
                    form["price_explanation"] or None,
                ),
            )
            if image_filename:
                image_upload.save(
                    os.path.join(current_app.config["UPLOAD_FOLDER"], image_filename)
                )
            database.executemany(
                "INSERT INTO listing_modes (listing_id, mode) VALUES (?, ?)",
                [(cursor.lastrowid, mode) for mode in exchange_modes],
            )
            database.commit()
            flash("İlan taslak kullanıcı adına yayınlandı.", "success")
            return redirect(url_for("main.listing_detail", listing_id=cursor.lastrowid))

    return render_template(
        "new_listing.html",
        categories=CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        condition_grades=CONDITION_GRADES,
        handover_points=HANDOVER_POINTS,
    )


@bp.get("/ilan/<int:listing_id>")
def listing_detail(listing_id):
    listing = get_db().execute(
        """
        SELECT listings.*, users.display_name, users.is_verified,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        JOIN users ON users.id = listings.owner_id
        WHERE listings.id = ?
        """,
        (listing_id,),
    ).fetchone()
    if listing is None:
        abort(404)
    return render_template(
        "listing_detail.html",
        listing=listing,
        handover_points=HANDOVER_POINTS,
    )


@bp.get("/profil/<int:user_id>")
def profile(user_id):
    database = get_db()
    user = database.execute(
        "SELECT * FROM users WHERE id = ?", (user_id,)
    ).fetchone()
    if user is None:
        abort(404)

    user_listings = database.execute(
        """
        SELECT listings.*,
               (SELECT GROUP_CONCAT(mode, '|') FROM listing_modes WHERE listing_id = listings.id) AS exchange_modes
        FROM listings
        WHERE owner_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (user_id,),
    ).fetchall()
    reviews = database.execute(
        """
        SELECT reviews.*, listings.title AS listing_title
        FROM reviews
        LEFT JOIN listings ON listings.id = reviews.listing_id
        WHERE reviews.reviewed_user_id = ?
        ORDER BY reviews.created_at DESC, reviews.id DESC
        """,
        (user_id,),
    ).fetchall()
    review_stats = database.execute(
        """
        SELECT COUNT(*) AS review_count,
               COALESCE(AVG(rating), 0) AS average_rating,
               COALESCE(SUM(CASE WHEN rating <= 2 THEN 1 ELSE 0 END), 0) AS negative_count
        FROM reviews
        WHERE reviewed_user_id = ?
        """,
        (user_id,),
    ).fetchone()
    return render_template(
        "profile.html",
        user=user,
        listings=user_listings,
        reviews=reviews,
        stats=review_stats,
    )


@bp.post("/profil/<int:user_id>/yorum")
def add_review(user_id):
    database = get_db()
    user = database.execute("SELECT id FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        abort(404)

    reviewer_name = request.form.get("reviewer_name", "").strip()
    comment = request.form.get("comment", "").strip()
    listing_id = request.form.get("listing_id", "").strip()
    try:
        rating = int(request.form.get("rating", "0"))
    except ValueError:
        rating = 0

    valid_listing = None
    if listing_id:
        valid_listing = database.execute(
            "SELECT id FROM listings WHERE id = ? AND owner_id = ?",
            (listing_id, user_id),
        ).fetchone()

    if not reviewer_name or not comment:
        flash("Yorum için ad ve açıklama alanlarını doldurun.", "error")
    elif rating not in range(1, 6):
        flash("1 ile 5 arasında bir puan seçin.", "error")
    elif listing_id and valid_listing is None:
        flash("Bu kullanıcıya ait geçerli bir ürün seçin.", "error")
    else:
        database.execute(
            """
            INSERT INTO reviews
                (reviewed_user_id, listing_id, reviewer_name, rating, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, int(listing_id) if listing_id else None, reviewer_name, rating, comment),
        )
        database.commit()
        flash("Değerlendirmen profile eklendi.", "success")

    return redirect(url_for("main.profile", user_id=user_id))


@bp.post("/yorum/<int:review_id>/yanit")
def reply_to_review(review_id):
    database = get_db()
    review = database.execute(
        "SELECT id, reviewed_user_id FROM reviews WHERE id = ?", (review_id,)
    ).fetchone()
    if review is None:
        abort(404)

    seller_reply = request.form.get("seller_reply", "").strip()
    if not seller_reply:
        flash("Yanıt alanı boş bırakılamaz.", "error")
    else:
        database.execute(
            """
            UPDATE reviews
            SET seller_reply = ?, replied_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (seller_reply, review_id),
        )
        database.commit()
        flash("Yanıtın yorumun altına eklendi.", "success")

    return redirect(url_for("main.profile", user_id=review["reviewed_user_id"]))


@bp.post("/ilan/<int:listing_id>/talep")
def request_listing(listing_id):
    database = get_db()
    listing = database.execute(
        "SELECT id FROM listings WHERE id = ? AND status = 'Aktif'", (listing_id,)
    ).fetchone()
    if listing is None:
        abort(404)

    receiver_name = request.form.get("receiver_name", "").strip()
    receiver_email = request.form.get("receiver_email", "").strip()
    request_type = request.form.get("request_type", "").strip()
    duration = request.form.get("duration", "").strip()
    handover_point = request.form.get("handover_point", "").strip()
    handover_date = request.form.get("handover_date", "").strip()
    handover_time = request.form.get("handover_time", "").strip()
    note = request.form.get("note", "").strip()
    available_modes = {
        row["mode"]
        for row in database.execute(
            "SELECT mode FROM listing_modes WHERE listing_id = ?", (listing_id,)
        ).fetchall()
    }

    if not receiver_name or not receiver_email.endswith("@agu.edu.tr"):
        flash("Adınızı ve geçerli bir AGÜ e-posta adresini girin.", "error")
    elif request_type not in available_modes:
        flash("Geçerli bir talep türü seçin.", "error")
    elif request_type == "Ödünç" and not duration:
        flash("Ödünç alma süresini seçin.", "error")
    elif handover_point not in HANDOVER_POINTS:
        flash("Geçerli bir teslim noktası seçin.", "error")
    elif not handover_date or not handover_time:
        flash("Teslim tarihi ve saat aralığını seçin.", "error")
    else:
        database.execute(
            """
            INSERT INTO exchange_requests
                (listing_id, receiver_name, receiver_email, request_type, duration,
                 handover_point, handover_date, handover_time, note)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                listing_id, receiver_name, receiver_email, request_type, duration,
                handover_point, handover_date, handover_time, note,
            ),
        )
        database.commit()
        flash("Talebin kaydedildi. Bu sürümde ilan sahibine bildirim gönderilmiyor.", "success")

    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.get("/yol-haritasi")
def roadmap():
    return render_template("roadmap.html")
