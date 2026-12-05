"""Accounts models: learner profiles, enrolment and progress."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import Course, Lesson


class Profile(models.Model):
    class Role(models.TextChoices):
        LEARNER = "learner", "Learner"
        STAFF = "staff", "Staff"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
        primary_key=True,
    )
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.LEARNER)
    weekly_goal = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(40)],
        help_text="Lessons the learner aims to finish each week (1 to 40).",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.get_username()} ({self.get_role_display()})"

    @property
    def is_staff(self):
        return self.role == self.Role.STAFF or self.user.is_staff


class Enrollment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "course"],
                name="unique_enrollment_per_user_and_course",
            )
        ]

    def __str__(self):
        return f"{self.user.get_username()} → {self.course.title}"

    @property
    def completed_lesson_ids(self):
        return set(self.progress.values_list("lesson_id", flat=True))

    @property
    def completed_count(self):
        return self.progress.count()

    @property
    def lesson_total(self):
        return self.course.lessons.count()

    @property
    def percent(self):
        total = self.lesson_total
        if not total:
            return 0
        return round(self.completed_count / total * 100)

    @property
    def best_attempt(self):
        return self.best_attempt_for(QuizAttempt.Kind.QUIZ)

    def best_attempt_for(self, kind):
        return self.attempts.filter(kind=kind).order_by("-score", "-created_at").first()


class LessonProgress(models.Model):
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="progress",
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="progress",
    )
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed_at"]
        verbose_name_plural = "lesson progress"
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "lesson"],
                name="unique_progress_per_enrollment_and_lesson",
            )
        ]

    def __str__(self):
        return f"{self.enrollment.user.get_username()} completed {self.lesson.title}"


class QuizAttempt(models.Model):
    class Kind(models.TextChoices):
        QUIZ = "quiz", "Quick quiz"
        FINAL_EXAM = "final_exam", "Final exam"

    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    kind = models.CharField(
        max_length=12,
        choices=Kind.choices,
        default=Kind.QUIZ,
    )
    score = models.PositiveSmallIntegerField(default=0)
    total = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.enrollment.course.title}: {self.get_kind_display()} {self.score}/{self.total}"

    @property
    def percent(self):
        if not self.total:
            return 0
        return round(self.score / self.total * 100)
