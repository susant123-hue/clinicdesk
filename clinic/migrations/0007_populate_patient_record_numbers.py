
from django.db import migrations

# Store the formatted identifier as text because CD- and the
# zero-padded digits are part of the patient-facing record number.


SEQUENCE_NAME = "clinic_patient_record_number_seq"

def populate_record_numbers(apps, schema_editor):
    Patient = apps.get_model("clinic", "Patient")
    database = schema_editor.connection.alias

    patients = Patient.objects.using(database).order_by(
        "created_at",
        "id",
    )

    batch = []
    last_number = 0

    for patient in patients.iterator():
        last_number += 1
        patient.record_number = f"CD-{last_number:06d}"
        batch.append(patient)

        if len(batch) >= 500:
            Patient.objects.using(database).bulk_update(
                batch,
                ["record_number"],
            )
            batch = []

    if batch:
        Patient.objects.using(database).bulk_update(
            batch,
            ["record_number"],
        )

    # Make the next sequence value follow the last assigned number.
    with schema_editor.connection.cursor() as cursor:
        cursor.execute(
           "SELECT setval(%s::regclass, %s, %s)",
            [SEQUENCE_NAME, max(last_number, 1), last_number > 0],
        )


def reverse_record_numbers(apps, schema_editor):
    Patient = apps.get_model("clinic", "Patient")
    database = schema_editor.connection.alias

    Patient.objects.using(database).all().update(record_number=None)


class Migration(migrations.Migration):

    dependencies = [
        ("clinic", "0006_patient_record_number"),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "CREATE SEQUENCE clinic_patient_record_number_seq "
                "START WITH 1 INCREMENT BY 1"
            ),
            reverse_sql=(
                "DROP SEQUENCE IF EXISTS clinic_patient_record_number_seq"
            ),
        ),
        migrations.RunPython(
            populate_record_numbers,
            reverse_record_numbers,
        ),
    ]
