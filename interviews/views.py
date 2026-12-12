import json
import logging
from datetime import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.models import UserProfile
from .forms import InterviewSetupForm
from .models import InterviewAnswer, InterviewQuestion, InterviewSession
from .services.analytics_service import build_user_analytics
from .services.answer_evaluator import evaluate_answer
from .services.question_service import select_questions_for_session
from .services.recommendation_engine import get_personalized_recommendations

logger = logging.getLogger(__name__)


def landing_view(request):
    """Render the public SaaS marketing landing page."""
    question_count = InterviewQuestion.objects.count()
    categories = [
        {"name": "Python", "topics": "OOP, Decorators, Generators, Django"},
        {"name": "Java", "topics": "JVM, Collections, Multithreading, Interfaces"},
        {"name": "Web Development", "topics": "HTML/CSS, JS, REST APIs, React"},
        {"name": "Database", "topics": "SQL Joins, Indexes, Normalization, ACID"},
        {"name": "Machine Learning", "topics": "TF-IDF, Overfitting, Metrics, NLP"},
        {"name": "HR & Behavioral", "topics": "STAR Method, Strengths, Leadership"},
    ]
    return render(
        request,
        "landing.html",
        {
            "question_count": question_count,
            "categories": categories,
        },
    )


@login_required
def dashboard_view(request):
    """Render the authenticated user's main dashboard."""
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name()},
    )
    analytics = build_user_analytics(request.user)
    recommendations = get_personalized_recommendations(request.user)

    return render(
        request,
        "dashboard/dashboard.html",
        {
            "profile": profile,
            "analytics": analytics,
            "recommendations": recommendations,
            "chart_data_json": json.dumps(analytics["chart_data"]),
        },
    )


@login_required
def analytics_view(request):
    """Render detailed performance analytics with Chart.js visualizations."""
    analytics = build_user_analytics(request.user)
    recommendations = get_personalized_recommendations(request.user)
    return render(
        request,
        "dashboard/analytics.html",
        {
            "analytics": analytics,
            "recommendations": recommendations,
            "chart_data_json": json.dumps(analytics["chart_data"]),
        },
    )


@login_required
def interview_setup_view(request):
    """Configure and start a new mock interview session."""
    profile, _ = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={"full_name": request.user.get_full_name()},
    )

    if request.method == "POST":
        form = InterviewSetupForm(request.POST)
        if form.is_valid():
            job_role = form.cleaned_data["job_role"]
            category = form.cleaned_data["category"]
            difficulty = form.cleaned_data["difficulty"]
            total_questions = form.cleaned_data["total_questions"]
            experience_level = form.cleaned_data["experience_level"]

            selected_questions = select_questions_for_session(
                user=request.user,
                job_role=job_role,
                category=category,
                difficulty=difficulty,
                total_questions=total_questions,
            )

            if not selected_questions:
                messages.error(
                    request,
                    "No interview questions are available in the database yet.",
                )
                return redirect("interviews:setup")

            with transaction.atomic():
                session = InterviewSession.objects.create(
                    user=request.user,
                    job_role=job_role,
                    category=category,
                    difficulty=difficulty,
                    experience_level=experience_level,
                    total_questions=len(selected_questions),
                    status="in_progress",
                )
                answer_objs = [
                    InterviewAnswer(
                        session=session,
                        question=q,
                        question_order=idx,
                    )
                    for idx, q in enumerate(selected_questions, start=1)
                ]
                InterviewAnswer.objects.bulk_create(answer_objs)

            return redirect("interviews:workspace", session_id=session.id)
    else:
        initial_category = request.GET.get("category") or profile.preferred_category
        valid_categories = dict(InterviewSession.SESSION_CATEGORY_CHOICES)
        if initial_category not in valid_categories:
            initial_category = "Mixed interview"

        initial_difficulty = request.GET.get("difficulty")
        if initial_difficulty not in ("Easy", "Medium", "Hard"):
            initial_difficulty = "Easy" if profile.experience_level == "Fresher" else "Medium"

        form = InterviewSetupForm(
            initial={
                "job_role": profile.target_role,
                "category": initial_category,
                "difficulty": initial_difficulty,
                "total_questions": 5,
                "experience_level": profile.experience_level,
            }
        )

    return render(
        request,
        "interviews/setup.html",
        {
            "form": form,
            "profile": profile,
            "total_bank_questions": InterviewQuestion.objects.count(),
        },
    )


@login_required
def interview_workspace_view(request, session_id):
    """Distraction-free workspace showing one interview question at a time."""
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    if session.status == "completed":
        return redirect("interviews:report", session_id=session.id)

    answers = list(
        session.answers.select_related("question").order_by("question_order")
    )
    if not answers:
        messages.error(request, "This interview session has no questions.")
        return redirect("interviews:dashboard")

    total = len(answers)
    try:
        current_order = int(request.GET.get("q", 1))
    except (TypeError, ValueError):
        current_order = 1
    current_order = max(1, min(total, current_order))

    current_answer = answers[current_order - 1]

    if request.method == "POST":
        user_text = request.POST.get("user_answer", "").strip()
        action = request.POST.get("action", "save")

        current_answer.user_answer = user_text
        current_answer.save(update_fields=["user_answer", "submitted_at"])

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            answered_total = sum(1 for a in answers if (a.id == current_answer.id and user_text) or (a.id != current_answer.id and a.user_answer.strip()))
            return JsonResponse(
                {
                    "saved": True,
                    "answered_count": answered_total,
                    "total_questions": total,
                    "saved_at": timezone.localtime().strftime("%I:%M %p"),
                }
            )

        if action == "prev" and current_order > 1:
            return redirect(f"{request.path}?q={current_order - 1}")
        if action == "next" and current_order < total:
            return redirect(f"{request.path}?q={current_order + 1}")
        if action == "review":
            return redirect("interviews:review", session_id=session.id)

        messages.success(request, f"Answer saved for Question {current_order}.")
        return redirect(f"{request.path}?q={current_order}")

    answered_count = sum(1 for a in answers if (a.user_answer or "").strip())
    progress_pct = round((current_order / total) * 100)

    return render(
        request,
        "interviews/workspace.html",
        {
            "session": session,
            "answers": answers,
            "current_answer": current_answer,
            "current_order": current_order,
            "total": total,
            "answered_count": answered_count,
            "progress_pct": progress_pct,
        },
    )


@login_required
def interview_review_view(request, session_id):
    """Pre-submission review screen summarizing answered and unanswered questions."""
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    if session.status == "completed":
        return redirect("interviews:report", session_id=session.id)

    answers = list(
        session.answers.select_related("question").order_by("question_order")
    )
    answered_count = sum(1 for a in answers if (a.user_answer or "").strip())
    unanswered_count = len(answers) - answered_count

    return render(
        request,
        "interviews/review.html",
        {
            "session": session,
            "answers": answers,
            "answered_count": answered_count,
            "unanswered_count": unanswered_count,
        },
    )


@login_required
@require_POST
def interview_submit_view(request, session_id):
    """
    Evaluate all answers in the session via NLP/ML engine and finalize the session.
    Uses atomic locking to prevent duplicate submissions.
    """
    with transaction.atomic():
        session = get_object_or_404(
            InterviewSession.objects.select_for_update(),
            id=session_id,
            user=request.user,
        )

        if session.status == "completed":
            messages.info(request, "This interview session was already submitted.")
            return redirect("interviews:report", session_id=session.id)

        answers = list(
            session.answers.select_related("question").order_by("question_order")
        )

        if not answers:
            messages.error(request, "Cannot submit an empty interview session.")
            return redirect("interviews:dashboard")

        total_score = 0.0
        for ans in answers:
            result = evaluate_answer(
                user_answer=ans.user_answer,
                reference_answer=ans.question.reference_answer,
                expected_concepts=ans.question.expected_concepts,
                category=ans.question.category,
            )
            ans.score = result["score"]
            ans.similarity_score = result["similarity_score"]
            ans.concept_coverage = result["concept_coverage"]
            ans.completeness_score = result["completeness_score"]
            ans.keyword_coverage = result["keyword_coverage"]
            ans.matched_concepts = result["matched_concepts"]
            ans.missing_concepts = result["missing_concepts"]
            ans.strengths = result["strengths"]
            ans.feedback = result["feedback"]
            ans.save(
                update_fields=[
                    "score",
                    "similarity_score",
                    "concept_coverage",
                    "completeness_score",
                    "keyword_coverage",
                    "matched_concepts",
                    "missing_concepts",
                    "strengths",
                    "feedback",
                    "submitted_at",
                ]
            )
            total_score += ans.score

        session.overall_score = round(total_score / len(answers), 1)
        session.status = "completed"
        session.completed_at = timezone.now()
        session.save(update_fields=["overall_score", "status", "completed_at"])

    messages.success(request, "Interview submitted and evaluated successfully.")
    return redirect("interviews:report", session_id=session.id)


@login_required
def interview_report_view(request, session_id):
    """Display the detailed NLP/ML evaluation report for a completed session."""
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    if session.status != "completed":
        return redirect("interviews:workspace", session_id=session.id)

    answers = list(
        session.answers.select_related("question").order_by("question_order")
    )
    answered_list = [a for a in answers if (a.user_answer or "").strip()]
    avg_score = round(sum(a.score for a in answers) / len(answers), 1) if answers else 0.0

    strongest_answer = max(answers, key=lambda a: a.score) if answers else None
    weakest_answer = min(answers, key=lambda a: a.score) if answers else None

    all_matched = []
    all_missing = []
    for a in answers:
        for c in (a.matched_concepts or []):
            if c not in all_matched:
                all_matched.append(c)
        for c in (a.missing_concepts or []):
            if c not in all_missing:
                all_missing.append(c)

    return render(
        request,
        "interviews/report.html",
        {
            "session": session,
            "answers": answers,
            "answered_count": len(answered_list),
            "avg_score": avg_score,
            "strongest_answer": strongest_answer,
            "weakest_answer": weakest_answer,
            "all_matched": all_matched,
            "all_missing": all_missing,
        },
    )


@login_required
def interview_history_view(request):
    """Display filterable, paginated interview history for the logged-in user."""
    sessions_qs = InterviewSession.objects.filter(user=request.user).order_by("-started_at")

    role_filter = request.GET.get("job_role", "").strip()
    category_filter = request.GET.get("category", "").strip()
    difficulty_filter = request.GET.get("difficulty", "").strip()
    date_filter = request.GET.get("date", "").strip()

    if role_filter:
        sessions_qs = sessions_qs.filter(job_role=role_filter)
    if category_filter:
        sessions_qs = sessions_qs.filter(category=category_filter)
    if difficulty_filter:
        sessions_qs = sessions_qs.filter(difficulty=difficulty_filter)
    if date_filter:
        try:
            parsed_date = datetime.strptime(date_filter, "%Y-%m-%d").date()
            sessions_qs = sessions_qs.filter(started_at__date=parsed_date)
        except ValueError:
            pass

    paginator = Paginator(sessions_qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    # Summary comparison across filtered completed sessions
    completed_filtered = [s for s in sessions_qs if s.status == "completed"]
    avg_filtered = (
        round(sum(s.overall_score for s in completed_filtered) / len(completed_filtered), 1)
        if completed_filtered
        else 0.0
    )

    return render(
        request,
        "interviews/history.html",
        {
            "page_obj": page_obj,
            "role_choices": [r[0] for r in UserProfile.ROLE_CHOICES],
            "category_choices": [c[0] for c in InterviewSession.SESSION_CATEGORY_CHOICES],
            "difficulty_choices": ["Easy", "Medium", "Hard"],
            "filters": {
                "job_role": role_filter,
                "category": category_filter,
                "difficulty": difficulty_filter,
                "date": date_filter,
            },
            "completed_count": len(completed_filtered),
            "avg_filtered": avg_filtered,
        },
    )


@login_required
@require_POST
def interview_delete_view(request, session_id):
    """Delete an interview session belonging strictly to the authenticated user."""
    session = get_object_or_404(InterviewSession, id=session_id, user=request.user)
    session.delete()
    messages.success(request, "Interview session deleted.")
    return redirect("interviews:history")


@login_required
def question_bank_view(request):
    """Browse, search, and filter the structured interview question bank."""
    qs = InterviewQuestion.objects.all().order_by("category", "difficulty", "id")

    category = request.GET.get("category", "").strip()
    difficulty = request.GET.get("difficulty", "").strip()
    role = request.GET.get("job_role", "").strip()
    query = request.GET.get("q", "").strip()

    if category:
        qs = qs.filter(category=category)
    if difficulty:
        qs = qs.filter(difficulty=difficulty)
    if role:
        qs = qs.filter(job_role=role)
    if query:
        qs = qs.filter(
            Q(question_text__icontains=query)
            | Q(explanation__icontains=query)
            | Q(reference_answer__icontains=query)
        )

    paginator = Paginator(qs, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    return render(
        request,
        "interviews/question_bank.html",
        {
            "page_obj": page_obj,
            "total_matching": qs.count(),
            "categories": [c[0] for c in InterviewQuestion.CATEGORY_CHOICES],
            "difficulties": [d[0] for d in InterviewQuestion.DIFFICULTY_CHOICES],
            "roles": [r[0] for r in UserProfile.ROLE_CHOICES],
            "filters": {
                "category": category,
                "difficulty": difficulty,
                "job_role": role,
                "q": query,
            },
        },
    )


@login_required
def question_detail_view(request, question_id):
    """Show full details, expected concepts, reference answer, and user attempts."""
    question = get_object_or_404(InterviewQuestion, id=question_id)
    user_attempts = (
        InterviewAnswer.objects.filter(
            session__user=request.user,
            session__status="completed",
            question=question,
        )
        .select_related("session")
        .order_by("-submitted_at")[:5]
    )

    return render(
        request,
        "interviews/question_detail.html",
        {
            "question": question,
            "user_attempts": user_attempts,
        },
    )
