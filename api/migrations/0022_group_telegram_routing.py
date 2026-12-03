from django.db import migrations, models


# Telegram manzili kursga ko'chirildi (qarzdorlik eslatmasi uchun).
COURSE_FIELDS = [
    ('telegram_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_thread_id', lambda: models.IntegerField(blank=True, null=True)),
]

# Guruhdagi eski Telegram ustunlari. Ba'zi bazalarda ular qolib ketgan bo'lishi
# mumkin (migratsiya yozuvisiz) — modelda yo'q, shuning uchun olib tashlanadi.
OLD_GROUP_FIELDS = [
    ('telegram_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_thread_id', lambda: models.IntegerField(blank=True, null=True)),
    ('telegram_payment_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_payment_thread_id', lambda: models.IntegerField(blank=True, null=True)),
]


def _existing_columns(schema_editor, table):
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        return {col.name for col in connection.introspection.get_table_description(cursor, table)}


def move_telegram_fields(apps, schema_editor):
    Course = apps.get_model('api', 'Course')
    existing = _existing_columns(schema_editor, Course._meta.db_table)
    for name, make_field in COURSE_FIELDS:
        if name in existing:
            continue
        field = make_field()
        field.set_attributes_from_name(name)
        schema_editor.add_field(Course, field)

    Group = apps.get_model('api', 'Group')
    existing = _existing_columns(schema_editor, Group._meta.db_table)
    for name, make_field in OLD_GROUP_FIELDS:
        if name not in existing:
            continue
        field = make_field()
        field.set_attributes_from_name(name)
        schema_editor.remove_field(Group, field)


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0021_quiztest'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AddField(model_name='course', name=name, field=make_field())
                for name, make_field in COURSE_FIELDS
            ],
            database_operations=[
                migrations.RunPython(move_telegram_fields, reverse_code=migrations.RunPython.noop),
            ],
        ),
    ]
