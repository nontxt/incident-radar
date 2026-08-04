# 3. No authentication yet

- Status: accepted
- Date: 2026-08-04

## Context

Incident Radar has no authentication and no authorisation. Any client that can
reach it can open an incident, change a severity or register a subscriber.

The service runs inside the private network, reachable only from the VPN and
from other internal services. Everything it holds — service names, incident
titles, engineer usernames — is already visible to anyone who can read the
deployment repositories.

Adding auth properly means choosing an identity provider, wiring token
validation, deciding what a role means for an incident, and finding somewhere
to put service-to-service credentials. That is a week of work for a system
whose current audience is one team.

## Decision

Ship without authentication. Rely on network placement for access control.

Record the identity of whoever performs a change as data instead: `PATCH`
carries an `actor` field, notes carry an `author`, and both are written to the
timeline. Attribution is not authentication — the field is self-reported and
nothing verifies it — but it makes the eventual switch a matter of populating
those fields from a verified principal rather than adding them.

## Consequences

- No login, no tokens, no key rotation, and nothing to explain to a new user.
- Attribution is honour-system. It is good enough for a team that trusts each
  other and worthless as evidence.
- The moment this is exposed beyond the private network, or to anyone outside
  the team, this decision has to be revisited before the exposure and not
  after.
- Subscriber secrets are already stored per subscriber and never returned by
  the API, so outbound webhook signing does not depend on this decision.
