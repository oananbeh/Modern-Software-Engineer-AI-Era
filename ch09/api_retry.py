"""What a background harness does with an API error, by status and headers.

The behaviors follow the Claude API rate-limit documentation as of
November 2026: a 429 with retry-after is a rate limit; a 429 whose
error_code is enforced_spend_limit_reached has no retry-after and will not
succeed until the next month or a tier change; a 400 for a self-set spend
limit will not succeed until the limit is raised.
"""
import random


def next_step(status, headers, body, attempt, max_attempts=5):
    error = body.get("error", {})
    if status == 429 and error.get("details", {}).get("error_code") == "enforced_spend_limit_reached":
        return "STOP", "organization spend cap reached; page the owner, do not retry"
    if status == 400 and "specified" in error.get("message", "") and "usage limits" in error.get("message", ""):
        return "STOP", "self-set spend limit reached; mark run as budget-blocked"
    if attempt >= max_attempts:
        return "STOP", f"gave up after {attempt} attempts"
    if status == 429 and "retry-after" in headers:
        return "WAIT", f"{int(headers['retry-after'])} s, as the server asked"
    if status in (429, 500, 529):
        delay = min(60, 2 ** attempt) * random.Random(attempt).uniform(0.5, 1.0)
        return "WAIT", f"{delay:.1f} s, exponential backoff with jitter"
    return "STOP", f"status {status} is not retryable"


if __name__ == "__main__":
    cases = [
        (429, {"retry-after": "17"}, {"error": {"type": "rate_limit_error"}}, 1),
        (529, {}, {"error": {"type": "overloaded_error"}}, 3),
        (429, {}, {"error": {"type": "rate_limit_error",
                             "details": {"error_code": "enforced_spend_limit_reached"}}}, 1),
        (400, {}, {"error": {"type": "invalid_request_error",
                             "message": "You have reached your specified API usage limits"}}, 1),
        (429, {"retry-after": "5"}, {"error": {"type": "rate_limit_error"}}, 5),
        (400, {}, {"error": {"type": "invalid_request_error", "message": "max_tokens too large"}}, 1),
    ]
    for status, headers, body, attempt in cases:
        step, why = next_step(status, headers, body, attempt)
        print(f"{status} attempt {attempt}: {step:<5} {why}")
