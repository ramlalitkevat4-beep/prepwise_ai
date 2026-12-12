from django.contrib import admin

from .models import InterviewAnswer, InterviewQuestion, InterviewSession


@admin.register(InterviewQuestion)
class InterviewQuestionAdmin(admin.ModelAdmin):
    list_display = ("short_question", "category", "job_role", "difficulty", "created_at")
    list_filter = ("category", "difficulty", "job_role")
    search_fields = ("question_text", "reference_answer", "explanation")

    def short_question(self, obj):
        return obj.question_text[:75] + ("..." if len(obj.question_text) > 75 else "")

    short_question.short_description = "Question"


class InterviewAnswerInline(admin.TabularInline):
    model = InterviewAnswer
    extra = 0
    readonly_fields = ("question", "score", "similarity_score", "concept_coverage")


@admin.register(InterviewSession)
class InterviewSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "job_role",
        "category",
        "difficulty",
        "total_questions",
        "overall_score",
        "status",
        "started_at",
    )
    list_filter = ("status", "category", "difficulty", "job_role")
    search_fields = ("user__username", "job_role")
    inlines = [InterviewAnswerInline]


@admin.register(InterviewAnswer)
class InterviewAnswerAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "session",
        "question_order",
        "score",
        "similarity_score",
        "concept_coverage",
        "submitted_at",
    )
    list_filter = ("session__status", "question__category")
