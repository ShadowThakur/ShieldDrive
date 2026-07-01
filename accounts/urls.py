from django.urls import path
from . import views
from django.contrib import admin
from django.urls import path, include

urlpatterns = [

    # ───────── AUTH ─────────
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),

    # ───────── PASSWORD RESET (OTP BASED) ─────────
    path(
        "forgot-password/",
        views.forgot_password_view,
        name="forgot_password"
    ),
    path(
        "reset-password/otp/",
        views.reset_password_otp_view,
        name="reset_password_otp"
    ),
    path(
        "reset-password/new/",
        views.reset_password_form_view,
        name="reset_password_form"
    ),

    # ───────── EMAIL / OTP VERIFICATION ─────────
    path(
        "verify-otp/",
        views.verify_otp_view,
        name="verify_otp"
    ),
    path(
        "verify-email/sent/",
        views.email_verification_sent_view,
        name="email_verification_sent"
    ),

    # ───────── DASHBOARD ─────────
    path("dashboard/", views.dashboard_view, name="dashboard"),

    # ───────── UPLOAD ─────────
    path("upload/", views.upload_view, name="upload"),
    path("api/upload/", views.upload_encrypted_file, name="upload_api"),

    # ───────── FILES ─────────
    path("files/", views.files_view, name="files"),
    path(
        "download/<int:file_id>/",
        views.download_encrypted,
        name="download_encrypted"
    ),
    path(
        "delete/<int:file_id>/",
        views.delete_file,
        name="delete_file"
    ),

    # ───────── SECURITY ─────────
    path(
        "api/security-log/",
        views.log_security_event,
        name="security_log"
    ),
    path(
        "api/decrypt-status/<int:file_id>/",
        views.decrypt_status,
        name="decrypt_status"
    ),
    path(
        "api/mark-downloaded/<int:file_id>/",
        views.mark_file_downloaded,
        name="mark_file_downloaded"
    ),
]
