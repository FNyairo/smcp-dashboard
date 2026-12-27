"""Start file for cPanel's Setup Python App. Entry point: application

The host starts copies of this file and may split them again after loading it.
Threads and database connections do not survive that, so the app is built in each
copy, when its first request comes in.
"""

import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "webapp"), HERE]
os.environ.setdefault("SMCP_ENGINE_DIR", HERE)

_lock, _built = threading.Lock(), {}


def _app():
    pid = os.getpid()
    if pid not in _built:
        with _lock:
            if pid not in _built:
                from a2wsgi import ASGIMiddleware
                from smcp_web.main import create_app
                from smcp_web.settings import Settings
                _built.clear()
                _built[pid] = ASGIMiddleware(create_app(Settings.load()))
    return _built[pid]


def _insecure(environ):
    """Plain http, by every sign the host gives. Certificate renewal has to stay on http."""
    return (environ.get("wsgi.url_scheme") == "http" and environ.get("SERVER_PORT") == "80"
            and environ.get("HTTPS", "off").lower() in ("", "off", "0")
            and environ.get("HTTP_X_FORWARDED_PROTO", "http") == "http"
            and not environ.get("PATH_INFO", "").startswith("/.well-known/"))


def application(environ, start_response):
    if _insecure(environ):          # passwords must not travel in the open
        from smcp_web.settings import Settings
        address = Settings.load().public_url
        if address:
            if environ["REQUEST_METHOD"] in ("GET", "HEAD"):
                start_response("302 Found", [("Location", address + "/"), ("Content-Length", "0")])
                return [b""]
            start_response("403 Forbidden", [("Content-Type", "text/plain"), ("Content-Length", "9")])
            return [b"Use https"]
    return _app()(environ, start_response)
