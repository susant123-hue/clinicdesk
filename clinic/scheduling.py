
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone

from clinic.models import TimeOff, WeeklySchedule


KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")


def slots_for(doctor, local_date):
    """
    Return the doctor's available appointment slots for a local date.

    Returned datetimes are timezone-aware and use Asia/Kathmandu.
    """
    # Query 1: Check whether the doctor has time off on this date.
    has_time_off = TimeOff.objects.filter(
        doctor=doctor,
        first_date__lte=local_date,
        last_date__gte=local_date,
    ).exists()

    if has_time_off:
        return []

    # Query 2: Fetch all schedule blocks for this weekday.
    schedules = WeeklySchedule.objects.filter(
        doctor=doctor,
        weekday=local_date.weekday(),
    ).order_by("start_time")

    available_slots = []

    for schedule in schedules:
        start = datetime.combine(
            local_date,
            schedule.start_time,
        )
        aware_start = timezone.make_aware(
            start,
            timezone=KATHMANDU_TZ,
        )

        slot_duration = timedelta(
            minutes=schedule.slot_length_minutes,
        )

        current_slot = aware_start
        block_end = datetime.combine(
            local_date,
            schedule.end_time,
            tzinfo=KATHMANDU_TZ,
        )

        while current_slot < block_end:
            available_slots.append(current_slot)
            current_slot += slot_duration

    return sorted(available_slots)
