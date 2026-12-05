"""Admin configuration. Every relationship is browsable from here."""

from django.contrib import admin

from .models import Choice, Course, GeneratedSet, Lesson, Question


class LessonInline(admin.TabularInline):
    model = Lesson
    extra = 1
    fields = ("position", "title", "minutes", "summary")
    ordering = ("position",)


class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1
    fields = ("kind", "position", "text", "source_section")
    ordering = ("kind", "position")


class ChoiceInline(admin.TabularInline):
    model = Choice
    extra = 2
    fields = ("text", "is_correct")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "category",
        "level",
        "instructor",
        "lesson_total",
        "is_published",
        "featured",
    )
    list_filter = ("category", "level", "is_published", "featured")
    search_fields = ("title", "subtitle", "instructor", "description")
    prepopulated_fields = {"slug": ("title",)}
    inlines = [LessonInline, QuestionInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "subtitle", "cover")}),
        (
            "Classification",
            {"fields": ("category", "level", "featured", "is_published")},
        ),
        ("Content", {"fields": ("description", "outcomes", "hours")}),
        (
            "Instructor and reach",
            {"fields": ("instructor", "instructor_role", "rating", "learners")},
        ),
        ("Ownership", {"fields": ("created_by",)}),
    )

    @admin.display(description="Lessons")
    def lesson_total(self, course):
        return course.lessons.count()


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "position", "minutes")
    list_filter = ("course",)
    search_fields = ("title", "summary", "course__title")
    ordering = ("course", "position")


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("text", "course", "kind", "position", "source_section")
    list_filter = ("course", "kind")
    search_fields = ("text", "source_section")
    inlines = [ChoiceInline]


@admin.register(Choice)
class ChoiceAdmin(admin.ModelAdmin):
    list_display = ("text", "question", "is_correct")
    list_filter = ("is_correct",)
    search_fields = ("text", "question__text")


@admin.register(GeneratedSet)
class GeneratedSetAdmin(admin.ModelAdmin):
    list_display = ("course", "source_name", "status", "quiz_count", "final_count", "created_at")
    list_filter = ("status", "course")
    search_fields = ("source_name", "course__title")
    readonly_fields = (
        "course",
        "created_by",
        "source_name",
        "source_text",
        "sections",
        "questions",
        "coverage",
        "status",
        "created_at",
        "published_at",
    )

    def has_add_permission(self, request):
        return False
