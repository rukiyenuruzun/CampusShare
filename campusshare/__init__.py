import os
import tempfile

from flask import Flask

from . import db, i18n
from .auth import bp as auth_bp
from .routes import bp
from .repository import remove_demo_listings, remove_non_agu_listings, seed_firestore


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    runtime_root = tempfile.gettempdir() if os.environ.get("VERCEL") else app.instance_path
    default_backend = (
        "firestore" if os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON") else "sqlite"
    )
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-campusshare-change-later"),
        DATABASE=os.path.join(runtime_root, "campusshare.sqlite3"),
        UPLOAD_FOLDER=os.path.join(runtime_root, "campusshare-uploads"),
        MAX_CONTENT_LENGTH=24 * 1024 * 1024,
        DATA_BACKEND=os.environ.get("DATA_BACKEND", default_backend),
        IMAGE_BACKEND=("blob" if os.environ.get("BLOB_READ_WRITE_TOKEN") else "local"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=bool(os.environ.get("VERCEL")),
        FIREBASE_WEB_CONFIG={
            "apiKey": os.environ.get("FIREBASE_WEB_API_KEY", ""),
            "authDomain": os.environ.get("FIREBASE_AUTH_DOMAIN", ""),
            "projectId": os.environ.get("FIREBASE_PROJECT_ID", ""),
            "appId": os.environ.get("FIREBASE_APP_ID", ""),
        },
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    i18n.init_app(app)
    app.register_blueprint(auth_bp)
    app.register_blueprint(bp)

    with app.app_context():
        if app.config["DATA_BACKEND"] == "firestore":
            seed_firestore()
            remove_non_agu_listings()
            remove_demo_listings()
        else:
            db.ensure_database()
            remove_non_agu_listings()
            remove_demo_listings()

    return app
