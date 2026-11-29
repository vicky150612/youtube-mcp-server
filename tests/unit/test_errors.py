"""Issue #4: common application errors (plan Section 5)."""

import ast
from pathlib import Path

import pytest

from youtube_mcp import errors
from youtube_mcp.errors import AppError

EXPECTED_CODES = {
    "ValidationError": "invalid_input",
    "ConstraintError": "impossible_constraints",
    "NotFoundError": "not_found",
    "UnavailableError": "unavailable",
    "InsufficientDataError": "not_enough_data",
    "AuthRequiredError": "auth_required",
    "ChannelRequiredError": "youtube_signup_required",
    "QuotaExceededError": "quota_exceeded",
    "OverBudgetError": "over_budget",
    "UnknownCostError": "unknown_cost",
    "RateLimitedError": "rate_limited",
    "ConfirmationError": "confirmation_failed",
    "ProposalStateError": "proposal_invalid",
    "ForbiddenError": "forbidden",
    "ProviderError": "provider_error",
}

SUBCLASSES = [getattr(errors, name) for name in EXPECTED_CODES]


def test_module_defines_exactly_the_planned_subclasses():
    defined = {
        name for name, obj in vars(errors).items()
        if isinstance(obj, type) and issubclass(obj, AppError) and obj is not AppError
    }
    assert defined == set(EXPECTED_CODES)
    assert set(errors.__all__) == defined | {"AppError"}


@pytest.mark.parametrize("name", EXPECTED_CODES)
def test_subclass_code(name):
    assert getattr(errors, name).code == EXPECTED_CODES[name]


def test_codes_are_unique_and_distinct_from_base():
    codes = [cls.code for cls in SUBCLASSES]
    assert len(set(codes)) == len(codes)
    assert AppError.code == "internal_error"
    assert AppError.code not in codes


@pytest.mark.parametrize("cls", [AppError, *SUBCLASSES], ids=lambda c: c.__name__)
def test_default_next_action_and_envelope(cls):
    error = cls("Something safe happened.")
    assert isinstance(error, AppError)
    assert isinstance(error, Exception)
    assert cls.__doc__
    assert error.message == "Something safe happened."
    assert str(error) == "Something safe happened."
    assert error.next_action == cls.default_action
    assert error.next_action.strip()
    assert error.as_dict() == {
        "code": cls.code,
        "message": "Something safe happened.",
        "next_action": cls.default_action,
    }


def test_explicit_next_action_overrides_default():
    error = errors.NotFoundError("Unknown video.", "Search for the video by title.")
    assert error.next_action == "Search for the video by title."
    assert error.as_dict()["next_action"] == "Search for the video by title."


def test_empty_next_action_falls_back_to_default():
    assert errors.RateLimitedError("Slow down.", "").next_action == errors.RateLimitedError.default_action


def test_specific_default_actions():
    assert "--authorise" in errors.AuthRequiredError.default_action
    assert "Pacific" in errors.QuotaExceededError.default_action


def test_envelope_has_only_safe_fields():
    try:
        raise errors.ProviderError("The YouTube API request failed.") from RuntimeError("secret detail")
    except AppError as error:
        envelope = error.as_dict()
    assert set(envelope) == {"code", "message", "next_action"}
    assert "secret detail" not in str(envelope)
    assert "Traceback" not in str(envelope)


def test_module_has_no_google_or_http_imports():
    tree = ast.parse(Path(errors.__file__).read_text(encoding="utf-8"))
    imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert imports == []
