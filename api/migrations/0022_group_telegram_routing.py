from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0021_quiztest'),
    ]

    operations = [
        migrations.AddField(
            model_name='group',
            name='telegram_chat_id',
            field=models.CharField(blank=True, default='', max_length=32),
        ),
        migrations.AddField(
            model_name='group',
            name='telegram_thread_id',
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='group',
            name='telegram_payment_chat_id',
            field=models.CharField(blank=True, default='', max_length=32),
        ),
        migrations.AddField(
            model_name='group',
            name='telegram_payment_thread_id',
            field=models.IntegerField(blank=True, null=True),
        ),
    ]
