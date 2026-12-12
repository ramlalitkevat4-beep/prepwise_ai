from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile


class RegisterForm(UserCreationForm):
    """User registration form with full name and email validation."""

    full_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "e.g., Aarav Sharma",
                "autocomplete": "name",
            }
        ),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "you@example.com",
                "autocomplete": "email",
            }
        ),
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Choose a username",
                "autocomplete": "username",
            }
        ),
    )

    class Meta:
        model = User
        fields = ("full_name", "username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "At least 8 characters",
                "autocomplete": "new-password",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Re-enter your password",
                "autocomplete": "new-password",
            }
        )

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        full_name = self.cleaned_data["full_name"].strip()
        parts = full_name.split(None, 1)
        user.first_name = parts[0] if parts else ""
        user.last_name = parts[1] if len(parts) > 1 else ""
        if commit:
            user.save()
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.full_name = full_name
            profile.save()
        return user


class LoginForm(AuthenticationForm):
    """Styled authentication form."""

    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your username",
                "autocomplete": "username",
            }
        )
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Enter your password",
                "autocomplete": "current-password",
            }
        )
    )


class OnboardingForm(forms.ModelForm):
    """Form to capture candidate role, experience, skills, and goals."""

    class Meta:
        model = UserProfile
        fields = (
            "full_name",
            "target_role",
            "experience_level",
            "preferred_category",
            "skills",
            "preparation_goals",
        )
        widgets = {
            "full_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Your full name"}
            ),
            "target_role": forms.Select(attrs={"class": "form-select"}),
            "experience_level": forms.Select(attrs={"class": "form-select"}),
            "preferred_category": forms.Select(attrs={"class": "form-select"}),
            "skills": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g., Python, Django, SQL, REST APIs, Data Structures",
                }
            ),
            "preparation_goals": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "e.g., Crack backend developer interviews within 6 weeks and improve system explanations.",
                }
            ),
        }

    def clean_full_name(self):
        name = self.cleaned_data.get("full_name", "").strip()
        if not name:
            raise forms.ValidationError("Please enter your full name.")
        return name


class ProfileUpdateForm(forms.ModelForm):
    """Profile editing form including account email."""

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )

    class Meta:
        model = UserProfile
        fields = (
            "full_name",
            "target_role",
            "experience_level",
            "preferred_category",
            "skills",
            "preparation_goals",
        )
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "target_role": forms.Select(attrs={"class": "form-select"}),
            "experience_level": forms.Select(attrs={"class": "form-select"}),
            "preferred_category": forms.Select(attrs={"class": "form-select"}),
            "skills": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Python, SQL, Machine Learning, Communication",
                }
            ),
            "preparation_goals": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if self.user:
            self.fields["email"].initial = self.user.email

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        qs = User.objects.filter(email__iexact=email)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise forms.ValidationError("This email is already in use by another account.")
        return email


class PreferencesSettingsForm(forms.ModelForm):
    """Preparation preferences form for the Settings page."""

    class Meta:
        model = UserProfile
        fields = (
            "target_role",
            "experience_level",
            "preferred_category",
            "daily_question_goal",
        )
        widgets = {
            "target_role": forms.Select(attrs={"class": "form-select"}),
            "experience_level": forms.Select(attrs={"class": "form-select"}),
            "preferred_category": forms.Select(attrs={"class": "form-select"}),
            "daily_question_goal": forms.NumberInput(
                attrs={"class": "form-control", "min": 1, "max": 50}
            ),
        }


class StyledPasswordChangeForm(PasswordChangeForm):
    """Bootstrap-styled password change form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})
