from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import UserProfile


class AuthenticationAndProfileTests(TestCase):
    def setUp(self):
        self.register_url = reverse("accounts:register")
        self.login_url = reverse("accounts:login")
        self.logout_url = reverse("accounts:logout")
        self.onboarding_url = reverse("accounts:onboarding")
        self.dashboard_url = reverse("interviews:dashboard")
        self.profile_url = reverse("accounts:profile")
        self.settings_url = reverse("accounts:settings")

    def test_registration_creates_profile_and_redirects_to_onboarding(self):
        response = self.client.post(
            self.register_url,
            {
                "full_name": "Priya Verma",
                "username": "priya_v",
                "email": "priya@example.com",
                "password1": "StrongPass#2026",
                "password2": "StrongPass#2026",
            },
        )
        self.assertRedirects(response, self.onboarding_url)
        user = User.objects.get(username="priya_v")
        self.assertEqual(user.email, "priya@example.com")
        profile = UserProfile.objects.get(user=user)
        self.assertEqual(profile.full_name, "Priya Verma")
        self.assertFalse(profile.onboarding_completed)

    def test_login_logout_and_protected_dashboard(self):
        # Unauthenticated access to dashboard redirects to login
        unauth_resp = self.client.get(self.dashboard_url)
        self.assertEqual(unauth_resp.status_code, 302)
        self.assertIn(self.login_url, unauth_resp.url)

        user = User.objects.create_user(
            username="rahul_k",
            email="rahul@example.com",
            password="SecurePass#99",
        )
        profile = user.profile
        profile.onboarding_completed = True
        profile.save()

        login_resp = self.client.post(
            self.login_url,
            {"username": "rahul_k", "password": "SecurePass#99"},
        )
        self.assertRedirects(login_resp, self.dashboard_url)

        logout_resp = self.client.post(self.logout_url)
        self.assertRedirects(logout_resp, reverse("landing"))

        after_logout = self.client.get(self.dashboard_url)
        self.assertEqual(after_logout.status_code, 302)

    def test_onboarding_updates_user_preferences(self):
        user = User.objects.create_user(
            username="ananya",
            email="ananya@example.com",
            password="SecurePass#99",
        )
        self.client.force_login(user)

        resp = self.client.post(
            self.onboarding_url,
            {
                "full_name": "Ananya Rao",
                "target_role": "Data Scientist",
                "experience_level": "0-2 years",
                "preferred_category": "Technical",
                "skills": "Python, Pandas, Scikit-learn",
                "preparation_goals": "Master ML evaluation metrics",
            },
        )
        self.assertRedirects(resp, self.dashboard_url)
        user.profile.refresh_from_db()
        self.assertTrue(user.profile.onboarding_completed)
        self.assertEqual(user.profile.target_role, "Data Scientist")
        self.assertEqual(user.profile.get_skills_list(), ["Python", "Pandas", "Scikit-learn"])

    def test_profile_and_settings_pages_render_and_update(self):
        user = User.objects.create_user(
            username="vikram",
            email="vikram@example.com",
            password="SecurePass#99",
        )
        self.client.force_login(user)

        resp_profile = self.client.post(
            self.profile_url,
            {
                "full_name": "Vikram Mehta",
                "email": "vikram.new@example.com",
                "target_role": "Backend Developer",
                "experience_level": "2-5 years",
                "preferred_category": "Technical",
                "skills": "Python, Django, PostgreSQL",
                "preparation_goals": "Prepare for senior backend roles",
            },
        )
        self.assertRedirects(resp_profile, self.profile_url)
        user.refresh_from_db()
        self.assertEqual(user.email, "vikram.new@example.com")

        resp_settings = self.client.post(
            self.settings_url,
            {
                "action": "preferences",
                "target_role": "Full Stack Developer",
                "experience_level": "2-5 years",
                "preferred_category": "Mixed interview",
                "daily_question_goal": 10,
            },
        )
        self.assertRedirects(resp_settings, self.settings_url)
        user.profile.refresh_from_db()
        self.assertEqual(user.profile.target_role, "Full Stack Developer")
        self.assertEqual(user.profile.daily_question_goal, 10)
