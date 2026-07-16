"""Enumerations shared by the models, schemas and service layer."""

from enum import Enum


class Severity(str, Enum):
    SEV1 = "SEV1"  # total outage, customer-facing
    SEV2 = "SEV2"  # major degradation
    SEV3 = "SEV3"  # minor degradation
    SEV4 = "SEV4"  # cosmetic or internal only


class Status(str, Enum):
    OPEN = "open"
    MITIGATED = "mitigated"
    RESOLVED = "resolved"


class EntryKind(str, Enum):
    NOTE = "note"
    STATUS_CHANGE = "status_change"
    SEVERITY_CHANGE = "severity_change"
    NOTIFICATION = "notification"


class Channel(str, Enum):
    EMAIL = "email"
    WEBHOOK = "webhook"


# Severity ordering is explicit on purpose. Sorting the member names puts SEV1
# first by accident of the alphabet, not by design, and the moment somebody
# renames a level that accident stops holding.
SEVERITY_RANK: dict[str, int] = {
    Severity.SEV1.value: 1,
    Severity.SEV2.value: 2,
    Severity.SEV3.value: 3,
    Severity.SEV4.value: 4,
}


def severity_rank(value: "Severity | str") -> int:
    """Return the numeric rank of a severity; lower means more severe."""
    key = value.value if isinstance(value, Severity) else str(value)
    try:
        return SEVERITY_RANK[key]
    except KeyError as exc:  # pragma: no cover - guarded by the enum at the boundary
        raise ValueError(f"unknown severity: {value!r}") from exc


def is_at_least(a: "Severity | str", b: "Severity | str") -> bool:
    """True when severity ``a`` is at least as severe as ``b``."""
    return severity_rank(a) <= severity_rank(b)
