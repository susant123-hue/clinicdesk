
import heapq
import random
import time as timer
from datetime import datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    WeeklySchedule,
)


KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")

DEMO_EMAIL_PREFIX = "demo.doctor."
DEMO_PATIENT_PREFIX = "Demo Patient "
DEMO_DEPARTMENT_PREFIX = "demo-"
DEMO_PASSWORD = "ClinicDeskDemo2026!"

DEPARTMENTS = [
    ("Cardiology", "demo-cardiology"),
    ("Dermatology", "demo-dermatology"),
    ("Pediatrics", "demo-pediatrics"),
    ("Orthopedics", "demo-orthopedics"),
    ("Neurology", "demo-neurology"),
    ("General Medicine", "demo-general-medicine"),
]

FIRST_NAMES = [
    "Aarav",
    "Aayush",
    "Anisha",
    "Anita",
    "Bibek",
    "Binita",
    "Dipesh",
    "Kabita",
    "Nabin",
    "Prakriti",
    "Ramesh",
    "Sita",
    "Suman",
    "Sunita",
    "Rojina",
]

LAST_NAMES = [
    "Sharma",
    "Poudel",
    "Gurung",
    "Thapa",
    "Karki",
    "Adhikari",
    "Rai",
    "Shrestha",
    "Bhandari",
    "Lama",
]


class Command(BaseCommand):
    help = (
        "Generate demo departments, doctors, patients, "
        "schedules, and appointments."
    )

    def add_arguments(self, parser):
        parser.add_argument("--doctors", type=int, default=30)
        parser.add_argument("--patients", type=int, default=10000)
        parser.add_argument("--days", type=int, default=60)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--clear", action="store_true")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "This command can only run when DEBUG=True."
            )

        doctor_count = options["doctors"]
        patient_count = options["patients"]
        days = options["days"]
        seed = options["seed"]

        if doctor_count < 1 or patient_count < 1 or days < 1:
            raise CommandError(
                "Doctors, patients, and days must all be greater than zero."
            )

        rng = random.Random(seed)
        started = timer.perf_counter()

        with transaction.atomic():
            if options["clear"]:
                self.clear_demo_data()

            self.check_existing_demo_data()

            departments = self.create_departments()

            doctors = self.create_doctors(
                departments,
                doctor_count,
                rng,
            )

            self.create_schedules(doctors)

            patients = self.create_patients(
                patient_count,
                rng,
            )

            appointment_count = self.create_appointments(
                doctors,
                patients,
                days,
                rng,
            )

        elapsed = timer.perf_counter() - started

        self.stdout.write(
            self.style.SUCCESS("Demo data created successfully.")
        )
        self.stdout.write(f"Departments: {len(departments)}")
        self.stdout.write(f"Doctors: {len(doctors)}")
        self.stdout.write(f"Patients: {len(patients)}")
        self.stdout.write(f"Appointments: {appointment_count}")
        self.stdout.write(f"Elapsed time: {elapsed:.2f} seconds")

    def clear_demo_data(self):
        demo_doctors = Doctor.objects.filter(
            user__email__startswith=DEMO_EMAIL_PREFIX
        )

        demo_patients = Patient.objects.filter(
            full_name__startswith=DEMO_PATIENT_PREFIX
        )

        Appointment.objects.filter(
            Q(doctor__in=demo_doctors)
            | Q(patient__in=demo_patients)
        ).delete()

        demo_patients.delete()
        demo_doctors.delete()

        User.objects.filter(
            email__startswith=DEMO_EMAIL_PREFIX
        ).delete()

        Department.objects.filter(
            slug__startswith=DEMO_DEPARTMENT_PREFIX
        ).delete()

        self.stdout.write("Previous demo data cleared.")

    def check_existing_demo_data(self):
        demo_exists = (
            Department.objects.filter(
                slug__startswith=DEMO_DEPARTMENT_PREFIX
            ).exists()
            or Doctor.objects.filter(
                user__email__startswith=DEMO_EMAIL_PREFIX
            ).exists()
            or Patient.objects.filter(
                full_name__startswith=DEMO_PATIENT_PREFIX
            ).exists()
        )

        if demo_exists:
            raise CommandError(
                "Demo data already exists. Use --clear to replace it."
            )

    def create_departments(self):
        departments = []

        for name, slug in DEPARTMENTS:
            department, _ = Department.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "is_active": True,
                },
            )

            departments.append(department)

        return departments

    def create_doctors(self, departments, count, rng):
        users = []
        doctors = []

        existing_nmc_numbers = set(
            Doctor.objects.values_list(
                "nmc_registration_number",
                flat=True,
            )
        )

        used_nmc_numbers = set(existing_nmc_numbers)

        password_hash = make_password(DEMO_PASSWORD)

        for index in range(1, count + 1):
            email = f"{DEMO_EMAIL_PREFIX}{index:04d}@example.com"

            users.append(
                User(
                    email=email,
                    full_name=f"Demo Doctor {index:04d}",
                    password=password_hash,
                    is_active=True,
                )
            )

        User.objects.bulk_create(
            users,
            batch_size=1000,
        )

        created_users = list(
            User.objects.filter(
                email__startswith=DEMO_EMAIL_PREFIX
            ).order_by("email")
        )

        for index, user in enumerate(created_users):
            while True:
                nmc_number = str(
                    rng.randint(10_000_000, 99_999_999)
                )

                if nmc_number not in used_nmc_numbers:
                    used_nmc_numbers.add(nmc_number)
                    break

            doctors.append(
                Doctor(
                    user=user,
                    department=departments[index % len(departments)],
                    nmc_registration_number=nmc_number,
                    consultation_fee=Decimal(
                        str(rng.choice([500, 600, 700, 800, 1000]))
                    ),
                    bio="Demo doctor profile.",
                    is_active=True,
                )
            )

        Doctor.objects.bulk_create(
            doctors,
            batch_size=1000,
        )

        return list(
            Doctor.objects.filter(
                user__email__startswith=DEMO_EMAIL_PREFIX
            )
            .select_related("user", "department")
            .order_by("user__email")
        )

    def create_schedules(self, doctors):
        schedules = []

        working_days = [0, 1, 2, 3, 4, 6]

        for doctor in doctors:
            for weekday in working_days:
                schedules.append(
                    WeeklySchedule(
                        doctor=doctor,
                        weekday=weekday,
                        start_time=time(8, 0),
                        end_time=time(18, 0),
                        slot_length_minutes=15,
                    )
                )

        WeeklySchedule.objects.bulk_create(
            schedules,
            batch_size=1000,
        )

    def create_patients(self, count, rng):
        today = timezone.localdate()

        existing_phones = set(
            Patient.objects.values_list(
                "phone",
                flat=True,
            )
        )

        used_phones = set(existing_phones)

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT COALESCE(
                    MAX(SUBSTRING(record_number FROM 4)::bigint),
                    0
                )
                FROM clinic_patient
                WHERE record_number LIKE 'CD-%'
                """
            )

            current_max = cursor.fetchone()[0]

            cursor.execute(
                """
                SELECT last_value, is_called
                FROM clinic_patient_record_number_seq
                """
            )

            sequence_value, sequence_called = cursor.fetchone()

            next_sequence_value = (
                sequence_value + 1
                if sequence_called
                else sequence_value
            )

            next_number = max(
                current_max + 1,
                next_sequence_value,
                1,
            )

            last_number = next_number + count - 1

            if last_number > 999999:
                raise CommandError(
                    "Not enough available patient record numbers."
                )

            if next_number == 1:
                cursor.execute(
                    """
                    SELECT setval(
                        'clinic_patient_record_number_seq',
                        1,
                        false
                    )
                    """
                )
            else:
                cursor.execute(
                    """
                    SELECT setval(
                        'clinic_patient_record_number_seq',
                        %s,
                        true
                    )
                    """,
                    [next_number - 1],
                )

            cursor.execute(
                """
                SELECT nextval('clinic_patient_record_number_seq')
                FROM generate_series(1, %s)
                """,
                [count],
            )

            record_numbers = [
                row[0] for row in cursor.fetchall()
            ]

        patients = []

        for index in range(count):
            while True:
                phone = (
                    rng.choice(["97", "98"])
                    + f"{rng.randrange(100_000_000):08d}"
                )

                if phone not in used_phones:
                    used_phones.add(phone)
                    break

            full_name = (
                f"{DEMO_PATIENT_PREFIX}"
                f"{rng.choice(FIRST_NAMES)} "
                f"{rng.choice(LAST_NAMES)} "
                f"{index + 1:05d}"
            )

            birth_years = rng.randint(0, 100)

            date_of_birth = today - timedelta(
                days=birth_years * 365
            )

            patients.append(
                Patient(
                    full_name=full_name,
                    record_number=(
                        f"CD-{record_numbers[index]:06d}"
                    ),
                    phone=phone,
                    date_of_birth=date_of_birth,
                    sex=rng.choice(["M", "F", "O"]),
                    user=None,
                )
            )

        Patient.objects.bulk_create(
            patients,
            batch_size=1000,
        )

        return list(
            Patient.objects.filter(
                full_name__startswith=DEMO_PATIENT_PREFIX
            ).order_by("record_number")
        )

    def create_appointments(self, doctors, patients, days, rng):
        today = timezone.localdate()
        now = timezone.now()

        first_day = today - timedelta(days=days // 2)

        available_slots = []

        for doctor in doctors:
            for day_offset in range(days):
                current_day = first_day + timedelta(
                    days=day_offset
                )

                if current_day.weekday() == 5:
                    continue

                day_start = datetime.combine(
                    current_day,
                    time(8, 0),
                    tzinfo=KATHMANDU_TZ,
                )

                day_end = datetime.combine(
                    current_day,
                    time(18, 0),
                    tzinfo=KATHMANDU_TZ,
                )

                slot_start = day_start

                while slot_start < day_end:
                    slot_end = slot_start + timedelta(
                        minutes=15
                    )

                    if slot_start > now:
                        available_slots.append(
                            (slot_start, slot_end, doctor)
                        )
                    else:
                        available_slots.append(
                            (slot_start, slot_end, doctor)
                        )

                    slot_start = slot_end

        selected_count = int(
            len(available_slots) * 0.60
        )

        selected_slots = rng.sample(
            available_slots,
            selected_count,
        )

        selected_slots.sort(
            key=lambda slot: (slot[0], slot[2].pk)
        )

        initial_availability = datetime(
            1900,
            1,
            1,
            tzinfo=KATHMANDU_TZ,
        )

        patient_heap = [
            (initial_availability, index)
            for index in range(len(patients))
        ]

        heapq.heapify(patient_heap)

        appointment_objects = []

        for start, end, doctor in selected_slots:
            available_at, patient_index = heapq.heappop(
                patient_heap
            )

            if available_at > start:
                heapq.heappush(
                    patient_heap,
                    (available_at, patient_index),
                )
                continue

            patient = patients[patient_index]

            if start < now:
                status = rng.choices(
                    [
                        Appointment.Status.COMPLETED,
                        Appointment.Status.NO_SHOW,
                        Appointment.Status.CANCELLED,
                    ],
                    weights=[80, 10, 10],
                    k=1,
                )[0]
            else:
                status = rng.choice(
                    [
                        Appointment.Status.BOOKED,
                        Appointment.Status.CONFIRMED,
                    ]
                )

            appointment_objects.append(
                Appointment(
                    patient=patient,
                    doctor=doctor,
                    start=start,
                    end=end,
                    fee_at_booking=doctor.consultation_fee,
                    status=status,
                    reason="Demo appointment.",
                    created_by=None,
                )
            )

            heapq.heappush(
                patient_heap,
                (end, patient_index),
            )

        Appointment.objects.bulk_create(
            appointment_objects,
            batch_size=1000,
        )

        return len(appointment_objects)
