"""Safe, structured application errors.

Every expected failure is raised as an ``AppError`` subclass with a stable
``code``, a user-readable ``message`` and a ``next_action``. The MCP layer
serialises them with ``as_dict()``; unexpected exceptions become
``internal_error``. Messages never contain stack traces, tokens or secrets.

See ``docs/architecture/Architecture_and_Interface_Plan.md`` Section 5. This
module has no Google or HTTP specifics: mapping API reasons and status codes
to these classes happens only in ``providers/live.py``.
"""

__all__ = [
    "AppError",
    "AuthRequiredError",
    "ChannelRequiredError",
    "ConfirmationError",
    "ConstraintError",
    "ForbiddenError",
    "InsufficientDataError",
    "NotFoundError",
    "OverBudgetError",
    "ProposalStateError",
    "ProviderError",
    "QuotaExceededError",
    "RateLimitedError",
    "UnavailableError",
    "UnknownCostError",
    "ValidationError",
]


class AppError(Exception):
    """Base class for all application errors returned to MCP clients."""

    code: str = "internal_error"
    default_action: str = "Try again or contact the maintainer."

    message: str
    next_action: str

    def __init__(self, message: str, next_action: str | None = None):
        super().__init__(message)
        self.message = message
        self.next_action = next_action or self.default_action

    def as_dict(self) -> dict[str, str]:
        """Return the client-safe error envelope: code, message, next_action."""
        return {"code": self.code, "message": self.message, "next_action": self.next_action}


class ValidationError(AppError):
    """Invalid ID, URL, date or constraint, detected before any API call."""

    code = "invalid_input"
    default_action = "Check the input."


class ConstraintError(AppError):
    """Contradictory or unsatisfiable playlist constraints."""

    code = "impossible_constraints"
    default_action = "Adjust the constraints."


class NotFoundError(AppError):
    """Unknown video, channel or proposal."""

    code = "not_found"
    default_action = "Check the identifier."


class UnavailableError(AppError):
    """Private, deleted or otherwise unavailable video."""

    code = "unavailable"
    default_action = "Choose an available item."


class InsufficientDataError(AppError):
    """Empty library or not enough metadata to produce a result."""

    code = "not_enough_data"
    default_action = "Provide more source data."


class AuthRequiredError(AppError):
    """Missing, expired or revoked grant. Retry only after re-authorising."""

    code = "auth_required"
    default_action = (
        "Re-authorise YouTube access with `python -m youtube_mcp.server --authorise`, then retry."
    )


class ChannelRequiredError(AppError):
    """The authorised account has no usable YouTube channel."""

    code = "youtube_signup_required"
    default_action = "Create a YouTube channel before continuing."


class QuotaExceededError(AppError):
    """Google reports the daily quota is exhausted."""

    code = "quota_exceeded"
    default_action = "Wait until the daily quota resets at midnight Pacific Time."


class OverBudgetError(AppError):
    """The local quota pre-check failed; no provider call was made."""

    code = "over_budget"
    default_action = "Reduce the scope or wait for the reset."


class UnknownCostError(AppError):
    """The operation is missing from the cost table, so the request fails closed."""

    code = "unknown_cost"
    default_action = "Ask the maintainer to register the operation cost."


class RateLimitedError(AppError):
    """Google kept rate limiting requests after limited retries."""

    code = "rate_limited"
    default_action = "Wait before retrying."


class ConfirmationError(AppError):
    """Playlist confirmation was declined, cancelled or unsupported; nothing was written."""

    code = "confirmation_failed"
    default_action = "Export the proposal manually if needed."


class ProposalStateError(AppError):
    """Proposal is expired, modified, foreign, already used or cancelled."""

    code = "proposal_invalid"
    default_action = "Generate a fresh proposal."


class ForbiddenError(AppError):
    """Google refused the operation, or a read-only provider was asked to write."""

    code = "forbidden"
    default_action = "Check the account and permissions."


class ProviderError(AppError):
    """Any other provider or API failure. Never retried without bound."""

    code = "provider_error"
    default_action = "Check configuration and connectivity."
