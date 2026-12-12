from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("analytics/", views.analytics_view, name="analytics"),
    path("interviews/start/", views.interview_setup_view, name="setup"),
    path("interviews/history/", views.interview_history_view, name="history"),
    path(
        "interviews/session/<int:session_id>/",
        views.interview_workspace_view,
        name="workspace",
    ),
    path(
        "interviews/session/<int:session_id>/review/",
        views.interview_review_view,
        name="review",
    ),
    path(
        "interviews/session/<int:session_id>/submit/",
        views.interview_submit_view,
        name="submit",
    ),
    path(
        "interviews/session/<int:session_id>/report/",
        views.interview_report_view,
        name="report",
    ),
    path(
        "interviews/session/<int:session_id>/delete/",
        views.interview_delete_view,
        name="delete",
    ),
    path("questions/", views.question_bank_view, name="question_bank"),
    path("questions/<int:question_id>/", views.question_detail_view, name="question_detail"),
]
