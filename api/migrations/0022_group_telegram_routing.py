from django.db import migrations, models


# Guruh Telegram maydonlari. Ba'zi bazalarda ustunlar oldin qo'shilib, migratsiya
# yozuvi saqlanmagan bo'lishi mumkin — shuning uchun faqat yo'q ustunlar qo'shiladi.
NEW_GROUP_FIELDS = [
    ('telegram_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_thread_id', lambda: models.IntegerField(blank=True, null=True)),
    ('telegram_payment_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_payment_thread_id', lambda: models.IntegerField(blank=True, null=True)),
]


def add_missing_group_columns(apps, schema_editor):
    Group = apps.get_model('api', 'Group')
    table = Group._meta.db_table
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        existing = {
            col.name for col in connection.introspection.get_table_description(cursor, table)
        }
    for name, make_field in NEW_GROUP_FIELDS:
        if name in existing:
            continue
        field = make_field()
        field.set_attributes_from_name(name)
        schema_editor.add_field(Group, field)


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0021_quiztest'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(
                    model_name='group',
                    name=name,
                    field=make_field(),
                )
                for name, make_field in NEW_GROUP_FIELDS
            ],
            database_operations=[
                migrations.RunPython(
                    add_missing_group_columns,
                    reverse_code=migrations.RunPython.noop,
                ),
            ],
        ),
    ]
