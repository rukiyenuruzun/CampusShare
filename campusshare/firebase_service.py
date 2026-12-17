import json
import os


def initialize_firebase():
    import firebase_admin
    from firebase_admin import credentials

    if not firebase_admin._apps:
        service_account = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
        if service_account:
            credential = credentials.Certificate(json.loads(service_account))
            firebase_admin.initialize_app(credential)
        else:
            firebase_admin.initialize_app()
    return firebase_admin.get_app()


def firestore_client():
    from firebase_admin import firestore

    initialize_firebase()
    return firestore.client()


def verify_auth_token(id_token):
    from firebase_admin import auth

    initialize_firebase()
    return auth.verify_id_token(id_token)
