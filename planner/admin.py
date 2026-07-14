from django.contrib import admin

from .models import (
    Assessment,
    Availability,
    Module,
    StudySession,
    Topic,
)


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "user")
    search_fields = ("name", "code", "user__username")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "module",
        "difficulty",
        "confidence",
        "estimated_hours",
    )
    list_filter = ("module", "difficulty", "confidence")
    search_fields = ("name", "module__name")


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "module",
        "assessment_type",
        "deadline",
        "weighting",
    )
    list_filter = ("assessment_type", "module")
    search_fields = ("title", "module__name")


@admin.register(Availability)
class AvailabilityAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "day_of_week",
        "start_time",
        "end_time",
    )
    list_filter = ("day_of_week", "user")


@admin.register(StudySession)
class StudySessionAdmin(admin.ModelAdmin):
    list_display = (
        "topic",
        "user",
        "scheduled_start",
        "scheduled_end",
        "status",
        "actual_minutes",
    )
    list_filter = (
        "status",
        "user",
        "topic__module",
    )
    search_fields = (
        "topic__name",
        "topic__module__name",
        "user__username",
    )
    date_hierarchy = "scheduled_start"