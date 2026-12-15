"""Dependencias y caché de respuestas JSON por instancia Flask."""
from functools import wraps
from threading import Lock
from time import monotonic

from flask import current_app, g, request


def get_sheet(name):
    return current_app.extensions["get_sheet"](name)


class ResponseCache:
    def __init__(self, revision):
        self.revision = revision
        self.lock = Lock()
        self.generation = 0
        self.entries = {}

    def clear(self):
        with self.lock:
            self.entries.clear()
            self.generation += 1


def cached(ttl):
    def decorate(view):
        @wraps(view)
        def read(*args, **kwargs):
            cache = current_app.extensions["response_cache"]
            key = (cache.revision(), request.endpoint, request.query_string)
            with cache.lock:
                version = cache.generation
                entry = cache.entries.get(key)
                if entry and entry[0] > monotonic():
                    return current_app.response_class(entry[1], mimetype="application/json")

            # No bloquear otras consultas mientras responde Sheets.
            response = view(*args, **kwargs)
            if g.get("partial_read"):
                response = current_app.make_response(response)
                response.headers["X-FitQuest-Read"] = "partial"
                return response
            if isinstance(response, current_app.response_class) and response.status_code == 200:
                with cache.lock:
                    if version == cache.generation:
                        if len(cache.entries) >= 256:
                            cache.entries.pop(next(iter(cache.entries)))
                        cache.entries[key] = (monotonic() + ttl, response.get_data())
            return response
        return read
    return decorate


def unavailable():
    # Compatibilidad con vistas 1.0 que esperan una lista incluso al fallar Sheets.
    return [], 200, {"X-FitQuest-Read": "unavailable"}
