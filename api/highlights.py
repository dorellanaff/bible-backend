import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from repository.user_highlights import (
    apply_user_highlight_changes,
    get_user_highlights,
)
from resources.firebase_auth import (
    FirebaseAuthUnavailable,
    InvalidFirebaseToken,
    verify_firebase_id_token,
)


highlights_blueprint = Blueprint("user_highlights", __name__)
HEX_COLOR_PATTERN = re.compile(r"^#[0-9a-fA-F]{6}$")
MAX_SYNC_BATCH_SIZE = 300


def _authenticated_user_id():
    authorization = request.headers.get("Authorization", "")
    scheme, separator, token = authorization.partition(" ")
    if not separator or scheme.lower() != "bearer" or not token.strip():
        return None, (jsonify({"error": "Authentication required."}), 401)

    try:
        return verify_firebase_id_token(token.strip()), None
    except InvalidFirebaseToken:
        return None, (jsonify({"error": "Invalid or expired authentication token."}), 401)
    except FirebaseAuthUnavailable:
        return None, (jsonify({"error": "Authentication service is unavailable."}), 503)


def _parse_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("updatedAt must be an ISO timestamp.")
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ValueError("updatedAt must be an ISO timestamp.") from error
    if timestamp.tzinfo is None:
        raise ValueError("updatedAt must include a timezone.")
    return timestamp.astimezone(timezone.utc)


def _highlight_id(highlight):
    version = highlight.get("version")
    book = highlight.get("book")
    chapter = highlight.get("chapter")
    verse = highlight.get("verse")
    if (
        not isinstance(version, str)
        or not version
        or not isinstance(book, str)
        or not book
        or type(chapter) is not int
        or chapter < 1
        or type(verse) is not int
        or verse < 1
    ):
        raise ValueError("Highlight reference is invalid.")
    return f"{version}-{book.lower().replace(' ', '')}-{chapter}-{verse}"


def _validate_highlight(value, updated_at):
    if not isinstance(value, dict):
        raise ValueError("highlight must be an object.")

    for field in ("book", "version", "text", "color"):
        if not isinstance(value.get(field), str) or not value[field]:
            raise ValueError(f"highlight.{field} is required.")

    if len(value["text"]) > 5000 or len(value["book"]) > 100:
        raise ValueError("Highlight field is too long.")
    if len(value["version"]) > 40 or not HEX_COLOR_PATTERN.fullmatch(value["color"]):
        raise ValueError("Highlight version or color is invalid.")
    if type(value.get("chapter")) is not int or value["chapter"] < 1:
        raise ValueError("Highlight chapter is invalid.")
    if type(value.get("verse")) is not int or value["verse"] < 1:
        raise ValueError("Highlight verse is invalid.")

    references = value.get("references", [])
    if not isinstance(references, list) or len(references) > 100:
        raise ValueError("Highlight references are invalid.")
    normalized_references = []
    for reference in references:
        if (
            not isinstance(reference, dict)
            or not isinstance(reference.get("source"), str)
            or not isinstance(reference.get("target"), str)
            or len(reference["source"]) > 120
            or len(reference["target"]) > 120
        ):
            raise ValueError("Highlight reference is invalid.")

        normalized_references.append({
            "source": reference["source"],
            "target": reference["target"],
        })

    created_at = _parse_timestamp(value.get("createdAt"))
    highlight_id = _highlight_id(value)
    return {
        "id": highlight_id,
        "book": value["book"],
        "chapter": value["chapter"],
        "verse": value["verse"],
        "text": value["text"],
        "color": value["color"],
        "version": value["version"],
        "createdAt": created_at.isoformat(),
        "updatedAt": updated_at.isoformat(),
        "references": normalized_references,
    }


def _validate_changes(body):
    if not isinstance(body, dict) or not isinstance(body.get("changes"), list):
        raise ValueError("Request body must contain a changes array.")
    if len(body["changes"]) > MAX_SYNC_BATCH_SIZE:
        raise ValueError(
            f"A sync batch cannot exceed {MAX_SYNC_BATCH_SIZE} changes.")

    changes = []
    for item in body["changes"]:
        if not isinstance(item, dict):
            raise ValueError("Each change must be an object.")
        deleted = item.get("deleted")
        if type(deleted) is not bool:
            raise ValueError("Each change must include a deleted boolean.")

        timestamp = _parse_timestamp(item.get("updatedAt"))
        highlight_id = item.get("id")
        if (
            not isinstance(highlight_id, str)
            or not highlight_id
            or len(highlight_id) > 256
            or any(character.isspace() for character in highlight_id)
        ):
            raise ValueError("Highlight ID is invalid.")

        highlight = None
        if deleted:
            if item.get("highlight") is not None:
                raise ValueError(
                    "Deleted highlights cannot include a payload.")
        else:
            highlight = _validate_highlight(item.get("highlight"), timestamp)
            if highlight_id != _highlight_id(highlight):
                raise ValueError("Highlight ID does not match its reference.")

        changes.append({
            "id": highlight_id,
            "updatedAt": timestamp,
            "deleted": deleted,
            "highlight": highlight,
        })
    return changes


@highlights_blueprint.get("/api/me/highlights")
def list_highlights():
    user_id, error_response = _authenticated_user_id()
    if error_response:
        return error_response
    return jsonify({"items": get_user_highlights(user_id)})


@highlights_blueprint.post("/api/me/highlights/sync")
def sync_highlights():
    user_id, error_response = _authenticated_user_id()
    if error_response:
        return error_response
    try:
        changes = _validate_changes(request.get_json(silent=True))
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    apply_user_highlight_changes(user_id, changes)
    return jsonify({"accepted": len(changes)})
