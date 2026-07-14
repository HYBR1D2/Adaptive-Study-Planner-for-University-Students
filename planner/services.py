from datetime import datetime, timedelta
from typing import Any

from django.utils import timezone

from .models import Assessment, Availability, StudySession, Topic


SESSION_DURATION = timedelta(hours=1)
PLANNING_DAYS = 14


def calculate_topic_priority(
    topic: Topic,
    now=None,
) -> tuple[float, str, Assessment | None]:
    """
    Calculate a topic priority using:
    - assessment urgency
    - low student confidence
    - topic difficulty
    """
    if now is None:
        now = timezone.now()

    assessment = (
        Assessment.objects.filter(
            module=topic.module,
            deadline__gte=now,
        )
        .order_by("deadline")
        .first()
    )

    urgency_score = 0.0

    if assessment is not None:
        seconds_until_deadline = (
            assessment.deadline - now
        ).total_seconds()

        days_until_deadline = max(
            seconds_until_deadline / 86400,
            1,
        )

        urgency_score = min(
            10,
            10 / days_until_deadline,
        )

    confidence_score = 6 - topic.confidence
    difficulty_score = topic.difficulty

    total_score = (
        urgency_score * 3
        + confidence_score * 2
        + difficulty_score
    )

    reason_parts = [
        f"confidence {topic.confidence}/5",
        f"difficulty {topic.difficulty}/5",
    ]

    if assessment is not None:
        days_remaining = max(
            (assessment.deadline.date() - now.date()).days,
            0,
        )

        reason_parts.insert(
            0,
            (
                f"nearest assessment is "
                f"{assessment.title} in "
                f"{days_remaining} day(s)"
            ),
        )
    else:
        reason_parts.insert(
            0,
            "no upcoming assessment",
        )

    reason = "; ".join(reason_parts)

    return total_score, reason, assessment


def make_aware_datetime(date_value, time_value):
    naive_datetime = datetime.combine(
        date_value,
        time_value,
    )

    return timezone.make_aware(
        naive_datetime,
        timezone.get_current_timezone(),
    )


def build_available_slots(user, now=None):
    """
    Convert the student's weekly availability into
    one-hour study slots for the next 14 days.
    """
    if now is None:
        now = timezone.now()

    availability_records = Availability.objects.filter(
        user=user
    ).order_by(
        "day_of_week",
        "start_time",
    )

    slots = []
    first_date = timezone.localdate(now)

    for day_offset in range(PLANNING_DAYS):
        current_date = first_date + timedelta(
            days=day_offset
        )

        matching_records = availability_records.filter(
            day_of_week=current_date.weekday()
        )

        for record in matching_records:
            slot_start = make_aware_datetime(
                current_date,
                record.start_time,
            )

            availability_end = make_aware_datetime(
                current_date,
                record.end_time,
            )

            while slot_start + SESSION_DURATION <= availability_end:
                slot_end = slot_start + SESSION_DURATION

                if slot_start >= now:
                    slots.append(
                        (slot_start, slot_end)
                    )

                slot_start = slot_end

    return sorted(slots, key=lambda slot: slot[0])


def slot_is_available(user, start_time, end_time):
    """
    Return False when another active session overlaps
    the proposed time slot.
    """
    return not StudySession.objects.filter(
        user=user,
        status__in=[
            StudySession.Status.SCHEDULED,
            StudySession.Status.IN_PROGRESS,
        ],
        scheduled_start__lt=end_time,
        scheduled_end__gt=start_time,
    ).exists()


def generate_study_schedule(user) -> dict[str, Any]:
    """
    Generate one study session for each topic that does
    not already have a future active session.
    """
    now = timezone.now()

    topics = Topic.objects.filter(
        module__user=user
    ).select_related("module")

    future_topic_ids = StudySession.objects.filter(
        user=user,
        scheduled_start__gte=now,
        status__in=[
            StudySession.Status.SCHEDULED,
            StudySession.Status.IN_PROGRESS,
        ],
    ).values_list(
        "topic_id",
        flat=True,
    )

    topics = topics.exclude(
        id__in=future_topic_ids
    )

    ranked_topics = []

    for topic in topics:
        score, reason, assessment = (
            calculate_topic_priority(
                topic,
                now=now,
            )
        )

        ranked_topics.append(
            {
                "topic": topic,
                "score": score,
                "reason": reason,
                "assessment": assessment,
            }
        )

    ranked_topics.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    available_slots = build_available_slots(
        user,
        now=now,
    )

    created_sessions = 0
    used_slots = set()

    for ranked_topic in ranked_topics:
        topic = ranked_topic["topic"]
        assessment = ranked_topic["assessment"]

        for slot_start, slot_end in available_slots:
            slot_key = (
                slot_start.isoformat(),
                slot_end.isoformat(),
            )

            if slot_key in used_slots:
                continue

            if (
                assessment is not None
                and slot_end > assessment.deadline
            ):
                continue

            if not slot_is_available(
                user,
                slot_start,
                slot_end,
            ):
                continue

            StudySession.objects.create(
                user=user,
                topic=topic,
                scheduled_start=slot_start,
                scheduled_end=slot_end,
                status=StudySession.Status.SCHEDULED,
                notes=(
                    "Automatically generated. "
                    f"Priority score: "
                    f"{ranked_topic['score']:.2f}. "
                    f"Reason: {ranked_topic['reason']}."
                ),
            )

            used_slots.add(slot_key)
            created_sessions += 1
            break

    return {
        "created": created_sessions,
        "topics_considered": len(ranked_topics),
        "slots_found": len(available_slots),
    }