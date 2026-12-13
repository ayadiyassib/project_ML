"""
Route protection middleware for ML Studio.

The workspace (ingestion, EDA, preprocessing, modelling, diagnostics, export)
is private: every request must be authenticated.  Only the public landing page,
the authentication flows, the administration site, the static assets and the
built-in documentation remain reachable by anonymous visitors.

The middleware is intentionally centralised (rather than a decorator on each
view) so a newly added view is protected by default instead of being forgotten.
"""

from __future__ import annotations

from urllib.parse import quote

from django.contrib import messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, resolve_url

# Exact paths reachable without authentication.
PUBLIC_PATHS: frozenset[str] = frozenset({"/"})

# Prefixes reachable without authentication (auth flows, admin, docs, static).
PUBLIC_PREFIXES: tuple[str, ...] = (
    "/auth/",
    "/admin/",
    "/docs/",
    "/static/",
)


def is_public_path(path: str) -> bool:
    """Return ``True`` when ``path`` may be reached anonymously."""
    return path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES)


class StudioLoginRequiredMiddleware:
    """Reject anonymous access to every private route."""

    def __init__(self, get_response) -> None:
        self.get_response = get_response

    def __call__(self, request: HttpRequest) -> HttpResponse:
        if request.user.is_authenticated or is_public_path(request.path):
            return self.get_response(request)

        login_base = resolve_url("accounts:login")
        login_url = f"{login_base}?next={quote(request.get_full_path())}"

        # HTMX fragments cannot display a full login page: ask the client to
        # perform a real navigation instead.
        if request.headers.get("HX-Request"):
            response = HttpResponse(status=401)
            response["HX-Redirect"] = login_url
            return response

        messages.warning(
            request,
            "Vous devez être connecté pour accéder à l'espace de travail ML Studio.",
        )
        return redirect(login_url)
