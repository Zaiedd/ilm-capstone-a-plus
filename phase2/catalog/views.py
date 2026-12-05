"""Public catalog views: browse, open a course, learn and take quizzes."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import Enrollment, LessonProgress, QuizAttempt

from .models import Course, Lesson, Question


def _published():
    return Course.objects.filter(is_published=True)


def home(request):
    courses = _published()
    featured = list(courses.filter(featured=True)[:3])
    if len(featured) < 3:
        featured = list(courses[:3])
    return render(
        request,
        "home.html",
        {
            "featured": featured,
            "course_total": courses.count(),
            "lesson_total": Lesson.objects.filter(course__is_published=True).count(),
        },
    )


def course_list(request):
    courses = _published()
    query = request.GET.get("q", "").strip()
    category = request.GET.get("category", "").strip()
    level = request.GET.get("level", "").strip()
    sort = request.GET.get("sort", "featured")

    if query:
        courses = courses.filter(
            Q(title__icontains=query)
            | Q(subtitle__icontains=query)
            | Q(description__icontains=query)
            | Q(instructor__icontains=query)
        )
    if category in Course.Category.values:
        courses = courses.filter(category=category)
    if level in Course.Level.values:
        courses = courses.filter(level=level)

    sort_options = {
        "featured": ("-featured", "title"),
        "newest": ("-created_at",),
        "rating": ("-rating", "title"),
        "popular": ("-learners", "title"),
        "title": ("title",),
    }
    courses = courses.order_by(*sort_options.get(sort, sort_options["featured"]))

    params = request.GET.copy()
    params.pop("page", None)

    return render(
        request,
        "catalog/course_list.html",
        {
            "courses": courses,
            "query": query,
            "category": category,
            "level": level,
            "sort": sort,
            "categories": Course.Category.choices,
            "levels": Course.Level.choices,
            "result_count": courses.count(),
            "has_filters": bool(query or category or level or sort != "featured"),
        },
    )


def course_detail(request, slug):
    course = get_object_or_404(_published(), slug=slug)
    enrollment = None
    completed_ids = set()
    best_quiz = None
    best_final = None

    if request.user.is_authenticated:
        enrollment = Enrollment.objects.filter(
            user=request.user, course=course
        ).first()
        if enrollment:
            completed_ids = enrollment.completed_lesson_ids
            best_quiz = enrollment.best_attempt_for(QuizAttempt.Kind.QUIZ)
            best_final = enrollment.best_attempt_for(QuizAttempt.Kind.FINAL_EXAM)

    questions = course.questions.prefetch_related("choices")
    return render(
        request,
        "catalog/course_detail.html",
        {
            "course": course,
            "lessons": course.lessons.all(),
            "quiz_questions": questions.filter(kind=Question.Kind.QUIZ),
            "final_questions": questions.filter(kind=Question.Kind.FINAL_EXAM),
            "enrollment": enrollment,
            "completed_ids": completed_ids,
            "best_quiz": best_quiz,
            "best_final": best_final,
        },
    )


@login_required
@require_POST
def enroll(request, slug):
    course = get_object_or_404(_published(), slug=slug)
    enrollment, created = Enrollment.objects.get_or_create(
        user=request.user, course=course
    )
    if created:
        course.learners += 1
        course.save(update_fields=["learners"])
        messages.success(request, f"You joined “{course.title}”. Start with lesson 1.")
    else:
        messages.info(request, "You are already enrolled in this course.")
    return redirect(course.get_absolute_url() + "#lessons")


@login_required
@require_POST
def toggle_lesson(request, slug, lesson_id):
    course = get_object_or_404(_published(), slug=slug)
    lesson = get_object_or_404(Lesson, pk=lesson_id, course=course)
    enrollment, _ = Enrollment.objects.get_or_create(
        user=request.user, course=course
    )

    progress = LessonProgress.objects.filter(
        enrollment=enrollment, lesson=lesson
    ).first()
    if progress:
        progress.delete()
        messages.info(request, f"Marked “{lesson.title}” as not finished.")
    else:
        LessonProgress.objects.create(enrollment=enrollment, lesson=lesson)
        messages.success(request, f"Nice work. “{lesson.title}” is complete.")
    return redirect(course.get_absolute_url() + "#lessons")


@login_required
@require_POST
def submit_quiz(request, slug, kind=Question.Kind.QUIZ):
    course = get_object_or_404(_published(), slug=slug)
    enrollment, _ = Enrollment.objects.get_or_create(
        user=request.user, course=course
    )

    questions = list(
        course.questions.filter(kind=kind).prefetch_related("choices")
    )
    score = 0
    for question in questions:
        selected = request.POST.get(f"question_{question.id}")
        correct = question.choices.filter(is_correct=True).first()
        if correct and selected and selected.isdigit() and int(selected) == correct.id:
            score += 1

    attempt = QuizAttempt.objects.create(
        enrollment=enrollment, kind=kind, score=score, total=len(questions)
    )
    label = "quiz" if kind == Question.Kind.QUIZ else "final exam"
    if questions and score == len(questions):
        messages.success(
            request, f"Perfect score on the {label}: {score} out of {len(questions)}."
        )
    elif questions:
        messages.info(
            request,
            f"You scored {score} out of {len(questions)} on the {label}.",
        )
    else:
        messages.info(request, f"This course does not have a {label} yet.")
    anchor = "#quiz" if kind == Question.Kind.QUIZ else "#final-exam"
    return redirect(course.get_absolute_url() + anchor)
