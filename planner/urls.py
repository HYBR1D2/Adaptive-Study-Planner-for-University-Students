from django.urls import path

from . import views


app_name = "planner"

urlpatterns = [
    path(
        "",
        views.dashboard,
        name="dashboard",
    ),

    path(
        "modules/",
        views.module_list,
        name="modules",
    ),
    path(
        "modules/<int:module_id>/edit/",
        views.module_edit,
        name="module_edit",
    ),
    path(
        "modules/<int:module_id>/delete/",
        views.module_delete,
        name="module_delete",
    ),

    path(
        "topics/",
        views.topic_list,
        name="topics",
    ),
    path(
        "topics/<int:topic_id>/edit/",
        views.topic_edit,
        name="topic_edit",
    ),
    path(
        "topics/<int:topic_id>/delete/",
        views.topic_delete,
        name="topic_delete",
    ),

    path(
        "assessments/",
        views.assessment_list,
        name="assessments",
    ),
    path(
        "assessments/<int:assessment_id>/edit/",
        views.assessment_edit,
        name="assessment_edit",
    ),
    path(
        "assessments/<int:assessment_id>/delete/",
        views.assessment_delete,
        name="assessment_delete",
    ),

    path(
        "availability/",
        views.availability_list,
        name="availability",
    ),
    path(
        "availability/<int:availability_id>/edit/",
        views.availability_edit,
        name="availability_edit",
    ),
    path(
        "availability/<int:availability_id>/delete/",
        views.availability_delete,
        name="availability_delete",
    ),

    path(
        "sessions/",
        views.session_list,
        name="sessions",
    ),
    path(
        "sessions/generate/",
        views.generate_schedule,
        name="generate_schedule",
    ),
    path(
        "sessions/<int:session_id>/edit/",
        views.session_edit,
        name="session_edit",
    ),
    path(
        "sessions/<int:session_id>/delete/",
        views.session_delete,
        name="session_delete",
    ),
    path(
        "sessions/<int:session_id>/<str:action>/",
        views.update_session_status,
        name="update_session_status",
    ),
]