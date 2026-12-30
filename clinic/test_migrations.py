from datetime import datetime, timezone
from decimal import Decimal

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class TestClinicDataMigrations(TransactionTestCase):
    migrate_from = [("clinic", "0005_appointment")]
    migrate_to = [("clinic", "0011_alter_appointment_fee_at_booking")]

    def setUp(self):
        super().setUp()

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)

        old_apps = executor.loader.project_state(self.migrate_from).apps

        User = old_apps.get_model("accounts", "User")
        Department = old_apps.get_model("clinic", "Department")
        Doctor = old_apps.get_model("clinic", "Doctor")
        Patient = old_apps.get_model("clinic", "Patient")
        Appointment = old_apps.get_model("clinic", "Appointment")

        user = User.objects.create(
            email="migration-doctor@example.com",
        )

        department = Department.objects.create(
            name="Migration Test Department",
            slug="migration-test-department",
            is_active=True,
        )

        doctor = Doctor.objects.create(
            user=user,
            department=department,
            nmc_registration_number="MIGRATION001",
            consultation_fee=Decimal("650.00"),
            bio="Migration test doctor.",
            is_active=True,
        )

        patient1 = Patient.objects.create(
            full_name="First Migration Patient",
            phone="9811111111",
            date_of_birth=datetime(1990, 1, 1).date(),
            sex="M",
        )

        patient2 = Patient.objects.create(
            full_name="Second Migration Patient",
            phone="9822222222",
            date_of_birth=datetime(1992, 2, 2).date(),
            sex="F",
        )

        Patient.objects.filter(pk=patient1.pk).update(
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        Patient.objects.filter(pk=patient2.pk).update(
            created_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
        )

        Appointment.objects.create(
            patient=patient1,
            doctor=doctor,
            start=datetime(2026, 2, 1, 9, 0, tzinfo=timezone.utc),
            end=datetime(2026, 2, 1, 9, 30, tzinfo=timezone.utc),
            status="booked",
            reason="Migration test appointment",
        )

        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_to)

        new_apps = executor.loader.project_state(self.migrate_to).apps

        Patient = new_apps.get_model("clinic", "Patient")
        Appointment = new_apps.get_model("clinic", "Appointment")

        migrated_patients = list(
            Patient.objects.order_by("created_at", "id")
        )
        migrated_appointment = Appointment.objects.get(
            patient_id=patient1.pk,
        )

        self.migrated_record_numbers = [
            patient.record_number for patient in migrated_patients
        ]
        self.migrated_appointment_fee = migrated_appointment.fee_at_booking

    def test_existing_data_is_migrated_correctly(self):
        self.assertEqual(
            self.migrated_record_numbers,
            ["CD-000001", "CD-000002"],
        )
        self.assertEqual(
            self.migrated_appointment_fee,
            Decimal("650.00"),
        )

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()