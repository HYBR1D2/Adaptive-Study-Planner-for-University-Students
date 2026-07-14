from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    AssessmentForm,
    AvailabilityForm,
    ModuleForm,
    StudySessionForm,
    TopicForm,
)
from .models import (
    Assessment,
    Availability,
    Module,
    StudySession,
    Topic,
)
from .services import generate_study_schedule


@login_required
def dashboard(request):
    modules = Module.objects.filter(user=request.user)

    all_sessions = StudySession.objects.filter(
        user=request.user
    )

    upcoming_assessments = Assessment.objects.filter(
        module__user=request.user,
        deadline__gte=timezone.now(),
    ).select_related("module").order_by("deadline")[:5]

    upcoming_sessions = all_sessions.filter(
        scheduled_start__gte=timezone.now(),
        status__in=[
            StudySession.Status.SCHEDULED,
            StudySession.Status.IN_PROGRESS,
        ],
    ).select_related(
        "topic",
        "topic__module",
    ).order_by("scheduled_start")[:5]

    recent_sessions = all_sessions.select_related(
        "topic",
        "topic__module",
    ).order_by("-scheduled_start")[:5]

    session_count = all_sessions.count()

    completed_count = all_sessions.filter(
        status=StudySession.Status.COMPLETED
    ).count()

    partial_count = all_sessions.filter(
        status=StudySession.Status.PARTIAL
    ).count()

    skipped_count = all_sessions.filter(
        status=StudySession.Status.SKIPPED
    ).count()

    active_count = all_sessions.filter(
        status__in=[
            StudySession.Status.SCHEDULED,
            StudySession.Status.IN_PROGRESS,
        ]
    ).count()

    total_minutes = (
        all_sessions.aggregate(
            total=Sum("actual_minutes")
        )["total"]
        or 0
    )

    total_hours = round(total_minutes / 60, 1)

    if session_count > 0:
        completion_percentage = round(
            (completed_count / session_count) * 100
        )
    else:
        completion_percentage = 0

    context = {
        "module_count": modules.count(),
        "topic_count": Topic.objects.filter(
            module__user=request.user
        ).count(),
        "assessment_count": Assessment.objects.filter(
            module__user=request.user
        ).count(),
        "session_count": session_count,
        "completed_count": completed_count,
        "partial_count": partial_count,
        "skipped_count": skipped_count,
        "active_count": active_count,
        "total_minutes": total_minutes,
        "total_hours": total_hours,
        "completion_percentage": completion_percentage,
        "upcoming_assessments": upcoming_assessments,
        "upcoming_sessions": upcoming_sessions,
        "recent_sessions": recent_sessions,
    }

    return render(
        request,
        "planner/dashboard.html",
        context,
    )


@login_required
def module_list(request):
    modules = Module.objects.filter(
        user=request.user
    ).order_by("name")

    if request.method == "POST":
        form = ModuleForm(request.POST)

        if form.is_valid():
            module = form.save(commit=False)
            module.user = request.user
            module.save()

            messages.success(
                request,
                "Module added successfully.",
            )

            return redirect("planner:modules")
    else:
        form = ModuleForm()

    return render(
        request,
        "planner/modules.html",
        {
            "modules": modules,
            "form": form,
        },
    )


@login_required
def module_edit(request, module_id):
    module = get_object_or_404(
        Module,
        id=module_id,
        user=request.user,
    )

    if request.method == "POST":
        form = ModuleForm(
            request.POST,
            instance=module,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Module updated successfully.",
            )

            return redirect("planner:modules")
    else:
        form = ModuleForm(instance=module)

    return render(
        request,
        "planner/module_edit.html",
        {
            "module": module,
            "form": form,
        },
    )


@login_required
@require_POST
def module_delete(request, module_id):
    module = get_object_or_404(
        Module,
        id=module_id,
        user=request.user,
    )

    module_name = module.name
    module.delete()

    messages.success(
        request,
        f"{module_name} was deleted.",
    )

    return redirect("planner:modules")


@login_required
def topic_list(request):
    topics = Topic.objects.filter(
        module__user=request.user
    ).select_related("module").order_by(
        "module__name",
        "name",
    )

    if request.method == "POST":
        form = TopicForm(
            request.POST,
            user=request.user,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Topic added successfully.",
            )

            return redirect("planner:topics")
    else:
        form = TopicForm(user=request.user)

    return render(
        request,
        "planner/topics.html",
        {
            "topics": topics,
            "form": form,
        },
    )


@login_required
def topic_edit(request, topic_id):
    topic = get_object_or_404(
        Topic,
        id=topic_id,
        module__user=request.user,
    )

    if request.method == "POST":
        form = TopicForm(
            request.POST,
            instance=topic,
            user=request.user,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Topic updated successfully.",
            )

            return redirect("planner:topics")
    else:
        form = TopicForm(
            instance=topic,
            user=request.user,
        )

    return render(
        request,
        "planner/topic_edit.html",
        {
            "topic": topic,
            "form": form,
        },
    )


@login_required
@require_POST
def topic_delete(request, topic_id):
    topic = get_object_or_404(
        Topic,
        id=topic_id,
        module__user=request.user,
    )

    topic_name = topic.name
    topic.delete()

    messages.success(
        request,
        f"{topic_name} was deleted.",
    )

    return redirect("planner:topics")


@login_required
def assessment_list(request):
    assessments = Assessment.objects.filter(
        module__user=request.user
    ).select_related("module").order_by("deadline")

    if request.method == "POST":
        form = AssessmentForm(
            request.POST,
            user=request.user,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Assessment added successfully.",
            )

            return redirect("planner:assessments")
    else:
        form = AssessmentForm(user=request.user)

    return render(
        request,
        "planner/assessments.html",
        {
            "assessments": assessments,
            "form": form,
        },
    )


@login_required
def assessment_edit(request, assessment_id):
    assessment = get_object_or_404(
        Assessment,
        id=assessment_id,
        module__user=request.user,
    )

    if request.method == "POST":
        form = AssessmentForm(
            request.POST,
            instance=assessment,
            user=request.user,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Assessment updated successfully.",
            )

            return redirect("planner:assessments")
    else:
        form = AssessmentForm(
            instance=assessment,
            user=request.user,
        )

    return render(
        request,
        "planner/assessment_edit.html",
        {
            "assessment": assessment,
            "form": form,
        },
    )


@login_required
@require_POST
def assessment_delete(request, assessment_id):
    assessment = get_object_or_404(
        Assessment,
        id=assessment_id,
        module__user=request.user,
    )

    assessment_title = assessment.title
    assessment.delete()

    messages.success(
        request,
        f"{assessment_title} was deleted.",
    )

    return redirect("planner:assessments")


@login_required
def availability_list(request):
    availability_records = Availability.objects.filter(
        user=request.user
    ).order_by(
        "day_of_week",
        "start_time",
    )

    if request.method == "POST":
        form = AvailabilityForm(request.POST)

        if form.is_valid():
            availability = form.save(commit=False)
            availability.user = request.user
            availability.save()

            messages.success(
                request,
                "Availability added successfully.",
            )

            return redirect("planner:availability")
    else:
        form = AvailabilityForm()

    return render(
        request,
        "planner/availability.html",
        {
            "availability_records": availability_records,
            "form": form,
        },
    )


@login_required
def availability_edit(request, availability_id):
    availability = get_object_or_404(
        Availability,
        id=availability_id,
        user=request.user,
    )

    if request.method == "POST":
        form = AvailabilityForm(
            request.POST,
            instance=availability,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Availability updated successfully.",
            )

            return redirect("planner:availability")
    else:
        form = AvailabilityForm(instance=availability)

    return render(
        request,
        "planner/availability_edit.html",
        {
            "availability": availability,
            "form": form,
        },
    )


@login_required
@require_POST
def availability_delete(request, availability_id):
    availability = get_object_or_404(
        Availability,
        id=availability_id,
        user=request.user,
    )

    day_name = availability.get_day_of_week_display()
    availability.delete()

    messages.success(
        request,
        f"{day_name} availability was deleted.",
    )

    return redirect("planner:availability")


@login_required
def session_list(request):
    sessions = StudySession.objects.filter(
        user=request.user
    ).select_related(
        "topic",
        "topic__module",
    ).order_by("scheduled_start")

    if request.method == "POST":
        form = StudySessionForm(
            request.POST,
            user=request.user,
        )

        if form.is_valid():
            session = form.save(commit=False)
            session.user = request.user
            session.save()

            messages.success(
                request,
                "Study session added successfully.",
            )

            return redirect("planner:sessions")
    else:
        form = StudySessionForm(user=request.user)

    return render(
        request,
        "planner/sessions.html",
        {
            "sessions": sessions,
            "form": form,
        },
    )


@login_required
def session_edit(request, session_id):
    session = get_object_or_404(
        StudySession,
        id=session_id,
        user=request.user,
    )

    if request.method == "POST":
        form = StudySessionForm(
            request.POST,
            instance=session,
            user=request.user,
        )

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "Study session updated successfully.",
            )

            return redirect("planner:sessions")
    else:
        form = StudySessionForm(
            instance=session,
            user=request.user,
        )

    return render(
        request,
        "planner/session_edit.html",
        {
            "session": session,
            "form": form,
        },
    )


@login_required
@require_POST
def session_delete(request, session_id):
    session = get_object_or_404(
        StudySession,
        id=session_id,
        user=request.user,
    )

    topic_name = session.topic.name
    session.delete()

    messages.success(
        request,
        f"The {topic_name} study session was deleted.",
    )

    return redirect("planner:sessions")


@login_required
@require_POST
def generate_schedule(request):
    result = generate_study_schedule(request.user)

    created = result["created"]
    topics_considered = result["topics_considered"]
    slots_found = result["slots_found"]

    if created > 0:
        messages.success(
            request,
            f"{created} study session(s) were generated successfully.",
        )
    elif topics_considered == 0:
        messages.info(
            request,
            "No new sessions were needed.",
        )
    elif slots_found == 0:
        messages.warning(
            request,
            "No available study slots were found.",
        )
    else:
        messages.warning(
            request,
            "No sessions could be placed before the deadlines.",
        )

    return redirect("planner:sessions")


@login_required
@require_POST
def update_session_status(request, session_id, action):
    session = get_object_or_404(
        StudySession,
        id=session_id,
        user=request.user,
    )

    allowed_actions = {
        "start",
        "complete",
        "partial",
        "skip",
    }

    if action not in allowed_actions:
        messages.error(
            request,
            "That session action is not valid.",
        )
        return redirect("planner:sessions")

    if action == "start":
        session.status = StudySession.Status.IN_PROGRESS
        session.save(update_fields=["status"])

        messages.success(
            request,
            f"{session.topic.name} is now in progress.",
        )

    elif action in {"complete", "partial"}:
        raw_minutes = request.POST.get(
            "actual_minutes",
            "0",
        )

        try:
            actual_minutes = int(raw_minutes)
        except (TypeError, ValueError):
            actual_minutes = 0

        actual_minutes = max(actual_minutes, 0)
        session.actual_minutes = actual_minutes

        if action == "complete":
            session.status = StudySession.Status.COMPLETED

            messages.success(
                request,
                f"{session.topic.name} was marked as completed.",
            )
        else:
            session.status = StudySession.Status.PARTIAL

        session.save(
            update_fields=[
                "status",
                "actual_minutes",
            ]
        )

        if action == "partial":
            result = generate_study_schedule(request.user)

            messages.success(
                request,
                (
                    f"{session.topic.name} was marked as partially "
                    f"completed. The schedule was recalculated and "
                    f"{result['created']} session(s) were generated."
                ),
            )

    elif action == "skip":
        session.status = StudySession.Status.SKIPPED
        session.actual_minutes = 0

        session.save(
            update_fields=[
                "status",
                "actual_minutes",
            ]
        )

        result = generate_study_schedule(request.user)

        messages.warning(
            request,
            (
                f"{session.topic.name} was skipped. "
                f"The schedule was recalculated and "
                f"{result['created']} session(s) were generated."
            ),
        )

    return redirect("planner:sessions")