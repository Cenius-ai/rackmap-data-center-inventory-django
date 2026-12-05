"""Response hardening plus the once-per-process boot self-heal.

Rackmap ships no inline scripts, so a strict script-src 'self' policy works.
"""
from django.conf import settings

from .boot import ensure_ready_once


class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        ensure_ready_once()
        response = self.get_response(request)
        response.setdefault("X-Content-Type-Options", "nosniff")
        response.setdefault("X-Frame-Options", "DENY")
        response.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self'; "
            # Inline style attributes carry per-rack elevation tints and cable
            # swatches; scripts stay strictly same-origin.
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "connect-src 'self'; "
            "form-action 'self'; "
            "base-uri 'self'; "
            "frame-ancestors 'none'",
        )
        if not settings.DEBUG:
            response.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
        return response
