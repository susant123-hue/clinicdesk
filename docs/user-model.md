# Django User Model: Mid-Project Changes

Django uses its default User model when no custom user model is configured.

Changing the user model after applying migrations can be difficult.

Existing database relationships may depend on the original auth.User model.

A live project may require careful schema migrations and data migration.

I would back up the production database before making any changes.

I would migrate existing users and relationships to the new custom model.

I would test authentication, permissions, and foreign-key relationships.

For this training project, I can reset the local database because it contains no real user data and no committed app migrations depend on auth.User.

I will configure AUTH_USER_MODEL before creating the initial migrations.
