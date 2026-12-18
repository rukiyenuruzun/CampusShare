import io
import os
from uuid import uuid4

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from PIL import Image, ImageOps
from werkzeug.utils import secure_filename

from .auth import login_required
from .passport import (
    GRADE_LABELS_TR,
    PASSPORT_DISCLAIMER_TR,
    PUBLICATION_LABELS_TR,
    SAFETY_LABELS_TR,
    VERIFICATION_LABELS_TR,
    evaluate_listing,
    format_condition_answers_tr,
    get_category_questions,
    map_grade_to_legacy_condition,
    map_publication_to_listing_status,
    parse_json_field,
)
from .repository import (
    add_listing_question,
    add_user_review,
    answer_listing_question,
    create_exchange_request,
    create_listing,
    featured_listings,
    find_listings,
    get_listing,
    get_listing_question,
    get_review,
    get_user,
    listing_stats,
    listing_questions,
    profile_data,
    record_listing_buyer_feedback,
    reply_user_review,
)


bp = Blueprint("main", __name__)

CATEGORIES = [
    "Elektronik",
    "Kitaplar",
    "Giyim",
    "Akademik ve Teknik Malzemeler",
    "Ev ve Yurt Eşyaları",
    "Hobi ve Eğlence",
]
LEGACY_CATEGORIES = ["Kitap", "Mutfak", "Kırtasiye", "Yurt Eşyası"]
FILTER_CATEGORIES = CATEGORIES + [c for c in LEGACY_CATEGORIES if c not in CATEGORIES]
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


MAX_IMAGE_SIDE = 1600


def resize_listing_image(stream, extension):
    image = Image.open(stream)
    image = ImageOps.exif_transpose(image)
    image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE))
    output = io.BytesIO()
    if extension in (".jpg", ".jpeg"):
        image.convert("RGB").save(output, format="JPEG", quality=85, optimize=True)
    elif extension == ".png":
        image.save(output, format="PNG", optimize=True)
    else:
        image.save(output, format="WEBP", quality=85)
    return output.getvalue()


def store_listing_image(upload, image_filename):
    if not image_filename:
        return None, None

    extension = os.path.splitext(image_filename)[1].lower()
    try:
        image_bytes = resize_listing_image(upload.stream, extension)
    except Exception:
        current_app.logger.exception("Image resize failed")
        return None, "Fotoğraf işlenemedi. Lütfen başka bir fotoğraf deneyin."

    if current_app.config.get("IMAGE_BACKEND") == "blob":
        try:
            from vercel.blob.sync import put_blob

            blob = put_blob(
                f"listings/{image_filename}",
                image_bytes,
                access="public",
                add_random_suffix=True,
                content_type=upload.mimetype,
            )
            return blob.url, None
        except Exception:
            current_app.logger.exception("Vercel Blob upload failed")
            return None, "Fotoğraf bulut depolamaya yüklenemedi. Lütfen tekrar deneyin."

    with open(os.path.join(current_app.config["UPLOAD_FOLDER"], image_filename), "wb") as saved:
        saved.write(image_bytes)
    return None, None


@bp.get("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], filename)


@bp.get("/")
def index():
    return render_template(
        "index.html",
        featured=featured_listings(),
        stats=listing_stats(),
    )


@bp.get("/ilanlar")
def listings():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    exchange_type = request.args.get("exchange_type", "").strip()
    return render_template(
        "listings.html",
        listings=find_listings(search, category, exchange_type),
        categories=FILTER_CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        selected_category=category,
        selected_exchange_type=exchange_type,
        search=search,
    )


@bp.route("/ilan/yeni", methods=("GET", "POST"))
@login_required
def new_listing():
    if request.method == "POST":
        form = {
            key: request.form.get(key, "").strip()
            for key in (
                "title",
                "brand",
                "description",
                "category",
                "condition_grade",
                "material_tip",
                "handover_point",
                "price",
                "price_explanation",
                "defect_notes",
            )
        }
        exchange_modes = list(dict.fromkeys(request.form.getlist("exchange_modes")))
        image_upload = request.files.get("image")
        image_filename, image_error = prepare_listing_image(image_upload)
        error = None
        required_fields = [
            form["title"],
            form["brand"],
            form["description"],
            form["category"],
            form["material_tip"],
            form["handover_point"],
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
        elif not image_filename:
            error = "Durum değerlendirmesi için en az bir ürün fotoğrafı ekleyin."
        elif form["category"] not in FILTER_CATEGORIES:
            error = "Geçerli bir kategori seçin."
        elif not exchange_modes or any(mode not in EXCHANGE_TYPES for mode in exchange_modes):
            error = "En az bir geçerli paylaşım seçeneği belirleyin."
        elif "Satış" in exchange_modes and (price is None or price <= 0):
            error = "Satış seçeneği için geçerli bir fiyat girin."

        condition_answers = {}
        if not error:
            category_questions = get_category_questions(form["category"])
            for question in category_questions:
                qid = question["id"]
                answer = request.form.get(f"survey_{qid}", "").strip()
                valid_values = {opt["value"] for opt in question["options"]}
                if answer in valid_values:
                    condition_answers[qid] = answer
            if len(condition_answers) < len(category_questions):
                error = "Lütfen durum değerlendirme anketindeki tüm soruları yanıtlayın."

        if "Satış" not in exchange_modes:
            price = None
            form["price_explanation"] = ""

        if error:
            flash(error, "error")
        else:
            safety_declaration = {
                "prohibitedOrContaminated": request.form.get("safety_prohibited") == "on",
                "hazardOrUnsure": request.form.get("safety_hazard") == "on",
            }
            seller_confirmed = request.form.get("seller_confirmed") == "on"
            evaluation = evaluate_listing({
                "title": form["title"],
                "brand": form["brand"],
                "category": form["category"],
                "photos": [image_filename] if image_filename else [],
                "condition_answers": condition_answers,
                "safety_declaration": safety_declaration,
                "seller_confirmed": seller_confirmed,
            })

            legacy_condition = map_grade_to_legacy_condition(evaluation["condition_grade"])
            listing_status = map_publication_to_listing_status(evaluation["publication_status"])
            legacy_mode = next(
                (mode for mode in exchange_modes if mode in NON_SALE_TYPES),
                "Ücretsiz",
            )
            price_status = "Manuel inceleme" if "Satış" in exchange_modes else "Fiyat yok"
            image_url, upload_error = store_listing_image(image_upload, image_filename)
            if upload_error:
                flash(upload_error, "error")
            else:
                listing_id = create_listing({
                    "owner_id": g.user["id"],
                    "title": form["title"],
                    "brand": form["brand"] or None,
                    "description": form["description"],
                    "category": form["category"],
                    "exchange_type": legacy_mode,
                    "exchange_modes": exchange_modes,
                    "condition_grade": legacy_condition,
                    "passport_grade": evaluation["condition_grade"],
                    "condition_source": "Seller Reported",
                    "listing_safety": evaluation["listing_safety"],
                    "publication_status": evaluation["publication_status"],
                    "reason_codes": evaluation["reason_codes"],
                    "condition_answers": condition_answers,
                    "defect_notes": form["defect_notes"],
                    "exchange_verification": "Seller Reported",
                    "disputed_count": 0,
                    "dispute_history": [],
                    "dispute_notes": None,
                    "reuse_count": 0,
                    "material_tip": form["material_tip"],
                    "handover_point": form["handover_point"],
                    "image_filename": image_filename if not image_url else None,
                    "image_url": image_url,
                    "price": price,
                    "currency": "TRY",
                    "price_status": price_status,
                    "price_explanation": form["price_explanation"] or None,
                    "status": listing_status,
                })
                pub_label = PUBLICATION_LABELS_TR.get(
                    evaluation["publication_status"], evaluation["publication_status"]
                )
                grade_label = GRADE_LABELS_TR.get(
                    evaluation["condition_grade"], evaluation["condition_grade"]
                )
                if evaluation["publication_status"] == "Published":
                    flash(
                        f"İlan yayınlandı · Durum notu: {grade_label} ({pub_label}).",
                        "success",
                    )
                else:
                    flash(
                        f"İlan kaydedildi · Durum notu: {grade_label} · Yayın durumu: {pub_label}.",
                        "info",
                    )
                return redirect(url_for("main.listing_detail", listing_id=listing_id))

    return render_template(
        "new_listing.html",
        categories=CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        condition_grades=CONDITION_GRADES,
        handover_points=HANDOVER_POINTS,
    )


@bp.get("/ilan/<listing_id>")
def listing_detail(listing_id):
    listing = get_listing(listing_id)
    if listing is None:
        abort(404)
    listing_dict = dict(listing)
    raw_answers = listing_dict.get("condition_answers_json") or listing_dict.get("condition_answers")
    raw_disputes = listing_dict.get("dispute_history_json") or listing_dict.get("dispute_history")
    passport_grade = listing_dict.get("passport_grade")
    listing_safety = listing_dict.get("listing_safety") or "Clear"
    publication_status = listing_dict.get("publication_status") or "Published"
    exchange_verification = listing_dict.get("exchange_verification") or "Seller Reported"
    passport_view = {
        "grade": passport_grade,
        "grade_label": GRADE_LABELS_TR.get(passport_grade, listing_dict.get("condition_grade")),
        "condition_source": listing_dict.get("condition_source") or "Seller Reported",
        "listing_safety": listing_safety,
        "safety_label": SAFETY_LABELS_TR.get(listing_safety, listing_safety),
        "publication_status": publication_status,
        "publication_label": PUBLICATION_LABELS_TR.get(publication_status, publication_status),
        "exchange_verification": exchange_verification,
        "verification_label": VERIFICATION_LABELS_TR.get(exchange_verification, exchange_verification),
        "disputed_count": int(listing_dict.get("disputed_count") or 0),
        "dispute_history": parse_json_field(raw_disputes, []),
        "dispute_notes": listing_dict.get("dispute_notes"),
        "answers": format_condition_answers_tr(listing_dict["category"], raw_answers),
        "defect_notes": listing_dict.get("defect_notes"),
        "disclaimer": PASSPORT_DISCLAIMER_TR,
    }
    return render_template(
        "listing_detail.html",
        listing=listing,
        questions=listing_questions(listing_id),
        passport=passport_view,
        handover_points=HANDOVER_POINTS,
    )


@bp.post("/ilan/<listing_id>/soru")
@login_required
def ask_listing_question(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)

    question = request.form.get("question", "").strip()
    if not question:
        flash("Sorunu yazmadan gönderemezsin.", "error")
    elif len(question) > 500:
        flash("Soru en fazla 500 karakter olabilir.", "error")
    elif str(listing["owner_id"]) == str(g.user["id"]):
        flash("Kendi ilanına soru soramazsın.", "error")
    else:
        add_listing_question(
            listing_id,
            g.user["id"],
            g.user["display_name"],
            question,
        )
        flash("Sorun satıcıya iletildi.", "success")

    return redirect(url_for("main.listing_detail", listing_id=listing_id) + "#questions")


@bp.post("/soru/<question_id>/yanit")
@login_required
def answer_question(question_id):
    question = get_listing_question(question_id)
    if question is None:
        abort(404)
    listing = get_listing(question["listing_id"])
    if listing is None:
        abort(404)
    if str(listing["owner_id"]) != str(g.user["id"]):
        abort(403)

    answer = request.form.get("answer", "").strip()
    if not answer:
        flash("Yanıt alanı boş bırakılamaz.", "error")
    elif len(answer) > 500:
        flash("Yanıt en fazla 500 karakter olabilir.", "error")
    else:
        answer_listing_question(question_id, answer)
        flash("Yanıtın ilanda yayınlandı.", "success")
    return redirect(
        url_for("main.listing_detail", listing_id=question["listing_id"]) + "#questions"
    )


@bp.post("/ilan/<listing_id>/dogrulama")
@login_required
def verify_listing_handover(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)
    if str(listing["owner_id"]) == str(g.user["id"]):
        abort(403)

    feedback_type = request.form.get("feedback_type", "").strip()
    note = request.form.get("dispute_note", "").strip()

    if feedback_type not in ("Buyer Confirmed", "Disputed"):
        flash("Geçerli bir doğrulama seçeneği belirleyin.", "error")
    elif feedback_type == "Disputed" and not note:
        flash("İtiraz bildirimi için kısa bir açıklama yazın.", "error")
    else:
        record_listing_buyer_feedback(listing_id, feedback_type, note)
        if feedback_type == "Buyer Confirmed":
            flash("Teslim sonrası alıcı onayı kaydedildi.", "success")
        else:
            flash(
                "İtiraz (Disputed) kaydı eklendi. Orijinal satıcı beyanı notu korunur.",
                "info",
            )

    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.get("/profil/<user_id>")
def profile(user_id):
    user, user_listings, reviews, review_stats = profile_data(user_id)
    if user is None:
        abort(404)
    return render_template(
        "profile.html",
        user=user,
        listings=user_listings,
        reviews=reviews,
        stats=review_stats,
    )


@bp.post("/profil/<user_id>/yorum")
@login_required
def add_review(user_id):
    if get_user(user_id) is None:
        abort(404)

    reviewer_name = g.user["display_name"]
    comment = request.form.get("comment", "").strip()
    listing_id = request.form.get("listing_id", "").strip()
    try:
        rating = int(request.form.get("rating", "0"))
    except ValueError:
        rating = 0

    valid_listing = None
    if listing_id:
        selected_listing = get_listing(listing_id)
        if selected_listing and str(selected_listing["owner_id"]) == str(user_id):
            valid_listing = selected_listing

    if str(g.user["id"]) == str(user_id):
        flash("Kendi profiline değerlendirme ekleyemezsin.", "error")
    elif not comment:
        flash("Yorum alanını doldurun.", "error")
    elif rating not in range(1, 6):
        flash("1 ile 5 arasında bir puan seçin.", "error")
    elif listing_id and valid_listing is None:
        flash("Bu kullanıcıya ait geçerli bir ürün seçin.", "error")
    else:
        add_user_review(user_id, listing_id, reviewer_name, rating, comment)
        flash("Değerlendirmen profile eklendi.", "success")

    return redirect(url_for("main.profile", user_id=user_id))


@bp.post("/yorum/<review_id>/yanit")
@login_required
def reply_to_review(review_id):
    review = get_review(review_id)
    if review is None:
        abort(404)
    if str(review["reviewed_user_id"]) != str(g.user["id"]):
        abort(403)

    seller_reply = request.form.get("seller_reply", "").strip()
    if not seller_reply:
        flash("Yanıt alanı boş bırakılamaz.", "error")
    else:
        reply_user_review(review_id, seller_reply)
        flash("Yanıtın yorumun altına eklendi.", "success")

    return redirect(url_for("main.profile", user_id=review["reviewed_user_id"]))


@bp.post("/ilan/<listing_id>/talep")
@login_required
def request_listing(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)

    receiver_name = g.user["display_name"]
    receiver_email = g.user["email"]
    request_type = request.form.get("request_type", "").strip()
    duration = request.form.get("duration", "").strip()
    handover_point = request.form.get("handover_point", "").strip()
    handover_date = request.form.get("handover_date", "").strip()
    handover_time = request.form.get("handover_time", "").strip()
    note = request.form.get("note", "").strip()
    available_modes = set(listing["exchange_modes"].split("|"))

    if str(listing["owner_id"]) == str(g.user["id"]):
        flash("Kendi ilanına talep gönderemezsin.", "error")
    elif request_type not in available_modes:
        flash("Geçerli bir talep türü seçin.", "error")
    elif request_type == "Ödünç" and not duration:
        flash("Ödünç alma süresini seçin.", "error")
    elif handover_point not in HANDOVER_POINTS:
        flash("Geçerli bir teslim noktası seçin.", "error")
    elif not handover_date or not handover_time:
        flash("Teslim tarihi ve saat aralığını seçin.", "error")
    else:
        create_exchange_request({
            "listing_id": listing_id,
            "receiver_name": receiver_name,
            "receiver_email": receiver_email,
            "request_type": request_type,
            "duration": duration,
            "handover_point": handover_point,
            "handover_date": handover_date,
            "handover_time": handover_time,
            "note": note,
        })
        flash("Talebin kaydedildi. Bu sürümde ilan sahibine bildirim gönderilmiyor.", "success")

    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.get("/yol-haritasi")
def roadmap():
    return render_template("roadmap.html")


@bp.get("/mesajlar")
@login_required
def messages_prototype():
    return send_from_directory(
        os.path.join(current_app.root_path, "prototypes"),
        "mesajlasma-pazarlik.html",
    )
