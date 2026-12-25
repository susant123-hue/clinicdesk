# ADR-0001: Split Django Settings

- Status: Accepted
- Date: 2026-12-25

## Context

The project needs separate configuration for different environments.
A single settings file can mix development and production concerns.

## Decision

Use a shared base settings file.
Create separate development, production, and test settings.
Keep common configuration in the base file.

## Alternatives Considered

- One settings file: simpler, but mixes environment-specific settings.
- Duplicate settings files: allows separation, but repeats configuration.

## Consequences

- Each environment can have appropriate settings.
- Shared configuration is easier to maintain.
