from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import uuid
import random


class EncryptedFile(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to="encrypted/")
    size = models.BigIntegerField(default=0)  # ✅ IMPORTANT
    uploaded_at = models.DateTimeField(auto_now_add=True)

    download_count = models.PositiveIntegerField(default=0)
    last_downloaded_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.file.name

class SecurityEvent(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    event = models.CharField(max_length=255)
    ip_address = models.GenericIPAddressField(null=True, blank=True) 
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.event}"

class DecryptionAttempt(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.ForeignKey(EncryptedFile, on_delete=models.CASCADE)

    failed_count = models.IntegerField(default=0)
    blocked_until = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("user", "file")

    def is_blocked(self):
        return self.blocked_until and self.blocked_until > timezone.now()



class LoginAttempt(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    failed_count = models.PositiveIntegerField(default=0)
    blocked_until = models.DateTimeField(null=True, blank=True)

    def is_blocked(self):
        return self.blocked_until and timezone.now() < self.blocked_until

    def __str__(self):
        return f"{self.user.username} - {self.failed_count}"
    





# ADD this model at the bottom of models.py

class EmailOTP(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now=True)
    attempts = models.PositiveIntegerField(default=0)

    def is_expired(self):
        return timezone.now() > self.created_at + timezone.timedelta(minutes=10)


    def __str__(self):
        return f"{self.user.username} - OTP"

