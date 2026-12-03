from rest_framework import serializers
from .models import Group, Course, Student, Payment, Trash, CRMUser, CRMSession


def _normalize_telegram_chat_id(value):
    """
    "-1004375592106" yoki "4375592106" (-100 avtomatik qo'shiladi).
    Bo'sh qiymat — umumiy manzil ishlatiladi.
    """
    import re
    value = (value or '').strip()
    if not value:
        return ''
    if not re.fullmatch(r'-?\d+', value):
        raise serializers.ValidationError(
            "Telegram ID faqat raqamlardan iborat bo'lishi kerak (masalan -1004375592106)."
        )
    if not value.startswith('-'):
        value = '-100' + value
    return value


class GroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = Group
        fields = '__all__'


class CourseSerializer(serializers.ModelSerializer):
    # 0–100 oralig'ida tekshiriladi; JSON'da string emas, son sifatida qaytadi.
    teacher_percent = serializers.DecimalField(
        max_digits=5,
        decimal_places=2,
        min_value=0,
        max_value=100,
        required=False,
        coerce_to_string=False,
    )

    class Meta:
        model = Course
        fields = '__all__'

    def validate_telegram_chat_id(self, value):
        return _normalize_telegram_chat_id(value)

    def validate_telegram_payment_chat_id(self, value):
        return _normalize_telegram_chat_id(value)



class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = '__all__'


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = '__all__'
        read_only_fields = ['owner', 'status']


class TrashSerializer(serializers.ModelSerializer):
    class Meta:
        model = Trash
        fields = '__all__'


class CRMUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CRMUser
        fields = ['id', 'username', 'name', 'phone', 'address', 'avatar', 'created_at']