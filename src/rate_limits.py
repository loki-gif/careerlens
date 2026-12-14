"""Groq request headers describe RPD and token headers describe TPM."""
from dataclasses import dataclass
import math
import random
import re

PART = re.compile(r"(\d+(?:\.\d+)?)(ms|s|m|h|d)")
UNITS = {"ms": .001, "s": 1, "m": 60, "h": 3600, "d": 86400}


def seconds(value):
    if not isinstance(value, str) or len(value) > 80:
        return None
    value = value.strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", value):
        return float(value)
    parts = PART.findall(value)
    if parts and "".join(n + unit for n, unit in parts) == value:
        return sum(float(n) * UNITS[unit] for n, unit in parts)
    return None


def limits(response):
    """Retain only numeric provider metadata. Never store raw headers."""
    result = {}
    for resource in ("requests", "tokens"):
        for field in ("limit", "remaining", "reset"):
            name = f"{field}_{resource}"
            raw = response.getheader("x-ratelimit-" + name.replace("_", "-"))
            if field == "reset":
                value = seconds(raw)
            else:
                value = int(raw) if isinstance(raw, str) and re.fullmatch(r"[0-9]{1,18}", raw) else None
            if value is not None:
                result[name] = value
    raw = response.getheader("Retry-After")
    if isinstance(raw, str) and re.fullmatch(r"\d+(?:\.\d+)?", raw.strip()):
        result["retry_after"] = seconds(raw)
    return result


def recovery(headers):
    hints = [headers.get("retry_after") or 0]
    for resource in ("requests", "tokens"):
        if headers.get("remaining_" + resource) == 0:
            hints.append(headers.get("reset_" + resource, 0))
    return max(hints)


@dataclass(frozen=True)
class RetryPolicy:
    max_retries: int = 2
    max_delay: float = 60
    budget: float = 90

    def __post_init__(self):
        if type(self.max_retries) is not int or not 0 <= self.max_retries <= 10:
            raise ValueError("Use 0 to 10 retries")
        for value in (self.max_delay, self.budget):
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError("Retry times must be finite and nonnegative")

    def delay(self, attempt, headers):
        return recovery(headers) or (2 ** attempt * random.uniform(1, 1.5))
