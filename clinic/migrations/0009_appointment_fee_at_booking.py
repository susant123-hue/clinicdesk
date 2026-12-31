from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("clinic", "0008_appointment_fee_at_booking_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="appointment",
            name="fee_at_booking",
            field=models.DecimalField(
                max_digits=7,
                decimal_places=2,
                null=True,
                blank=True,
            ),
        ),
    ]