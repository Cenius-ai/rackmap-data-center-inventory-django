"""Sign-up, login and logout.

The login form accepts either the username or the email address, so the demo
hint can print the standard email while the account itself is keyed on
`cenius` — both spellings work.
"""
from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.core.cache import cache
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST

from ..forms import SignupForm

WRONG_CREDENTIALS = "That username and password did not match an account."


def _client_key(request) -> str:
    ip = request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
    ip = ip or request.META.get("REMOTE_ADDR", "unknown")
    identifier = (request.POST.get("username") or "").strip().lower()
    return f"login:{ip}:{identifier}"


def _throttled(request) -> bool:
    return cache.get(_client_key(request), 0) >= settings.LOGIN_MAX_ATTEMPTS


def _register_failure(request) -> None:
    key = _client_key(request)
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, settings.LOGIN_ATTEMPT_WINDOW)


def _safe_next(request, fallback: str) -> str:
    candidate = request.POST.get("next") or request.GET.get("next") or ""
    if candidate and url_has_allowed_host_and_scheme(
        candidate, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return candidate
    return fallback


@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)

    next_url = request.POST.get("next") or request.GET.get("next") or ""
    context = {"next": next_url, "nav": "login"}

    if request.method == "POST":
        identifier = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""

        if _throttled(request):
            context["error"] = "Too many sign-in attempts. Wait a few minutes and try again."
            return render(request, "auth/login.html", context, status=429)

        if not identifier or not password:
            context["error"] = WRONG_CREDENTIALS
            return render(request, "auth/login.html", context, status=200)

        username = identifier
        if "@" in identifier:
            match = User.objects.filter(email__iexact=identifier).only("username").first()
            if match is not None:
                username = match.username

        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            _register_failure(request)
            context["error"] = WRONG_CREDENTIALS
            context["entered_username"] = identifier
            return render(request, "auth/login.html", context, status=200)

        cache.delete(_client_key(request))
        login(request, user)
        messages.success(request, f"Signed in as {user.username}.")
        return redirect(_safe_next(request, settings.LOGIN_REDIRECT_URL))

    return render(request, "auth/login.html", context)


@require_http_methods(["GET", "POST"])
def signup_view(request):
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)

    form = SignupForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, f"Account created — welcome, {user.username}.")
        return redirect(settings.LOGIN_REDIRECT_URL)

    return render(request, "auth/signup.html", {"form": form, "nav": "signup"}, status=200 if request.method == "GET" else 200)


@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, "Signed out.")
    return redirect(reverse("login"))
