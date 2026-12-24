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
from .i18n import get_language, gettext as _, translate_system
from .passport import (
    PASSPORT_LABELS,
    evaluate_listing,
    format_condition_answers,
    get_category_questions,
    map_grade_to_legacy_condition,
    map_publication_to_listing_status,
    parse_json_field,
)
from .price_governance import evaluate_price, public_price_limits
from .repository import (
    CATEGORY_ALIASES,
    add_conversation_message,
    add_listing_question,
    add_user_review,
    answer_listing_question,
    create_exchange_request,
    create_listing,
    create_notification,
    conversation_messages,
    featured_listings,
    find_listings,
    get_conversation,
    get_listing,
    get_listing_question,
    get_message,
    get_or_create_conversation,
    get_review,
    get_user,
    listing_stats,
    listing_questions,
    profile_data,
    list_conversations,
    mark_all_notifications_read,
    mark_notification_read,
    record_listing_buyer_feedback,
    reply_user_review,
    update_listing,
    update_offer_status,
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
LEGACY_CATEGORIES = ["Mutfak", "Kırtasiye"]
FILTER_CATEGORIES = CATEGORIES + [c for c in LEGACY_CATEGORIES if c not in CATEGORIES]
EXCHANGE_TYPES = ["Ödünç", "Takas", "Ücretsiz", "Satış"]
NON_SALE_TYPES = ["Ödünç", "Takas", "Ücretsiz"]
CONDITION_GRADES = ["Yeni gibi", "İyi", "Yıpranmış"]
HANDOVER_POINTS = [
    "Erkilet Kapısı",
    "VakıfBank Kapısı",
    "Çelik Bina",
    "Ambar Bina",
    "Fabrika Binası",
    "Lab Binası",
]
ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_LISTING_IMAGES = 5
STATUS_ACTIVE = "Aktif"
STATUS_REVIEW = "İncelemede"
STATUS_COMPLETED = "Tamamlandı"
STATUS_DELETED = "Silindi"
MAX_IMAGE_BYTES = 4 * 1024 * 1024


def prepare_listing_image(upload):
    if upload is None or not upload.filename:
        return None, None

    safe_name = secure_filename(upload.filename)
    extension = os.path.splitext(safe_name)[1].lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        return None, _("Fotoğraf JPG, PNG veya WebP formatında olmalıdır.")

    upload.stream.seek(0, os.SEEK_END)
    size = upload.stream.tell()
    upload.stream.seek(0)
    if size > MAX_IMAGE_BYTES:
        return None, _("Her fotoğraf en fazla 4 MB olabilir.")

    header = upload.stream.read(12)
    upload.stream.seek(0)
    is_jpeg = header.startswith(b"\xff\xd8\xff")
    is_png = header.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    if not (is_jpeg or is_png or is_webp):
        return None, _("Seçilen dosya geçerli bir görsel değil.")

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
        return None, _("Fotoğraf işlenemedi. Lütfen başka bir fotoğraf deneyin.")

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
            return None, _("Fotoğraf bulut depolamaya yüklenemedi. Lütfen tekrar deneyin.")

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
    selected_categories = list(dict.fromkeys(
        CATEGORY_ALIASES.get(value.strip(), value.strip())
        for value in request.args.getlist("category") if value.strip()
    ))
    category = selected_categories[0] if len(selected_categories) == 1 else ""
    exchange_type = request.args.get("exchange_type", "").strip()
    return render_template(
        "listings.html",
        listings=find_listings(search, selected_categories or category, exchange_type),
        categories=FILTER_CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        selected_category=category,
        selected_categories=selected_categories,
        selected_exchange_type=exchange_type,
        search=search,
    )


@bp.route("/ilan/yeni", methods=("GET", "POST"))
@login_required
def new_listing():
    draft = None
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
        selected_categories = list(dict.fromkeys(request.form.getlist("categories")))
        if not selected_categories and request.form.get("category"):
            selected_categories = [request.form.get("category").strip()]
        primary_category = selected_categories[0] if selected_categories else ""
        exchange_modes = list(dict.fromkeys(request.form.getlist("exchange_modes")))
        image_uploads = [
            upload for upload in request.files.getlist("images") if upload.filename
        ]
        if not image_uploads and request.files.get("image"):
            image_uploads = [request.files["image"]]
        prepared_images = []
        image_error = None
        if len(image_uploads) > MAX_LISTING_IMAGES:
            image_error = _(
                "En fazla {n} fotoğraf ekleyebilirsin.", n=MAX_LISTING_IMAGES
            )
        else:
            for image_upload in image_uploads:
                image_filename, current_error = prepare_listing_image(image_upload)
                if current_error:
                    image_error = current_error
                    break
                prepared_images.append((image_upload, image_filename))
        error = None
        required_fields = [
            form["title"],
            form["brand"],
            form["description"],
            primary_category,
            form["material_tip"],
            form["handover_point"],
        ]

        try:
            price = float(form["price"].replace(",", ".")) if form["price"] else None
        except ValueError:
            price = None
            error = _("Fiyatı geçerli bir sayı olarak girin.")

        price_result = None
        if image_error:
            error = image_error
        elif not error and not all(required_fields):
            error = _("Lütfen zorunlu alanları doldurun.")
        elif not prepared_images:
            error = _("Durum değerlendirmesi için en az bir ürün fotoğrafı ekleyin.")
        elif not selected_categories or any(category not in FILTER_CATEGORIES for category in selected_categories):
            error = _("Geçerli bir kategori seçin.")
        elif not exchange_modes or any(mode not in EXCHANGE_TYPES for mode in exchange_modes):
            error = _("En az bir geçerli paylaşım seçeneği belirleyin.")
        elif request.form.get("hygiene_confirmed") != "on":
            error = _("İlan vermek için hijyen rehberini okuyup onaylamalısın.")
        elif "Satış" in exchange_modes and (price is None or price <= 0):
            error = _("Satış seçeneği için geçerli bir fiyat girin.")

        if not error and "Satış" in exchange_modes:
            price_result = evaluate_price(
                primary_category, price, allow_without_comparables=True
            )
            if price_result["blocked"]:
                error = translate_system(price_result["price_explanation"])

        condition_answers = {}
        if not error:
            category_questions = get_category_questions(primary_category)
            for question in category_questions:
                qid = question["id"]
                answer = request.form.get(f"survey_{qid}", "").strip()
                valid_values = {opt["value"] for opt in question["options"]}
                if answer in valid_values:
                    condition_answers[qid] = answer
            if len(condition_answers) < len(category_questions):
                error = _("Lütfen durum değerlendirme anketindeki tüm soruları yanıtlayın.")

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
                "category": primary_category,
                "categories": selected_categories,
                "photos": [filename for _upload, filename in prepared_images],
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
            price_status = price_result["price_status"] if price_result else "Fiyat yok"
            if price_result and price_result["listing_status"] != "Aktif":
                listing_status = price_result["listing_status"]
            stored_images = []
            upload_error = None
            for image_upload, image_filename in prepared_images:
                image_url, current_error = store_listing_image(image_upload, image_filename)
                if current_error:
                    upload_error = current_error
                    break
                stored_images.append({
                    "filename": image_filename if not image_url else None,
                    "url": image_url,
                })
            if upload_error:
                flash(upload_error, "error")
            else:
                primary_image = stored_images[0]
                listing_id = create_listing({
                    "owner_id": g.user["id"],
                    "title": form["title"],
                    "brand": form["brand"] or None,
                    "description": form["description"],
                    "category": primary_category,
                    "categories": selected_categories,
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
                    "image_filename": primary_image["filename"],
                    "image_url": primary_image["url"],
                    "images": stored_images,
                    "price": price,
                    "currency": "TRY",
                    "price_status": price_status,
                    "price_explanation": form["price_explanation"] or None,
                    "price_governance_explanation": (
                        price_result["price_explanation"] if price_result else None
                    ),
                    "price_reason_code": (
                        price_result["reason_code"] if price_result else None
                    ),
                    "reference_price": (
                        price_result["reference_price"] if price_result else None
                    ),
                    "price_ceiling": (
                        price_result["price_ceiling"] if price_result else None
                    ),
                    "status": listing_status,
                })
                labels = PASSPORT_LABELS[get_language()]
                pub_label = labels["publication"].get(
                    evaluation["publication_status"], evaluation["publication_status"]
                )
                grade_label = labels["grade"].get(
                    evaluation["condition_grade"], evaluation["condition_grade"]
                )
                if evaluation["publication_status"] == "Published":
                    flash(
                        _(
                            "İlan yayınlandı · Durum notu: {grade} ({status}).",
                            grade=grade_label, status=pub_label,
                        ),
                        "success",
                    )
                else:
                    flash(
                        _(
                            "İlan kaydedildi · Durum notu: {grade} · Yayın durumu: {status}.",
                            grade=grade_label, status=pub_label,
                        ),
                        "info",
                    )
                return redirect(url_for("main.listing_detail", listing_id=listing_id))

        # Buraya gelindiyse hata vardır: yazılanlar forma geri konur.
        flash(_("Yazdıkların korundu. Fotoğrafları yeniden eklemen gerekiyor."), "info")
        draft = {
            **{key: request.form.get(key, "") for key in form},
            "category": primary_category,
            "categories": selected_categories,
            "exchange_modes": exchange_modes,
            "answers": {
                key.removeprefix("survey_"): value
                for key, value in request.form.items() if key.startswith("survey_")
            },
            "checked": [
                key for key in (
                    "safety_prohibited", "safety_hazard",
                    "seller_confirmed", "hygiene_confirmed",
                ) if request.form.get(key) == "on"
            ],
        }

    return render_template(
        "new_listing.html",
        draft=draft,
        categories=FILTER_CATEGORIES,
        exchange_types=EXCHANGE_TYPES,
        condition_grades=CONDITION_GRADES,
        handover_points=HANDOVER_POINTS,
        price_limits=public_price_limits(),
    )


@bp.get("/ilan/<listing_id>")
def listing_detail(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] == STATUS_DELETED:
        abort(404)
    listing_dict = dict(listing)
    raw_answers = listing_dict.get("condition_answers_json") or listing_dict.get("condition_answers")
    raw_disputes = listing_dict.get("dispute_history_json") or listing_dict.get("dispute_history")
    passport_grade = listing_dict.get("passport_grade")
    listing_safety = listing_dict.get("listing_safety") or "Clear"
    publication_status = listing_dict.get("publication_status") or "Published"
    exchange_verification = listing_dict.get("exchange_verification") or "Seller Reported"
    language = get_language()
    labels = PASSPORT_LABELS[language]
    passport_view = {
        "grade": passport_grade,
        "grade_label": labels["grade"].get(
            passport_grade, _(listing_dict.get("condition_grade"))
        ),
        "condition_source": listing_dict.get("condition_source") or "Seller Reported",
        "listing_safety": listing_safety,
        "safety_label": labels["safety"].get(listing_safety, listing_safety),
        "publication_status": publication_status,
        "publication_label": labels["publication"].get(publication_status, publication_status),
        "exchange_verification": exchange_verification,
        "verification_label": labels["verification"].get(exchange_verification, exchange_verification),
        "disputed_count": int(listing_dict.get("disputed_count") or 0),
        "dispute_history": parse_json_field(raw_disputes, []),
        "dispute_notes": listing_dict.get("dispute_notes"),
        "answers": format_condition_answers(
            listing_dict["category"], raw_answers, language
        ),
        "defect_notes": listing_dict.get("defect_notes"),
        "disclaimer": labels["disclaimer"],
    }
    return render_template(
        "listing_detail.html",
        listing=listing,
        questions=listing_questions(listing_id),
        passport=passport_view,
        handover_points=HANDOVER_POINTS,
        offer_price_limit=public_price_limits().get(listing["category"]),
    )


def get_own_listing(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] == STATUS_DELETED:
        abort(404)
    if str(listing["owner_id"]) != str(g.user["id"]):
        abort(403)
    return listing


@bp.route("/ilan/<listing_id>/duzenle", methods=("GET", "POST"))
@login_required
def edit_listing(listing_id):
    listing = get_own_listing(listing_id)
    fields = (
        "title", "brand", "description", "material_tip", "handover_point",
        "defect_notes", "price", "price_explanation",
    )
    if request.method == "POST":
        form = {key: request.form.get(key, "").strip() for key in fields}
        form["exchange_modes"] = list(dict.fromkeys(request.form.getlist("exchange_modes")))
        for_sale = "Satış" in form["exchange_modes"]
        # Eski ilanlardaki, artık listede olmayan teslim noktası korunabilir.
        valid_points = {*HANDOVER_POINTS, listing["handover_point"]}
        error = None
        price = None
        price_result = None
        if not all(form[key] for key in ("title", "brand", "description", "material_tip")):
            error = _("Lütfen zorunlu alanları doldurun.")
        elif form["handover_point"] not in valid_points:
            error = _("Geçerli bir teslim noktası seçin.")
        elif not form["exchange_modes"] or any(
            mode not in EXCHANGE_TYPES for mode in form["exchange_modes"]
        ):
            error = _("En az bir geçerli paylaşım seçeneği belirleyin.")
        elif for_sale:
            try:
                price = float(form["price"].replace(",", "."))
            except ValueError:
                price = 0
            price_result = evaluate_price(
                listing["category"], price, allow_without_comparables=True
            )
            if price_result["blocked"]:
                error = translate_system(price_result["price_explanation"])

        if error:
            flash(error, "error")
        else:
            changes = {
                **{key: form[key] for key in fields if key not in ("price", "price_explanation")},
                "exchange_modes": form["exchange_modes"],
                "exchange_type": next(
                    (mode for mode in form["exchange_modes"] if mode in NON_SALE_TYPES),
                    "Ücretsiz",
                ),
                "price": price,
                "price_explanation": (form["price_explanation"] or None) if for_sale else None,
                "price_status": price_result["price_status"] if for_sale else "Fiyat yok",
                "price_governance_explanation": (
                    price_result["price_explanation"] if for_sale else None
                ),
                "price_reason_code": price_result["reason_code"] if for_sale else None,
                "reference_price": price_result["reference_price"] if for_sale else None,
                "price_ceiling": price_result["price_ceiling"] if for_sale else None,
            }
            # Düzenleme bekleyen bir ilanı yayına almaz; yalnızca incelemeye düşürebilir.
            if (
                for_sale
                and listing["status"] == STATUS_ACTIVE
                and price_result["listing_status"] != STATUS_ACTIVE
            ):
                changes["status"] = price_result["listing_status"]
            update_listing(listing_id, changes)
            flash(_("İlanın güncellendi."), "success")
            return redirect(url_for("main.listing_detail", listing_id=listing_id))
    else:
        form = {key: dict(listing).get(key) or "" for key in fields}
        form["exchange_modes"] = listing["exchange_modes"].split("|")

    return render_template(
        "edit_listing.html",
        listing=listing,
        form=form,
        exchange_types=EXCHANGE_TYPES,
        handover_points=list(dict.fromkeys([*HANDOVER_POINTS, listing["handover_point"]])),
        price_limit=public_price_limits().get(listing["category"]),
    )


@bp.post("/ilan/<listing_id>/durum")
@login_required
def change_listing_status(listing_id):
    listing = get_own_listing(listing_id)
    action = request.form.get("action")
    if action == "complete" and listing["status"] == STATUS_ACTIVE:
        update_listing(listing_id, {"status": STATUS_COMPLETED})
        flash(_("İlan kapatıldı. İstersen yeniden yayınlayabilirsin."), "success")
    elif action == "reopen" and listing["status"] == STATUS_COMPLETED:
        update_listing(listing_id, {"status": STATUS_ACTIVE})
        flash(_("İlan yeniden yayında."), "success")
    else:
        abort(400)
    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.post("/ilan/<listing_id>/sil")
@login_required
def delete_listing(listing_id):
    get_own_listing(listing_id)
    # Kayıt gizlenir: karşı tarafın mesajları, yorumlar ve itiraz sayısı kaybolmaz.
    update_listing(listing_id, {"status": STATUS_DELETED})
    flash(_("İlanın silindi."), "success")
    return redirect(url_for("main.profile", user_id=g.user["id"]))


@bp.post("/ilan/<listing_id>/soru")
@login_required
def ask_listing_question(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)

    question = request.form.get("question", "").strip()
    if not question:
        flash(_("Sorunu yazmadan gönderemezsin."), "error")
    elif len(question) > 500:
        flash(_("Soru en fazla 500 karakter olabilir."), "error")
    elif str(listing["owner_id"]) == str(g.user["id"]):
        flash(_("Kendi ilanına soru soramazsın."), "error")
    else:
        add_listing_question(
            listing_id,
            g.user["id"],
            g.user["display_name"],
            question,
        )
        flash(_("Sorun satıcıya iletildi."), "success")

    return redirect(url_for("main.listing_detail", listing_id=listing_id) + "#questions")


@bp.post("/soru/<question_id>/yanit")
@login_required
def answer_question(question_id):
    question = get_listing_question(question_id)
    if question is None:
        abort(404)
    listing = get_listing(question["listing_id"])
    if listing is None or listing["status"] == STATUS_DELETED:
        abort(404)
    if str(listing["owner_id"]) != str(g.user["id"]):
        abort(403)

    answer = request.form.get("answer", "").strip()
    if not answer:
        flash(_("Yanıt alanı boş bırakılamaz."), "error")
    elif len(answer) > 500:
        flash(_("Yanıt en fazla 500 karakter olabilir."), "error")
    else:
        answer_listing_question(question_id, answer)
        flash(_("Yanıtın ilanda yayınlandı."), "success")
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
        flash(_("Geçerli bir doğrulama seçeneği belirleyin."), "error")
    elif feedback_type == "Disputed" and not note:
        flash(_("İtiraz bildirimi için kısa bir açıklama yazın."), "error")
    else:
        record_listing_buyer_feedback(listing_id, feedback_type, note)
        if feedback_type == "Buyer Confirmed":
            flash(_("Teslim sonrası alıcı onayı kaydedildi."), "success")
        else:
            flash(
                _("İtiraz (Disputed) kaydı eklendi. Orijinal satıcı beyanı notu korunur."),
                "info",
            )

    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.get("/profil/<user_id>")
def profile(user_id):
    user, user_listings, reviews, review_stats = profile_data(user_id)
    if user is None:
        abort(404)
    visible = [item for item in user_listings if item["status"] != STATUS_DELETED]
    is_owner = g.user is not None and str(g.user["id"]) == str(user_id)
    return render_template(
        "profile.html",
        user=user,
        listings=[item for item in visible if item["status"] == STATUS_ACTIVE],
        # Yayında olmayan ilanları yalnızca sahibi görür.
        inactive_listings=(
            [item for item in visible if item["status"] != STATUS_ACTIVE] if is_owner else []
        ),
        reviewable_listings=[
            item for item in visible if item["status"] in (STATUS_ACTIVE, STATUS_COMPLETED)
        ],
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
        if (
            selected_listing
            and str(selected_listing["owner_id"]) == str(user_id)
            and selected_listing["status"] in (STATUS_ACTIVE, STATUS_COMPLETED)
        ):
            valid_listing = selected_listing

    if str(g.user["id"]) == str(user_id):
        flash(_("Kendi profiline değerlendirme ekleyemezsin."), "error")
    elif not comment:
        flash(_("Yorum alanını doldurun."), "error")
    elif rating not in range(1, 6):
        flash(_("1 ile 5 arasında bir puan seçin."), "error")
    elif listing_id and valid_listing is None:
        flash(_("Bu kullanıcıya ait geçerli bir ürün seçin."), "error")
    else:
        add_user_review(user_id, listing_id, reviewer_name, rating, comment)
        flash(_("Değerlendirmen profile eklendi."), "success")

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
        flash(_("Yanıt alanı boş bırakılamaz."), "error")
    else:
        reply_user_review(review_id, seller_reply)
        flash(_("Yanıtın yorumun altına eklendi."), "success")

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
        flash(_("Kendi ilanına talep gönderemezsin."), "error")
    elif request_type not in available_modes:
        flash(_("Geçerli bir talep türü seçin."), "error")
    elif request_type == "Ödünç" and not duration:
        flash(_("Ödünç alma süresini seçin."), "error")
    elif handover_point not in HANDOVER_POINTS:
        flash(_("Geçerli bir teslim noktası seçin."), "error")
    elif not handover_date or not handover_time:
        flash(_("Teslim tarihi ve saat aralığını seçin."), "error")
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
        conversation_id = get_or_create_conversation(
            listing_id, g.user["id"], listing["owner_id"]
        )
        request_body = (
            f"{request_type} talebi · {handover_date} {handover_time} · "
            f"{handover_point}"
        )
        if note:
            request_body += f" · {note}"
        add_conversation_message(
            conversation_id, g.user["id"], request_body, message_type="request"
        )
        create_notification(
            listing["owner_id"],
            "request",
            f"{listing['title']} için yeni talep",
            f"{receiver_name}, {request_type} talebi gönderdi.",
            url_for("main.messages", conversation_id=conversation_id),
        )
        flash(_("Talebin kaydedildi ve ilan sahibine bildirim gönderildi."), "success")

    return redirect(url_for("main.listing_detail", listing_id=listing_id))


@bp.get("/mesajlar")
@login_required
def messages():
    conversations = list_conversations(g.user["id"])
    selected_id = request.args.get("conversation_id")
    active = get_conversation(selected_id, g.user["id"]) if selected_id else None
    if active is None and conversations:
        active = get_conversation(conversations[0]["id"], g.user["id"])
    message_items = conversation_messages(active["id"]) if active else []
    return render_template(
        "messages.html",
        conversations=conversations,
        active_conversation=active,
        conversation_messages=message_items,
        price_limits=public_price_limits(),
    )


@bp.post("/ilan/<listing_id>/mesaj")
@login_required
def start_listing_conversation(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)
    if str(listing["owner_id"]) == str(g.user["id"]):
        abort(403)
    conversation_id = get_or_create_conversation(
        listing_id, g.user["id"], listing["owner_id"]
    )
    return redirect(url_for("main.messages", conversation_id=conversation_id))


@bp.post("/mesaj/<conversation_id>")
@login_required
def send_message(conversation_id):
    conversation = get_conversation(conversation_id, g.user["id"])
    if conversation is None:
        abort(404)
    body = request.form.get("body", "").strip()
    if not body:
        flash(_("Mesaj alanı boş bırakılamaz."), "error")
    elif len(body) > 1000:
        flash(_("Mesaj en fazla 1000 karakter olabilir."), "error")
    else:
        add_conversation_message(conversation_id, g.user["id"], body)
        recipient_id = (
            conversation["seller_id"]
            if str(g.user["id"]) == str(conversation["buyer_id"])
            else conversation["buyer_id"]
        )
        create_notification(
            recipient_id,
            "message",
            f"{conversation['listing_title']} hakkında yeni mesaj",
            f"{g.user['display_name']}: {body[:100]}",
            url_for("main.messages", conversation_id=conversation_id),
        )
    return redirect(url_for("main.messages", conversation_id=conversation_id))


@bp.post("/ilan/<listing_id>/teklif")
@login_required
def make_offer(listing_id):
    listing = get_listing(listing_id)
    if listing is None or listing["status"] != "Aktif":
        abort(404)
    if str(listing["owner_id"]) == str(g.user["id"]):
        abort(403)
    if "Satış" not in listing["exchange_modes"].split("|") or not listing["price"]:
        abort(400)
    try:
        amount = float(request.form.get("amount", "").replace(",", "."))
    except ValueError:
        amount = 0
    note = request.form.get("note", "").strip()
    price_result = evaluate_price(
        listing["category"], amount, allow_without_comparables=True
    )
    if price_result["blocked"]:
        flash(translate_system(price_result["price_explanation"]), "error")
        return redirect(url_for("main.listing_detail", listing_id=listing_id))
    conversation_id = get_or_create_conversation(
        listing_id, g.user["id"], listing["owner_id"]
    )
    body = note or f"{amount:.2f} TL fiyat teklifi"
    add_conversation_message(
        conversation_id,
        g.user["id"],
        body,
        message_type="offer",
        offer_amount=amount,
        offer_status="pending",
    )
    create_notification(
        listing["owner_id"],
        "offer",
        f"{listing['title']} için yeni teklif",
        f"{g.user['display_name']} {amount:.2f} TL teklif verdi.",
        url_for("main.messages", conversation_id=conversation_id),
    )
    flash(_("Teklifin satıcıya gönderildi."), "success")
    return redirect(url_for("main.messages", conversation_id=conversation_id))


@bp.post("/teklif/<message_id>/yanit")
@login_required
def answer_offer(message_id):
    message = get_message(message_id)
    if message is None or message["message_type"] != "offer":
        abort(404)
    conversation = get_conversation(message["conversation_id"], g.user["id"])
    if conversation is None or str(message["sender_id"]) == str(g.user["id"]):
        abort(403)
    action = request.form.get("action")
    if action not in ("accepted", "rejected") or message["offer_status"] != "pending":
        abort(400)
    update_offer_status(message_id, action)
    status_text = "kabul edildi" if action == "accepted" else "reddedildi"
    create_notification(
        message["sender_id"],
        "offer_response",
        f"Teklifin {status_text}",
        f"{conversation['listing_title']} için teklifin {status_text}.",
        url_for("main.messages", conversation_id=conversation["id"]),
    )
    flash(
        _("Teklif kabul edildi.") if action == "accepted" else _("Teklif reddedildi."),
        "success",
    )
    return redirect(url_for("main.messages", conversation_id=conversation["id"]))


@bp.post("/bildirim/<notification_id>/okundu")
@login_required
def read_notification(notification_id):
    if not mark_notification_read(notification_id, g.user["id"]):
        abort(404)
    return ("", 204)

@bp.get("/hijyen-rehberi")
def hygiene_guide():
    return render_template("hygiene.html")


@bp.post("/bildirimler/okundu")
@login_required
def read_all_notifications():
    mark_all_notifications_read(g.user["id"])
    return ("", 204)
