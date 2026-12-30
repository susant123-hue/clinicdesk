from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.db import IntegrityError, transaction

from clinic.factories import (
    AppointmentFactory,
    DoctorFactory,
    PatientFactory,
)
from clinic.models import Appointment

pytestmark = pytest.mark.django_db

KATHMANDU = ZoneInfo("Asia/Kathmandu")


def test_database_rejects_overlapping_appointments_for_same_doctor():
    appointment = AppointmentFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        AppointmentFactory(
            doctor=appointment.doctor,
            patient=PatientFactory(),
            start=appointment.start + timedelta(minutes=10),
            end=appointment.end + timedelta(minutes=40),
        )


def test_appointment_fee_is_preserved_when_doctor_fee_changes():
    appointment = AppointmentFactory()
    appointment.refresh_from_db()

    original_fee = appointment.fee_at_booking

    appointment.doctor.consultation_fee = Decimal("750.00")
    appointment.doctor.save(update_fields=["consultation_fee"])

    appointment.refresh_from_db()

    assert appointment.fee_at_booking == original_fee
    assert appointment.fee_at_booking == Decimal("500.00")


def test_database_allows_appointments_that_touch():
    appointment = AppointmentFactory()

    next_appointment = AppointmentFactory(
        doctor=appointment.doctor,
        patient=PatientFactory(),
        start=appointment.end,
        end=appointment.end + timedelta(minutes=30),
    )

    assert next_appointment.pk is not None


def test_cancelled_appointment_frees_doctor_time():
    appointment = AppointmentFactory()
    appointment.status = Appointment.Status.CANCELLED
    appointment.save()

    replacement = AppointmentFactory(
        doctor=appointment.doctor,
        patient=PatientFactory(),
        start=appointment.start,
        end=appointment.end,
    )

    assert replacement.pk is not None


def test_different_doctors_can_have_appointments_at_same_time():
    appointment = AppointmentFactory()

    other = AppointmentFactory(
        doctor=DoctorFactory(),
        patient=PatientFactory(),
        start=appointment.start,
        end=appointment.end,
    )

    assert other.pk is not None


def test_same_patient_cannot_have_overlapping_appointments_with_different_doctors():
    appointment = AppointmentFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        AppointmentFactory(
            doctor=DoctorFactory(),
            patient=appointment.patient,
            start=appointment.start,
            end=appointment.end,
        )


def test_appointment_end_must_be_after_start():
    appointment = AppointmentFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        AppointmentFactory(
            doctor=DoctorFactory(),
            patient=PatientFactory(),
            start=appointment.start,
            end=appointment.start,
        )


def test_active_queryset_excludes_cancelled_appointments():
    active_appointment = AppointmentFactory()
    cancelled_appointment = AppointmentFactory(
        status=Appointment.Status.CANCELLED,
    )

    active_ids = Appointment.objects.active().values_list("id", flat=True)

    assert active_appointment.id in active_ids
    assert cancelled_appointment.id not in active_ids


def test_upcoming_queryset_returns_active_future_appointments():
    now = datetime.now(KATHMANDU)
    upcoming = AppointmentFactory(
        start=now + timedelta(hours=2),
        end=now + timedelta(hours=3),
    )
    past = AppointmentFactory(
        start=now - timedelta(hours=3),
        end=now - timedelta(hours=2),
    )
    cancelled = AppointmentFactory(
        start=now + timedelta(hours=4),
        end=now + timedelta(hours=5),
        status=Appointment.Status.CANCELLED,
    )

    results = Appointment.objects.upcoming(now)

    assert upcoming in results
    assert past not in results
    assert cancelled not in results


def test_overlapping_queryset_returns_intersecting_active_appointments():
    appointment = AppointmentFactory()
    cancelled = AppointmentFactory(
        status=Appointment.Status.CANCELLED,
    )

    results = Appointment.objects.overlapping(
        appointment.start + timedelta(minutes=10),
        appointment.end + timedelta(minutes=10),
    )

    assert appointment in results
    assert cancelled not in results


def test_for_local_day_uses_kathmandu_midnight_boundaries():
    target_day = datetime(2026, 12, 29, tzinfo=KATHMANDU).date()

    previous_day_late = AppointmentFactory(
        start=datetime(2026, 12, 28, 23, 59, tzinfo=KATHMANDU),
        end=datetime(2026, 12, 29, 0, 29, tzinfo=KATHMANDU),
    )
    target_day_early = AppointmentFactory(
        start=datetime(2026, 12, 29, 0, 10, tzinfo=KATHMANDU),
        end=datetime(2026, 12, 29, 0, 40, tzinfo=KATHMANDU),
    )

    results = Appointment.objects.for_local_day(target_day)

    assert target_day_early in results
    assert previous_day_late not in results
