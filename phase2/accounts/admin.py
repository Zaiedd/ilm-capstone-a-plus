"""Admin for profiles, enrolments, lesson progress and quiz attempts."""

from django.contrib import admin

from .models import Enrollment, LessonProgress, Profile, QuizAttempt


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "weekly_goal", "created_at")
    list_filter = ("role",)
    search_fields = ("user__username", "user__first_name", "user__last_name")


class LessonProgressInline(admin.TabularInline):
    model = LessonProgress
    extra = 0
    fields = ("lesson", "completed_at")
    readonly_fields = ("completed_at",)


class QuizAttemptInline(admin.TabularInline):
    model = QuizAttempt
    extra = 0
    fields = ("kind", "score", "total", "created_at")
    readonly_fields = ("created_at",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("user", "course", "completed_count", "percent", "created_at")
    list_filter = ("course",)
    search_fields = ("user__username", "course__title")
    inlines = [LessonProgressInline, QuizAttemptInline]

    @admin.display(description="Lessons done")
    def completed_count(self, enrollment):
        return enrollment.completed_count

    @admin.display(description="Progress")
    def percent(self, enrollment):
        return f"{enrollment.percent}%"


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "kind", "score", "total", "percent", "created_at")
    list_filter = ("kind", "created_at")
    search_fields = ("enrollment__user__username", "enrollment__course__title")

    @admin.display(description="Percent")
    def percent(self, attempt):
        return f"{attempt.percent}%"


@admin.register(LessonProgress)
class LessonProgressAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "lesson", "completed_at")
    list_filter = ("completed_at",)
    search_fields = ("enrollment__user__username", "lesson__title")
