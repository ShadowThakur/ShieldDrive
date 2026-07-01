from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class Command(BaseCommand):
    help = "Delete unverified users older than 24 hours"

    def handle(self, *args, **kwargs):
        cutoff_time = timezone.now() - timedelta(hours=24)

        unverified_users = User.objects.filter(
            is_active=False,
            date_joined__lt=cutoff_time
        )

        count = unverified_users.count()
        unverified_users.delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Deleted {count} unverified user(s)"
            )
        )
