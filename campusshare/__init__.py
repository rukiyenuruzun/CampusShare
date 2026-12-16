import os
import tempfile

from flask import Flask

from . import db
from .routes import bp
from .repository import seed_firestore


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
        MAX_CONTENT_LENGTH=4 * 1024 * 1024,
        DATA_BACKEND=os.environ.get("DATA_BACKEND", default_backend),
        IMAGE_BACKEND=("blob" if os.environ.get("BLOB_READ_WRITE_TOKEN") else "local"),
    )

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)
    app.register_blueprint(bp)

    with app.app_context():
        if app.config["DATA_BACKEND"] == "firestore":
            seed_firestore()
        else:
            db.ensure_database()

    return app
