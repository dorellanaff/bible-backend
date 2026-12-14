import os

from flask import Flask, jsonify
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix


DEFAULT_LIMITS = ("60 per minute", "1000 per day")


def handle_rate_limit(error):
    return jsonify({
        "error": "Too many requests. Please try again later.",
        "type": "RateLimitExceeded",
        "status": 429,
    }), 429


def initialize_rate_limiter(
    app: Flask,
    default_limits: tuple[str, ...] = DEFAULT_LIMITS,
) -> Limiter:
    if os.environ.get("RENDER", "").lower() == "true":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=list(default_limits),
        storage_uri="memory://",
        headers_enabled=True,
    )
    limiter.init_app(app)
    app.register_error_handler(429, handle_rate_limit)
    return limiter
