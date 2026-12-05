"""Catalog models: courses, lessons and quizzes."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class Course(models.Model):
    class Category(models.TextChoices):
        PROGRAMMING = "programming", "Programming"
        MATHEMATICS = "mathematics", "Mathematics"
        LANGUAGES = "languages", "Languages"
        DATA = "data", "Data & AI"
        DESIGN = "design", "Design"
        WEB = "web", "Web development"

    class Level(models.TextChoices):
        BEGINNER = "beginner", "Beginner"
        INTERMEDIATE = "intermediate", "Intermediate"
        ADVANCED = "advanced", "Advanced"

    slug = models.SlugField(max_length=80, unique=True)
    title = models.CharField(max_length=140)
    subtitle = models.CharField(max_length=220, blank=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.PROGRAMMING,
    )
    level = models.CharField(
        max_length=20,
        choices=Level.choices,
        default=Level.BEGINNER,
    )
    description = models.TextField()
    outcomes = models.TextField(
        help_text="One learning outcome per line.",
        blank=True,
    )
    hours = models.PositiveSmallIntegerField(
        default=6,
        validators=[MinValueValidator(1), MaxValueValidator(200)],
    )
    instructor = models.CharField(max_length=100)
    instructor_role = models.CharField(max_length=160, blank=True)
    rating = models.DecimalField(max_digits=3, decimal_places=1, default=4.8)
    learners = models.PositiveIntegerField(default=0)
    cover = models.CharField(
        max_length=120,
        default="images/cover-python.svg",
        help_text="Path inside the static images folder.",
    )
    featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="authored_courses",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-featured", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("course_detail", kwargs={"slug": self.slug})

    @property
    def outcome_list(self):
        return [line.strip() for line in self.outcomes.splitlines() if line.strip()]

    @property
    def lesson_count(self):
        return self.lessons.count()

    @property
    def total_minutes(self):
        return sum(self.lessons.values_list("minutes", flat=True))


class Lesson(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="lessons",
    )
    position = models.PositiveSmallIntegerField(default=1)
    title = models.CharField(max_length=160)
    summary = models.CharField(max_length=260, blank=True)
    minutes = models.PositiveSmallIntegerField(
        default=10,
        validators=[MinValueValidator(1), MaxValueValidator(240)],
    )

    class Meta:
        ordering = ["position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["course", "position"],
                name="unique_lesson_position_per_course",
            )
        ]

    def __str__(self):
        return f"{self.course.title} · {self.position}. {self.title}"


class Question(models.Model):
    class Kind(models.TextChoices):
        QUIZ = "quiz", "Quick quiz"
        FINAL_EXAM = "final_exam", "Final exam"

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    kind = models.CharField(
        max_length=12,
        choices=Kind.choices,
        default=Kind.QUIZ,
    )
    position = models.PositiveSmallIntegerField(default=1)
    text = models.CharField(max_length=400)
    source_section = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["kind", "position", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["course", "kind", "position"],
                name="unique_question_position_per_course_and_kind",
            )
        ]

    def __str__(self):
        return self.text


class Choice(models.Model):
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="choices",
    )
    text = models.CharField(max_length=300)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.text


class GeneratedSet(models.Model):
    """A reviewed-but-unpublished AI question set for one course."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="generated_sets",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_sets",
    )
    source_name = models.CharField(max_length=160)
    source_text = models.TextField()
    sections = models.JSONField(default=list)
    questions = models.JSONField(default=list)
    coverage = models.JSONField(default=dict)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.course.title}: {self.source_name}"

    def count(self, kind):
        return sum(1 for item in self.questions if item.get("kind") == kind)

    @property
    def quiz_count(self):
        return self.count(Question.Kind.QUIZ)

    @property
    def final_count(self):
        return self.count(Question.Kind.FINAL_EXAM)
