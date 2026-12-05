from django.urls import path

from . import views

urlpatterns = [
    path("signup/", views.signup, name="signup"),
    path("login/", views.SignInView.as_view(), name="login"),
    path("logout/", views.SignOutView.as_view(), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("manage/courses/new/", views.course_create, name="course_create"),
    path(
        "manage/courses/<slug:slug>/edit/",
        views.course_update,
        name="course_update",
    ),
    path(
        "manage/courses/<slug:slug>/delete/",
        views.course_delete,
        name="course_delete",
    ),
    path(
        "manage/courses/<slug:slug>/generate/",
        views.course_generate,
        name="course_generate",
    ),
    path(
        "manage/generations/<int:pk>/",
        views.generation_review,
        name="generation_review",
    ),
    path(
        "manage/generations/<int:pk>/regenerate/",
        views.generation_regenerate,
        name="generation_regenerate",
    ),
    path(
        "manage/generations/<int:pk>/publish/",
        views.generation_publish,
        name="generation_publish",
    ),
    path(
        "manage/generations/<int:pk>/discard/",
        views.generation_discard,
        name="generation_discard",
    ),
]
