from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import (
    HttpResponse,
    JsonResponse,
    Http404
)
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.utils import timezone
from django.utils.timezone import localtime
from django.db.models import Sum
from .models import EmailOTP

from datetime import timedelta
import json
import boto3

from .models import (
    EncryptedFile,
    SecurityEvent,
    DecryptionAttempt,
    LoginAttempt
)

from django.contrib.auth.tokens import default_token_generator
from django.utils.http import (
    urlsafe_base64_encode,
    urlsafe_base64_decode
)
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail


# =========================================================
# REGISTER + EMAIL VERIFICATION
# =========================================================

from django.contrib.auth.models import User
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.conf import settings

from django.core.mail import send_mail
from django.conf import settings
from datetime import timedelta
from django.utils import timezone
import random


import random
from django.core.mail import send_mail
from .models import EmailOTP


def register_view(request):
    # 🧹 AUTO CLEAN unverified users after 30 minutes
    User.objects.filter(
        is_active=False,
        date_joined__lt=timezone.now() - timedelta(minutes=30)
    ).delete()

    if request.method == "POST":
        username = request.POST["username"]
        password = request.POST["password"]
        email = request.POST["email"]

        if User.objects.filter(username=username).exists():
            return render(request, "register.html", {
                "error": "Username already exists"
            })

        if User.objects.filter(email=email).exists():
            return render(request, "register.html", {
                "error": "Email already registered"
            })

        # 🔐 CREATE USER (INACTIVE UNTIL OTP VERIFIED)
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            is_active=False
        )

        # 🔢 GENERATE OTP
        otp = str(random.randint(100000, 999999))

        # ⏱ STORE OTP + TIME IN SESSION
        request.session["verify_user_id"] = user.id
        request.session["email_otp"] = otp
        request.session["otp_created_at"] = timezone.now().isoformat()

        # 📧 SEND OTP EMAIL
        send_mail(
            subject="ShieldDrive Email Verification OTP",
            message=f"Your ShieldDrive verification OTP is:\n\n{otp}\n\nThis OTP is valid for 10 minutes.",
            from_email="shielddrive.noreply@gmail.com",
            recipient_list=[email],
        )

        return redirect("verify_otp")

    return render(request, "register.html")







def verify_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (User.DoesNotExist, ValueError, TypeError):
        user = None

    if user and default_token_generator.check_token(user, token):
        user.is_active = True
        user.save()
        return render(request, "email_verified.html")

    return render(request, "email_verification_failed.html")


# =========================================================
# LOGIN + RATE LIMIT + VERIFICATION GUARD
# =========================================================

def login_view(request):
    user = None
    auth_user = None
    current_ip = None

    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        # 1️⃣ Check user exists
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return render(request, "login.html", {
                "error": "Account not registered. Please register first."
            })

        # 2️⃣ Block unverified users
        if not user.is_active:
            otp = str(random.randint(100000, 999999))

            request.session["verify_user_id"] = user.id
            request.session["email_otp"] = otp
            request.session["otp_created_at"] = timezone.now().isoformat()

            send_mail(
                subject="ShieldDrive Email Verification OTP",
                message=f"Your ShieldDrive verification OTP is:\n\n{otp}\n\nThis OTP is valid for 10 minutes.",
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[user.email],
            )

            SecurityEvent.objects.create(
                user=user,
                event="Login blocked: email not verified",
                ip_address=get_client_ip(request)
            )

            return redirect("verify_otp")

        # 3️⃣ Check login attempts
        attempt, _ = LoginAttempt.objects.get_or_create(user=user)

        if attempt.is_blocked():
            SecurityEvent.objects.create(
                user=user,
                event="Blocked login attempt",
                ip_address=get_client_ip(request)
            )
            return render(request, "login.html", {
                "error": "Account temporarily locked. Try again later."
            })

        # 4️⃣ Authenticate password
        auth_user = authenticate(request, username=username, password=password)

        if auth_user is None:
            attempt.failed_count += 1

            SecurityEvent.objects.create(
                user=user,
                event="Failed login attempt",
                ip_address=get_client_ip(request)
            )

            if attempt.failed_count >= 5:
                attempt.blocked_until = timezone.now() + timedelta(minutes=5)

                SecurityEvent.objects.create(
                    user=user,
                    event="Account locked due to multiple failed attempts",
                    ip_address=get_client_ip(request)
                )

            attempt.save()
            return render(request, "login.html", {
                "error": "Incorrect password."
            })

        # ✅ SUCCESS LOGIN STARTS HERE
        current_ip = get_client_ip(request)

        last_login_event = SecurityEvent.objects.filter(
            user=user,
            event="Successful login"
        ).order_by("-created_at").first()

        previous_ip = last_login_event.ip_address if last_login_event else None

        SecurityEvent.objects.create(
            user=user,
            event="Successful login",
            ip_address=current_ip
        )

        # 5️⃣ Unusual login alert
        if previous_ip and previous_ip != current_ip:
            location = get_geo_location(current_ip)
            device_info = get_device_info(request)
            
            send_mail(
                subject="⚠️ ShieldDrive Security Alert: New Login Detected",
                message=f"""
We detected a new login to your ShieldDrive account.

📍 Location: {location}
🌐 IP Address: {current_ip}
📱 Device: {device_info}
🕒 Time: {timezone.now().strftime('%d %b %Y, %I:%M %p')}

Was this you?

If NOT:
• Change your password immediately
• Review recent activity in your dashboard

If this was you, no action is needed.
""",
        from_email=settings.EMAIL_HOST_USER,
        recipient_list=[user.email],
    )


        # 6️⃣ Reset attempts & login user
        attempt.failed_count = 0
        attempt.blocked_until = None
        attempt.save(update_fields=["failed_count", "blocked_until"])

        login(request, auth_user)
        return redirect("dashboard")

    # GET request
    return render(request, "login.html")




# =========================================================
# DASHBOARD
# =========================================================

from django.contrib.auth.decorators import login_required
from django.db.models import Sum

@login_required
def dashboard_view(request):
    user = request.user
    files = EncryptedFile.objects.filter(owner=user)

    # 🔐 last successful login event (with IP)
    last_login_event = SecurityEvent.objects.filter(
        user=user,
        event="Successful login"
    ).order_by("-created_at").first()

    context = {
        "user": user,
        "total_files": files.count(),
        "total_size": files.aggregate(Sum("size"))["size__sum"] or 0,
        "last_login": user.last_login,
        "last_login_event": last_login_event,
        "recent_files": files.order_by("-uploaded_at")[:5],
        "security_events": SecurityEvent.objects.filter(
            user=user
        ).order_by("-created_at")[:5],
        "storage_limit": 100 * 1024 * 1024,  # 100 MB
    }

    return render(request, "dashboard.html", context)



# =========================================================
# UPLOAD
# =========================================================

@login_required
def upload_view(request):
    return render(request, "upload.html")


@csrf_exempt
@login_required
def upload_encrypted_file(request):
    if request.method == "POST" and request.FILES.get("file"):
        encrypted_file = request.FILES["file"]

        EncryptedFile.objects.create(
            owner=request.user,
            file=encrypted_file,
            size=encrypted_file.size
        )

        return JsonResponse({"status": "success"})

    return JsonResponse({"status": "failed"}, status=400)


# =========================================================
# FILES
# =========================================================

@login_required
def files_view(request):
    files = EncryptedFile.objects.filter(
        owner=request.user
    ).order_by("-uploaded_at")

    return render(request, "files.html", {"files": files})


@login_required
def download_encrypted(request, file_id):
    ef = get_object_or_404(
        EncryptedFile,
        id=file_id,
        owner=request.user
    )

    response = HttpResponse(
        ef.file.open("rb"),
        content_type="application/octet-stream"
    )
    response["Content-Disposition"] = (
        f'attachment; filename="{ef.file.name.split("/")[-1]}"'
    )
    return response


@login_required
def delete_file(request, file_id):
    file = get_object_or_404(
        EncryptedFile,
        id=file_id,
        owner=request.user
    )

    file.file.delete(save=False)
    file.delete()
    return redirect("files")


# =========================================================
# SECURITY LOGGING + DECRYPTION RATE LIMIT
# =========================================================

@csrf_exempt
@login_required
def log_security_event(request):
    if request.method != "POST":
        return JsonResponse({"status": "failed"}, status=400)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"status": "invalid_json"}, status=400)

    event = data.get("event", "")
    file_id = data.get("file_id")

    if "decryption" in event and file_id:
        attempt, _ = DecryptionAttempt.objects.get_or_create(
            user=request.user,
            file_id=file_id
        )

        attempt.failed_count += 1

        if attempt.failed_count >= 5:
            attempt.blocked_until = timezone.now() + timedelta(minutes=5)

            SecurityEvent.objects.create(
                user=request.user,
                event="Decryption temporarily blocked (too many invalid keys)"
            )

        attempt.save()

    if event:
        SecurityEvent.objects.create(
            user=request.user,
            event=event
        )

    return JsonResponse({"status": "logged"})


@login_required
def decrypt_status(request, file_id):
    attempt = DecryptionAttempt.objects.filter(
        user=request.user,
        file_id=file_id
    ).first()

    if attempt and attempt.is_blocked():
        return JsonResponse({
            "blocked": True,
            "until": localtime(attempt.blocked_until).strftime("%d %b, %I:%M %p")
        })

    return JsonResponse({"blocked": False})


@login_required
def mark_file_downloaded(request, file_id):
    ef = get_object_or_404(
        EncryptedFile,
        id=file_id,
        owner=request.user
    )

    ef.download_count += 1
    ef.last_downloaded_at = timezone.now()
    ef.save(update_fields=["download_count", "last_downloaded_at"])

    return JsonResponse({"status": "ok"})


def verify_otp_view(request):
    user_id = request.session.get("verify_user_id")
    session_otp = request.session.get("email_otp")
    created_at = request.session.get("otp_created_at")

    if not user_id or not session_otp or not created_at:
        return render(request, "verification_failed.html")

    user = User.objects.get(id=user_id)

    # ⏱️ BACKEND OTP EXPIRY (REAL SECURITY)
    otp_created_time = timezone.datetime.fromisoformat(created_at)
    otp_age = timezone.now() - otp_created_time

    if otp_age > timedelta(minutes=10):
        return render(request, "verification_failed.html")

    # 📧 MASK EMAIL
    email = user.email
    masked_email = email[:2] + "*****@" + email.split("@")[1]

    # ⏳ Remaining seconds for timer
    remaining_seconds = max(0, 600 - int(otp_age.total_seconds()))

    if request.method == "POST":
        entered_otp = request.POST.get("otp")

        if entered_otp == session_otp:
            user.is_active = True
            user.save()

            # 🧹 CLEAR SESSION
            request.session.flush()

            return render(request, "email_verified.html")

        return render(request, "verify_otp.html", {
            "error": "Invalid OTP",
            "username": user.username,
            "masked_email": masked_email,
            "remaining_seconds": remaining_seconds,
        })

    return render(request, "verify_otp.html", {
        "username": user.username,
        "masked_email": masked_email,
        "remaining_seconds": remaining_seconds,
    })





def email_verification_sent_view(request):
    return render(request, "email_verification_sent.html")


def forgot_password_view(request):
    if request.method == "POST":
        identifier = request.POST.get("identifier")

        user = (
            User.objects.filter(username=identifier).first()
            or User.objects.filter(email=identifier).first()
        )

        if not user:
            return render(request, "password_reset.html", {
                "error": "Account not found."
            })

        otp = str(random.randint(100000, 999999))

        request.session["reset_user_id"] = user.id
        request.session["reset_otp"] = otp
        request.session["reset_otp_created_at"] = timezone.now().isoformat()

        send_mail(
            subject="ShieldDrive Password Reset OTP",
            message=f"Your password reset OTP is:\n\n{otp}\n\nValid for 10 minutes.",
            from_email="shielddrive.noreply@gmail.com",
            recipient_list=[user.email],
        )

        return redirect("reset_password_otp")

    return render(request, "password_reset.html")



def reset_password_otp_view(request):
    user_id = request.session.get("reset_user_id")
    session_otp = request.session.get("reset_otp")
    created_at = request.session.get("reset_otp_created_at")

    if not user_id or not session_otp or not created_at:
        return render(request, "verification_failed.html")

    user = User.objects.get(id=user_id)

    # ⏱ OTP expiry check
    otp_created_time = timezone.datetime.fromisoformat(created_at)
    otp_age = timezone.now() - otp_created_time

    if otp_age > timedelta(minutes=10):
        return render(request, "verification_failed.html")

    # 📧 MASK EMAIL (FOR TEMPLATE)
    email = user.email
    masked_email = email[:2] + "*****@" + email.split("@")[1]

    remaining_seconds = max(0, 600 - int(otp_age.total_seconds()))

    if request.method == "POST":
        entered_otp = request.POST.get("otp")

        if entered_otp == session_otp:
            return redirect("reset_password_form")

        return render(request, "reset_password_otp.html", {
            "error": "Invalid OTP",
            "masked_email": masked_email,
            "remaining_seconds": remaining_seconds
        })

    return render(request, "reset_password_otp.html", {
        "masked_email": masked_email,
        "remaining_seconds": remaining_seconds
    })



def reset_password_form_view(request):
    user_id = request.session.get("reset_user_id")

    if not user_id:
        return redirect("forgot_password")

    user = User.objects.get(id=user_id)

    if request.method == "POST":
        password1 = request.POST.get("password1")
        password2 = request.POST.get("password2")

        if password1 != password2:
            return render(request, "reset_password_form.html", {
                "error": "Passwords do not match."
            })

        user.set_password(password1)
        user.save()
        
        request.session.flush()
        
        messages.success(
            request,
            "Password reset successful. Please login with your new password."
)
        return redirect("login")

    return render(request, "reset_password_form.html")


def logout_view(request):
    logout(request)
    return redirect("login")

def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0]
    return request.META.get("REMOTE_ADDR")


import requests

def get_geo_location(ip):
    try:
        response = requests.get(f"http://ip-api.com/json/{ip}", timeout=3)
        data = response.json()

        if data.get("status") == "success":
            city = data.get("city", "Unknown city")
            country = data.get("country", "Unknown country")
            return f"{city}, {country}"
    except:
        pass

    return "Unknown location"


def get_device_info(request):
    ua = request.META.get("HTTP_USER_AGENT", "").lower()

    # 📱 Device type
    if "mobile" in ua or "android" in ua or "iphone" in ua:
        device = "📱 Mobile"
    else:
        device = "💻 Desktop"

    # 🧭 OS
    if "android" in ua:
        os = "🤖 Android"
    elif "iphone" in ua or "ipad" in ua:
        os = "🍎 iOS"
    elif "windows" in ua:
        os = "🪟 Windows"
    elif "mac os" in ua:
        os = "🍏 macOS"
    elif "linux" in ua:
        os = "🐧 Linux"
    else:
        os = "❓ Unknown OS"

    # 🌐 Browser
    if "chrome" in ua and "edg" not in ua:
        browser = "🌐 Chrome"
    elif "edg" in ua:
        browser = "🌀 Edge"
    elif "firefox" in ua:
        browser = "🦊 Firefox"
    elif "safari" in ua and "chrome" not in ua:
        browser = "🧭 Safari"
    else:
        browser = "❓ Unknown Browser"

    return f"{device} | {os} | {browser}"

