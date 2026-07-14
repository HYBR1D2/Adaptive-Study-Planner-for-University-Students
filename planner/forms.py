from django import forms

from .models import (
    Assessment,
    Availability,
    Module,
    StudySession,
    Topic,
)


class ModuleForm(forms.ModelForm):
    class Meta:
        model = Module
        fields = ["name", "code"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "For example: Software Engineering",
                }
            ),
            "code": forms.TextInput(
                attrs={
                    "placeholder": "For example: COMP3001",
                }
            ),
        }


class TopicForm(forms.ModelForm):
    class Meta:
        model = Topic
        fields = [
            "module",
            "name",
            "difficulty",
            "confidence",
            "estimated_hours",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "placeholder": "For example: Database Normalisation",
                }
            ),
            "difficulty": forms.NumberInput(
                attrs={
                    "min": 1,
                    "max": 5,
                }
            ),
            "confidence": forms.NumberInput(
                attrs={
                    "min": 1,
                    "max": 5,
                }
            ),
            "estimated_hours": forms.NumberInput(
                attrs={
                    "min": 0.5,
                    "step": 0.5,
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        if user is not None:
            self.fields["module"].queryset = Module.objects.filter(
                user=user
            ).order_by("name")


class AssessmentForm(forms.ModelForm):
    deadline = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={
                "type": "datetime-local",
            },
        ),
    )

    class Meta:
        model = Assessment
        fields = [
            "module",
            "title",
            "assessment_type",
            "deadline",
            "weighting",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "For example: Final Examination",
                }
            ),
            "weighting": forms.NumberInput(
                attrs={
                    "min": 0,
                    "max": 100,
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        if user is not None:
            self.fields["module"].queryset = Module.objects.filter(
                user=user
            ).order_by("name")


class AvailabilityForm(forms.ModelForm):
    class Meta:
        model = Availability
        fields = [
            "day_of_week",
            "start_time",
            "end_time",
        ]
        widgets = {
            "start_time": forms.TimeInput(
                attrs={
                    "type": "time",
                }
            ),
            "end_time": forms.TimeInput(
                attrs={
                    "type": "time",
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        start_time = cleaned_data.get("start_time")
        end_time = cleaned_data.get("end_time")

        if start_time and end_time and end_time <= start_time:
            self.add_error(
                "end_time",
                "End time must be later than start time.",
            )

        return cleaned_data


class StudySessionForm(forms.ModelForm):
    scheduled_start = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={
                "type": "datetime-local",
            },
        ),
    )

    scheduled_end = forms.DateTimeField(
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            format="%Y-%m-%dT%H:%M",
            attrs={
                "type": "datetime-local",
            },
        ),
    )

    class Meta:
        model = StudySession
        fields = [
            "topic",
            "scheduled_start",
            "scheduled_end",
            "status",
            "actual_minutes",
            "notes",
        ]
        widgets = {
            "actual_minutes": forms.NumberInput(
                attrs={
                    "min": 0,
                }
            ),
            "notes": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Optional notes",
                }
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)

        if user is not None:
            self.fields["topic"].queryset = Topic.objects.filter(
                module__user=user
            ).select_related("module").order_by(
                "module__name",
                "name",
            )

    def clean(self):
        cleaned_data = super().clean()

        scheduled_start = cleaned_data.get("scheduled_start")
        scheduled_end = cleaned_data.get("scheduled_end")

        if (
            scheduled_start
            and scheduled_end
            and scheduled_end <= scheduled_start
        ):
            self.add_error(
                "scheduled_end",
                "Ending time must be later than starting time.",
            )

        return cleaned_data