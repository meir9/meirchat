"""Safe, per-response diagnostics from the final outgoing provider request."""
import math


def sampling_report(payload):
    # Never include conversation text, URLs, credentials, stop strings or request headers.
    keys = ("temperature", "top_p", "top_k", "min_p", "repeat_penalty", "rep_pen",
            "repetition_penalty", "frequency_penalty", "presence_penalty", "dry_multiplier",
            "dry_allowed_length", "max_tokens", "max_length", "max_context_length")
    return {k: payload[k] for k in keys
            if type(payload.get(k)) in (int, float) and math.isfinite(payload[k])}
