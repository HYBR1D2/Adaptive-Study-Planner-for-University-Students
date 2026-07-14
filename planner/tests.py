from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Assessment,
    Availability,
    Module,
    StudySession,
    Topic,
)
from .services import (
    build_available_slots,
    calculate_topic_priority,
    generate_study_schedule,
    slot_is_available,
)


User = get_user_model()


class PlannerServiceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="service_student",
            password="TestingPassword123!",
        )

        self.module = Module.objects.create(
            user=self.user,
            name="Software Development",
            code="COMP101",
        )

        self.topic = Topic.objects.create(
            module=self.module,
            name="Django Testing",
            difficulty=5,
            confidence=2,
            estimated_hours=Decimal("4.0"),
        )

        self.fixed_now = timezone.make_aware(
            datetime(2026, 7, 12, 8, 0)
        )

        self.study_date = self.fixed_now.date() + timedelta(
            days=1
        )

    def create_availability(
        self,
        start_time=time(9, 0),
        end_time=time(12, 0),
    ):
        return Availability.objects.create(
            user=self.user,
            day_of_week=self.study_date.weekday(),
            start_time=start_time,
            end_time=end_time,
        )

    def create_assessment(self, days_until_deadline=7):
        return Assessment.objects.create(
            module=self.module,
            title="Final Examination",
            assessment_type="exam",
            deadline=self.fixed_now + timedelta(
                days=days_until_deadline
            ),
            weighting=60,
        )

    def test_priority_uses_urgency_confidence_and_difficulty(self):
        assessment = self.create_assessment(
            days_until_deadline=1
        )

        score, reason, returned_assessment = (
            calculate_topic_priority(
                self.topic,
                now=self.fixed_now,
            )
        )

        self.assertAlmostEqual(score, 43.0)
        self.assertEqual(returned_assessment, assessment)
        self.assertIn("nearest assessment", reason)
        self.assertIn("confidence 2/5", reason)
        self.assertIn("difficulty 5/5", reason)

    def test_priority_without_assessment(self):
        score, reason, assessment = (
            calculate_topic_priority(
                self.topic,
                now=self.fixed_now,
            )
        )

        expected_score = (
            (6 - self.topic.confidence) * 2
            + self.topic.difficulty
        )

        self.assertEqual(score, expected_score)
        self.assertIsNone(assessment)
        self.assertIn("no upcoming assessment", reason)

    def test_availability_creates_one_hour_slots(self):
        self.create_availability(
            start_time=time(9, 0),
            end_time=time(12, 0),
        )

        slots = build_available_slots(
            self.user,
            now=self.fixed_now,
        )

        study_day_slots = [
            slot
            for slot in slots
            if slot[0].date() == self.study_date
        ]

        self.assertEqual(len(study_day_slots), 3)

        self.assertEqual(
            [slot[0].hour for slot in study_day_slots],
            [9, 10, 11],
        )

        for slot_start, slot_end in study_day_slots:
            self.assertEqual(
                slot_end - slot_start,
                timedelta(hours=1),
            )

    def test_active_session_blocks_overlapping_slot(self):
        start_time = timezone.make_aware(
            datetime.combine(
                self.study_date,
                time(9, 0),
            )
        )

        end_time = start_time + timedelta(hours=1)

        session = StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            scheduled_start=start_time,
            scheduled_end=end_time,
            status=StudySession.Status.SCHEDULED,
        )

        overlapping_start = start_time + timedelta(
            minutes=30
        )

        overlapping_end = end_time + timedelta(
            minutes=30
        )

        self.assertFalse(
            slot_is_available(
                self.user,
                overlapping_start,
                overlapping_end,
            )
        )

        session.status = StudySession.Status.COMPLETED
        session.save(update_fields=["status"])

        self.assertTrue(
            slot_is_available(
                self.user,
                overlapping_start,
                overlapping_end,
            )
        )

    @patch("planner.services.timezone.now")
    def test_schedule_generator_creates_unique_sessions(
        self,
        mocked_now,
    ):
        mocked_now.return_value = self.fixed_now

        second_topic = Topic.objects.create(
            module=self.module,
            name="Database Design",
            difficulty=4,
            confidence=3,
            estimated_hours=Decimal("3.0"),
        )

        assessment = self.create_assessment()
        self.create_availability()

        result = generate_study_schedule(self.user)

        sessions = StudySession.objects.filter(
            user=self.user
        ).order_by("scheduled_start")

        self.assertEqual(result["created"], 2)
        self.assertEqual(result["topics_considered"], 2)
        self.assertEqual(sessions.count(), 2)

        topic_ids = set(
            sessions.values_list(
                "topic_id",
                flat=True,
            )
        )

        self.assertEqual(
            topic_ids,
            {
                self.topic.id,
                second_topic.id,
            },
        )

        session_starts = list(
            sessions.values_list(
                "scheduled_start",
                flat=True,
            )
        )

        self.assertEqual(
            len(session_starts),
            len(set(session_starts)),
        )

        for session in sessions:
            self.assertLessEqual(
                session.scheduled_end,
                assessment.deadline,
            )

            self.assertEqual(
                session.status,
                StudySession.Status.SCHEDULED,
            )

            self.assertIn(
                "Automatically generated",
                session.notes,
            )

            self.assertIn(
                "Priority score",
                session.notes,
            )

    @patch("planner.services.timezone.now")
    def test_generator_does_not_duplicate_active_topic(
        self,
        mocked_now,
    ):
        mocked_now.return_value = self.fixed_now

        self.create_availability()
        self.create_assessment()

        start_time = timezone.make_aware(
            datetime.combine(
                self.study_date,
                time(9, 0),
            )
        )

        StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            scheduled_start=start_time,
            scheduled_end=start_time + timedelta(hours=1),
            status=StudySession.Status.SCHEDULED,
        )

        result = generate_study_schedule(self.user)

        self.assertEqual(result["created"], 0)
        self.assertEqual(result["topics_considered"], 0)

        self.assertEqual(
            StudySession.objects.filter(
                user=self.user,
                topic=self.topic,
            ).count(),
            1,
        )


class PlannerViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student",
            password="TestingPassword123!",
        )

        self.other_user = User.objects.create_user(
            username="other_student",
            password="TestingPassword123!",
        )

        self.client = Client()

        self.client.login(
            username="student",
            password="TestingPassword123!",
        )

        self.module = Module.objects.create(
            user=self.user,
            name="Web Development",
            code="WEB101",
        )

        self.topic = Topic.objects.create(
            module=self.module,
            name="Django Views",
            difficulty=4,
            confidence=3,
            estimated_hours=Decimal("3.0"),
        )

        self.fixed_now = timezone.make_aware(
            datetime(2026, 7, 12, 8, 0)
        )

        self.study_date = self.fixed_now.date() + timedelta(
            days=1
        )

    def create_session(
        self,
        status=StudySession.Status.SCHEDULED,
        actual_minutes=0,
        hour=9,
    ):
        start_time = timezone.make_aware(
            datetime.combine(
                self.study_date,
                time(hour, 0),
            )
        )

        return StudySession.objects.create(
            user=self.user,
            topic=self.topic,
            scheduled_start=start_time,
            scheduled_end=start_time + timedelta(hours=1),
            status=status,
            actual_minutes=actual_minutes,
        )

    def test_dashboard_requires_login(self):
        logged_out_client = Client()

        response = logged_out_client.get(
            reverse("planner:dashboard")
        )

        self.assertEqual(response.status_code, 302)

        self.assertIn(
            reverse("login"),
            response.url,
        )

    def test_student_registration_creates_and_logs_in_user(self):
        self.client.logout()

        response = self.client.post(
            reverse("register"),
            {
                "username": "new_student",
                "password1": "TestingAccount#4821",
                "password2": "TestingAccount#4821",
            },
        )

        self.assertRedirects(
            response,
            reverse("planner:dashboard"),
        )

        self.assertTrue(
            User.objects.filter(
                username="new_student"
            ).exists()
        )

        self.assertIn(
            "_auth_user_id",
            self.client.session,
        )

    def test_module_can_be_added_edited_and_deleted(self):
        add_response = self.client.post(
            reverse("planner:modules"),
            {
                "name": "Computer Networks",
                "code": "NET101",
            },
        )

        self.assertRedirects(
            add_response,
            reverse("planner:modules"),
        )

        module = Module.objects.get(
            user=self.user,
            code="NET101",
        )

        edit_response = self.client.post(
            reverse(
                "planner:module_edit",
                args=[module.id],
            ),
            {
                "name": "Advanced Computer Networks",
                "code": "NET201",
            },
        )

        self.assertRedirects(
            edit_response,
            reverse("planner:modules"),
        )

        module.refresh_from_db()

        self.assertEqual(
            module.name,
            "Advanced Computer Networks",
        )

        self.assertEqual(module.code, "NET201")

        delete_response = self.client.post(
            reverse(
                "planner:module_delete",
                args=[module.id],
            )
        )

        self.assertRedirects(
            delete_response,
            reverse("planner:modules"),
        )

        self.assertFalse(
            Module.objects.filter(id=module.id).exists()
        )

    def test_user_cannot_edit_another_users_module(self):
        other_module = Module.objects.create(
            user=self.other_user,
            name="Private Module",
            code="PRIVATE",
        )

        response = self.client.get(
            reverse(
                "planner:module_edit",
                args=[other_module.id],
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_session_can_be_completed_with_actual_minutes(self):
        session = self.create_session()

        response = self.client.post(
            reverse(
                "planner:update_session_status",
                args=[session.id, "complete"],
            ),
            {
                "actual_minutes": "45",
            },
        )

        self.assertRedirects(
            response,
            reverse("planner:sessions"),
        )

        session.refresh_from_db()

        self.assertEqual(
            session.status,
            StudySession.Status.COMPLETED,
        )

        self.assertEqual(
            session.actual_minutes,
            45,
        )

    @patch("planner.services.timezone.now")
    def test_skipped_session_triggers_rescheduling(
        self,
        mocked_now,
    ):
        mocked_now.return_value = self.fixed_now

        Availability.objects.create(
            user=self.user,
            day_of_week=self.study_date.weekday(),
            start_time=time(9, 0),
            end_time=time(12, 0),
        )

        Assessment.objects.create(
            module=self.module,
            title="Coursework",
            assessment_type="coursework",
            deadline=self.fixed_now + timedelta(days=7),
            weighting=50,
        )

        original_session = self.create_session()

        response = self.client.post(
            reverse(
                "planner:update_session_status",
                args=[original_session.id, "skip"],
            )
        )

        self.assertRedirects(
            response,
            reverse("planner:sessions"),
        )

        original_session.refresh_from_db()

        self.assertEqual(
            original_session.status,
            StudySession.Status.SKIPPED,
        )

        replacement_sessions = StudySession.objects.filter(
            user=self.user,
            topic=self.topic,
            status=StudySession.Status.SCHEDULED,
        ).exclude(id=original_session.id)

        self.assertTrue(
            replacement_sessions.exists()
        )

    def test_dashboard_displays_correct_statistics(self):
        self.create_session(
            status=StudySession.Status.COMPLETED,
            actual_minutes=90,
            hour=9,
        )

        self.create_session(
            status=StudySession.Status.SKIPPED,
            actual_minutes=0,
            hour=11,
        )

        response = self.client.get(
            reverse("planner:dashboard")
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.context["module_count"],
            1,
        )

        self.assertEqual(
            response.context["topic_count"],
            1,
        )

        self.assertEqual(
            response.context["session_count"],
            2,
        )

        self.assertEqual(
            response.context["completed_count"],
            1,
        )

        self.assertEqual(
            response.context["skipped_count"],
            1,
        )

        self.assertEqual(
            response.context["active_count"],
            0,
        )

        self.assertEqual(
            response.context["total_hours"],
            1.5,
        )

        self.assertEqual(
            response.context["completion_percentage"],
            50,
        )