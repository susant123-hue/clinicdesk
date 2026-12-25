# ADR-0003: PostgreSQL in Every Environment

- Status: Accepted
- Date: 2026-12-25

## Context

Different databases can behave differently across environments.
Consistent database use makes testing more predictable.

## Decision

Use PostgreSQL in development, testing, and production.
Configure database connections through environment variables.

## Alternatives Considered

- SQLite locally and PostgreSQL in production: easier setup, but may hide database differences.
- MySQL everywhere: valid, but PostgreSQL is the selected standard.

## Consequences

- Database behavior stays consistent across environments.
- PostgreSQL must be available and configured.
- The current SQLite configuration still needs updating.
