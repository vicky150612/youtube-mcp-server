"""Issue #3: the YouTubeProvider Protocol and its implementations agree."""

import ast
import inspect
from pathlib import Path

import pytest

from youtube_mcp.providers import base
from youtube_mcp.providers.base import YouTubeProvider
from youtube_mcp.providers.cached import CachingProvider
from youtube_mcp.providers.fixture import FixtureProvider
from youtube_mcp.providers.live import LiveProvider

EXPECTED_METHODS = {
    "get_videos", "search_videos", "get_channels", "resolve_channel",
    "search_channels", "get_recent_uploads", "get_categories",
    "get_library", "account_fingerprint",
    "create_playlist", "add_playlist_item",
    "auth_status", "ensure_write_scope", "sign_out",
}

IMPLEMENTATIONS = [FixtureProvider, LiveProvider, CachingProvider]


def protocol_methods() -> dict[str, inspect.Signature]:
    return {
        name: inspect.signature(member)
        for name, member in vars(YouTubeProvider).items()
        if inspect.isfunction(member) and not name.startswith("_")
    }


def test_protocol_declares_all_plan_methods():
    assert set(protocol_methods()) == EXPECTED_METHODS


def test_protocol_methods_are_documented():
    assert YouTubeProvider.__doc__
    for name in EXPECTED_METHODS:
        assert getattr(YouTubeProvider, name).__doc__, name


def test_protocol_has_no_quota_parameters():
    for name, sig in protocol_methods().items():
        assert not any("quota" in p for p in sig.parameters), name


def test_base_module_has_no_google_imports():
    tree = ast.parse(Path(base.__file__).read_text(encoding="utf-8"))
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules.append(node.module or "")
    banned = ("google", "googleapiclient", "httpx", "youtube_mcp.providers.live")
    assert not [m for m in modules if m.startswith(banned)]


@pytest.mark.parametrize("impl", IMPLEMENTATIONS, ids=lambda c: c.__name__)
def test_implementation_matches_protocol(impl):
    for name, proto_sig in protocol_methods().items():
        method = getattr(impl, name, None)
        assert callable(method), f"{impl.__name__} is missing {name}"
        impl_params = inspect.signature(method).parameters
        for pname, proto_param in proto_sig.parameters.items():
            assert pname in impl_params, f"{impl.__name__}.{name} lacks '{pname}'"
            impl_param = impl_params[pname]
            assert impl_param.kind == proto_param.kind, f"{impl.__name__}.{name}.{pname}"
            if proto_param.default is not inspect.Parameter.empty:
                assert impl_param.default == proto_param.default, f"{impl.__name__}.{name}.{pname}"
