"""
Question Selection Service.

Selects relevant, non-duplicate interview questions based on target job role,
interview category, difficulty level, and candidate history.
"""
import random
from django.db.models import Avg

from interviews.models import InterviewAnswer, InterviewQuestion

# Maps session-level interview modes to concrete Question Bank categories
MODE_CATEGORY_MAP = {
    "Technical": ["Python", "Java", "Web Development", "Database", "Machine Learning"],
    "Coding concepts": ["Python", "Java", "Web Development", "Database"],
    "HR": ["HR"],
    "Behavioral": ["Behavioral"],
    "Mixed interview": [
        "Python",
        "Java",
        "Web Development",
        "Database",
        "Machine Learning",
        "HR",
        "Behavioral",
    ],
    "Python": ["Python"],
    "Java": ["Java"],
    "Web Development": ["Web Development"],
    "Database": ["Database"],
    "Machine Learning": ["Machine Learning"],
}

ROLE_PRIORITY_CATEGORIES = {
    "Python Developer": ["Python", "Database", "Web Development", "HR", "Behavioral"],
    "Java Developer": ["Java", "Database", "Web Development", "HR", "Behavioral"],
    "Full Stack Developer": ["Web Development", "Python", "Database", "Java", "HR", "Behavioral"],
    "Frontend Developer": ["Web Development", "HR", "Behavioral"],
    "Backend Developer": ["Python", "Java", "Database", "Web Development", "HR", "Behavioral"],
    "Data Analyst": ["Database", "Python", "Machine Learning", "HR", "Behavioral"],
    "Data Scientist": ["Machine Learning", "Python", "Database", "HR", "Behavioral"],
    "Machine Learning Engineer": ["Machine Learning", "Python", "Database", "HR", "Behavioral"],
    "Software Engineer": ["Python", "Java", "Web Development", "Database", "HR", "Behavioral"],
    "HR Interview Candidate": ["HR", "Behavioral"],
}


def select_questions_for_session(
    user,
    job_role: str,
    category: str,
    difficulty: str,
    total_questions: int,
) -> list[InterviewQuestion]:
    """
    Select up to `total_questions` distinct questions prioritized by:
      1. Matching target category & role
      2. Matching requested difficulty
      3. Weak categories or unpracticed questions for the user
    Falls back cleanly if exact filter combinations have fewer items.
    """
    allowed_categories = MODE_CATEGORY_MAP.get(category, [category])
    role_categories = ROLE_PRIORITY_CATEGORIES.get(job_role, allowed_categories)

    # Intersect mode categories with role-relevant categories when possible
    prioritized_categories = [c for c in role_categories if c in allowed_categories]
    if not prioritized_categories:
        prioritized_categories = allowed_categories

    # Find questions user already practiced recently to prefer fresh questions first
    practiced_ids = set(
        InterviewAnswer.objects.filter(session__user=user)
        .exclude(user_answer__exact="")
        .values_list("question_id", flat=True)
    )

    # Find weak categories for this user to gently prioritize improvement areas
    weak_cats = set(
        InterviewAnswer.objects.filter(
            session__user=user,
            session__status="completed",
        )
        .values("question__category")
        .annotate(avg_score=Avg("score"))
        .filter(avg_score__lt=65.0)
        .values_list("question__category", flat=True)
    )

    selected = []
    selected_ids = set()

    def _add_from_queryset(qs):
        candidates = list(qs.exclude(id__in=selected_ids))
        # Sort: unpracticed first, then weak category, then exact role match, with slight shuffle
        random.shuffle(candidates)
        candidates.sort(
            key=lambda q: (
                0 if q.id not in practiced_ids else 1,
                0 if q.category in weak_cats else 1,
                0 if q.job_role == job_role else 1,
            )
        )
        for q in candidates:
            if len(selected) >= total_questions:
                break
            selected.append(q)
            selected_ids.add(q.id)

    # Tier 1: Exact role + prioritized categories + exact difficulty
    _add_from_queryset(
        InterviewQuestion.objects.filter(
            category__in=prioritized_categories,
            difficulty=difficulty,
            job_role=job_role,
        )
    )

    # Tier 2: Prioritized categories + exact difficulty (any role)
    if len(selected) < total_questions:
        _add_from_queryset(
            InterviewQuestion.objects.filter(
                category__in=prioritized_categories,
                difficulty=difficulty,
            )
        )

    # Tier 3: Prioritized categories + any difficulty
    if len(selected) < total_questions:
        _add_from_queryset(
            InterviewQuestion.objects.filter(
                category__in=prioritized_categories,
            )
        )

    # Tier 4: Allowed mode categories (e.g. any technical category)
    if len(selected) < total_questions:
        _add_from_queryset(
            InterviewQuestion.objects.filter(
                category__in=allowed_categories,
            )
        )

    # Tier 5: Final fallback across entire bank so requested count is honored if available
    if len(selected) < total_questions:
        _add_from_queryset(InterviewQuestion.objects.all())

    return selected[:total_questions]
