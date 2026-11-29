"""Issue #17: desktop PKCE consent, incremental scopes, token storage and sign-out."""

import base64
import logging
import os
import threading
import urllib.error
import urllib.request
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
import pytest
from conftest import FakeClock

from youtube_mcp.auth.oauth import (
    READ_SCOPE, WRITE_SCOPE, DesktopClient, OAuthManager, desktop_consent,
)
from youtube_mcp.auth.tokens import ProtectedFileTokenStore
from youtube_mcp.errors import AuthRequiredError, ProviderError


class Store(dict):
    load = dict.get
    save = dict.__setitem__

    def delete(self, slot):
        self.pop(slot, None)


def browser(responses):
    """Fake browser: hit the loopback redirect with each (state_override, params) in turn."""
    seen = {}

    def open_browser(link):
        query = {k: v[0] for k, v in parse_qs(urlsplit(link).query).items()}
        seen.update(query)

        def hit():
            for state, params in responses:
                url = query["redirect_uri"] + "?" + urlencode(
                    {"state": state or query["state"], **params})
                try:
                    urllib.request.urlopen(url, timeout=5).read()
                except urllib.error.HTTPError:
                    pass

        threading.Thread(target=hit, daemon=True).start()
        return True

    return open_browser, seen


def test_consent_uses_pkce_s256_random_loopback_and_checks_state():
    open_browser, seen = browser([("forged-state", {"code": "evil"}), (None, {"code": "good"})])
    code, verifier, redirect = desktop_consent("client-1", READ_SCOPE,
                                               open_browser=open_browser, timeout=10)
    assert code == "good"
    assert seen["code_challenge_method"] == "S256"
    expected = base64.urlsafe_b64encode(sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    assert seen["code_challenge"] == expected
    assert len(verifier) >= 43
    url = urlsplit(redirect)
    assert (url.scheme, url.hostname, url.path) == ("http", "127.0.0.1", "/oauth2redirect")
    assert url.port and url.port != 80
    assert seen["redirect_uri"] == redirect
    assert seen["scope"] == READ_SCOPE and WRITE_SCOPE not in seen["scope"].split()
    assert seen["access_type"] == "offline"


def test_consent_declined_raises_auth_required():
    open_browser, _ = browser([(None, {"error": "access_denied"})])
    with pytest.raises(AuthRequiredError):
        desktop_consent("client-1", READ_SCOPE, open_browser=open_browser, timeout=10)


def test_consent_without_browser_raises_auth_required():
    with pytest.raises(AuthRequiredError):
        desktop_consent("client-1", READ_SCOPE, open_browser=lambda _: False, timeout=1)


def token_server(scopes, log):
    def handler(request):
        data = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        log.append((request.url.path, data))
        if request.url.path == "/revoke":
            return httpx.Response(200)
        client = data["client_id"]
        body = {"access_token": f"access-{client}-{len(log)}", "expires_in": 3600,
                "scope": scopes[client]}
        if data["grant_type"] == "authorization_code":
            body["refresh_token"] = f"refresh-{client}"
        return httpx.Response(200, json=body)
    return httpx.Client(transport=httpx.MockTransport(handler))


def manager(scopes=None, store=None, clock=None):
    log, consents = [], []
    scopes = scopes or {"read-client": READ_SCOPE, "write-client": WRITE_SCOPE}

    def consent(client_id, scope):
        consents.append((client_id, scope))
        return "code", "verifier", "http://127.0.0.1:5555/oauth2redirect"

    kwargs = {"clock": clock} if clock else {}
    oauth = OAuthManager(DesktopClient("read-client", "s"), DesktopClient("write-client", "s"),
                         store if store is not None else Store(),
                         http=token_server(scopes, log), consent=consent, **kwargs)
    return oauth, log, consents


def test_read_grant_never_requests_write_scope_until_playlist_creation():
    oauth, _, consents = manager()
    oauth.authorise()
    oauth.token()
    oauth.auth_status()
    assert consents == [("read-client", READ_SCOPE)]
    oauth.ensure_write_scope()
    assert consents[-1] == ("write-client", WRITE_SCOPE)


def test_read_slot_rejects_write_scope_escalation():
    oauth, _, _ = manager({"read-client": f"{READ_SCOPE} {WRITE_SCOPE}", "write-client": WRITE_SCOPE})
    with pytest.raises(AuthRequiredError):
        oauth.authorise()


def test_unexpected_scope_is_rejected():
    oauth, _, _ = manager({"read-client": f"{READ_SCOPE} https://mail.google.com/",
                           "write-client": WRITE_SCOPE})
    with pytest.raises(AuthRequiredError):
        oauth.authorise()


def test_only_refresh_token_is_stored_and_access_token_is_cached_in_memory():
    store = Store()
    oauth, log, _ = manager(store=store)
    access = oauth.authorise()
    assert store == {"read": "refresh-read-client"}
    assert access not in store.values()
    assert oauth.token() == access  # served from memory, no refresh call
    assert len(log) == 1


def test_expired_access_token_refreshes_from_store():
    clock = FakeClock()
    oauth, log, _ = manager(clock=clock)
    first = oauth.authorise()
    clock.advance(hours=1)
    assert oauth.token() != first
    assert log[-1][1]["grant_type"] == "refresh_token"
    assert log[-1][1]["refresh_token"] == "refresh-read-client"


def test_refresh_failure_deletes_token_with_reauth_instructions():
    store = Store(read="refresh-stale")
    transport = httpx.MockTransport(lambda _: httpx.Response(400, json={"error": "invalid_grant"}))
    oauth = OAuthManager(DesktopClient("r", "s"), DesktopClient("w", "s"), store,
                         http=httpx.Client(transport=transport))
    with pytest.raises(AuthRequiredError) as error:
        oauth.token()
    assert "read" not in store
    assert "Re-authorise" in error.value.message
    assert "--authorise" in error.value.next_action


def test_sign_out_revokes_both_grants_and_deletes_them():
    store = Store()
    oauth, log, _ = manager(store=store)
    oauth.authorise()
    oauth.ensure_write_scope()
    oauth.sign_out()
    revoked = {data["token"] for path, data in log if path == "/revoke"}
    assert revoked == {"refresh-read-client", "refresh-write-client"}
    assert store == {} and oauth.access == {}


def test_sign_out_deletes_locally_even_if_revocation_fails():
    store = Store(read="refresh-x")
    transport = httpx.MockTransport(lambda _: httpx.Response(503))
    oauth = OAuthManager(DesktopClient("r", "s"), DesktopClient("w", "s"), store,
                         http=httpx.Client(transport=transport))
    with pytest.raises(ProviderError):
        oauth.sign_out()
    assert store == {}


def test_tokens_are_never_logged(caplog):
    with caplog.at_level(logging.DEBUG):
        oauth, _, _ = manager()
        oauth.authorise()
        oauth.ensure_write_scope()
        oauth.sign_out()
    assert "refresh-" not in caplog.text and "access-" not in caplog.text


def test_gitignore_excludes_credential_files():
    gitignore = (Path(__file__).parents[2] / ".gitignore").read_text(encoding="utf-8")
    for pattern in (".env", "credentials.json", "token.json", "client_secret*.json"):
        assert pattern in gitignore.splitlines()


@pytest.mark.skipif(os.name != "posix", reason="protected-file fallback is POSIX only")
def test_protected_file_store_is_user_only(tmp_path):
    store = ProtectedFileTokenStore(tmp_path / "creds")
    store.save("read", "refresh-x")
    assert store.load("read") == "refresh-x"
    assert (tmp_path / "creds").stat().st_mode & 0o077 == 0
    store.delete("read")
    assert store.load("read") is None


@pytest.mark.skipif(os.name == "posix", reason="non-POSIX platforms must use the OS store")
def test_protected_file_store_refused_off_posix(tmp_path):
    with pytest.raises(ProviderError):
        ProtectedFileTokenStore(tmp_path / "creds")
