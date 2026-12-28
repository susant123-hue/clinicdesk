
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from clinic.factories import (
    DoctorFactory,
    TimeOffFactory,
    WeeklyScheduleFactory,
)
from clinic.models import TimeOff, WeeklySchedule
from clinic.scheduling import slots_for


pytestmark = pytest.mark.django_db

MONDAY = date(2026, 12, 28)


# --------------------------------------------------
# WeeklySchedule overlap validation
# --------------------------------------------------


@pytest.mark.parametrize(
    ("start_time", "end_time", "should_overlap"),
    [
        (time(8, 0), time(9, 0), False),    # Before
        (time(12, 0), time(13, 0), False),  # After
        (time(10, 0), time(11, 0), True),   # Inside
        (time(8, 0), time(13, 0), True),    # Around
        (time(9, 0), time(12, 0), True),    # Equal
    ],
)
def test_weekly_schedule_overlap_validation(
    start_time,
    end_time,
    should_overlap,
):
    existing = WeeklyScheduleFactory(
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=existing.doctor,
        weekday=existing.weekday,
        start_time=start_time,
        end_time=end_time,
    )

    if should_overlap:
        with pytest.raises(ValidationError):
            candidate.full_clean()
    else:
        candidate.full_clean()


@pytest.mark.parametrize(
    ("start_time", "end_time"),
    [
        (time(8, 0), time(9, 0)),    # Touches the start
        (time(12, 0), time(13, 0)),  # Touches the end
    ],
)
def test_weekly_schedule_allows_touching_blocks(
    start_time,
    end_time,
):
    existing = WeeklyScheduleFactory(
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=existing.doctor,
        weekday=existing.weekday,
        start_time=start_time,
        end_time=end_time,
    )

    candidate.full_clean()


def test_weekly_schedule_different_doctor_can_overlap():
    existing = WeeklyScheduleFactory(
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=DoctorFactory(),
        weekday=existing.weekday,
        start_time=time(10, 0),
        end_time=time(11, 0),
    )

    candidate.full_clean()


def test_weekly_schedule_different_weekday_can_overlap():
    existing = WeeklyScheduleFactory(
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=existing.doctor,
        weekday=WeeklySchedule.Weekday.TUESDAY,
        start_time=time(10, 0),
        end_time=time(11, 0),
    )

    candidate.full_clean()


def test_weekly_schedule_can_validate_same_saved_row_again():
    schedule = WeeklyScheduleFactory()

    schedule.full_clean()
    schedule.full_clean()


def test_weekly_schedule_rejects_uneven_slot_duration():
    schedule = WeeklyScheduleFactory.build(
        start_time=time(9, 0),
        end_time=time(10, 10),
        slot_length_minutes=15,
    )

    with pytest.raises(ValidationError):
        schedule.full_clean()


# --------------------------------------------------
# WeeklySchedule database constraints
# --------------------------------------------------


@pytest.mark.parametrize(
    ("start_time", "end_time", "slot_length"),
    [
        (time(10, 0), time(9, 0), 15),    # End before start
        (time(9, 0), time(10, 0), 12),    # Invalid slot length
        (time(5, 0), time(6, 0), 15),     # Before 06:00
        (time(20, 0), time(21, 15), 15),  # After 21:00
    ],
)
def test_weekly_schedule_database_constraints(
    start_time,
    end_time,
    slot_length,
):
    doctor = DoctorFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        WeeklySchedule.objects.create(
            doctor=doctor,
            weekday=WeeklySchedule.Weekday.MONDAY,
            start_time=start_time,
            end_time=end_time,
            slot_length_minutes=slot_length,
        )


# --------------------------------------------------
# TimeOff database constraint
# --------------------------------------------------


def test_time_off_rejects_last_date_before_first_date():
    doctor = DoctorFactory()

    with pytest.raises(IntegrityError), transaction.atomic():
        TimeOff.objects.create(
            doctor=doctor,
            first_date=date(2026, 12, 30),
            last_date=date(2026, 12, 28),
            reason="Invalid date range",
        )


# --------------------------------------------------
# Slot generation
# --------------------------------------------------


def test_slots_for_returns_multiple_schedule_blocks():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=MONDAY.weekday(),
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=MONDAY.weekday(),
        start_time=time(11, 0),
        end_time=time(12, 0),
        slot_length_minutes=30,
    )

    slots = slots_for(doctor, MONDAY)

    assert [slot.strftime("%H:%M") for slot in slots] == [
        "09:00",
        "09:15",
        "09:30",
        "09:45",
        "11:00",
        "11:30",
    ]


# --------------------------------------------------
# TimeOff behavior
# --------------------------------------------------


@pytest.mark.parametrize(
    "check_date",
    [
        date(2026, 12, 28),  # First date
        date(2026, 12, 30),  # Last date
    ],
)
def test_slots_for_returns_empty_during_time_off(check_date):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=check_date.weekday(),
    )

    TimeOffFactory(
        doctor=doctor,
        first_date=date(2026, 12, 28),
        last_date=date(2026, 12, 30),
    )

    assert slots_for(doctor, check_date) == []


def test_slots_for_returns_slots_outside_time_off():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=date(2027, 1, 4).weekday(),
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )

    TimeOffFactory(
        doctor=doctor,
        first_date=date(2026, 12, 28),
        last_date=date(2026, 12, 30),
    )

    slots = slots_for(doctor, date(2027, 1, 4))

    assert len(slots) == 4


# --------------------------------------------------
# Kathmandu timezone
# --------------------------------------------------


def test_slots_for_returns_kathmandu_aware_datetimes():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=MONDAY.weekday(),
        start_time=time(9, 0),
        end_time=time(9, 30),
        slot_length_minutes=15,
    )

    slots = slots_for(doctor, MONDAY)

    assert slots[0].utcoffset().total_seconds() == (
        5 * 3600 + 45 * 60
    )

    utc_slot = slots[0].astimezone(ZoneInfo("UTC"))

    assert utc_slot == datetime(
        2026,
        12,
        28,
        3,
        15,
        tzinfo=ZoneInfo("UTC"),
    )


# --------------------------------------------------
# Database query count
# --------------------------------------------------


def test_slots_for_uses_at_most_two_queries(
    django_assert_num_queries,
):
    doctor = DoctorFactory()

    for start_hour in (9, 11, 13, 15):
        WeeklyScheduleFactory(
            doctor=doctor,
            weekday=MONDAY.weekday(),
            start_time=time(start_hour, 0),
            end_time=time(start_hour + 1, 0),
            slot_length_minutes=15,
        )

    with django_assert_num_queries(2):
        slots = slots_for(doctor, MONDAY)

    assert len(slots) == 16
