# 2. The timeline is append-only

- Status: accepted
- Date: 2026-07-28

## Context

An incident record answers "what is the state now". During a review the
question is "what did we know, and when did we know it" — which the current
state cannot answer.

The obvious cheap version is a `notes` text column that people edit. It is
worthless for review: it has no ordering, no attribution, and the last writer
silently discards what came before.

## Decision

`TimelineEntry` is append-only. Rows are inserted and never updated or
deleted. Each carries a kind, an author, a body and a creation timestamp.

Notes (`kind = note`) are written by humans. Status changes, severity changes
and notification attempts are written by the system, with the previous and the
new value in the body and the acting identity in `author`. The actor is
`"system"` when the change was automatic.

Consequently the service layer owns state changes. `update_incident` in
`app/services_layer/incident_service.py` is the only supported path for
changing an incident's status or severity, because it is the only place that
writes the matching entry.

## Consequences

- The timeline is a reliable record. Nothing that happened can be quietly
  removed from it.
- A correction is a new entry, not an edit. Someone who writes the wrong thing
  writes a second note saying so, and both remain visible.
- Entries are read oldest first, ordered by `created_at` then `id`; the id
  breaks ties between entries written within the same tick, which happens when
  one `PATCH` changes severity and status together.
- The table grows without bound. At a few thousand rows a year this is not a
  problem worth engineering around today.
- The rule is a convention, not a constraint. A direct `UPDATE` against the
  database bypasses it entirely and leaves a record that looks trustworthy and
  is not.
