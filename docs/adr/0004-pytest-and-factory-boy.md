# ADR-0004: pytest and factory_boy
- Status: Accepted
- Date: 2026-12-25
## Context
The project needs reliable automated tests.
Reusable data reduces repetitive setup.
## Decision
Use pytest as the primary test runner.
Use pytest-django for Django integration.
Use factory_boy to create reusable test objects.
## Alternatives Considered
- Django unittest and TestCase: built in, but less flexible for this workflow.
- Manual test data: simple, but repetitive and harder to maintain.
## Consequences
- Tests are easier to organize and execute.
- Factories reduce repeated setup code.
- Additional testing dependencies must be maintained.
