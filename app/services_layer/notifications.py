"""Outbound notification delivery.

TODO(INC-103): implement subscriber notification on severity escalation.
See the Notification Contract page in Confluence for the payload shape,
signing scheme and retry policy. Do not invent the contract.
"""

from app.models.incident import Incident
from app.models.subscriber import Subscriber


def notify_severity_raised(
    incident: Incident,
    subscribers: list[Subscriber],
    severity_from: str,
    severity_to: str,
) -> None:
    raise NotImplementedError
