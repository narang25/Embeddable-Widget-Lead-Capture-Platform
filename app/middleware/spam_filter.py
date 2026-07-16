import time
import re


def check_honeypot(honeypot_value: str | None) -> bool:
    """
    Returns True if spam detected.
    Honeypot field should always be empty — bots fill it, humans don't see it.
    """
    if honeypot_value and honeypot_value.strip():
        return True
    return False


def check_bot_speed(page_load_ts: float | None, min_seconds: float = 2.0) -> bool:
    """
    Returns True if spam detected.
    If form was submitted less than `min_seconds` after page load, it's likely a bot.
    """
    if page_load_ts is None:
        return False  # Don't penalize if timestamp is missing

    elapsed = time.time() - page_load_ts
    if elapsed < min_seconds:
        return True
    return False


def check_suspicious_content(data: dict) -> bool:
    """
    Returns True if spam detected.
    Basic heuristic: reject submissions containing excessive URLs or known spam patterns.
    """
    text = " ".join(str(v) for v in data.values())

    # More than 3 URLs in a single submission is suspicious
    url_count = len(re.findall(r"https?://", text, re.IGNORECASE))
    if url_count > 3:
        return True

    return False


def is_spam(honeypot: str | None, page_load_ts: float | None, data: dict) -> bool:
    """
    Run all spam checks. Returns True if any check flags spam.
    """
    if check_honeypot(honeypot):
        return True
    if check_bot_speed(page_load_ts):
        return True
    if check_suspicious_content(data):
        return True
    return False
