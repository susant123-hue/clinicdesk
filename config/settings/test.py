import os

os.environ.setdefault(
    "SECRET_KEY",
    "test-only-insecure-secret-key-not-for-production",
)

from .base import *  # noqa: F403, E402

SECRET_KEY = "test-only-insecure-secret-key-not-for-production"  # noqa: S105

PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Keep automated tests usable over local HTTP.
SECURE_HSTS_SECONDS = 0
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
