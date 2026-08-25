# Incident Radar

Incident Radar is the internal system of record for production incidents. It
answers three questions: what is broken right now, how bad is it, and who has
been told.

A small FastAPI service over SQLite. Four entities — services, incidents,
timeline entries and subscribers — and an append-only timeline that records
every state change.

## Requirements

- Python 3.12
- No external services; the store is a local SQLite file

## Running it

    python -m venv .venv && source .venv/bin/activate
    make install
    make seed
    make run

The API is then on <http://localhost:8000>, with interactive documentation at
<http://localhost:8000/docs> and the OpenAPI schema at
<http://localhost:8000/openapi.json>.

Configuration is read from the environment or a local `.env` file. Copy
`.env.example` to `.env` to change the database location or the public base
URL used to build incident links; every setting has a working default.

## Seeding

    make seed

Loads four services, twelve incidents spread over the last six weeks with
their timelines, and four subscribers. The loader is idempotent — rows are
matched on their natural keys, so re-running it neither duplicates nor
overwrites anything.

## Testing

    make test

The suite runs against an in-memory SQLite database through FastAPI's
`TestClient`; it needs no running server and no seeded data.

    make lint     # ruff check
    make fmt      # ruff format

## Endpoints

| Method | Path                              | Purpose                                             |
|--------|-----------------------------------|-----------------------------------------------------|
| GET    | `/health`                         | Liveness probe, returns the running version         |
| GET    | `/services`                       | List all services                                   |
| POST   | `/services`                       | Register a service                                  |
| GET    | `/services/{key}`                 | Service detail with its open incident count         |
| GET    | `/incidents`                      | List incidents, filtered by `service` and `status`  |
| POST   | `/incidents`                      | Open an incident; the reference is generated        |
| GET    | `/incidents/{reference}`          | Incident detail including the timeline              |
| PATCH  | `/incidents/{reference}`          | Change status, severity or assignee                 |
| POST   | `/incidents/{reference}/timeline` | Append a note                                       |
| GET    | `/services/{key}/subscribers`     | List subscribers for a service                      |
| POST   | `/services/{key}/subscribers`     | Register a subscriber                               |
| GET    | `/stats/open-by-severity`         | Counts of open incidents grouped by severity        |

Incidents carry a human-facing reference in the form `IR-2026-0001`, assigned
on create. Use it, not the numeric id, in every path.

## Incident lifecycle

    open ──▶ mitigated ──▶ resolved

`open` is where every incident starts. It moves to `mitigated` when customer
impact has stopped and to `resolved` when the underlying cause has been
addressed. `resolved` is terminal: an incident that recurs is filed as a new
one and cross-referenced in the timeline. Any other transition returns `409`.

Each forward transition stamps its timestamp, and every status or severity
change appends a timeline entry recording the previous and the new value.
Those entries are written by the service layer and never by hand — see
`docs/adr/0002-append-only-timeline.md`.

## Docker

    docker build -t incident-radar .
    docker run -p 8000:8000 incident-radar

## Layout

    app/models/           SQLModel tables
    app/schemas/          Pydantic v2 request and response bodies
    app/api/              routers; routing and serialisation only
    app/services_layer/   business rules, the state machine, timeline writes
    docs/                 architecture notes and decision records
    tests/                pytest suite

`app/services_layer/` is named that way rather than `services` because
`Service` is also a domain entity, and the collision reads badly in imports.
