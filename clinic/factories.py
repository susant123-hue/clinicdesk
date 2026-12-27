
import uuid

import factory

from accounts.tests.factories import UserFactory
from clinic.models import Department, Doctor, Patient


class DepartmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.LazyFunction(
        lambda: f"Department {uuid.uuid4().hex[:12]}"
    )
    slug = factory.LazyFunction(
        lambda: f"department-{uuid.uuid4().hex[:12]}"
    )
    is_active = True


class DoctorFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Doctor

    user = factory.SubFactory(UserFactory)
    department = factory.SubFactory(DepartmentFactory)
    nmc_registration_number = factory.LazyFunction(
        lambda: str(uuid.uuid4().int)[:12]
    )
    consultation_fee = "500.00"
    bio = "Experienced medical professional."
    is_active = True


class PatientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Patient

    user = None
    full_name = factory.LazyFunction(
        lambda: f"Patient {uuid.uuid4().hex[:12]}"
    )
    phone = factory.LazyFunction(
        lambda: f"98{uuid.uuid4().int % 100_000_000:08d}"
    )
    date_of_birth = factory.Faker(
        "date_of_birth",
        minimum_age=18,
        maximum_age=80,
    )
    sex = Patient.Sex.MALE
