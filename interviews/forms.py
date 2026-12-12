from django import forms

from accounts.models import UserProfile
from .models import InterviewSession


class InterviewSetupForm(forms.Form):
    """Validates mock interview configuration chosen by the user."""

    QUESTION_COUNT_CHOICES = [
        (5, "5 Questions (Quick Practice)"),
        (10, "10 Questions (Standard Session)"),
        (15, "15 Questions (Full Mock)"),
    ]

    DIFFICULTY_CHOICES = [
        ("Easy", "Easy"),
        ("Medium", "Medium"),
        ("Hard", "Hard"),
    ]

    job_role = forms.ChoiceField(
        choices=UserProfile.ROLE_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    category = forms.ChoiceField(
        choices=InterviewSession.SESSION_CATEGORY_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    difficulty = forms.ChoiceField(
        choices=DIFFICULTY_CHOICES,
        initial="Medium",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    total_questions = forms.TypedChoiceField(
        choices=QUESTION_COUNT_CHOICES,
        coerce=int,
        initial=5,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    experience_level = forms.ChoiceField(
        choices=UserProfile.EXPERIENCE_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
