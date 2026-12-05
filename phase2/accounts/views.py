"""Accounts, dashboard and staff-only course management views."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from catalog.models import Choice, Course, GeneratedSet, Question
from catalog.services.extraction import (
    ExtractionError,
    extract_text,
    split_into_sections,
)
from catalog.services.generation import (
    MIN_FINAL_EXAM,
    MIN_QUIZ,
    GenerationError,
    ai_is_configured,
    generate_question_sets,
)

from .forms import CourseForm, SignInForm, SignUpForm
from .models import Enrollment, Profile, QuizAttempt


def staff_required(view):
    """Allow only staff accounts; send anonymous users to the sign-in page."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.info(request, "Sign in with a staff account to manage courses.")
            return redirect(f"/login/?next={request.path}")
        profile = getattr(request.user, "profile", None)
        is_staff = request.user.is_staff or (
            profile is not None and profile.role == Profile.Role.STAFF
        )
        if not is_staff:
            messages.error(request, "That page is only available to staff accounts.")
            return redirect("dashboard")
        return view(request, *args, **kwargs)

    return wrapper


def signup(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(
            request, f"Welcome to Ilm, {user.first_name or user.get_username()}."
        )
        return redirect("dashboard")

    return render(request, "accounts/signup.html", {"form": form})


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = SignInForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, "Signed in. Welcome back.")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "We could not sign you in. Check your details.")
        return super().form_invalid(form)


class SignOutView(LogoutView):
    next_page = "home"

    def post(self, request, *args, **kwargs):
        messages.info(request, "You have signed out.")
        return super().post(request, *args, **kwargs)


@login_required
def dashboard(request):
    enrollments = (
        Enrollment.objects.filter(user=request.user)
        .select_related("course")
        .prefetch_related("progress", "attempts")
    )

    rows = []
    total_lessons = 0
    completed_lessons = 0
    attempted = 0
    percent_sum = 0

    for enrollment in enrollments:
        completed = enrollment.completed_count
        total = enrollment.lesson_total
        total_lessons += total
        completed_lessons += completed
        best = enrollment.best_attempt
        if best:
            attempted += 1
            percent_sum += best.percent
        rows.append(
            {
                "enrollment": enrollment,
                "course": enrollment.course,
                "completed": completed,
                "total": total,
                "percent": enrollment.percent,
                "best": best,
                "best_final": enrollment.best_attempt_for(
                    QuizAttempt.Kind.FINAL_EXAM
                ),
            }
        )

    profile = getattr(request.user, "profile", None)
    overall = round(completed_lessons / total_lessons * 100) if total_lessons else 0

    return render(
        request,
        "accounts/dashboard.html",
        {
            "rows": rows,
            "profile": profile,
            "overall": overall,
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "course_count": len(rows),
            "quiz_count": attempted,
            "average_score": round(percent_sum / attempted) if attempted else 0,
            "weekly_goal": profile.weekly_goal if profile else 5,
        },
    )


@staff_required
def course_create(request):
    form = CourseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        course = form.save(commit=False)
        course.created_by = request.user
        course.save()
        messages.success(request, f"Created “{course.title}”.")
        return redirect(course.get_absolute_url())

    return render(
        request,
        "staff/course_form.html",
        {"form": form, "headline": "New course", "action": "Create course"},
    )


@staff_required
def course_update(request, slug):
    course = get_object_or_404(Course, slug=slug)
    form = CourseForm(request.POST or None, instance=course)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"Saved changes to “{course.title}”.")
        return redirect(course.get_absolute_url())

    return render(
        request,
        "staff/course_form.html",
        {
            "form": form,
            "course": course,
            "headline": f"Edit {course.title}",
            "action": "Save changes",
        },
    )


@staff_required
def course_delete(request, slug):
    course = get_object_or_404(Course, slug=slug)
    if request.method == "POST":
        title = course.title
        course.delete()
        messages.success(request, f"Deleted “{title}”.")
        return redirect("course_list")
    return render(request, "staff/course_confirm_delete.html", {"course": course})


@staff_required
def course_generate(request, slug):
    """Upload a course file and turn it into quiz and final-exam questions."""
    course = get_object_or_404(Course, slug=slug)
    if request.method == "POST":
        upload = request.FILES.get("file")
        if not upload:
            messages.error(request, "Choose a course file to upload.")
        else:
            try:
                text = extract_text(upload)
                sections = split_into_sections(text)
                questions, coverage = generate_question_sets(sections)
            except (ExtractionError, GenerationError) as exc:
                messages.error(request, str(exc))
            else:
                draft = GeneratedSet.objects.create(
                    course=course,
                    created_by=request.user,
                    source_name=upload.name[:160],
                    source_text=text,
                    sections=sections,
                    questions=questions,
                    coverage=coverage,
                )
                messages.success(
                    request,
                    "Questions generated. Review them before publishing.",
                )
                return redirect("generation_review", pk=draft.pk)

    return render(
        request,
        "staff/generate_questions.html",
        {
            "course": course,
            "min_quiz": MIN_QUIZ,
            "min_final": MIN_FINAL_EXAM,
            "ai_ready": ai_is_configured(),
        },
    )


@staff_required
def generation_review(request, pk):
    draft = get_object_or_404(
        GeneratedSet.objects.select_related("course"), pk=pk
    )
    quiz = [
        item for item in draft.questions if item["kind"] == Question.Kind.QUIZ
    ]
    final = [
        item
        for item in draft.questions
        if item["kind"] == Question.Kind.FINAL_EXAM
    ]
    return render(
        request,
        "staff/generation_review.html",
        {
            "draft": draft,
            "quiz_questions": quiz,
            "final_questions": final,
            "can_publish": len(quiz) >= MIN_QUIZ
            and len(final) >= MIN_FINAL_EXAM,
            "min_quiz": MIN_QUIZ,
            "min_final": MIN_FINAL_EXAM,
        },
    )


@staff_required
@require_POST
def generation_regenerate(request, pk):
    draft = get_object_or_404(
        GeneratedSet.objects.select_related("course"), pk=pk
    )
    if draft.status == GeneratedSet.Status.PUBLISHED:
        messages.info(request, "That question set is already published.")
        return redirect("generation_review", pk=pk)
    try:
        sections = draft.sections or split_into_sections(draft.source_text)
        questions, coverage = generate_question_sets(sections)
    except (ExtractionError, GenerationError) as exc:
        messages.error(request, str(exc))
    else:
        draft.sections = sections
        draft.questions = questions
        draft.coverage = coverage
        draft.save(update_fields=["sections", "questions", "coverage"])
        messages.success(request, "Regenerated. Review the new questions.")
    return redirect("generation_review", pk=pk)


@staff_required
@require_POST
def generation_publish(request, pk):
    draft = get_object_or_404(
        GeneratedSet.objects.select_related("course"), pk=pk
    )
    if draft.status == GeneratedSet.Status.PUBLISHED:
        messages.info(request, "That question set was already published.")
        return redirect(draft.course.get_absolute_url())

    quiz = [
        item for item in draft.questions if item["kind"] == Question.Kind.QUIZ
    ]
    final = [
        item
        for item in draft.questions
        if item["kind"] == Question.Kind.FINAL_EXAM
    ]
    if len(quiz) < MIN_QUIZ or len(final) < MIN_FINAL_EXAM:
        messages.error(
            request,
            f"Publishing needs at least {MIN_QUIZ} quiz and "
            f"{MIN_FINAL_EXAM} final exam questions.",
        )
        return redirect("generation_review", pk=pk)

    selected = [
        kind
        for kind in (Question.Kind.QUIZ, Question.Kind.FINAL_EXAM)
        if request.POST.get(f"publish_{kind}")
    ]
    if not selected:
        messages.error(request, "Choose at least one question set to publish.")
        return redirect("generation_review", pk=pk)

    with transaction.atomic():
        for kind in selected:
            Question.objects.filter(course=draft.course, kind=kind).delete()
            position = 0
            for item in draft.questions:
                if item["kind"] != kind:
                    continue
                position += 1
                question = Question.objects.create(
                    course=draft.course,
                    kind=kind,
                    position=position,
                    text=item["text"],
                    source_section=(
                        item.get("section_title") or item.get("section", "")
                    ),
                )
                Choice.objects.bulk_create(
                    [
                        Choice(
                            question=question,
                            text=choice["text"],
                            is_correct=choice["is_correct"],
                        )
                        for choice in item["choices"]
                    ]
                )
        draft.status = GeneratedSet.Status.PUBLISHED
        draft.published_at = timezone.now()
        draft.save(update_fields=["status", "published_at"])

    messages.success(
        request, "Published. Learners can take the new questions now."
    )
    return redirect(draft.course.get_absolute_url() + "#quiz")


@staff_required
@require_POST
def generation_discard(request, pk):
    draft = get_object_or_404(GeneratedSet, pk=pk)
    course = draft.course
    draft.delete()
    messages.info(request, "Discarded the generated questions.")
    return redirect("course_detail", slug=course.slug)
