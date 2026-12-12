"""
Personalized Question Recommendation Engine.

Generates study topics, difficulty progression advice, skill gaps, and concrete
practice questions based strictly on real user interview history and profile.
"""
from collections import Counter
from django.db.models import Avg, Count

from accounts.models import UserProfile
from interviews.models import InterviewAnswer, InterviewQuestion, InterviewSession
from .question_service import ROLE_PRIORITY_CATEGORIES


def get_personalized_recommendations(user) -> dict:
    """
    Analyze the user's completed interview answers and profile to produce
    actionable, data-driven recommendations.
    """
    profile, _ = UserProfile.objects.get_or_create(user=user)

    completed_sessions = InterviewSession.objects.filter(
        user=user, status="completed"
    ).order_by("-completed_at")

    completed_answers = InterviewAnswer.objects.filter(
        session__user=user,
        session__status="completed",
    ).select_related("question")

    total_sessions = completed_sessions.count()
    overall_avg = (
        completed_sessions.aggregate(avg=Avg("overall_score"))["avg"] or 0.0
    )

    # Category-level performance
    cat_stats = list(
        completed_answers.values("question__category")
        .annotate(avg_score=Avg("score"), attempts=Count("id"))
        .order_by("avg_score")
    )

    weak_categories = [
        {
            "category": row["question__category"],
            "avg_score": round(row["avg_score"] or 0.0, 1),
            "attempts": row["attempts"],
        }
        for row in cat_stats
        if (row["avg_score"] or 0.0) < 70.0
    ]

    # Collect most frequently missed concepts across evaluated answers
    missed_counter = Counter()
    low_scoring_question_ids = []
    practiced_question_ids = set()

    for ans in completed_answers:
        practiced_question_ids.add(ans.question_id)
        if ans.score < 65.0:
            low_scoring_question_ids.append(ans.question_id)
        for concept in (ans.missing_concepts or []):
            missed_counter[concept] += 1

    topics_to_revise = [
        {"topic": concept, "miss_count": count}
        for concept, count in missed_counter.most_common(6)
    ]

    # Determine difficulty progression recommendation
    if total_sessions == 0:
        if profile.experience_level == "Fresher":
            recommended_difficulty = "Easy"
            difficulty_reason = (
                "Start with Easy questions to establish strong fundamentals and clear concept explanations."
            )
        elif profile.experience_level in ("2-5 years", "5+ years"):
            recommended_difficulty = "Medium"
            difficulty_reason = (
                "Begin with Medium questions aligned with your experience level before advancing to Hard."
            )
        else:
            recommended_difficulty = "Medium"
            difficulty_reason = (
                "Start with Medium questions for balanced conceptual and practical coverage."
            )
    elif overall_avg >= 78.0:
        recommended_difficulty = "Hard"
        difficulty_reason = (
            f"Your average score is {overall_avg:.1f}%. Advance to Hard questions to test deeper architectural and edge-case reasoning."
        )
    elif overall_avg >= 55.0:
        recommended_difficulty = "Medium"
        difficulty_reason = (
            f"Your average score is {overall_avg:.1f}%. Focus on Medium questions to solidify consistency before moving to Hard."
        )
    else:
        recommended_difficulty = "Easy"
        difficulty_reason = (
            f"Your average score is {overall_avg:.1f}%. Reinforce core fundamentals with Easy questions and review missing concepts."
        )

    # Recommend specific questions:
    # 1) Questions from weak categories not yet practiced
    # 2) Previously missed/low-scoring questions to retry
    # 3) Role-aligned unpracticed questions
    recommended_questions = []
    seen_ids = set()

    weak_cat_names = [w["category"] for w in weak_categories]
    if weak_cat_names:
        qs_weak = InterviewQuestion.objects.filter(
            category__in=weak_cat_names,
        ).exclude(id__in=practiced_question_ids)[:4]
        for q in qs_weak:
            recommended_questions.append(q)
            seen_ids.add(q.id)

    if len(recommended_questions) < 6 and low_scoring_question_ids:
        qs_retry = InterviewQuestion.objects.filter(
            id__in=low_scoring_question_ids
        ).exclude(id__in=seen_ids)[:2]
        for q in qs_retry:
            recommended_questions.append(q)
            seen_ids.add(q.id)

    if len(recommended_questions) < 6:
        role_cats = ROLE_PRIORITY_CATEGORIES.get(
            profile.target_role,
            ["Python", "Web Development", "Database", "HR"],
        )
        qs_role = (
            InterviewQuestion.objects.filter(category__in=role_cats)
            .exclude(id__in=seen_ids | practiced_question_ids)
            .order_by("difficulty", "id")[: 6 - len(recommended_questions)]
        )
        for q in qs_role:
            recommended_questions.append(q)
            seen_ids.add(q.id)

    if len(recommended_questions) < 6:
        qs_extra = InterviewQuestion.objects.exclude(id__in=seen_ids)[: 6 - len(recommended_questions)]
        recommended_questions.extend(qs_extra)

    # Skills to improve
    skills_to_improve = []
    for w in weak_categories[:3]:
        skills_to_improve.append(
            f"Strengthen {w['category']} concepts (current avg: {w['avg_score']}%)"
        )
    if not skills_to_improve and profile.target_role:
        role_cats = ROLE_PRIORITY_CATEGORIES.get(profile.target_role, ["Technical"])
        skills_to_improve.append(
            f"Complete a baseline {profile.target_role} session covering {', '.join(role_cats[:3])}"
        )

    return {
        "has_history": total_sessions > 0,
        "target_role": profile.target_role,
        "recommended_difficulty": recommended_difficulty,
        "difficulty_reason": difficulty_reason,
        "weak_categories": weak_categories,
        "topics_to_revise": topics_to_revise,
        "skills_to_improve": skills_to_improve,
        "recommended_questions": recommended_questions,
    }
