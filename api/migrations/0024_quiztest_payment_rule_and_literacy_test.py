from django.db import migrations, models


TEST_NAME = 'Kompyuter Savodxonligi (oraliq)'

# (savol, [variantlar], to'g'ri javob)
QUESTIONS = [
    ("Ctrl + P tezkor tugmasi nima uchun ishlatiladi?",
     ["Saqlaydi", "Yangi hujjat ochadi", "Chop etadi", "Faylni yopadi"], "Chop etadi"),
    ("Enter tugmasi Word dasturida nima uchun ishlatiladi?",
     ["Hujjatni saqlash uchun", "Keyingi qatorga tushish (yangi paragraf yaratish) uchun",
      "Matnni tagiga chizish uchun", "Nusxa olish uchun"],
     "Keyingi qatorga tushish (yangi paragraf yaratish) uchun"),
    ("Ctrl + I tezkor tugmasi nima uchun ishlatiladi?",
     ["Qalinlashtiradi", "Kursiv yozadi", "Tagiga chizadi", "O'chiradi"], "Kursiv yozadi"),
    ("PowerPoint dasturi nima?",
     ["Matn yozish va tahrirlash uchun dastur", "Hisob-kitob ishlari uchun dastur",
      "Taqdimot tayyorlash uchun dastur", "Video montaj qilish uchun dastur"],
     "Taqdimot tayyorlash uchun dastur"),
    ("Alt + Shift tezkor tugmasi nima uchun ishlatiladi?",
     ["Matnni ajratib oladi", "Yozuv tilini o'zgartiradi", "Dasturni yopadi", "Ekranni o'chiradi"],
     "Yozuv tilini o'zgartiradi"),
    ("Ctrl + Z tezkor tugmasi nima uchun ishlatiladi?",
     ["Matnni qalinlashtiradi", "Qilingan ishni ortga qaytaradi", "Hujjatni yopadi",
      "Matnni kursiv qiladi"], "Qilingan ishni ortga qaytaradi"),
    ("Tab tugmasi Word dasturida qanday ishlatiladi?",
     ["Hujjatni saqlash uchun", "Yangi sahifa qo'shish uchun",
      "Matnni surish va jadvalda yangi katakka o'tish uchun"],
     "Matnni surish va jadvalda yangi katakka o'tish uchun"),
    ("Ctrl + U tezkor tugmasi nima uchun ishlatiladi?",
     ["Qalinlashtiradi", "Kursiv qiladi", "Tagiga chizadi"], "Tagiga chizadi"),
    ("Ctrl + N tezkor tugmasi nima uchun ishlatiladi?",
     ["Saqlaydi", "Yopadi", "Yangi hujjat ochadi", "Nusxa oladi"], "Yangi hujjat ochadi"),
    ("Ctrl + C tezkor tugmasi nima uchun ishlatiladi?",
     ["Matnni qirqib tashlaydi", "Nusxani joylashtiradi", "Matndan nusxa ko'chiradi",
      "Matnni o'chiradi"], "Matndan nusxa ko'chiradi"),
    ("Ctrl + X tezkor tugmasi nima uchun ishlatiladi?",
     ["Faqat nusxa oladi", "Matndan nusxa oladi va uni qirqib tashlaydi",
      "Nusxani joylashtiradi", "Ishni ortga qaytaradi"],
     "Matndan nusxa oladi va uni qirqib tashlaydi"),
    ("Excel dasturi nima?",
     ["Matn yozish va tahrirlash uchun dastur",
      "Hisob-kitob ishlari va elektron jadvallar bilan ishlash uchun dastur",
      "Internet brauzer dasturi", "Taqdimot tayyorlash uchun dastur"],
     "Hisob-kitob ishlari va elektron jadvallar bilan ishlash uchun dastur"),
    ("Caps Lock tugmasi qanday vazifa bajaradi?",
     ["Raqamlarni kiritish rejimini o'zgartiradi",
      "Katta va kichik harflar rejimini yoqadi/o'chiradi", "Klaviaturani qulflaydi",
      "Til almashtiradi"], "Katta va kichik harflar rejimini yoqadi/o'chiradi"),
    ("Ctrl + Y tezkor tugmasi qanday vazifa bajaradi?",
     ["Matnni tagiga chizadi", "Hujjatni saqlaydi", "Yangi sahifa qo'shadi",
      "Bekor qilingan ishni qaytaradi"], "Bekor qilingan ishni qaytaradi"),
    ("Ctrl + A tezkor tugmasi nima uchun ishlatiladi?",
     ["Hujjatni saqlaydi", "Yangi hujjat ochadi", "Nusxa oladi",
      "Matnning hammasini belgilaydi"], "Matnning hammasini belgilaydi"),
    ("Ctrl + V tezkor tugmasi nima uchun ishlatiladi?",
     ["Matndan nusxa oladi", "Matnni qirqib tashlaydi",
      "Ko'chirib olingan matnni joylashtiradi"], "Ko'chirib olingan matnni joylashtiradi"),
    ("Shift + harf tugmasi nima uchun ishlatiladi?",
     ["Barcha harflarni katta qiladi", "Tilni almashtiradi",
      "Bir martalik katta harf yozadi", "Matnni belgilaydi"],
     "Bir martalik katta harf yozadi"),
    ("Word dasturi nima?",
     ["Elektron jadvallar bilan ishlash uchun dastur", "Taqdimot tayyorlash uchun dastur",
      "Rasmlar va fotosuratlarni tahrirlash dasturi",
      "Matn muharriri — matn yozish va tahrirlash imkonini beruvchi dastur"],
     "Matn muharriri — matn yozish va tahrirlash imkonini beruvchi dastur"),
    ("Ctrl + B tezkor tugmasi nima uchun ishlatiladi?",
     ["Yozuvni o'ng tarafga og'diradi", "Yozuvni qalinlashtiradi", "Yozuvni tagiga chizadi",
      "Rangini o'zgartiradi"], "Yozuvni qalinlashtiradi"),
    ("Ctrl + S tezkor tugmasi nima uchun ishlatiladi?",
     ["Matnni chop etadi", "Yangi hujjat ochadi", "Yozilgan matnni saqlaydi",
      "Matnni barchasini belgilaydi"], "Yozilgan matnni saqlaydi"),
]


def _question_dicts():
    return [{"question": q, "options": opts, "answer": ans} for q, opts, ans in QUESTIONS]


def seed_literacy_test(apps, schema_editor):
    QuizTest = apps.get_model('api', 'QuizTest')
    if QuizTest.objects.filter(name=TEST_NAME, type='oraliq').exists():
        return
    QuizTest.objects.create(
        user=None,
        name=TEST_NAME,
        type='oraliq',
        time_per_question=30,
        max_wrong=3,
        pass_score=17,
        questions=_question_dicts(),
        student_ids=[],
        payment_rule='count',
    )


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0023_course_telegram_columns'),
    ]

    operations = [
        migrations.AddField(
            model_name='quiztest',
            name='payment_rule',
            field=models.CharField(default='stage', max_length=10),
        ),
        migrations.RunPython(seed_literacy_test, reverse_code=migrations.RunPython.noop),
    ]
