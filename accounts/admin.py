from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "full_name",
        "target_role",
        "experience_level",
        "preferred_category",
        "onboarding_completed",
        "updated_at",
    )
    list_filter = ("target_role", "experience_level", "preferred_category", "onboarding_completed")
    search_fields = ("user__username", "user__email", "full_name", "skills")
