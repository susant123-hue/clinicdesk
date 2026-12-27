
import calendar
import re
from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


class Department(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="clinic_department_name_ci_unique",
            ),
        ]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.PROTECT,
        related_name="doctor_profile",
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="doctors",
    )
    nmc_registration_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^\d+$",
                message="NMC registration number must contain digits only.",
            ),
        ],
    )
    consultation_fee = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    Q(consultation_fee__gte=0)
                    & Q(consultation_fee__lte=10000)
                ),
                name="clinic_doctor_fee_range",
            ),
        ]

    def __str__(self):
        return self.user.full_name or self.user.email


def normalise_phone(value):
    """Validate a Nepal mobile number and return 10 digits."""
    if not isinstance(value, str):
        raise ValidationError("Phone number must be text.")

    value = value.strip()

    pattern = r"^(?:\+977 )?(?:97|98)\d(?:[ -]?\d{3})[ -]?\d{4}$"

    if not re.fullmatch(pattern, value):
        raise ValidationError(
            "Enter a valid Nepal mobile number starting with 97 or 98."
        )

    digits = re.sub(r"\D", "", value)

    if value.startswith("+977 "):
        digits = digits[3:]

    return digits


class Patient(models.Model):
    class Sex(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"
        OTHER = "O", "Other"

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="patient_profile",
    )
    full_name = models.CharField(max_length=255)
    phone = models.CharField(
        max_length=10,
        validators=[
            RegexValidator(
                regex=r"^(97|98)\d{8}$",
                message="Phone must contain 10 digits starting with 97 or 98.",
            ),
        ],
    )
    date_of_birth = models.DateField()
    sex = models.CharField(max_length=1, choices=Sex.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                Lower("full_name"),
                "phone",
                "date_of_birth",
                name="clinic_patient_identity_unique",
            ),
        ]

    def clean(self):
        super().clean()

        if self.phone:
            self.phone = normalise_phone(self.phone)

        if self.date_of_birth:
            today = timezone.localdate()

            if self.date_of_birth > today:
                raise ValidationError(
                    {"date_of_birth": "Date of birth cannot be in the future."}
                )

            earliest_year = today.year - 120
            earliest_date = date(
                earliest_year,
                today.month,
                min(
                    today.day,
                    calendar.monthrange(earliest_year, today.month)[1],
                ),
            )

            if self.date_of_birth < earliest_date:
                raise ValidationError(
                    {"date_of_birth": "Patient cannot be older than 120 years."}
                )

    def save(self, *args, **kwargs):
        if self.phone:
            self.phone = normalise_phone(self.phone)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name
