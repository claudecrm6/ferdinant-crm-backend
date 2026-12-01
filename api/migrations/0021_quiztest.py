from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0020_course_teacher_percent'),
    ]

    operations = [
        migrations.CreateModel(
            name='QuizTest',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=200)),
                ('type', models.CharField(blank=True, default='', max_length=10)),
                ('time_per_question', models.IntegerField(default=30)),
                ('max_wrong', models.IntegerField(default=3)),
                ('pass_score', models.IntegerField(default=0)),
                ('questions', models.JSONField(blank=True, default=list)),
                ('student_ids', models.JSONField(blank=True, default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='quiz_tests', to='api.crmuser')),
            ],
        ),
    ]
