from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("courses/", views.course_list, name="course_list"),
    path("courses/<slug:slug>/", views.course_detail, name="course_detail"),
    path("courses/<slug:slug>/enroll/", views.enroll, name="enroll"),
    path(
        "courses/<slug:slug>/lessons/<int:lesson_id>/toggle/",
        views.toggle_lesson,
        name="toggle_lesson",
    ),
    path("courses/<slug:slug>/quiz/", views.submit_quiz, name="submit_quiz"),
    path(
        "courses/<slug:slug>/final-exam/",
        views.submit_quiz,
        {"kind": "final_exam"},
        name="submit_final_exam",
    ),
]
