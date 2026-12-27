
import uuid

import factory
from factory.django import DjangoModelFactory

from accounts.models import User


class UserFactory(DjangoModelFactory):
    class Meta:
        model = User
        skip_postgeneration_save = True

    email = factory.LazyFunction(
        lambda: f"user-{uuid.uuid4().hex[:12]}@example.com"
    )
    full_name = factory.Faker("name")
    password = factory.PostGenerationMethodCall(
        "set_password",
        "TestPass123!",
    )
