from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Module(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="modules",
    )
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class Topic(models.Model):
    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="topics",
    )
    name = models.CharField(max_length=150)

    difficulty = models.PositiveSmallIntegerField(
        default=3,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )

    confidence = models.PositiveSmallIntegerField(
        default=3,
        validators=[
            MinValueValidator(1),
            MaxValueValidator(5),
        ],
    )

    estimated_hours = models.DecimalField(
        max_digits=5,
        decimal_places=1,
        default=1.0,
    )

    def __str__(self):
        return f"{self.module.name} - {self.name}"


class Assessment(models.Model):
    ASSESSMENT_TYPES = [
        ("exam", "Exam"),
        ("coursework", "Coursework"),
        ("presentation", "Presentation"),
    ]

    module = models.ForeignKey(
        Module,
        on_delete=models.CASCADE,
        related_name="assessments",
    )

    title = models.CharField(max_length=150)

    assessment_type = models.CharField(
        max_length=20,
        choices=ASSESSMENT_TYPES,
    )

    deadline = models.DateTimeField()

    weighting = models.PositiveSmallIntegerField(
        default=0,
        validators=[
            MinValueValidator(0),
            MaxValueValidator(100),
        ],
    )

    def __str__(self):
        return f"{self.module.name} - {self.title}"


class Availability(models.Model):
    DAYS_OF_WEEK = [
        (0, "Monday"),
        (1, "Tuesday"),
        (2, "Wednesday"),
        (3, "Thursday"),
        (4, "Friday"),
        (5, "Saturday"),
        (6, "Sunday"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="availability",
    )

    day_of_week = models.PositiveSmallIntegerField(
        choices=DAYS_OF_WEEK,
    )

    start_time = models.TimeField()
    end_time = models.TimeField()

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.get_day_of_week_display()} "
            f"{self.start_time} to {self.end_time}"
        )

    class Meta:
        ordering = ["day_of_week", "start_time"]
        verbose_name_plural = "Availability"


class StudySession(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "Scheduled"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"
        PARTIAL = "partial", "Partially completed"
        SKIPPED = "skipped", "Skipped"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_sessions",
    )

    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="study_sessions",
    )

    scheduled_start = models.DateTimeField()
    scheduled_end = models.DateTimeField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED,
    )

    actual_minutes = models.PositiveIntegerField(default=0)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.topic.name} - "
            f"{self.scheduled_start:%d %b %Y %H:%M}"
        )

    class Meta:
        ordering = ["scheduled_start"]