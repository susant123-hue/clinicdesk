from django.db import migrations
from django.db.models import OuterRef, Subquery


def populate_appointment_fees(apps, schema_editor):
    Doctor = apps.get_model("clinic", "Doctor")
    Appointment = apps.get_model("clinic", "Appointment")
    database = schema_editor.connection.alias

    Appointment.objects.using(database).update(
        fee_at_booking=Subquery(
            Doctor.objects.using(database)
            .filter(pk=OuterRef("doctor_id"))
            .values("consultation_fee")[:1]
        )
    )


def reverse_appointment_fees(apps, schema_editor):
    Appointment = apps.get_model("clinic", "Appointment")
    database = schema_editor.connection.alias

    Appointment.objects.using(database).update(
        fee_at_booking=None,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("clinic", "0009_appointment_fee_at_booking"),
    ]

    operations = [
        migrations.RunPython(
            populate_appointment_fees,
            reverse_appointment_fees,
        ),
    ]