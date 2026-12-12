from django.contrib.auth.models import User
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class UserProfile(models.Model):
    """Stores candidate preferences, target role, and preparation goals."""

    ROLE_CHOICES = [
        ("Python Developer", "Python Developer"),
        ("Java Developer", "Java Developer"),
        ("Full Stack Developer", "Full Stack Developer"),
        ("Frontend Developer", "Frontend Developer"),
        ("Backend Developer", "Backend Developer"),
        ("Data Analyst", "Data Analyst"),
        ("Data Scientist", "Data Scientist"),
        ("Machine Learning Engineer", "Machine Learning Engineer"),
        ("Software Engineer", "Software Engineer"),
        ("HR Interview Candidate", "HR Interview Candidate"),
    ]

    EXPERIENCE_CHOICES = [
        ("Fresher", "Fresher"),
        ("0-2 years", "0–2 years"),
        ("2-5 years", "2–5 years"),
        ("5+ years", "5+ years"),
    ]

    CATEGORY_PREF_CHOICES = [
        ("Technical", "Technical"),
        ("HR", "HR"),
        ("Behavioral", "Behavioral"),
        ("Coding concepts", "Coding concepts"),
        ("Mixed interview", "Mixed interview"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=150, blank=True)
    target_role = models.CharField(
        max_length=100,
        choices=ROLE_CHOICES,
        default="Python Developer",
    )
    experience_level = models.CharField(
        max_length=50,
        choices=EXPERIENCE_CHOICES,
        default="Fresher",
    )
    preferred_category = models.CharField(
        max_length=50,
        choices=CATEGORY_PREF_CHOICES,
        default="Mixed interview",
    )
    skills = models.TextField(
        blank=True,
        help_text="Comma-separated list of skills (e.g., Python, Django, SQL)",
    )
    preparation_goals = models.TextField(blank=True)
    daily_question_goal = models.PositiveIntegerField(default=5)
    onboarding_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.display_name} ({self.target_role})"

    @property
    def display_name(self):
        return self.full_name.strip() or self.user.get_full_name().strip() or self.user.username

    def get_skills_list(self):
        """Return cleaned list of individual skills."""
        if not self.skills:
            return []
        return [s.strip() for s in self.skills.split(",") if s.strip()]


@receiver(post_save, sender=User)
def create_or_ensure_user_profile(sender, instance, created, **kwargs):
    """Automatically create a UserProfile when a new User registers."""
    if created:
        UserProfile.objects.get_or_create(
            user=instance,
            defaults={"full_name": instance.get_full_name()},
        )
