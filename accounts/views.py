from django.contrib import messages
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from interviews.models import InterviewAnswer, InterviewSession

from .forms import (
    LoginForm,
    OnboardingForm,
    PreferencesSettingsForm,
    ProfileUpdateForm,
    RegisterForm,
    StyledPasswordChangeForm,
)
from .models import UserProfile


def register_view(request):
    """Register a new user account and redirect to onboarding."""
    if request.user.is_authenticated:
        return redirect("interviews:dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                "Account created successfully. Let's personalize your preparation plan.",
            )
            return redirect("accounts:onboarding")
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    """Authenticate an existing user and route to onboarding or dashboard."""
    if request.user.is_authenticated:
        return redirect("interviews:dashboard")

    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            profile, _ = UserProfile.objects.get_or_create(user=user)
            next_url = request.POST.get("next") or request.GET.get("next")
            if not profile.onboarding_completed:
                return redirect("accounts:onboarding")
            if next_url:
                return redirect(next_url)
            return redirect("interviews:dashboard")
    else:
        form = LoginForm(request)

    return render(
        request,
        "accounts/login.html",
        {"form": form, "next": request.GET.get("next", "")},
    )


@require_POST
def logout_view(request):
    """Log out the current user safely via POST."""
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("landing")


@login_required
def onboarding_view(request):
    """Configure initial role, experience level, skills, and goals."""
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name()},
    )

    if request.method == "POST":
        form = OnboardingForm(request.POST, instance=profile)
        if form.is_valid():
            saved_profile = form.save(commit=False)
            saved_profile.onboarding_completed = True
            saved_profile.save()
            messages.success(
                request,
                "Your preparation profile is ready. You can start your first mock interview anytime.",
            )
            return redirect("interviews:dashboard")
    else:
        form = OnboardingForm(instance=profile)

    return render(
        request,
        "accounts/onboarding.html",
        {"form": form, "profile": profile},
    )


@login_required
def profile_view(request):
    """Display and update the authenticated user's profile."""
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name()},
    )

    if request.method == "POST":
        form = ProfileUpdateForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            updated_profile = form.save(commit=False)
            updated_profile.onboarding_completed = True
            updated_profile.save()
            request.user.email = form.cleaned_data["email"]
            request.user.save(update_fields=["email"])
            messages.success(request, "Profile updated successfully.")
            return redirect("accounts:profile")
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)

    completed_sessions = InterviewSession.objects.filter(
        user=request.user, status="completed"
    )
    total_sessions = completed_sessions.count()
    total_answers = InterviewAnswer.objects.filter(
        session__user=request.user, session__status="completed"
    ).exclude(user_answer="").count()

    return render(
        request,
        "accounts/profile.html",
        {
            "form": form,
            "profile": profile,
            "skills_list": profile.get_skills_list(),
            "total_sessions": total_sessions,
            "total_answers": total_answers,
        },
    )


@login_required
def settings_view(request):
    """Manage preparation preferences and password security."""
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name()},
    )

    pref_form = PreferencesSettingsForm(instance=profile)
    password_form = StyledPasswordChangeForm(request.user)

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "preferences":
            pref_form = PreferencesSettingsForm(request.POST, instance=profile)
            if pref_form.is_valid():
                pref_form.save()
                messages.success(request, "Preparation preferences saved.")
                return redirect("accounts:settings")
        elif action == "password":
            password_form = StyledPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password updated successfully.")
                return redirect("accounts:settings")

    return render(
        request,
        "accounts/settings.html",
        {
            "profile": profile,
            "pref_form": pref_form,
            "password_form": password_form,
        },
    )
