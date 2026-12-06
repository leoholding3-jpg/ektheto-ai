from django.core.management.base import BaseCommand
from django.utils import timezone

from backend.intelligence.models import DailyBrief, MarketFact


class Command(BaseCommand):
    help = "Delete expired EKTHETO market facts and briefings. Schedule daily in the cloud."

    def handle(self, *args, **options):
        now = timezone.now()
        expired_briefs, _ = DailyBrief.objects.filter(expires_at__lte=now).delete()
        expired_facts, _ = MarketFact.objects.filter(expires_at__lte=now).delete()
        self.stdout.write(self.style.SUCCESS(f"Removed {expired_briefs} expired briefings and {expired_facts} expired facts."))
