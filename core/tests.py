from decimal import Decimal
from datetime import timedelta
from django.test import TestCase
from django.utils import timezone
from django.core.management import call_command
from core.models import CustomUser, OlympiadEvent, Inscription, Exam, Result, School
from core.services import apply_cutoff_with_ties


class FolioGenerationTestCase(TestCase):
    def setUp(self):
        self.event_2026 = OlympiadEvent.objects.create(name="OMM Oaxaca 2026", year=2026)
        self.event_2027 = OlympiadEvent.objects.create(name="OMM Oaxaca 2027", year=2027)
        self.student = CustomUser.objects.create_user(
            username="student_test",
            email="student@test.com",
            password="Password123!",
            role=CustomUser.ROLE_ESTUDIANTE
        )

    def test_folio_format_and_uniqueness(self):
        inscription_2026 = Inscription.objects.create(student=self.student, event=self.event_2026)
        self.assertTrue(inscription_2026.folio.startswith("OAX-26-"))
        self.assertEqual(len(inscription_2026.folio), 15) # OAX-26-XXXX-ABC = 3+1+2+1+4+1+3 = 15 chars

        inscription_2027 = Inscription.objects.create(student=self.student, event=self.event_2027)
        self.assertTrue(inscription_2027.folio.startswith("OAX-27-"))
        self.assertNotEqual(inscription_2026.folio, inscription_2027.folio)


class SmartCutoffTestCase(TestCase):
    def setUp(self):
        self.event = OlympiadEvent.objects.create(name="OMM Test", year=2026)
        self.exam = Exam.objects.create(event=self.event, name="Examen Estatal")

        # Create 12 students with scores
        # Scores: 100, 95, 90, 85, 80, 75, 70, 65, 60, 60, 60, 50
        # Spots 9, 10, 11 all have 60 pts. Target cutoff = 10.
        # Expectation: positions 1 to 11 qualify (11 total) because of tie at 60 pts.
        scores = [100, 95, 90, 85, 80, 75, 70, 65, 60, 60, 60, 50]
        for i, sc in enumerate(scores):
            u = CustomUser.objects.create_user(username=f"user_{i}", password="pwd")
            ins = Inscription.objects.create(student=u, event=self.event)
            Result.objects.create(inscription=ins, exam=self.exam, score=Decimal(sc))

    def test_cutoff_with_ties(self):
        res = apply_cutoff_with_ties(self.exam.id, target_cutoff_count=10)
        self.assertTrue(res['success'])
        self.assertEqual(res['qualified_count'], 11)
        self.assertEqual(res['cutoff_score'], 60.0)
        self.assertTrue(res['extended'])

        qualified_results = Result.objects.filter(exam=self.exam, is_qualified=True)
        self.assertEqual(qualified_results.count(), 11)

        disqualified_results = Result.objects.filter(exam=self.exam, is_qualified=False)
        self.assertEqual(disqualified_results.count(), 1)
        self.assertEqual(disqualified_results.first().score, Decimal(50))


class InactiveUserPurgeTestCase(TestCase):
    def setUp(self):
        two_years_and_a_day_ago = timezone.now() - timedelta(days=731)

        # Inactive Student
        self.inactive_student = CustomUser.objects.create_user(
            username="old_student", role=CustomUser.ROLE_ESTUDIANTE
        )
        self.inactive_student.date_joined = two_years_and_a_day_ago
        self.inactive_student.last_login = two_years_and_a_day_ago
        self.inactive_student.save()

        # Inactive Teacher
        self.inactive_teacher = CustomUser.objects.create_user(
            username="old_teacher", role=CustomUser.ROLE_MAESTRO
        )
        self.inactive_teacher.date_joined = two_years_and_a_day_ago
        self.inactive_teacher.last_login = None
        self.inactive_teacher.save()

        # Exempt Roles (Admin, Delegate, Coach)
        self.admin = CustomUser.objects.create_user(
            username="old_admin", role=CustomUser.ROLE_ADMINISTRADOR
        )
        self.admin.date_joined = two_years_and_a_day_ago
        self.admin.save()

        # Active Student
        self.active_student = CustomUser.objects.create_user(
            username="active_student", role=CustomUser.ROLE_ESTUDIANTE
        )

    def test_purge_inactive_users_command(self):
        call_command('purge_inactive_users')

        self.assertFalse(CustomUser.objects.filter(username="old_student").exists())
        self.assertFalse(CustomUser.objects.filter(username="old_teacher").exists())
        self.assertTrue(CustomUser.objects.filter(username="old_admin").exists())
        self.assertTrue(CustomUser.objects.filter(username="active_student").exists())


class RoleRestrictionTestCase(TestCase):
    def test_public_registration_restricts_roles(self):
        # Attempt to register Delegate via public endpoint
        response = self.client.post('/register/', {
            'username': 'fake_delegate',
            'email': 'del@test.com',
            'password': 'Password123!',
            'password_confirm': 'Password123!',
            'first_name': 'Fake',
            'last_name': 'Delegate',
            'role': CustomUser.ROLE_DELEGADO,
        })
        self.assertFalse(CustomUser.objects.filter(username='fake_delegate').exists())
