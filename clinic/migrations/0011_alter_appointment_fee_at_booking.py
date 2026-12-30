from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("clinic", "0010_populate_appointment_fees"),
    ]

    operations = [
        migrations.AlterField(
            model_name="appointment",
            name="fee_at_booking",
            field=models.DecimalField(
                max_digits=7,
                decimal_places=2,
            ),
        ),
    ]