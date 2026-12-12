from django.contrib.auth.models import User
from django.db import models


class InterviewQuestion(models.Model):
    """Structured interview question with expected concepts and reference answer."""

    CATEGORY_CHOICES = [
        ("Python", "Python"),
        ("Java", "Java"),
        ("Web Development", "Web Development"),
        ("Database", "Database"),
        ("Machine Learning", "Machine Learning"),
        ("HR", "HR"),
        ("Behavioral", "Behavioral"),
    ]

    DIFFICULTY_CHOICES = [
        ("Easy", "Easy"),
        ("Medium", "Medium"),
        ("Hard", "Hard"),
    ]

    question_text = models.TextField()
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, db_index=True)
    job_role = models.CharField(max_length=100, db_index=True)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, db_index=True)
    relevant_skills = models.JSONField(default=list, blank=True)
    expected_concepts = models.JSONField(default=list)
    reference_answer = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["category", "difficulty", "id"]
        indexes = [
            models.Index(fields=["category", "difficulty"]),
            models.Index(fields=["job_role", "category"]),
        ]

    def __str__(self):
        preview = self.question_text[:70] + ("..." if len(self.question_text) > 70 else "")
        return f"[{self.category} | {self.difficulty}] {preview}"


class InterviewSession(models.Model):
    """Represents one mock interview practice session owned by a user."""

    STATUS_CHOICES = [
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    SESSION_CATEGORY_CHOICES = [
        ("Mixed interview", "Mixed interview"),
        ("Technical", "Technical"),
        ("Coding concepts", "Coding concepts"),
        ("HR", "HR"),
        ("Behavioral", "Behavioral"),
        ("Python", "Python"),
        ("Java", "Java"),
        ("Web Development", "Web Development"),
        ("Database", "Database"),
        ("Machine Learning", "Machine Learning"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="interview_sessions",
    )
    job_role = models.CharField(max_length=100, db_index=True)
    category = models.CharField(max_length=50, choices=SESSION_CATEGORY_CHOICES, db_index=True)
    difficulty = models.CharField(max_length=20, db_index=True)
    experience_level = models.CharField(max_length=50, default="Fresher")
    total_questions = models.PositiveIntegerField(default=5)
    overall_score = models.FloatField(default=0.0)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="in_progress",
        db_index=True,
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["user", "-started_at"]),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.job_role} ({self.category}, {self.status})"

    @property
    def answered_count(self):
        return self.answers.exclude(user_answer__exact="").count()


class InterviewAnswer(models.Model):
    """Stores a candidate's answer and NLP/ML evaluation metrics for one question."""

    session = models.ForeignKey(
        InterviewSession,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    question = models.ForeignKey(
        InterviewQuestion,
        on_delete=models.CASCADE,
        related_name="user_answers",
    )
    question_order = models.PositiveIntegerField(default=1)
    user_answer = models.TextField(blank=True)
    score = models.FloatField(default=0.0)
    similarity_score = models.FloatField(default=0.0)
    concept_coverage = models.FloatField(default=0.0)
    completeness_score = models.FloatField(default=0.0)
    keyword_coverage = models.FloatField(default=0.0)
    matched_concepts = models.JSONField(default=list)
    missing_concepts = models.JSONField(default=list)
    feedback = models.TextField(blank=True)
    strengths = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["question_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "question"],
                name="unique_question_per_session",
            )
        ]

    def __str__(self):
        return f"Session {self.session_id} Q{self.question_order} ({self.score:.1f})"
