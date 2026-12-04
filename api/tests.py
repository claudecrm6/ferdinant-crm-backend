from unittest import mock

from django.test import TestCase, SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .models import CRMUser, CRMSession, Group, Student, Payment, QuizTest
from .test_access import MONTHS_UZ, evaluate_access, make_access_token


class TestAccessTests(TestCase):
    """Testga kirish uchun majburiy to'lov tekshiruvi (backend).

    Qoida: to'lov yo'q -> kirish yo'q; oraliq to'lov -> oraliq test;
    yakuniy to'lov -> yakuniy test.
    """

    def setUp(self):
        self.user = CRMUser.objects.create(username="teacher", password_hash="x")
        self.session = CRMSession.objects.create(user=self.user)
        self.other = CRMUser.objects.create(username="other", password_hash="x")
        self.group = Group.objects.create(user=self.user, name="G1", price=500000)
        now = timezone.localtime()
        self.month = MONTHS_UZ[now.month - 1]
        self.year = now.year
        self.student = Student.objects.create(
            name="Ali", group=self.group, original_debt=500000, paid_amount=0
        )
        self.client = APIClient()
        self.client.cookies["crm_session"] = self.session.token

    # --- yordamchi ---
    def pay(self, amount, stage=""):
        # Frontend kabi: Payment yozuvi + Student qarzi yangilanadi
        Payment.objects.create(
            owner=self.user, student=self.student, amount=amount,
            month=self.month, year=self.year, date="2026-01-01", stage=stage,
        )
        self.student.paid_amount += amount
        self.student.save()

    def check(self, test_type):
        return self.client.post(
            "/api/tests/check-access/",
            {"student_id": self.student.id, "test_type": test_type},
            format="json",
        )

    # --- to'lov umuman yo'q ---
    def test_nothing_paid_denies_oraliq(self):
        r = self.check("oraliq")
        self.assertEqual(r.status_code, 403)
        self.assertFalse(r.data["allowed"])
        self.assertEqual(r.data["code"], "no_payment")
        self.assertNotIn("access_token", r.data)

    def test_nothing_paid_denies_yakuniy(self):
        r = self.check("yakuniy")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "no_payment")

    def test_nothing_paid_denies_untyped(self):
        self.assertEqual(self.check("").status_code, 403)

    # --- oraliq ---
    def test_oraliq_allowed_after_partial_oraliq_payment(self):
        self.pay(200000, "oraliq")
        r = self.check("oraliq")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["allowed"])
        self.assertIn("access_token", r.data)

    def test_oraliq_allowed_after_full_oraliq_payment(self):
        self.pay(500000, "oraliq")
        self.assertEqual(self.check("oraliq").status_code, 200)

    def test_legacy_payment_without_stage_counts_as_oraliq(self):
        self.pay(100000, "")
        self.assertEqual(self.check("oraliq").status_code, 200)

    def test_untyped_test_uses_oraliq_rule(self):
        self.assertEqual(self.check("").status_code, 403)
        self.pay(200000, "oraliq")
        self.assertEqual(self.check("").status_code, 200)

    def test_oraliq_denied_when_only_yakuniy_paid(self):
        self.pay(300000, "yakuniy")
        r = self.check("oraliq")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "oraliq_payment_required")

    # --- yakuniy ---
    def test_yakuniy_denied_after_only_oraliq_payment(self):
        self.pay(200000, "oraliq")
        r = self.check("yakuniy")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "yakuniy_payment_required")

    def test_yakuniy_allowed_after_yakuniy_payment(self):
        self.pay(200000, "oraliq")
        self.pay(300000, "yakuniy")
        r = self.check("yakuniy")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["allowed"])

    def test_yakuniy_allowed_when_yakuniy_is_the_only_payment(self):
        self.pay(300000, "yakuniy")
        self.assertEqual(self.check("yakuniy").status_code, 200)

    # --- soxta holatga qarshi ---
    def test_forged_student_record_is_rejected(self):
        # Student maydonlari qo'lda to'liq qilingan, lekin to'lov yozuvi yo'q
        self.student.paid_amount = 500000
        self.student.save()
        self.assertEqual(self.student.debt_amount, 0)
        r = self.check("oraliq")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "no_payment")

    def test_previous_month_payment_does_not_count(self):
        Payment.objects.create(
            owner=self.user, student=self.student, amount=500000,
            month="Yanvar" if self.month != "Yanvar" else "Fevral",
            year=self.year, date="2026-01-01", stage="oraliq",
        )
        self.student.paid_amount = 500000
        self.student.save()
        self.assertEqual(self.check("oraliq").status_code, 403)

    # --- kirish huquqlari ---
    def test_requires_login(self):
        c = APIClient()
        r = c.post("/api/tests/check-access/", {"student_id": self.student.id}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_other_teachers_student_forbidden(self):
        s2 = CRMSession.objects.create(user=self.other)
        c = APIClient()
        c.cookies["crm_session"] = s2.token
        self.pay(500000, "oraliq")
        r = c.post("/api/tests/check-access/", {"student_id": self.student.id}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "forbidden")

    def test_bad_test_type(self):
        self.assertEqual(self.check("final").status_code, 400)

    # --- natija endpointi ---
    @mock.patch("api.views.telegram_service.send_to_admins", return_value=True)
    def test_quiz_result_requires_token(self, send):
        r = APIClient().post(
            "/api/telegram/send-quiz-result/",
            {"test_name": "T", "name": "Ali", "score": 5, "total": 10},
            format="json",
        )
        self.assertEqual(r.status_code, 403)
        send.assert_not_called()

    @mock.patch("api.views.telegram_service.send_to_admins", return_value=True)
    def test_quiz_result_rejects_forged_token(self, send):
        r = APIClient().post(
            "/api/telegram/send-quiz-result/",
            {"name": "Ali", "access_token": "fake"}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        send.assert_not_called()

    @mock.patch("api.views.telegram_service.send_to_admins", return_value=True)
    def test_quiz_result_accepted_with_valid_token(self, send):
        self.pay(500000, "oraliq")
        token = self.check("oraliq").data["access_token"]
        r = APIClient().post(
            "/api/telegram/send-quiz-result/",
            {"test_name": "T", "name": "Ali", "score": 5, "total": 10, "access_token": token},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        send.assert_called_once()

    @mock.patch("api.views.telegram_service.send_to_admins", return_value=True)
    def test_quiz_result_rechecks_payment_state(self, send):
        # Token olingan, keyin to'lov bekor qilingan (o'chirilgan) bo'lsa — rad etiladi
        self.pay(500000, "oraliq")
        token = self.check("oraliq").data["access_token"]
        Payment.objects.all().delete()
        r = APIClient().post(
            "/api/telegram/send-quiz-result/",
            {"name": "Ali", "access_token": token}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        send.assert_not_called()

    @mock.patch("api.views.telegram_service.send_to_admins", return_value=True)
    def test_oraliq_token_cannot_be_used_for_yakuniy(self, send):
        self.pay(500000, "oraliq")
        # yakuniy uchun token qo'lda yasalgan, lekin to'lov yetarli emas
        token = make_access_token(self.student, "yakuniy", self.user)
        r = APIClient().post(
            "/api/telegram/send-quiz-result/",
            {"name": "Ali", "access_token": token}, format="json",
        )
        self.assertEqual(r.status_code, 403)
        send.assert_not_called()


class CourseTeacherPercentTests(TestCase):
    """Kurs uchun o'qituvchi foizi: doimiy saqlanishi va 0–100 tekshiruvi."""

    def setUp(self):
        from .models import Course
        self.Course = Course
        self.user = CRMUser.objects.create(username="t1", password_hash="x")
        self.session = CRMSession.objects.create(user=self.user)
        self.client = APIClient()
        self.client.cookies["crm_session"] = self.session.token

    def create(self, **extra):
        return self.client.post(
            "/api/courses/", {"name": "Ingliz tili", "price": 500000, **extra}, format="json"
        )

    def test_default_percent_is_zero(self):
        r = self.create()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["teacher_percent"], 0)

    def test_percent_is_persisted_and_returned_as_number(self):
        r = self.create(teacher_percent=40.5)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["teacher_percent"], 40.5)
        got = self.client.get("/api/courses/")
        self.assertEqual(got.data[0]["teacher_percent"], 40.5)
        self.assertEqual(float(self.Course.objects.get().teacher_percent), 40.5)

    def test_boundaries_0_and_100_accepted(self):
        self.assertEqual(self.create(teacher_percent=0).status_code, 201)
        self.assertEqual(self.create(teacher_percent=100).status_code, 201)

    def test_out_of_range_rejected(self):
        for bad in (-1, -0.01, 100.01, 101, 1000):
            r = self.create(teacher_percent=bad)
            self.assertEqual(r.status_code, 400, bad)
            self.assertIn("teacher_percent", r.data)
        self.assertEqual(self.Course.objects.count(), 0)

    def test_non_numeric_rejected(self):
        self.assertEqual(self.create(teacher_percent="abc").status_code, 400)

    def test_edit_updates_percent_and_invalid_edit_keeps_old(self):
        cid = self.create(teacher_percent=30).data["id"]
        ok = self.client.put(
            f"/api/courses/{cid}/",
            {"name": "Ingliz tili", "price": 500000, "teacher_percent": 55}, format="json",
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(float(self.Course.objects.get(pk=cid).teacher_percent), 55.0)
        bad = self.client.put(
            f"/api/courses/{cid}/",
            {"name": "Ingliz tili", "price": 500000, "teacher_percent": 150}, format="json",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(float(self.Course.objects.get(pk=cid).teacher_percent), 55.0)

    def test_old_client_put_without_percent_does_not_reset_it(self):
        cid = self.create(teacher_percent=25).data["id"]
        r = self.client.put(
            f"/api/courses/{cid}/", {"name": "Yangi nom", "price": 600000}, format="json"
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(float(self.Course.objects.get(pk=cid).teacher_percent), 25.0)


class QuizTestStorageTests(TestCase):
    """Testlar serverda saqlanadi; foydalanuvchi faqat o'z testlarini ko'radi."""

    def setUp(self):
        self.user = CRMUser.objects.create(username="teacher2", password_hash="x")
        self.session = CRMSession.objects.create(user=self.user)
        self.other = CRMUser.objects.create(username="other2", password_hash="x")
        self.other_session = CRMSession.objects.create(user=self.other)
        self.client = APIClient()
        self.client.cookies["crm_session"] = self.session.token

    def payload(self, name="Yangi test"):
        return {
            "name": name,
            "type": "oraliq",
            "settings": {"timePerQuestion": 30, "maxWrong": 3, "passScore": 1},
            "questions": [{"question": "2+2?", "answer": "4", "options": ["3", "4"]}],
            "studentIds": [],
        }

    def test_created_test_is_listed(self):
        r = self.client.post("/api/quiz-tests/", self.payload(), format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["name"], "Yangi test")
        listed = self.client.get("/api/quiz-tests/").data
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["settings"]["passScore"], 1)

    def test_other_user_sees_shared_test(self):
        self.client.post("/api/quiz-tests/", self.payload(), format="json")
        c = APIClient()
        c.cookies["crm_session"] = self.other_session.token
        self.assertEqual(len(c.get("/api/quiz-tests/").data), 1)

    def test_update_and_delete(self):
        tid = self.client.post("/api/quiz-tests/", self.payload(), format="json").data["id"]
        r = self.client.put(f"/api/quiz-tests/{tid}/", self.payload("Tahrirlangan"), format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["name"], "Tahrirlangan")
        self.assertEqual(self.client.delete(f"/api/quiz-tests/{tid}/").status_code, 204)
        self.assertEqual(self.client.get("/api/quiz-tests/").data, [])

    def test_cannot_modify_other_users_test(self):
        tid = self.client.post("/api/quiz-tests/", self.payload(), format="json").data["id"]
        c = APIClient()
        c.cookies["crm_session"] = self.other_session.token
        self.assertEqual(c.delete(f"/api/quiz-tests/{tid}/").status_code, 403)

    def test_invalid_payload_rejected(self):
        bad = self.payload()
        bad["questions"] = []
        self.assertEqual(self.client.post("/api/quiz-tests/", bad, format="json").status_code, 400)

    def test_requires_login(self):
        self.assertEqual(APIClient().get("/api/quiz-tests/").status_code, 401)


class TelegramRoutingTests(SimpleTestCase):
    """Qarzdorlik manzili kursga qarab; to'lov cheklari doim umumiy manzilga."""

    COMMON = dict(
        TELEGRAM_GROUP_CHAT_ID='-1004375592106', TELEGRAM_DEBT_THREAD_ID=1,
        TELEGRAM_PAYMENT_CHAT_ID='-1004375592106', TELEGRAM_PAYMENT_THREAD_ID=365,
    )

    class _Course:
        def __init__(self, chat='', thread=None):
            self.telegram_chat_id = chat
            self.telegram_thread_id = thread

    @override_settings(**COMMON)
    def test_course_without_chat_uses_common_debt_target(self):
        from . import telegram_service as ts
        self.assertEqual(ts.debt_target_for_course(None), ('-1004375592106', None))
        self.assertEqual(ts.debt_target_for_course(self._Course()), ('-1004375592106', None))

    @override_settings(**COMMON)
    def test_course_with_chat_uses_its_debt_topic(self):
        from . import telegram_service as ts
        course = self._Course(chat='-1009999999999', thread=5)
        self.assertEqual(ts.debt_target_for_course(course), ('-1009999999999', 5))

    @override_settings(**COMMON)
    def test_payment_target_common_when_course_has_none(self):
        from . import telegram_service as ts
        self.assertEqual(ts.payment_target_for_course(None), ('-1004375592106', 365))
        self.assertEqual(ts.payment_target_for_course(self._Course()), ('-1004375592106', 365))

    @override_settings(**COMMON)
    def test_course_payment_chat_overrides_common(self):
        from . import telegram_service as ts
        course = self._Course()
        course.telegram_payment_chat_id = '-1008888888888'
        course.telegram_payment_thread_id = 3
        self.assertEqual(ts.payment_target_for_course(course), ('-1008888888888', 3))

    def test_unique_targets_keeps_order_and_drops_duplicates(self):
        from . import telegram_service as ts
        targets = [('-1', 5), ('-2', None), ('-1', 5), ('-3', 7)]
        self.assertEqual(ts._unique_targets(targets), [('-1', 5), ('-2', None), ('-3', 7)])


class QuizCountRuleTests(TestCase):
    """'count' qoidasi: oraliq — 1 ta to'lov, yakuniy — 2 ta to'lov (umumiy)."""

    def setUp(self):
        self.user = CRMUser.objects.create(username="teacher3", password_hash="x")
        self.session = CRMSession.objects.create(user=self.user)
        self.group = Group.objects.create(user=self.user, name="G3", price=500000)
        self.student = Student.objects.create(
            name="Vali", group=self.group, original_debt=500000, paid_amount=0
        )
        self.oraliq = QuizTest.objects.create(
            name="Savodxonlik oraliq", type="oraliq", payment_rule="count",
            questions=[{"question": "q", "answer": "a", "options": ["a", "b"]}],
        )
        self.yakuniy = QuizTest.objects.create(
            name="Savodxonlik yakuniy", type="yakuniy", payment_rule="count",
            questions=[{"question": "q", "answer": "a", "options": ["a", "b"]}],
        )
        self.client = APIClient()
        self.client.cookies["crm_session"] = self.session.token

    def pay(self, amount, month="Yanvar"):
        Payment.objects.create(
            owner=self.user, student=self.student, amount=amount,
            month=month, year=2026, date="2026-01-01", stage="",
        )

    def check(self, test):
        return self.client.post(
            "/api/tests/check-access/",
            {"student_id": self.student.id, "test_id": test.id},
            format="json",
        )

    def test_oraliq_denied_without_payment(self):
        r = self.check(self.oraliq)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "payments_required")

    def test_oraliq_allowed_with_one_payment(self):
        self.pay(100000)
        self.assertEqual(self.check(self.oraliq).status_code, 200)

    def test_yakuniy_denied_with_one_payment(self):
        self.pay(100000)
        r = self.check(self.yakuniy)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data["code"], "payments_required")

    def test_yakuniy_allowed_with_two_payments(self):
        self.pay(100000)
        self.pay(100000, month="Fevral")
        self.assertEqual(self.check(self.yakuniy).status_code, 200)

    def test_payments_count_across_months(self):
        # oy cheklovisiz: o'tgan oydagi to'lov ham sanaladi
        self.pay(100000, month="Dekabr")
        self.assertEqual(self.check(self.oraliq).status_code, 200)

    def test_test_id_overrides_client_type(self):
        # Mijoz test_type=oraliq yuborsa ham, serverdagi yakuniy test yakuniy qoidasida tekshiriladi
        self.pay(100000)
        r = self.client.post(
            "/api/tests/check-access/",
            {"student_id": self.student.id, "test_id": self.yakuniy.id, "test_type": "oraliq"},
            format="json",
        )
        self.assertEqual(r.status_code, 403)

    def test_unknown_test_id_returns_404(self):
        r = self.client.post(
            "/api/tests/check-access/",
            {"student_id": self.student.id, "test_id": 999999},
            format="json",
        )
        self.assertEqual(r.status_code, 404)
