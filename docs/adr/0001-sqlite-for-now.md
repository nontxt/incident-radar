# 1. SQLite for now

- Status: accepted
- Date: 2026-07-16

## Context

Incident Radar needs a store. The realistic load is a few hundred incidents a
year, a few thousand timeline entries, and a handful of engineers reading the
API during an incident. Writes are rare and small; reads are mostly a filtered
list and a single detail page.

The pressure to reach for PostgreSQL is habit rather than requirement. It
would add a container to every developer machine, a service to CI, and a
migration tool, before the first endpoint exists.

## Decision

Use SQLite through SQLModel, addressed by a `DATABASE_URL` setting.

Schema creation is `SQLModel.metadata.create_all` at startup. There is no
migration tool yet.

## Consequences

- A developer clones the repository, runs `make seed` and has a working system
  with no infrastructure at all. Tests run against an in-memory database and
  need no fixtures beyond the schema.
- `DATABASE_URL` is a normal SQLAlchemy URL, so moving to PostgreSQL is a
  configuration change plus the migration tool we deliberately skipped.
- Concurrent writes serialise. At this volume that is invisible; if incident
  creation ever becomes bursty this is the first thing to revisit.
- SQLite has no timezone type. Everything is stored as naive UTC and produced
  by `app.db.utcnow()`, which is a discipline the schema cannot enforce.
- `create_all` never alters an existing table. The first field we change on a
  populated database is the moment we need Alembic, and that will be an
  unpleasant afternoon rather than a crisis.
