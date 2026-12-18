import json
import os
from threading import Lock


class FirebaseAuthUnavailable(Exception):
    pass


class InvalidFirebaseToken(Exception):
    pass


_firebase_app = None
_firebase_app_lock = Lock()


def _get_firebase_app():
    global _firebase_app

    if _firebase_app is not None:
        return _firebase_app

    project_id = os.environ.get("FIREBASE_PROJECT_ID")
    if not project_id:
        raise FirebaseAuthUnavailable(
            "Firebase authentication is not configured.")

    try:
        import firebase_admin
        from firebase_admin import credentials
        from google.auth.exceptions import GoogleAuthError
    except ImportError as error:
        raise FirebaseAuthUnavailable(
            "Firebase Admin SDK is not installed."
        ) from error

    with _firebase_app_lock:
        if _firebase_app is not None:
            return _firebase_app

        service_account_json = os.environ.get("FIREBASE_SERVICE_ACCOUNT_JSON")
        try:
            if service_account_json:
                service_account = json.loads(service_account_json)
                credential = credentials.Certificate(service_account)
            else:
                credential = credentials.ApplicationDefault()
            _firebase_app = firebase_admin.initialize_app(
                credential,
                {"projectId": project_id},
            )
        except (ValueError, GoogleAuthError) as error:
            raise FirebaseAuthUnavailable(
                "Firebase service account configuration is invalid."
            ) from error

    return _firebase_app


def verify_firebase_id_token(token: str) -> str:
    if not token:
        raise InvalidFirebaseToken("Missing Firebase ID token.")

    try:
        from firebase_admin import auth
        from firebase_admin.exceptions import FirebaseError
    except ImportError as error:
        raise FirebaseAuthUnavailable(
            "Firebase Admin SDK is not installed."
        ) from error

    app = _get_firebase_app()
    try:
        claims = auth.verify_id_token(token, app=app, check_revoked=True)
    except (auth.InvalidIdTokenError, auth.ExpiredIdTokenError) as error:
        raise InvalidFirebaseToken(
            "Firebase ID token is invalid or expired.") from error
    except FirebaseError as error:
        raise FirebaseAuthUnavailable(
            "Firebase token verification is temporarily unavailable."
        ) from error

    user_id = claims.get("uid")
    if not isinstance(user_id, str) or not user_id:
        raise InvalidFirebaseToken("Firebase ID token has no user ID.")
    return user_id
