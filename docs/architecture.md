# Architecture

## Layers

Incident Radar is three layers and one shared enum module.

    app/api/              FastAPI routers
    app/schemas/          Pydantic v2 boundary types
    app/services_layer/   business rules
    app/models/           SQLModel tables
    app/enums.py          Severity, Status, EntryKind, Channel

The rule is one-directional: routers call the service layer, the service layer
calls the models. Nothing below the service layer knows that HTTP exists, and
nothing in `app/api/` contains a business rule.

A router is allowed to do three things: bind path, query and body parameters;
call one service-layer function; and return the result. Where it looks like
more than that — `POST /services`, which checks for a duplicate key — it is
because the operation is CRUD with a single guard and a whole module for it
would be ceremony.

## Request flow

    HTTP request
      → router (app/api/…)            binds and validates the request
      → service layer                 applies the rules, writes the timeline
      → SQLModel session              commits
      → schema                        serialises the response

The session comes from a FastAPI dependency (`app/api/deps.py`) so that tests
can swap in an in-memory database without touching the application.

Rule violations are raised as `DomainError` subclasses — `NotFound` (404) and
`Conflict` (409) — from `app/services_layer/__init__.py`. A single exception
handler registered in `app/main.py` turns them into `{"detail": "…"}`
responses. Raising `HTTPException` from the service layer would have worked
too, and would have coupled the rules to the transport for no gain.

## The incident state machine

    open ──▶ mitigated ──▶ resolved

`STATUS_FLOW` in `app/services_layer/incident_service.py` is the whole
definition. It is a dictionary of allowed successors, so an unlisted move is
rejected by construction rather than by a chain of conditionals.

- A new incident is `open`, with `mitigated_at` and `resolved_at` unset.
- `open → mitigated` stamps `mitigated_at`; `mitigated → resolved` stamps
  `resolved_at`.
- `open → resolved` is not permitted. Something stopped the customer impact,
  and the timeline should say when.
- `resolved` is terminal. Re-opening returns `409`, as does changing the
  severity of a resolved incident.
- Setting the status to the value it already has is a no-op and writes nothing.

Severity moves freely in either direction while the incident is not resolved.
Raising severity is an escalation; lowering it is a reassessment.

## Why the timeline is append-only

Every status change and every severity change appends a `TimelineEntry` whose
body carries the previous and the new value, together with the actor that made
the change. Nothing updates or deletes an entry. The timeline is the audit
trail for an incident, and an audit trail that can be edited is not one.

The practical consequence is that `update_incident` is the only supported way
to change an incident's status or severity. A direct database write produces a
row that is correct and a history that is wrong.

## Why SQLModel

The alternative was SQLAlchemy plus a separate set of Pydantic models, which
means writing each field twice and keeping the two in step by hand. SQLModel
collapses the table definition and the validation layer into one declaration
while remaining ordinary SQLAlchemy underneath, so nothing is lost if a query
eventually needs the full Core API.

Boundary types are still separate. `app/schemas/` exists because what a client
may send is not what the table stores: `SubscriberCreate` accepts a `secret`
and `SubscriberRead` never returns one, and an incident is created against a
service *key* while the row holds a foreign key. Reusing the table classes as
request bodies would have leaked both.

## Storage

SQLite, addressed by `DATABASE_URL`. Timestamps are stored as naive UTC —
SQLite has no timezone type — and `app.db.utcnow()` is the only thing that
produces them, so aware and naive values never mix. See
`docs/adr/0001-sqlite-for-now.md`.
