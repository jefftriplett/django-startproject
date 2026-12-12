from django.conf import global_settings
from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect
from django.shortcuts import resolve_url
from django.urls import NoReverseMatch
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.csrf import csrf_failure as default_csrf_failure
from django.views.generic.base import View

from config import __version__


class VersionView(View):
    """Plain-text version at /version.txt, which the workspace's `just check-versions` reads."""

    def get(self, request):
        return HttpResponse(__version__, content_type="text/plain")


def login_paths():
    """Paths of every login form this project serves."""
    paths = {resolve_url(settings.LOGIN_URL)}
    for name in ("account_login", "admin:login"):
        try:
            paths.add(reverse(name))
        except NoReverseMatch:
            pass
    return paths


def login_redirect_url():
    """Where a signed-in user goes when there's no safe `next`.

    Django's default LOGIN_REDIRECT_URL (/accounts/profile/) doesn't exist here,
    so when it isn't set explicitly, fall back to the admin index.
    """
    if settings.LOGIN_REDIRECT_URL != global_settings.LOGIN_REDIRECT_URL:
        return resolve_url(settings.LOGIN_REDIRECT_URL)
    try:
        return reverse("admin:index")
    except NoReverseMatch:
        return "/"


def csrf_failure(request, reason=""):
    """Send an already signed-in user away from a re-submitted login form.

    1Password autofill and Enter can submit the login form twice. The first POST
    signs the user in and rotates the CSRF token, so the second carries a stale
    token and fails the CSRF check. The user is signed in, so redirect them on
    instead of showing a 403. Every other CSRF failure gets Django's default 403.
    """
    if request.method == "POST" and request.user.is_authenticated and request.path in login_paths():
        next_url = request.POST.get("next") or request.GET.get("next") or ""
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect(login_redirect_url())
    return default_csrf_failure(request, reason=reason)
