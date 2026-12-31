
import calendar
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeOperators
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import connections, models
from django.db.models import F, Func, Q, Value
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

    # Store the formatted patient-facing identifier as text.
    record_number = models.CharField(
        max_length=9,
        unique=True,
    )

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

        # PostgreSQL sequences allocate distinct values safely
        # when multiple receptionists register patients concurrently.
        if self._state.adding and not self.record_number:
            database = kwargs.get("using") or self._state.db or "default"

            with connections[database].cursor() as cursor:
                cursor.execute(
                    "SELECT nextval("
                    "'clinic_patient_record_number_seq'::regclass"
                    ")"
                )
                next_number = cursor.fetchone()[0]

            self.record_number = f"CD-{next_number:06d}"

        super().save(*args, **kwargs)

    def __str__(self):
        return self.full_name


class WeeklySchedule(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="weekly_schedules",
    )
    weekday = models.IntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_length_minutes = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="clinic_schedule_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(slot_length_minutes__in=[10, 15, 20, 30]),
                name="clinic_schedule_valid_slot_length",
            ),
            models.CheckConstraint(
                condition=(
                    Q(start_time__gte=time(6, 0))
                    & Q(end_time__lte=time(21, 0))
                ),
                name="clinic_schedule_hours_range",
            ),
        ]

    def clean(self):
        super().clean()

        if not self.start_time or not self.end_time:
            return

        if not self.slot_length_minutes:
            return

        if self.end_time <= self.start_time:
            return

        start = datetime.combine(date.min, self.start_time)
        end = datetime.combine(date.min, self.end_time)

        duration = end - start
        slot_duration = timedelta(minutes=self.slot_length_minutes)

        if duration % slot_duration:
            raise ValidationError(
                {
                    "slot_length_minutes": (
                        "Working hours must contain a whole number of slots."
                    )
                }
            )

        if self.doctor_id is None or self.weekday is None:
            return

        overlapping = WeeklySchedule.objects.filter(
            doctor_id=self.doctor_id,
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)

        if overlapping.exists():
            raise ValidationError(
                "This schedule overlaps another schedule for this doctor."
            )

    def __str__(self):
        return (
            f"{self.doctor} - "
            f"{self.get_weekday_display()} "
            f"{self.start_time}-{self.end_time}"
        )


class TimeOff(models.Model):
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="time_off_periods",
    )
    first_date = models.DateField()
    last_date = models.DateField()
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["first_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(last_date__gte=F("first_date")),
                name="clinic_timeoff_valid_date_range",
            ),
        ]

    def __str__(self):
        return (
            f"{self.doctor} - "
            f"{self.first_date} to {self.last_date}"
        )


class AppointmentQuerySet(models.QuerySet):
    def active(self):
        return self.exclude(status="cancelled")

    def upcoming(self, now):
        return self.active().filter(start__gte=now)

    def overlapping(self, start, end):
        return self.active().filter(
            start__lt=end,
            end__gt=start,
        )

    def for_local_day(self, day):
        kathmandu_tz = ZoneInfo("Asia/Kathmandu")

        day_start = datetime.combine(
            day,
            time.min,
            tzinfo=kathmandu_tz,
        )

        next_day_start = datetime.combine(
            day + timedelta(days=1),
            time.min,
            tzinfo=kathmandu_tz,
        )

        return self.filter(
            start__gte=day_start,
            start__lt=next_day_start,
        )


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        CONFIRMED = "confirmed", "Confirmed"
        CHECKED_IN = "checked_in", "Checked In"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        NO_SHOW = "no_show", "No Show"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="appointments",
    )
    start = models.DateTimeField()
    end = models.DateTimeField()

    # Preserve the doctor's consultation fee at booking time.
    fee_at_booking = models.DecimalField(
        max_digits=7,
        decimal_places=2,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.BOOKED,
    )
    reason = models.TextField(blank=True)
    created_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_appointments",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AppointmentQuerySet.as_manager()

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")),
                name="clinic_appt_end_after_start",
            ),
            ExclusionConstraint(
                name="clinic_appt_doctor_no_overlap",
                expressions=[
                    ("doctor", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start"),
                            F("end"),
                            Value("[)"),
                            function="TSTZRANGE",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
                index_type="GIST",
            ),
            ExclusionConstraint(
                name="clinic_appt_patient_no_overlap",
                expressions=[
                    ("patient", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start"),
                            F("end"),
                            Value("[)"),
                            function="TSTZRANGE",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
                index_type="GIST",
            ),
        ]
        indexes = [
            models.Index(
                fields=["doctor", "start"],
                name="clinic_appt_doctor_start_idx",
            ),
            models.Index(
                fields=["patient", "start"],
                name="clinic_appt_patient_start_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding and self.fee_at_booking is None:
            self.fee_at_booking = self.doctor.consultation_fee

        super().save(*args, **kwargs)

    def __str__(self):
        return (
            f"{self.patient} - {self.doctor} - "
            f"{self.start:%Y-%m-%d %H:%M}"
        )
