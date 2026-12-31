import uuid
from datetime import time, timedelta

import factory

from django.utils import timezone

from accounts.tests.factories import UserFactory
from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    WeeklySchedule,
    TimeOff,
)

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


class WeeklyScheduleFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = WeeklySchedule

    doctor = factory.SubFactory(DoctorFactory)
    weekday = WeeklySchedule.Weekday.MONDAY
    start_time = time(9, 0)
    end_time = time(12, 0)
    slot_length_minutes = 15


class TimeOffFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = TimeOff

    doctor = factory.SubFactory(DoctorFactory)
    first_date = factory.Faker("future_date")
    last_date = factory.LazyAttribute(
        lambda obj: obj.first_date + timedelta(days=2)
    )
    reason = "Annual leave"

class AppointmentFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Appointment

    patient = factory.SubFactory(PatientFactory)
    doctor = factory.SubFactory(DoctorFactory)
    start = factory.LazyFunction(
        lambda: timezone.now() + timedelta(days=1)
    )
    end = factory.LazyAttribute(
        lambda obj: obj.start + timedelta(minutes=30)
    )
    status = Appointment.Status.BOOKED
    reason = "General consultation"
    created_by = None


