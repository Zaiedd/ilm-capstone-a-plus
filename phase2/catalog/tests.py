"""Tests for the catalog: models, search, enrolment, lessons, quiz and 404."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import Enrollment, LessonProgress, QuizAttempt

from .models import Choice, Course, Lesson, Question

User = get_user_model()


class CatalogTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="learner@example.com",
            email="learner@example.com",
            password="Str0ngPass!23",
        )
        cls.course = Course.objects.create(
            slug="python-test",
            title="Python Test Course",
            subtitle="A short test course.",
            category=Course.Category.PROGRAMMING,
            level=Course.Level.BEGINNER,
            description="Learn enough Python to pass this test.",
            outcomes="Write a loop\nRead an error",
            hours=4,
            instructor="Hana Adel",
            rating="4.9",
            learners=0,
            featured=True,
        )
        cls.lesson_one = Lesson.objects.create(
            course=cls.course, position=1, title="First lesson", minutes=8
        )
        cls.lesson_two = Lesson.objects.create(
            course=cls.course, position=2, title="Second lesson", minutes=10
        )
        cls.question_one = Question.objects.create(
            course=cls.course, position=1, text="What assigns a value?"
        )
        cls.correct_one = Choice.objects.create(
            question=cls.question_one, text="=", is_correct=True
        )
        Choice.objects.create(question=cls.question_one, text="==", is_correct=False)
        cls.question_two = Question.objects.create(
            course=cls.course, position=2, text="Which one repeats code?"
        )
        Choice.objects.create(question=cls.question_two, text="if", is_correct=False)
        cls.correct_two = Choice.objects.create(
            question=cls.question_two, text="for", is_correct=True
        )

        cls.other = Course.objects.create(
            slug="algebra-test",
            title="Algebra Test Course",
            category=Course.Category.MATHEMATICS,
            level=Course.Level.INTERMEDIATE,
            description="Equations without fear.",
            instructor="Omar Magdy",
        )


class CourseModelTests(CatalogTestBase):
    def test_course_helpers_and_relations(self):
        self.assertEqual(str(self.course), "Python Test Course")
        self.assertEqual(self.course.get_absolute_url(), "/courses/python-test/")
        self.assertEqual(self.course.lesson_count, 2)
        self.assertEqual(self.course.total_minutes, 18)
        self.assertEqual(self.course.outcome_list, ["Write a loop", "Read an error"])
        self.assertEqual(str(self.lesson_one), "Python Test Course · 1. First lesson")


class CatalogViewTests(CatalogTestBase):
    def test_home_lists_featured_courses(self):
        self.other.is_published = False
        self.other.save()
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Python Test Course")
        self.assertNotContains(response, "Algebra Test Course")

    def test_catalog_hides_unpublished_courses(self):
        self.other.is_published = False
        self.other.save()
        response = self.client.get(reverse("course_list"))
        self.assertContains(response, "Python Test Course")
        self.assertNotContains(response, "Algebra Test Course")
        self.assertEqual(self.client.get("/courses/algebra-test/").status_code, 404)

    def test_search_and_filters_are_server_side(self):
        response = self.client.get(reverse("course_list"), {"q": "Omar"})
        self.assertContains(response, "Algebra Test Course")
        self.assertNotContains(response, "Python Test Course")

        response = self.client.get(reverse("course_list"), {"q": "nothing-matches"})
        self.assertContains(response, "No courses match those filters")

        response = self.client.get(
            reverse("course_list"), {"category": "mathematics"}
        )
        self.assertContains(response, "Algebra Test Course")
        self.assertNotContains(response, "Python Test Course")

        response = self.client.get(reverse("course_list"), {"level": "beginner"})
        self.assertContains(response, "Python Test Course")
        self.assertNotContains(response, "Algebra Test Course")

    def test_course_detail_shows_lessons_and_quiz(self):
        response = self.client.get(self.course.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "First lesson")
        self.assertContains(response, "What assigns a value?")
        self.assertContains(response, "Sign in to enroll")


class LearningFlowTests(CatalogTestBase):
    def setUp(self):
        self.client.force_login(self.user)

    def test_enrolling_creates_one_enrollment(self):
        url = reverse("enroll", args=[self.course.slug])
        response = self.client.post(url)
        self.assertRedirects(
            response, self.course.get_absolute_url() + "#lessons"
        )
        self.assertTrue(
            Enrollment.objects.filter(user=self.user, course=self.course).exists()
        )
        self.course.refresh_from_db()
        self.assertEqual(self.course.learners, 1)

        self.client.post(url)
        self.assertEqual(
            Enrollment.objects.filter(user=self.user, course=self.course).count(), 1
        )
        self.course.refresh_from_db()
        self.assertEqual(self.course.learners, 1)

    def test_toggle_lesson_adds_then_removes_progress(self):
        url = reverse("toggle_lesson", args=[self.course.slug, self.lesson_one.id])
        self.client.post(url)
        enrollment = Enrollment.objects.get(user=self.user, course=self.course)
        self.assertTrue(
            LessonProgress.objects.filter(
                enrollment=enrollment, lesson=self.lesson_one
            ).exists()
        )

        self.client.post(url)
        self.assertFalse(
            LessonProgress.objects.filter(
                enrollment=enrollment, lesson=self.lesson_one
            ).exists()
        )

    def test_quiz_scores_and_saves_attempt(self):
        response = self.client.post(
            reverse("submit_quiz", args=[self.course.slug]),
            {
                f"question_{self.question_one.id}": self.correct_one.id,
                f"question_{self.question_two.id}": Choice.objects.filter(
                    question=self.question_two, is_correct=False
                )
                .first()
                .id,
            },
        )
        self.assertEqual(response.status_code, 302)
        attempt = QuizAttempt.objects.get()
        self.assertEqual(attempt.score, 1)
        self.assertEqual(attempt.total, 2)
        self.assertEqual(attempt.percent, 50)

    def test_get_requests_do_not_change_progress(self):
        response = self.client.get(
            reverse("toggle_lesson", args=[self.course.slug, self.lesson_one.id])
        )
        self.assertEqual(response.status_code, 405)
        self.assertFalse(LessonProgress.objects.exists())


class CustomNotFoundTests(TestCase):
    @override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"])
    def test_custom_404_page_renders(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "This page took a different course.", status_code=404)
