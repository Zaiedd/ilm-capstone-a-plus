"""Tests for sign up, roles, dashboard and staff course CRUD."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import Course, Lesson

from .models import Enrollment, LessonProgress, Profile, QuizAttempt

User = get_user_model()


class SignUpTests(TestCase):
    def valid_payload(self, **overrides):
        payload = {
            "full_name": "Mona Ali",
            "email": "mona@example.com",
            "weekly_goal": 6,
            "password1": "Learn1234",
            "password2": "Learn1234",
            "terms": "on",
        }
        payload.update(overrides)
        return payload

    def test_sign_up_creates_user_profile_and_logs_in(self):
        response = self.client.post(reverse("signup"), self.valid_payload())
        self.assertRedirects(response, reverse("dashboard"))

        user = User.objects.get(username="mona@example.com")
        self.assertEqual(user.email, "mona@example.com")
        self.assertEqual(user.first_name, "Mona")
        self.assertEqual(user.profile.weekly_goal, 6)
        self.assertEqual(user.profile.role, Profile.Role.LEARNER)
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.id)

    def test_sign_up_rejects_duplicate_email(self):
        User.objects.create_user(username="mona@example.com", password="Learn1234")
        response = self.client.post(reverse("signup"), self.valid_payload())
        self.assertContains(response, "An account with this email already exists.")
        self.assertEqual(User.objects.filter(username="mona@example.com").count(), 1)

    def test_sign_up_validates_each_field(self):
        response = self.client.post(
            reverse("signup"),
            self.valid_payload(
                email="not-an-email",
                weekly_goal=99,
                password1="abcdefgh",
                password2="different1",
                terms="",
            ),
        )
        self.assertContains(response, "That does not look like an email address.")
        self.assertContains(response, "Choose 40 lessons per week or fewer.")
        self.assertContains(response, "Include at least one number.")
        self.assertContains(response, "The two passwords do not match.")
        self.assertContains(response, "Please accept the terms to continue.")
        self.assertFalse(User.objects.exists())

    def test_sign_up_rejects_short_password(self):
        response = self.client.post(
            reverse("signup"),
            self.valid_payload(password1="a1", password2="a1"),
        )
        self.assertContains(response, "Use at least 8 characters.")


class AuthAndDashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="nour@example.com",
            email="nour@example.com",
            password="Learn1234",
            first_name="Nour",
        )
        cls.staff = User.objects.create_user(
            username="staff@example.com",
            email="staff@example.com",
            password="Learn1234",
            is_staff=True,
        )
        cls.course = Course.objects.create(
            slug="python-test",
            title="Python Test Course",
            category=Course.Category.PROGRAMMING,
            level=Course.Level.BEGINNER,
            description="A test course.",
            instructor="Hana Adel",
        )
        cls.lesson = Lesson.objects.create(
            course=cls.course, position=1, title="First lesson", minutes=8
        )

    def test_profile_created_for_every_user_with_role(self):
        self.assertEqual(self.user.profile.role, Profile.Role.LEARNER)
        self.assertEqual(self.staff.profile.role, Profile.Role.STAFF)
        self.assertTrue(self.staff.profile.is_staff)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_dashboard_shows_progress_and_best_score(self):
        self.client.force_login(self.user)
        enrollment = Enrollment.objects.create(user=self.user, course=self.course)
        LessonProgress.objects.create(enrollment=enrollment, lesson=self.lesson)
        QuizAttempt.objects.create(enrollment=enrollment, score=2, total=3)

        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Welcome back, Nour")
        self.assertContains(response, "Python Test Course")
        self.assertEqual(response.context["overall"], 100)
        self.assertEqual(response.context["average_score"], 67)

    def test_login_and_logout(self):
        response = self.client.post(
            reverse("login"),
            {"username": "nour@example.com", "password": "Learn1234"},
        )
        self.assertRedirects(response, reverse("dashboard"))

        response = self.client.post(reverse("logout"))
        self.assertRedirects(response, reverse("home"))
        self.assertNotIn("_auth_user_id", self.client.session)


class RoleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(
            username="learner@example.com",
            email="learner@example.com",
            password="Learn1234",
        )
        cls.staff = User.objects.create_user(
            username="staff@example.com",
            email="staff@example.com",
            password="Learn1234",
            is_staff=True,
        )
        cls.course = Course.objects.create(
            slug="python-test",
            title="Python Test Course",
            category=Course.Category.PROGRAMMING,
            level=Course.Level.BEGINNER,
            description="A test course.",
            instructor="Hana Adel",
        )

    def test_learner_cannot_open_staff_pages(self):
        self.client.force_login(self.learner)
        response = self.client.get(reverse("course_create"))
        self.assertRedirects(response, reverse("dashboard"))
        messages = [str(message) for message in response.wsgi_request._messages]
        self.assertIn("only available to staff accounts", " ".join(messages))

    def test_anonymous_is_sent_to_login_for_staff_pages(self):
        response = self.client.get(reverse("course_create"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_staff_can_create_edit_and_delete_a_course(self):
        self.client.force_login(self.staff)
        payload = {
            "title": "New Staff Course",
            "slug": "new-staff-course",
            "subtitle": "Made in a test.",
            "category": Course.Category.DESIGN,
            "level": Course.Level.BEGINNER,
            "description": "Created through the staff form.",
            "outcomes": "One\nTwo",
            "hours": 3,
            "instructor": "Staff Teacher",
            "instructor_role": "Coach",
            "rating": "4.5",
            "learners": 0,
            "cover": "images/cover-design.svg",
            "is_published": "on",
        }
        response = self.client.post(reverse("course_create"), payload)
        self.assertEqual(response.status_code, 302)
        course = Course.objects.get(slug="new-staff-course")
        self.assertEqual(course.created_by, self.staff)

        payload["title"] = "Edited Staff Course"
        response = self.client.post(
            reverse("course_update", args=[course.slug]), payload
        )
        self.assertEqual(response.status_code, 302)
        course.refresh_from_db()
        self.assertEqual(course.title, "Edited Staff Course")

        response = self.client.post(reverse("course_delete", args=[course.slug]))
        self.assertRedirects(response, reverse("course_list"))
        self.assertFalse(Course.objects.filter(slug="new-staff-course").exists())

    def test_staff_form_shows_validation_errors(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("course_create"), {"title": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required.")
        self.assertFalse(Course.objects.filter(title="").exists())
