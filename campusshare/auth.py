from functools import wraps
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from .firebase_service import verify_auth_token
from .repository import get_user, upsert_authenticated_user


bp = Blueprint("auth", __name__)


def is_agu_email(email):
    return bool(email) and email.casefold().endswith("@agu.edu.tr")


def safe_next_url(value):
    if not value:
        return url_for("main.index")
    parsed = urlsplit(value)
    if parsed.scheme or parsed.netloc or not value.startswith("/"):
        return url_for("main.index")
    return value


def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Bu işlem için AGÜ hesabınla giriş yapmalısın.", "error")
            return redirect(url_for("auth.login", next=request.full_path.rstrip("?")))
        return view(**kwargs)

    return wrapped_view


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = get_user(user_id) if user_id is not None else None
    if user_id is not None and g.user is None:
        session.clear()


@bp.app_context_processor
def inject_auth_context():
    return {"current_user": getattr(g, "user", None)}


@bp.get("/giris")
def login():
    if g.user is not None:
        return redirect(url_for("main.index"))

    firebase_config = current_app.config.get("FIREBASE_WEB_CONFIG", {})
    return render_template(
        "auth.html",
        firebase_config=firebase_config,
        auth_ready=all(firebase_config.values()),
        next_url=safe_next_url(request.args.get("next")),
    )


@bp.post("/oturum")
def create_session():
    payload = request.get_json(silent=True) or {}
    id_token = payload.get("id_token", "")
    if not id_token:
        return jsonify(error="Oturum anahtarı eksik."), 400

    try:
        decoded = verify_auth_token(id_token)
    except Exception:
        current_app.logger.exception("Firebase authentication failed")
        return jsonify(error="Giriş doğrulanamadı. Lütfen tekrar dene."), 401

    email = decoded.get("email", "").casefold()
    if not decoded.get("email_verified") or not is_agu_email(email):
        return jsonify(error="Yalnızca doğrulanmış @agu.edu.tr hesapları kullanılabilir."), 403

    display_name = (decoded.get("name") or email.split("@", 1)[0]).strip()
    user = upsert_authenticated_user(decoded["uid"], email, display_name)
    session.clear()
    session["user_id"] = user["id"]
    return jsonify(redirect=safe_next_url(payload.get("next")))


@bp.post("/cikis")
def logout():
    session.clear()
    flash("Oturumun kapatıldı.", "success")
    return redirect(url_for("main.index"))
