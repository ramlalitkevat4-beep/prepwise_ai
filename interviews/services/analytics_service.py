"""
Performance Analytics Service.

Aggregates real interview session and answer metrics from SQLite using
Django ORM and Pandas/NumPy for Chart.js visualizations and dashboards.
"""
from collections import Counter
import pandas as pd

from interviews.models import InterviewAnswer, InterviewSession


def build_user_analytics(user) -> dict:
    """
    Compute comprehensive analytics for a user's completed interview sessions.
    Returns empty-state flags cleanly when no completed interviews exist.
    """
    completed_sessions = list(
        InterviewSession.objects.filter(user=user, status="completed").order_by("completed_at", "started_at")
    )
    in_progress_sessions = InterviewSession.objects.filter(
        user=user, status="in_progress"
    ).order_by("-started_at")

    if not completed_sessions:
        return {
            "has_data": False,
            "total_interviews": 0,
            "average_score": 0.0,
            "best_score": 0.0,
            "questions_practiced": 0,
            "strongest_category": "N/A",
            "weakest_category": "N/A",
            "recent_sessions": [],
            "in_progress_sessions": list(in_progress_sessions[:3]),
            "category_breakdown": [],
            "chart_data": {
                "performance_over_time": {"labels": [], "scores": []},
                "category_performance": {"labels": [], "scores": []},
                "score_distribution": {
                    "labels": ["Needs Work (0-39)", "Developing (40-59)", "Good (60-79)", "Strong (80-100)"],
                    "counts": [0, 0, 0, 0],
                },
                "skill_strengths": {"labels": [], "scores": []},
            },
            "top_matched_concepts": [],
            "top_missing_concepts": [],
        }

    session_df = pd.DataFrame(
        [
            {
                "id": s.id,
                "label": (s.completed_at or s.started_at).strftime("%d %b"),
                "role": s.job_role,
                "category": s.category,
                "score": round(float(s.overall_score), 1),
            }
            for s in completed_sessions
        ]
    )

    total_interviews = len(completed_sessions)
    average_score = round(float(session_df["score"].mean()), 1)
    best_score = round(float(session_df["score"].max()), 1)

    answers = list(
        InterviewAnswer.objects.filter(
            session__user=user,
            session__status="completed",
        ).select_related("question")
    )

    answered_list = [a for a in answers if (a.user_answer or "").strip()]
    questions_practiced = len(answered_list)

    # Category-wise stats using Pandas
    category_breakdown = []
    strongest_category = "N/A"
    weakest_category = "N/A"

    if answers:
        ans_df = pd.DataFrame(
            [
                {
                    "category": a.question.category,
                    "score": float(a.score),
                    "concept_coverage": float(a.concept_coverage),
                    "similarity": float(a.similarity_score),
                }
                for a in answers
            ]
        )
        grouped = (
            ans_df.groupby("category")
            .agg(
                avg_score=("score", "mean"),
                avg_concept=("concept_coverage", "mean"),
                count=("score", "count"),
            )
            .reset_index()
            .sort_values("avg_score", ascending=False)
        )

        for _, row in grouped.iterrows():
            category_breakdown.append(
                {
                    "category": row["category"],
                    "avg_score": round(float(row["avg_score"]), 1),
                    "avg_concept": round(float(row["avg_concept"]), 1),
                    "count": int(row["count"]),
                }
            )

        if category_breakdown:
            strongest_category = category_breakdown[0]["category"]
            weakest_category = category_breakdown[-1]["category"]

    # Score distribution across individual answers
    buckets = [0, 0, 0, 0]
    matched_counter = Counter()
    missing_counter = Counter()

    for ans in answers:
        s = float(ans.score)
        if s < 40:
            buckets[0] += 1
        elif s < 60:
            buckets[1] += 1
        elif s < 80:
            buckets[2] += 1
        else:
            buckets[3] += 1

        for c in (ans.matched_concepts or []):
            matched_counter[c] += 1
        for c in (ans.missing_concepts or []):
            missing_counter[c] += 1

    # Recent sessions (newest first)
    recent_sessions = list(reversed(completed_sessions))[:5]

    chart_data = {
        "performance_over_time": {
            "labels": session_df["label"].tolist(),
            "scores": session_df["score"].tolist(),
        },
        "category_performance": {
            "labels": [c["category"] for c in category_breakdown],
            "scores": [c["avg_score"] for c in category_breakdown],
        },
        "score_distribution": {
            "labels": [
                "Needs Work (0-39)",
                "Developing (40-59)",
                "Good (60-79)",
                "Strong (80-100)",
            ],
            "counts": buckets,
        },
        "skill_strengths": {
            "labels": [c["category"] for c in category_breakdown],
            "scores": [c["avg_concept"] for c in category_breakdown],
        },
    }

    return {
        "has_data": True,
        "total_interviews": total_interviews,
        "average_score": average_score,
        "best_score": best_score,
        "questions_practiced": questions_practiced,
        "strongest_category": strongest_category,
        "weakest_category": weakest_category,
        "recent_sessions": recent_sessions,
        "in_progress_sessions": list(in_progress_sessions[:3]),
        "category_breakdown": category_breakdown,
        "chart_data": chart_data,
        "top_matched_concepts": matched_counter.most_common(5),
        "top_missing_concepts": missing_counter.most_common(5),
    }
