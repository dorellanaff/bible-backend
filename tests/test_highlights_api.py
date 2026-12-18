import unittest
from unittest.mock import patch

from flask import Flask

from api.highlights import _validate_changes, highlights_blueprint
from resources.firebase_auth import InvalidFirebaseToken


class HighlightValidationTests(unittest.TestCase):
    def setUp(self):
        self.valid_change = {
            "id": "RVR1960-juan-3-16",
            "updatedAt": "2026-12-17T17:00:00Z",
            "deleted": False,
            "highlight": {
                "id": "RVR1960-juan-3-16",
                "book": "Juan",
                "chapter": 3,
                "verse": 16,
                "text": "Porque de tal manera amó Dios al mundo.",
                "color": "#fef08a",
                "version": "RVR1960",
                "createdAt": "2026-12-17T16:00:00Z",
            },
        }

    def test_valid_highlight_change_is_normalized_to_utc(self):
        changes = _validate_changes({"changes": [self.valid_change]})

        self.assertEqual(changes[0]["id"], "RVR1960-juan-3-16")
        self.assertEqual(
            changes[0]["updatedAt"].isoformat(), "2026-12-17T17:00:00+00:00")
        self.assertFalse(changes[0]["deleted"])

    def test_rejects_highlight_id_that_does_not_match_reference(self):
        change = {
            **self.valid_change,
            "id": "RVR1960-juan-3-17",
        }

        with self.assertRaisesRegex(ValueError, "does not match"):
            _validate_changes({"changes": [change]})

    def test_rejects_timestamp_without_timezone(self):
        change = {
            **self.valid_change,
            "updatedAt": "2026-12-17T17:00:00",
        }

        with self.assertRaisesRegex(ValueError, "timezone"):
            _validate_changes({"changes": [change]})


class HighlightRouteTests(unittest.TestCase):
    def setUp(self):
        app = Flask(__name__)
        app.register_blueprint(highlights_blueprint)
        self.client = app.test_client()

    def test_highlights_require_a_bearer_token(self):
        response = self.client.get("/api/me/highlights")

        self.assertEqual(response.status_code, 401)

    def test_invalid_firebase_token_is_rejected(self):
        with patch(
            "api.highlights.verify_firebase_id_token",
            side_effect=InvalidFirebaseToken(),
        ):
            response = self.client.get(
                "/api/me/highlights",
                headers={"Authorization": "Bearer invalid-token"},
            )

        self.assertEqual(response.status_code, 401)

    def test_authenticated_user_only_reads_their_highlights(self):
        with (
            patch("api.highlights.verify_firebase_id_token",
                  return_value="firebase-user"),
            patch("api.highlights.get_user_highlights", return_value=[]) as get_highlights,
        ):
            response = self.client.get(
                "/api/me/highlights",
                headers={"Authorization": "Bearer valid-token"},
            )

        self.assertEqual(response.status_code, 200)
        get_highlights.assert_called_once_with("firebase-user")

    def test_sync_validates_the_entire_batch_before_writing(self):
        with (
            patch("api.highlights.verify_firebase_id_token",
                  return_value="firebase-user"),
            patch("api.highlights.apply_user_highlight_changes") as apply_changes,
        ):
            response = self.client.post(
                "/api/me/highlights/sync",
                headers={"Authorization": "Bearer valid-token"},
                json={"changes": [{"id": "invalid"}]},
            )

        self.assertEqual(response.status_code, 400)
        apply_changes.assert_not_called()

    def test_authenticated_user_can_sync_highlights(self):
        change = {
            "id": "RVR1960-juan-3-16",
            "updatedAt": "2026-12-17T17:00:00Z",
            "deleted": False,
            "highlight": {
                "book": "Juan",
                "chapter": 3,
                "verse": 16,
                "text": "Porque de tal manera amó Dios al mundo.",
                "color": "#fef08a",
                "version": "RVR1960",
                "createdAt": "2026-12-17T16:00:00Z",
            },
        }
        with (
            patch("api.highlights.verify_firebase_id_token",
                  return_value="firebase-user"),
            patch("api.highlights.apply_user_highlight_changes") as apply_changes,
        ):
            response = self.client.post(
                "/api/me/highlights/sync",
                headers={"Authorization": "Bearer valid-token"},
                json={"changes": [change]},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"accepted": 1})
        apply_changes.assert_called_once()
        self.assertEqual(apply_changes.call_args.args[0], "firebase-user")


if __name__ == "__main__":
    unittest.main()
