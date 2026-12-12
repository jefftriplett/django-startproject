import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse


@pytest.fixture
def login_url():
    return reverse("admin:login")


@pytest.fixture
def signed_in_client(db):
    user = get_user_model().objects.create_user(username="jeff", password="pw")
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    return client


def test_stale_token_redirects_to_next_from_post(signed_in_client, login_url):
    response = signed_in_client.post(login_url, {"csrfmiddlewaretoken": "stale", "next": "/version.txt"})

    assert response.status_code == 302
    assert response["Location"] == "/version.txt"


def test_stale_token_redirects_to_next_from_query_string(signed_in_client, login_url):
    response = signed_in_client.post(f"{login_url}?next=/version.txt", {"csrfmiddlewaretoken": "stale"})

    assert response.status_code == 302
    assert response["Location"] == "/version.txt"


def test_off_site_next_falls_back(signed_in_client, login_url):
    response = signed_in_client.post(login_url, {"csrfmiddlewaretoken": "stale", "next": "https://evil.example/"})

    assert response.status_code == 302
    assert response["Location"] == reverse("admin:index")


def test_no_next_falls_back(signed_in_client, login_url):
    response = signed_in_client.post(login_url, {"csrfmiddlewaretoken": "stale"})

    assert response.status_code == 302
    assert response["Location"] == reverse("admin:index")


def test_explicit_login_redirect_url_is_used(signed_in_client, login_url, settings):
    settings.LOGIN_REDIRECT_URL = "/version.txt"

    response = signed_in_client.post(login_url, {"csrfmiddlewaretoken": "stale"})

    assert response.status_code == 302
    assert response["Location"] == "/version.txt"


def test_anonymous_bad_token_gets_403(login_url):
    client = Client(enforce_csrf_checks=True)

    response = client.post(login_url, {"csrfmiddlewaretoken": "stale", "next": "/version.txt"})

    assert response.status_code == 403


def test_signed_in_bad_token_on_other_url_gets_403(signed_in_client):
    response = signed_in_client.post("/apis/version/", {"csrfmiddlewaretoken": "stale", "next": "/version.txt"})

    assert response.status_code == 403
