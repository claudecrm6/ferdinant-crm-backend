import django.core.validators
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0019_payment_stage_status'),
    ]

    operations = [
        migrations.AddField(
            model_name='course',
            name='teacher_percent',
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal('0'),
                max_digits=5,
                validators=[
                    django.core.validators.MinValueValidator(0),
                    django.core.validators.MaxValueValidator(100),
                ],
            ),
        ),
    ]
