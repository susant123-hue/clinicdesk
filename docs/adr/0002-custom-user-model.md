# ADR-0002: Custom User Model with Email Login
- Status: Accepted
- Date: 2026-12-25
## Context
The application needs email-based login.
Future account features may need custom fields.
## Decision
Create a custom user model in the accounts app.
Use email as the unique login identifier.
Set AUTH_USER_MODEL to accounts.User.
## Alternatives Considered
- Django default User: simpler, but username-based by default.
- Add email to default User: requires extra login customization.
## Consequences
- Users can authenticate using email.
- Custom fields and behavior are easier to manage.
- Migrations require careful management.
