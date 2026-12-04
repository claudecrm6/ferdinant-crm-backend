"""
Testga kirish uchun majburiy to'lov tekshiruvi (BACKEND).

Qoidalar (to'lov bosqichi — Payment.stage — bo'yicha):
- Hech qanday to'lov yo'q (joriy oy)      : testga kirish YO'Q (oraliq ham, yakuniy ham).
- Oraliq test  : joriy oy uchun "oraliq" bosqichidagi to'lov qilingan bo'lishi shart.
                 To'lov qisman bo'lishi mumkin — shu o'zi kifoya.
- Yakuniy test : joriy oy uchun "yakuniy" bosqichidagi to'lov qilingan bo'lishi shart.
- Turi tanlanmagan test (test_type="") oraliq qoidasi bo'yicha tekshiriladi.

Tekshiruv faqat Student maydonlariga (paid_amount/debt_amount) tayanmaydi: ular
frontend tomonidan yoziladi. Haqiqiy holat Payment yozuvlari bilan solishtiriladi.
"""
from django.core import signing
from django.utils import timezone

from .models import Payment

MONTHS_UZ = [
    "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
    "Iyul", "Avgust", "Sentyabr", "Oktyabr", "Noyabr", "Dekabr",
]

TEST_TYPE_ORALIQ = "oraliq"
TEST_TYPE_YAKUNIY = "yakuniy"
VALID_TEST_TYPES = ("", TEST_TYPE_ORALIQ, TEST_TYPE_YAKUNIY)

PAYMENT_RULE_STAGE = "stage"
PAYMENT_RULE_COUNT = "count"
# 'count' qoidasida talab qilinadigan to'lovlar soni (umumiy, oy cheklovisiz)
COUNT_REQUIRED = {TEST_TYPE_ORALIQ: 1, TEST_TYPE_YAKUNIY: 2}

ACCESS_TOKEN_SALT = "quiz-access"
ACCESS_TOKEN_MAX_AGE = 2 * 60 * 60  # 2 soat


def _fmt(n):
    return f"{int(n):,}".replace(",", " ")


def _effective_stage(payment):
    # Eski (bosqichsiz) yozuvlar oraliq deb hisoblanadi.
    return payment.stage or TEST_TYPE_ORALIQ


def _evaluate_count_rule(student, test_type):
    """
    'count' qoidasi: oraliq — kamida 1 ta to'lov, yakuniy — kamida 2 ta to'lov.
    To'lovlar umumiy sanaladi (oy cheklovisiz).
    """
    from django.db.models import Sum

    kind = TEST_TYPE_YAKUNIY if test_type == TEST_TYPE_YAKUNIY else TEST_TYPE_ORALIQ
    required = COUNT_REQUIRED[kind]
    payments = Payment.objects.filter(student=student, amount__gt=0)
    count = payments.count()
    paid = int(payments.aggregate(total=Sum('amount'))['total'] or 0)
    obligation = int(student.original_debt or 0)

    details = {
        "student": student.name,
        "required_payments": required,
        "payments_count": count,
        "paid_amount": paid,
        "required_amount": obligation,
        "debt_amount": max(0, obligation - paid),
        "test_type": kind,
        "payment_rule": PAYMENT_RULE_COUNT,
    }
    kind_label = "Yakuniy" if kind == TEST_TYPE_YAKUNIY else "Oraliq"
    if count >= required:
        return {
            "allowed": True,
            "code": "ok",
            "message": f"{kind_label} testga kirish tasdiqlandi.",
            "details": details,
        }
    return {
        "allowed": False,
        "code": "payments_required",
        "message": f"{kind_label} testga kirish uchun kamida {required} ta to'lov qilingan "
                   f"bo'lishi kerak. Hozircha {count} ta to'lov qayd etilgan.",
        "details": details,
    }


def evaluate_access(student, test_type, payment_rule=PAYMENT_RULE_STAGE):
    """
    O'quvchining testga kirish huquqini tekshiradi.

    Qaytaradi: dict(allowed, code, message, details)
    """
    test_type = test_type or TEST_TYPE_ORALIQ  # turi yo'q bo'lsa oraliq qoidasi
    if payment_rule == PAYMENT_RULE_COUNT:
        return _evaluate_count_rule(student, test_type)
    now = timezone.localtime()
    month_name = MONTHS_UZ[now.month - 1]
    year = now.year

    obligation = int(student.original_debt or 0)
    payments = list(
        Payment.objects.filter(student=student, month=month_name, year=year).order_by("id")
    )
    paid_real = int(sum(p.amount for p in payments))
    stages_paid = {_effective_stage(p) for p in payments}
    debt = max(0, obligation - paid_real)

    details = {
        "student": student.name,
        "month": month_name,
        "year": year,
        "required_amount": obligation,
        "paid_amount": paid_real,
        "debt_amount": debt,
        "payments_count": len(payments),
        "paid_stages": sorted(stages_paid),
        "test_type": test_type,
    }

    def deny(code, message):
        return {"allowed": False, "code": code, "message": message, "details": details}

    # --- Umuman to'lov qilinmagan: na oraliq, na yakuniy testga kirish mumkin ---
    if not payments:
        return deny(
            "no_payment",
            f"{month_name} oyi uchun hali to'lov qilinmagan. Testga kirish uchun avval "
            "oraliq yoki yakuniy to'lovni amalga oshiring.",
        )

    # --- Yakuniy test: yakuniy bosqichdagi to'lov bo'lishi shart ---
    if test_type == TEST_TYPE_YAKUNIY:
        if TEST_TYPE_YAKUNIY not in stages_paid:
            return deny(
                "yakuniy_payment_required",
                f"Yakuniy testga kirish uchun {month_name} oyi bo'yicha yakuniy to'lov "
                f"qilingan bo'lishi shart. Hozircha faqat oraliq to'lov qayd etilgan "
                f"({_fmt(paid_real)} so'm).",
            )
        return {
            "allowed": True,
            "code": "ok",
            "message": "Yakuniy to'lov tasdiqlandi, testga kirish mumkin.",
            "details": details,
        }

    # --- Oraliq test: oraliq bosqichdagi to'lov bo'lishi shart (qisman ham bo'ladi) ---
    if TEST_TYPE_ORALIQ not in stages_paid:
        return deny(
            "oraliq_payment_required",
            f"Oraliq testga kirish uchun {month_name} oyi bo'yicha oraliq to'lov qilingan "
            "bo'lishi shart. Hozircha oraliq to'lov qayd etilmagan.",
        )

    return {
        "allowed": True,
        "code": "ok",
        "message": "Oraliq to'lov tasdiqlandi, testga kirish mumkin.",
        "details": details,
    }


# ===================== KIRISH TOKENI =====================
def make_access_token(student, test_type, user, payment_rule=PAYMENT_RULE_STAGE):
    payload = {
        "s": student.id,
        "t": test_type or "",
        "r": payment_rule or PAYMENT_RULE_STAGE,
        "u": user.id if user else None,
    }
    return signing.dumps(payload, salt=ACCESS_TOKEN_SALT)


def read_access_token(token):
    """Token to'g'ri va muddati o'tmagan bo'lsa payload, aks holda None."""
    if not token or not isinstance(token, str):
        return None
    try:
        return signing.loads(token, salt=ACCESS_TOKEN_SALT, max_age=ACCESS_TOKEN_MAX_AGE)
    except signing.BadSignature:  # SignatureExpired ham shundan meros
        return None
