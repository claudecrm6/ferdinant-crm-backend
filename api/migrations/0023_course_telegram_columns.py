from django.db import migrations, models


# Kursdagi qarzdorlik Telegram maydonlari. 0022 bazada oldingi versiya bilan qayd
# etilgan bo'lishi mumkin, shuning uchun ustunlar shu yerda kafolatlanadi.
COURSE_FIELDS = [
    ('telegram_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_thread_id', lambda: models.IntegerField(blank=True, null=True)),
    ('telegram_payment_chat_id', lambda: models.CharField(blank=True, default='', max_length=32)),
    ('telegram_payment_thread_id', lambda: models.IntegerField(blank=True, null=True)),
]

# Guruhdagi eski Telegram ustunlari (modelda yo'q) — bazada qolgan bo'lsa olib tashlanadi.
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


def sync_telegram_columns(apps, schema_editor):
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
        ('api', '0022_group_telegram_routing'),
    ]

    operations = [
        migrations.RunPython(sync_telegram_columns, reverse_code=migrations.RunPython.noop),
    ]
