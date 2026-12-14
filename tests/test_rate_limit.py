import os
import unittest
from unittest.mock import patch

from flask import Flask

from resources.rate_limit import initialize_rate_limiter


class RateLimitTests(unittest.TestCase):
    def test_limit_is_enforced_per_client_ip(self):
        app = Flask(__name__)
        with patch.dict(os.environ, {"RENDER": ""}):
            initialize_rate_limiter(app, default_limits=("1 per minute",))

        @app.get("/resource")
        def resource():
            return {"ok": True}

        client = app.test_client()
        first_ip = {"REMOTE_ADDR": "198.51.100.1"}
        other_ip = {"REMOTE_ADDR": "198.51.100.2"}

        first_response = client.get(
            "/resource",
            environ_overrides=first_ip,
        )
        self.assertEqual(first_response.status_code, 200)

        limited_response = client.get(
            "/resource",
            environ_overrides=first_ip,
        )
        self.assertEqual(limited_response.status_code, 429)
        self.assertEqual(
            limited_response.get_json()["type"],
            "RateLimitExceeded",
        )

        other_response = client.get(
            "/resource",
            environ_overrides=other_ip,
        )
        self.assertEqual(other_response.status_code, 200)

    def test_render_proxy_uses_forwarded_client_ip(self):
        app = Flask(__name__)
        with patch.dict(os.environ, {"RENDER": "true"}):
            initialize_rate_limiter(app, default_limits=("1 per minute",))

        @app.get("/resource")
        def resource():
            return {"ok": True}

        client = app.test_client()
        forwarded_ip = {"HTTP_X_FORWARDED_FOR": "198.51.100.3"}

        first_response = client.get(
            "/resource",
            environ_overrides=forwarded_ip,
        )
        self.assertEqual(first_response.status_code, 200)
        limited_response = client.get(
            "/resource",
            environ_overrides=forwarded_ip,
        )
        self.assertEqual(limited_response.status_code, 429)


if __name__ == "__main__":
    unittest.main()
