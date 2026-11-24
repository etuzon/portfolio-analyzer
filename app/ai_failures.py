"""Closed diagnostic vocabulary; never retain provider messages or details."""

PROVIDER_REASONS = frozenset({
    "planner_timeout", "capacity_timeout", "client_disconnected", "bridge_unreachable",
    "cli_missing", "process_stopped", "response_too_large", "invalid_protocol",
    "disabled_tool", "configuration_rejected", "invalid_decision", "invalid_response",
    "turn_failed", "turn_interrupted", "context_limit", "usage_limit", "rate_limited",
    "provider_overloaded", "model_unavailable", "provider_unauthorized", "provider_bad_request",
    "provider_internal_error", "provider_http_error", "stream_connection_failed",
    "stream_disconnected", "provider_retry_exhausted", "provider_policy_rejected",
})

TRANSIENT_PROVIDER_REASONS = frozenset({
    "process_stopped", "rate_limited", "provider_overloaded", "provider_internal_error",
    "provider_http_error", "stream_connection_failed", "stream_disconnected", "provider_retry_exhausted",
})


def safe_reason(value):
    return value if isinstance(value, str) and value in PROVIDER_REASONS else None


def safe_http_status(value):
    return value if type(value) is int and 100 <= value <= 599 else None


def recoverable_provider_failure(code, reason, http_status=None):
    if reason in {"provider_unauthorized", "turn_interrupted", "client_disconnected"}:
        return False
    if code in {"ai_provider_busy", "ai_bridge_unavailable"}:
        return True
    if code != "ai_provider_unavailable" or reason not in TRANSIENT_PROVIDER_REASONS:
        return False
    # A transport envelope can also carry a nontransient provider rejection.
    return http_status is None or http_status in {408, 425, 429} or 500 <= http_status <= 599


def native_failure(error):
    """Read only documented Codex error identifiers, never message/additionalDetails."""
    info = error.get("codexErrorInfo") if isinstance(error, dict) else None
    scalar = {
        "contextWindowExceeded": "context_limit", "sessionBudgetExceeded": "usage_limit",
        "usageLimitExceeded": "usage_limit", "rateLimitExceeded": "rate_limited",
        "flexUnavailable": "provider_overloaded", "serverOverloaded": "provider_overloaded",
        "policyCapacityUnavailable": "provider_overloaded", "modelNotFound": "model_unavailable",
        "unauthorized": "provider_unauthorized", "badRequest": "provider_bad_request",
        "internalServerError": "provider_internal_error", "cyberPolicy": "provider_policy_rejected",
        "misalignmentPolicyViolation": "provider_policy_rejected", "inferenceHookDenied": "provider_policy_rejected",
    }
    if isinstance(info, str):
        return scalar.get(info, "turn_failed"), None
    structured = {"httpConnectionFailed": "provider_http_error",
        "responseStreamConnectionFailed": "stream_connection_failed",
        "responseStreamDisconnected": "stream_disconnected",
        "responseTooManyFailedAttempts": "provider_retry_exhausted"}
    if isinstance(info, dict) and len(info) == 1:
        key = next(iter(info))
        if key in structured and isinstance(info[key], dict):
            status = safe_http_status(info[key].get("httpStatusCode"))
            reason = ("provider_unauthorized" if status in {401, 403} else
                      "rate_limited" if status == 429 else structured[key])
            return reason, status
    return "turn_failed", None
