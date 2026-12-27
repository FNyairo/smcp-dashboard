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


def application(environ, start_response):
    return _app()(environ, start_response)
