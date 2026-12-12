from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import InterviewAnswer, InterviewQuestion, InterviewSession
from .services.analytics_service import build_user_analytics
from .services.answer_evaluator import (
    compute_tfidf_cosine_similarity,
    evaluate_answer,
    evaluate_concept_coverage,
)
from .services.keyword_extractor import extract_keywords
from .services.question_service import select_questions_for_session
from .services.recommendation_engine import get_personalized_recommendations
from .services.text_preprocessor import clean_text, preprocess_text, remove_stopwords, tokenize


class NLPEvaluationEngineTests(TestCase):
    def test_text_preprocessing_pipeline(self):
        raw = "Python's Inheritance allows a class to reuse methods & attributes!"
        cleaned = clean_text(raw)
        self.assertNotIn("!", cleaned)
        self.assertEqual(cleaned, cleaned.lower())

        tokens = tokenize(cleaned)
        self.assertIn("inheritance", tokens)

        filtered = remove_stopwords(tokens)
        self.assertNotIn("to", filtered)
        self.assertIn("inheritance", filtered)

        proc = preprocess_text(raw)
        self.assertTrue(len(proc["stemmed_tokens"]) > 0)

    def test_keyword_extraction(self):
        text = (
            "Database indexes use B-tree structures to speed up read queries "
            "while introducing write overhead and extra disk storage."
        )
        keywords = extract_keywords(text, max_keywords=8)
        self.assertIn("indexes", keywords)
        self.assertIn("queries", keywords)

    def test_tfidf_cosine_similarity_and_concept_coverage(self):
        ref = (
            "Inheritance in Python allows a child class to derive from a parent class, "
            "inheriting methods and attributes for code reusability."
        )
        good = (
            "Inheritance lets a child class inherit methods and attributes from a parent class, "
            "which promotes code reusability."
        )
        unrelated = "Bananas and apples are healthy fruits rich in vitamins."

        sim_good = compute_tfidf_cosine_similarity(ref, good)
        sim_bad = compute_tfidf_cosine_similarity(ref, unrelated)
        self.assertGreater(sim_good, sim_bad)
        self.assertGreater(sim_good, 30.0)

        proc = preprocess_text(good)
        cov, matched, missing = evaluate_concept_coverage(
            ["code reusability", "parent class", "child class", "inheriting methods", "inheriting attributes"],
            proc["cleaned_text"],
            set(proc["stemmed_tokens"]),
        )
        self.assertGreaterEqual(cov, 80.0)
        self.assertIn("parent class", matched)
        self.assertEqual(len(missing), 0)

    def test_evaluate_answer_empty_filler_and_strong(self):
        concepts = ["code reusability", "parent class", "child class", "inheriting methods", "inheriting attributes"]
        ref = (
            "Inheritance allows a child class to derive from a parent class, "
            "inheriting methods and inheriting attributes to improve code reusability."
        )

        # Empty answer
        empty_res = evaluate_answer("", ref, concepts, "Python")
        self.assertEqual(empty_res["score"], 0.0)
        self.assertEqual(empty_res["missing_concepts"], concepts)

        # Repetitive filler answer should not score high despite length
        filler = " ".join(["very good important thing stuff nice answer"] * 25)
        filler_res = evaluate_answer(filler, ref, concepts, "Python")
        self.assertLessEqual(filler_res["score"], 30.0)

        # Strong answer
        strong = (
            "Inheritance lets a child class extend a parent class by inheriting methods "
            "and inheriting attributes, which improves code reusability across programs."
        )
        strong_res = evaluate_answer(strong, ref, concepts, "Python")
        self.assertGreater(strong_res["score"], 70.0)
        self.assertGreater(strong_res["concept_coverage"], 75.0)


class InterviewWorkflowAndSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_questions")

    def setUp(self):
        self.user_a = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="Password#123",
        )
        self.user_a.profile.onboarding_completed = True
        self.user_a.profile.target_role = "Python Developer"
        self.user_a.profile.save()

        self.user_b = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="Password#123",
        )
        self.user_b.profile.onboarding_completed = True
        self.user_b.profile.save()

    def test_question_selection_returns_unique_questions(self):
        qs = select_questions_for_session(
            user=self.user_a,
            job_role="Python Developer",
            category="Python",
            difficulty="Easy",
            total_questions=5,
        )
        self.assertEqual(len(qs), 5)
        self.assertEqual(len({q.id for q in qs}), 5)

    def test_full_mock_interview_flow_analytics_and_recommendations(self):
        self.client.force_login(self.user_a)

        # 1. Start interview via Setup view
        setup_resp = self.client.post(
            reverse("interviews:setup"),
            {
                "job_role": "Python Developer",
                "category": "Python",
                "difficulty": "Easy",
                "total_questions": 5,
                "experience_level": "Fresher",
            },
        )
        session = InterviewSession.objects.get(user=self.user_a)
        self.assertRedirects(
            setup_resp,
            reverse("interviews:workspace", args=[session.id]),
        )
        self.assertEqual(session.answers.count(), 5)

        # 2. Save answers in workspace
        answers = list(session.answers.order_by("question_order"))
        for idx, ans in enumerate(answers, start=1):
            sample_text = (
                f"{ans.question.reference_answer}"
                if idx <= 3
                else "Short incomplete note."
            )
            action = "next" if idx < 5 else "review"
            ws_resp = self.client.post(
                f"{reverse('interviews:workspace', args=[session.id])}?q={idx}",
                {"user_answer": sample_text, "action": action},
            )
            if idx < 5:
                self.assertEqual(ws_resp.status_code, 302)
                self.assertIn(f"q={idx + 1}", ws_resp.url)
            else:
                self.assertRedirects(
                    ws_resp,
                    reverse("interviews:review", args=[session.id]),
                )

        # 3. Submit interview
        submit_url = reverse("interviews:submit", args=[session.id])
        submit_resp = self.client.post(submit_url)
        report_url = reverse("interviews:report", args=[session.id])
        self.assertRedirects(submit_resp, report_url)

        session.refresh_from_db()
        self.assertEqual(session.status, "completed")
        self.assertGreater(session.overall_score, 0.0)

        # 4. Duplicate submission is handled safely without error or score reset
        dup_resp = self.client.post(submit_url)
        self.assertRedirects(dup_resp, report_url)

        # 5. Analytics reflects real DB data
        analytics = build_user_analytics(self.user_a)
        self.assertTrue(analytics["has_data"])
        self.assertEqual(analytics["total_interviews"], 1)
        self.assertEqual(analytics["questions_practiced"], 5)
        self.assertEqual(analytics["strongest_category"], "Python")

        # 6. Recommendations work based on history
        recs = get_personalized_recommendations(self.user_a)
        self.assertTrue(recs["has_history"])
        self.assertTrue(len(recs["recommended_questions"]) > 0)

        # 7. History filtering
        hist_resp = self.client.get(
            reverse("interviews:history"),
            {"job_role": "Python Developer", "category": "Python", "difficulty": "Easy"},
        )
        self.assertEqual(hist_resp.status_code, 200)
        self.assertContains(hist_resp, "Python Developer")

    def test_security_user_cannot_access_or_delete_other_users_session(self):
        session_a = InterviewSession.objects.create(
            user=self.user_a,
            job_role="Python Developer",
            category="Python",
            difficulty="Easy",
            total_questions=1,
            status="in_progress",
        )
        q = InterviewQuestion.objects.first()
        InterviewAnswer.objects.create(session=session_a, question=q, question_order=1)

        self.client.force_login(self.user_b)

        # Cannot open workspace, review, report, submit, or delete user A's session
        self.assertEqual(
            self.client.get(reverse("interviews:workspace", args=[session_a.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("interviews:review", args=[session_a.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(reverse("interviews:report", args=[session_a.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("interviews:submit", args=[session_a.id])).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(reverse("interviews:delete", args=[session_a.id])).status_code,
            404,
        )
        self.assertTrue(InterviewSession.objects.filter(id=session_a.id).exists())

    def test_all_public_and_authenticated_pages_render_cleanly(self):
        self.assertEqual(self.client.get(reverse("landing")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:register")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)

        self.client.force_login(self.user_a)
        for url_name in [
            "accounts:onboarding",
            "accounts:profile",
            "accounts:settings",
            "interviews:dashboard",
            "interviews:setup",
            "interviews:question_bank",
            "interviews:analytics",
            "interviews:history",
        ]:
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200, f"Failed rendering {url_name}")

        first_q = InterviewQuestion.objects.first()
        self.assertEqual(
            self.client.get(reverse("interviews:question_detail", args=[first_q.id])).status_code,
            200,
        )
