import os
import unittest
from unittest.mock import patch

from resources.firebase_auth import (
    FirebaseAuthUnavailable,
    InvalidFirebaseToken,
    verify_firebase_id_token,
)


class FirebaseAuthTests(unittest.TestCase):
    def test_missing_token_is_rejected(self):
        with self.assertRaises(InvalidFirebaseToken):
            verify_firebase_id_token("")

    def test_missing_project_configuration_is_unavailable(self):
        with (
            patch.dict(os.environ, {"FIREBASE_PROJECT_ID": ""}),
            patch("resources.firebase_auth._firebase_app", None),
        ):
            with self.assertRaises(FirebaseAuthUnavailable):
                verify_firebase_id_token("token")


if __name__ == "__main__":
    unittest.main()
