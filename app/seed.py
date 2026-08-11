"""Idempotent development data loader.

Run with ``make seed`` or ``python -m app.seed``. Re-running is safe: services,
incidents and subscribers are matched on their natural keys and existing rows
are left exactly as they are.
"""

import os
from datetime import datetime, timedelta

from sqlmodel import Session, select

from app.db import create_db_and_tables, engine, utcnow
from app.enums import Channel, EntryKind, Severity, Status
from app.models.incident import Incident
from app.models.service import Service
from app.models.subscriber import Subscriber
from app.models.timeline import TimelineEntry

WEBHOOK_TARGET = os.environ.get(
    "SEED_WEBHOOK_URL", "https://webhook.site/00000000-0000-0000-0000-000000000000"
)

SERVICES: list[dict] = [
    {
        "key": "checkout-api",
        "name": "Checkout API",
        "owner_team": "Payments",
        "tier": 1,
        "repo_url": "https://github.com/example/checkout-api",
    },
    {
        "key": "search-indexer",
        "name": "Search Indexer",
        "owner_team": "Discovery",
        "tier": 2,
        "repo_url": "https://github.com/example/search-indexer",
    },
    {
        "key": "notify-gateway",
        "name": "Notification Gateway",
        "owner_team": "Platform",
        "tier": 2,
        "repo_url": "https://github.com/example/notify-gateway",
    },
    {
        "key": "billing-worker",
        "name": "Billing Worker",
        "owner_team": "Payments",
        "tier": 3,
        "repo_url": "https://github.com/example/billing-worker",
    },
]

# (kind, author, body, minutes after the incident was created)
Entry = tuple[EntryKind, str, str, int]

INCIDENTS: list[dict] = [
    {
        "reference": "IR-2026-0001",
        "service": "checkout-api",
        "title": "Payment authorisation failures during card vault rotation",
        "description": (
            "Authorisation calls returned 502 for roughly nine minutes while the card "
            "vault credentials were rotated. Rotation ran before the new key had "
            "propagated to every pod."
        ),
        "severity": Severity.SEV1,
        "status": Status.RESOLVED,
        "assignee": "marta.lindqvist",
        "days_ago": 41,
        "mitigated_after": 14,
        "resolved_after": 190,
        "entries": [
            (EntryKind.NOTE, "pagerduty", "Paged on checkout_authorisation_error_ratio > 0.4.", 0),
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "Rotation job at 09:02 lines up exactly. Rolling back the key.",
                6,
            ),
            (
                EntryKind.STATUS_CHANGE,
                "marta.lindqvist",
                "Status changed from open to mitigated",
                14,
            ),
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Auth ratio back to baseline. Watching for the next 30 minutes.",
                25,
            ),
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "Rotation now waits for propagation before cutting over.",
                180,
            ),
            (
                EntryKind.STATUS_CHANGE,
                "marta.lindqvist",
                "Status changed from mitigated to resolved",
                190,
            ),
        ],
    },
    {
        "reference": "IR-2026-0002",
        "service": "search-indexer",
        "title": "Indexer lag after bulk catalogue import",
        "description": "A 1.2M row supplier import pushed indexer lag to forty minutes.",
        "severity": Severity.SEV3,
        "status": Status.RESOLVED,
        "assignee": "priya.raghavan",
        "days_ago": 37,
        "mitigated_after": 95,
        "resolved_after": 420,
        "entries": [
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Lag alert fired. Import queue is the obvious suspect.",
                0,
            ),
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Throttled the import to 200 rows/s, lag is draining.",
                40,
            ),
            (
                EntryKind.STATUS_CHANGE,
                "priya.raghavan",
                "Status changed from open to mitigated",
                95,
            ),
            (
                EntryKind.STATUS_CHANGE,
                "priya.raghavan",
                "Status changed from mitigated to resolved",
                420,
            ),
        ],
    },
    {
        "reference": "IR-2026-0003",
        "service": "billing-worker",
        "title": "Invoice PDF footer shows stale company address",
        "description": "Invoices generated after the office move carried the old address.",
        "severity": Severity.SEV4,
        "status": Status.RESOLVED,
        "assignee": "tomas.novak",
        "days_ago": 33,
        "mitigated_after": 240,
        "resolved_after": 1500,
        "entries": [
            (EntryKind.NOTE, "finance-ops", "Reported by finance. Cosmetic, no reissue needed.", 0),
            (EntryKind.STATUS_CHANGE, "tomas.novak", "Status changed from open to mitigated", 240),
            (
                EntryKind.STATUS_CHANGE,
                "tomas.novak",
                "Status changed from mitigated to resolved",
                1500,
            ),
        ],
    },
    {
        "reference": "IR-2026-0004",
        "service": "notify-gateway",
        "title": "Outbound webhook queue backed up behind slow consumer",
        "description": (
            "One subscriber endpoint took 30s to respond and the shared worker pool "
            "drained. Deliveries to every other subscriber were delayed."
        ),
        "severity": Severity.SEV2,
        "status": Status.RESOLVED,
        "assignee": "tomas.novak",
        "days_ago": 28,
        "mitigated_after": 33,
        "resolved_after": 610,
        "entries": [
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Queue depth 40k and climbing. One target is eating the pool.",
                0,
            ),
            (EntryKind.SEVERITY_CHANGE, "tomas.novak", "Severity changed from SEV3 to SEV2", 11),
            (EntryKind.NOTE, "tomas.novak", "Suspended the slow target. Depth falling.", 25),
            (EntryKind.STATUS_CHANGE, "tomas.novak", "Status changed from open to mitigated", 33),
            (
                EntryKind.STATUS_CHANGE,
                "marta.lindqvist",
                "Status changed from mitigated to resolved",
                610,
            ),
        ],
    },
    {
        "reference": "IR-2026-0005",
        "service": "checkout-api",
        "title": "Elevated 5xx from checkout-api after deploy 2026.31.2",
        "description": "Roughly 2% of checkout requests returned 500 after the release.",
        "severity": Severity.SEV2,
        "status": Status.MITIGATED,
        "assignee": "marta.lindqvist",
        "days_ago": 19,
        "mitigated_after": 22,
        "entries": [
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "Error rate stepped up at the deploy boundary. Rolling back.",
                0,
            ),
            (EntryKind.NOTE, "priya.raghavan", "Rollback complete, errors back to baseline.", 18),
            (
                EntryKind.STATUS_CHANGE,
                "marta.lindqvist",
                "Status changed from open to mitigated",
                22,
            ),
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "Root cause still open: null currency on guest carts.",
                60,
            ),
        ],
    },
    {
        "reference": "IR-2026-0006",
        "service": "search-indexer",
        "title": "Autocomplete returns stale results for new SKUs",
        "description": "New SKUs took up to six hours to appear in autocomplete.",
        "severity": Severity.SEV3,
        "status": Status.MITIGATED,
        "assignee": "priya.raghavan",
        "days_ago": 15,
        "mitigated_after": 150,
        "entries": [
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Suggest index refresh is on a 6h cron, not the event stream.",
                0,
            ),
            (EntryKind.NOTE, "priya.raghavan", "Dropped the cron to 15 minutes as a stopgap.", 140),
            (
                EntryKind.STATUS_CHANGE,
                "priya.raghavan",
                "Status changed from open to mitigated",
                150,
            ),
        ],
    },
    {
        "reference": "IR-2026-0007",
        "service": "checkout-api",
        "title": "Checkout latency above SLO for EU traffic",
        "description": (
            "p95 checkout latency in eu-west-1 has been above the 800ms SLO since the "
            "morning peak. Cart and payment calls both contribute; the shared session "
            "store is the leading suspect."
        ),
        "severity": Severity.SEV2,
        "status": Status.OPEN,
        "assignee": "marta.lindqvist",
        "days_ago": 0,
        "hours_ago": 3,
        "entries": [
            (EntryKind.NOTE, "grafana", "SLO burn rate alert: checkout p95 eu-west-1 at 1.4s.", 0),
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "Confirmed on the EU dashboard. US and APAC are clean.",
                8,
            ),
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Session store p99 is 300ms, was 40ms yesterday. Digging.",
                35,
            ),
        ],
    },
    {
        "reference": "IR-2026-0008",
        "service": "billing-worker",
        "title": "Retry storm against the tax service",
        "description": "A malformed VAT code caused unbounded retries against the tax provider.",
        "severity": Severity.SEV3,
        "status": Status.MITIGATED,
        "assignee": "tomas.novak",
        "days_ago": 11,
        "mitigated_after": 70,
        "entries": [
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Tax provider rate-limited us. Retries have no ceiling.",
                0,
            ),
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Capped retries at 5 and quarantined the bad invoice.",
                62,
            ),
            (EntryKind.STATUS_CHANGE, "tomas.novak", "Status changed from open to mitigated", 70),
        ],
    },
    {
        "reference": "IR-2026-0009",
        "service": "notify-gateway",
        "title": "Notification gateway dropped messages during broker failover",
        "description": (
            "An unplanned broker failover lost in-flight messages that had been "
            "acknowledged but not yet persisted. 214 notifications were never delivered."
        ),
        "severity": Severity.SEV1,
        "status": Status.RESOLVED,
        "assignee": "tomas.novak",
        "days_ago": 8,
        "mitigated_after": 46,
        "resolved_after": 900,
        "entries": [
            (EntryKind.NOTE, "pagerduty", "Paged on delivery_success_ratio < 0.9.", 0),
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Broker failed over at 14:07. Acks were not durable.",
                12,
            ),
            (EntryKind.STATUS_CHANGE, "tomas.novak", "Status changed from open to mitigated", 46),
            (EntryKind.NOTE, "marta.lindqvist", "Replayed 214 messages from the audit log.", 300),
            (
                EntryKind.STATUS_CHANGE,
                "tomas.novak",
                "Status changed from mitigated to resolved",
                900,
            ),
        ],
    },
    {
        "reference": "IR-2026-0010",
        "service": "search-indexer",
        "title": "Indexer metrics dashboard missing p99 panel",
        "description": "The p99 panel was dropped in a dashboard refactor and never restored.",
        "severity": Severity.SEV4,
        "status": Status.OPEN,
        "assignee": None,
        "days_ago": 6,
        "entries": [
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Noticed while triaging IR-2026-0006. Internal only.",
                0,
            ),
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Panel JSON is in the dashboards repo history, easy restore.",
                90,
            ),
        ],
    },
    {
        "reference": "IR-2026-0011",
        "service": "notify-gateway",
        "title": "Template rendering errors on multi-locale payloads",
        "description": "Payloads carrying more than one locale failed template rendering.",
        "severity": Severity.SEV2,
        "status": Status.MITIGATED,
        "assignee": "priya.raghavan",
        "days_ago": 4,
        "mitigated_after": 55,
        "entries": [
            (
                EntryKind.NOTE,
                "priya.raghavan",
                "Renderer throws on a list where it expects a string.",
                0,
            ),
            (EntryKind.SEVERITY_CHANGE, "priya.raghavan", "Severity changed from SEV3 to SEV2", 20),
            (EntryKind.NOTE, "priya.raghavan", "Falling back to the default locale for now.", 50),
            (
                EntryKind.STATUS_CHANGE,
                "priya.raghavan",
                "Status changed from open to mitigated",
                55,
            ),
        ],
    },
    {
        "reference": "IR-2026-0012",
        "service": "billing-worker",
        "title": "Nightly reconciliation job overruns its window",
        "description": (
            "The reconciliation job now finishes at 07:40, past the 06:00 window, and "
            "overlaps the morning invoice run."
        ),
        "severity": Severity.SEV3,
        "status": Status.OPEN,
        "assignee": "tomas.novak",
        "days_ago": 2,
        "entries": [
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Runtime has grown 20 minutes a week since the ledger migration.",
                0,
            ),
            (
                EntryKind.NOTE,
                "marta.lindqvist",
                "No customer impact yet, but the overlap is a hazard.",
                45,
            ),
            (
                EntryKind.NOTE,
                "tomas.novak",
                "Profiling points at the unindexed settlement_date scan.",
                300,
            ),
        ],
    },
]

SUBSCRIBERS: list[dict] = [
    {
        "service": "checkout-api",
        "channel": Channel.WEBHOOK,
        "target": WEBHOOK_TARGET,
        "min_severity": Severity.SEV2,
        "secret": "checkout-webhook-secret",
    },
    {
        "service": "checkout-api",
        "channel": Channel.EMAIL,
        "target": "payments-oncall@example.com",
        "min_severity": Severity.SEV1,
        "secret": None,
    },
    {
        "service": "search-indexer",
        "channel": Channel.EMAIL,
        "target": "discovery@example.com",
        "min_severity": Severity.SEV2,
        "secret": None,
    },
    {
        "service": "notify-gateway",
        "channel": Channel.WEBHOOK,
        "target": WEBHOOK_TARGET,
        "min_severity": Severity.SEV3,
        "secret": "notify-webhook-secret",
    },
]


def _created_at(spec: dict, now: datetime) -> datetime:
    return now - timedelta(days=spec.get("days_ago", 0), hours=spec.get("hours_ago", 2))


def seed_services(session: Session) -> dict[str, Service]:
    by_key: dict[str, Service] = {}
    for spec in SERVICES:
        service = session.exec(select(Service).where(Service.key == spec["key"])).first()
        if service is None:
            service = Service(**spec)
            session.add(service)
            session.commit()
            session.refresh(service)
        by_key[service.key] = service
    return by_key


def seed_incidents(session: Session, services: dict[str, Service], now: datetime) -> int:
    created = 0
    for spec in INCIDENTS:
        existing = session.exec(
            select(Incident).where(Incident.reference == spec["reference"])
        ).first()
        if existing is not None:
            continue
        created_at = _created_at(spec, now)
        incident = Incident(
            reference=spec["reference"],
            title=spec["title"],
            description=spec["description"],
            service_id=services[spec["service"]].id,
            severity=spec["severity"],
            status=spec["status"],
            assignee=spec["assignee"],
            created_at=created_at,
            mitigated_at=(
                created_at + timedelta(minutes=spec["mitigated_after"])
                if "mitigated_after" in spec
                else None
            ),
            resolved_at=(
                created_at + timedelta(minutes=spec["resolved_after"])
                if "resolved_after" in spec
                else None
            ),
        )
        session.add(incident)
        session.commit()
        session.refresh(incident)
        for kind, author, body, offset in spec["entries"]:
            session.add(
                TimelineEntry(
                    incident_id=incident.id,
                    kind=kind,
                    author=author,
                    body=body,
                    created_at=created_at + timedelta(minutes=offset),
                )
            )
        session.commit()
        created += 1
    return created


def seed_subscribers(session: Session, services: dict[str, Service]) -> int:
    created = 0
    for spec in SUBSCRIBERS:
        service = services[spec["service"]]
        existing = session.exec(
            select(Subscriber).where(
                Subscriber.service_id == service.id,
                Subscriber.channel == spec["channel"],
                Subscriber.target == spec["target"],
            )
        ).first()
        if existing is not None:
            continue
        session.add(
            Subscriber(
                service_id=service.id,
                channel=spec["channel"],
                target=spec["target"],
                min_severity=spec["min_severity"],
                secret=spec["secret"],
                active=True,
            )
        )
        session.commit()
        created += 1
    return created


def seed(session: Session, now: datetime | None = None) -> dict[str, int]:
    now = now or utcnow()
    services = seed_services(session)
    return {
        "services": len(services),
        "incidents": seed_incidents(session, services, now),
        "subscribers": seed_subscribers(session, services),
    }


def main() -> None:
    create_db_and_tables()
    with Session(engine) as session:
        result = seed(session)
    print(
        "seeded: {services} services, {incidents} new incidents, "
        "{subscribers} new subscribers".format(**result)
    )


if __name__ == "__main__":
    main()
