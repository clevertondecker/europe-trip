"""Shared evidence URL and ISO date validation (no network access)."""
from urllib.parse import urlparse
from datetime import date

def is_https_url(value) -> bool:
    if not isinstance(value, str) or value != value.strip():
        return False
    try:
        parsed = urlparse(value)
        return parsed.scheme == "https" and bool(parsed.hostname)
    except ValueError:
        return False


def parse_iso_date(value) -> date:
    """Require a real calendar date in canonical YYYY-MM-DD form."""
    if not isinstance(value, str):
        raise ValueError("Data de evidência inválida")
    parsed = date.fromisoformat(value)
    if parsed.isoformat() != value:
        raise ValueError("Data deve usar AAAA-MM-DD")
    return parsed
