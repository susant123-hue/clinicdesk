from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from clinic.factories import (
    DepartmentFactory,
    DoctorFactory,
    PatientFactory,
)
from clinic.models import Department, Patient, normalise_phone


pytestmark = pytest.mark.django_db


# --------------------------------------------------
# Department tests
# --------------------------------------------------


def test_department_name_is_case_insensitive_unique():
    Department.objects.create(
        name="Cardiology",
        slug="cardiology",
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        Department.objects.create(
            name="CARDIOLOGY",
            slug="cardiology-duplicate",
        )


# --------------------------------------------------
# Doctor tests
# --------------------------------------------------


@pytest.mark.parametrize(
    "fee",
    ["-0.01", "10000.01"],
)
def test_database_rejects_doctor_fee_outside_range(fee):
    department = DepartmentFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory(
            department=department,
            consultation_fee=Decimal(fee),
        )


@pytest.mark.parametrize(
    "registration_number",
    ["ABC123", "123-456", "12 34"],
)
def test_doctor_rejects_non_digit_nmc_number(registration_number):
    doctor = DoctorFactory()
    doctor.nmc_registration_number = registration_number

    with pytest.raises(ValidationError):
        doctor.full_clean()


# --------------------------------------------------
# Patient phone tests
# --------------------------------------------------


@pytest.mark.parametrize(
    ("phone", "expected"),
    [
        ("9841234567", "9841234567"),
        ("984 123 4567", "9841234567"),
        ("984-123-4567", "9841234567"),
        ("+977 984-1234567", "9841234567"),
        ("9741234567", "9741234567"),
        ("9812345678", "9812345678"),
    ],
)
def test_normalise_phone_accepts_valid_numbers(phone, expected):
    assert normalise_phone(phone) == expected


@pytest.mark.parametrize(
    "phone",
    [
        "1234567890",
        "9641234567",
        "984123456",
        "98412345678",
        "+9779841234567",
        "98abc34567",
        "",
    ],
)
def test_normalise_phone_rejects_invalid_numbers(phone):
    with pytest.raises(ValidationError):
        normalise_phone(phone)


def test_patient_save_normalises_phone():
    patient = PatientFactory.build(phone="+977 984-1234567")
    patient.save()

    assert patient.phone == "9841234567"


def test_patient_save_rejects_invalid_phone():
    patient = PatientFactory.build(phone="1234567890")

    with pytest.raises(ValidationError):
        patient.save()


# --------------------------------------------------
# Patient identity uniqueness tests
# --------------------------------------------------

def test_patient_identity_is_case_insensitive_unique():
    Patient.objects.create(
        full_name="Susant Poudel",
        phone="9841234567",
        date_of_birth=date(1998, 5, 10),
        sex=Patient.Sex.MALE,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        Patient.objects.create(
            full_name="SUSANT POUDEL",
            phone="9841234567",
            date_of_birth=date(1998, 5, 10),
            sex=Patient.Sex.MALE,
        )


# --------------------------------------------------
# Patient record number tests
# --------------------------------------------------


def test_patient_record_numbers_are_unique_and_formatted():
    patient1 = PatientFactory()
    patient2 = PatientFactory()

    assert patient1.record_number.startswith("CD-")
    assert len(patient1.record_number) == 9
    assert patient1.record_number[3:].isdigit()

    assert patient2.record_number.startswith("CD-")
    assert len(patient2.record_number) == 9
    assert patient2.record_number[3:].isdigit()

    assert patient1.record_number != patient2.record_number


# --------------------------------------------------
# Patient date-of-birth validation tests
# --------------------------------------------------


def test_patient_rejects_future_date_of_birth():
    patient = PatientFactory.build(
        record_number="CD-999997",
        date_of_birth=date.today() + timedelta(days=1),
    )

    with pytest.raises(ValidationError):
        patient.full_clean()


def test_patient_rejects_age_over_120_years():
    patient = PatientFactory.build(
        record_number="CD-999998",
        date_of_birth=date(1800, 1, 1),
    )

    with pytest.raises(ValidationError):
        patient.full_clean()


def test_patient_accepts_valid_date_of_birth():
    patient = PatientFactory.build(
        record_number="CD-999999",
        date_of_birth=date(1998, 5, 10),
    )

    patient.full_clean()


# --------------------------------------------------
# Factory tests
# --------------------------------------------------


def test_all_clinic_factories_create_records():
    department = DepartmentFactory()
    doctor = DoctorFactory()
    patient = PatientFactory()

    assert department.pk is not None
    assert doctor.pk is not None
    assert patient.pk is not None
    assert patient.record_number is not None
