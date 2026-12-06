from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Generate the daily EKTHETO market briefing from configured, sourced news ingestion."

    def handle(self, *args, **options):
        raise CommandError(
            "Daily briefing generation is intentionally disabled until full-article evidence ingestion, "
            "the selected news-provider scope, and AI credentials are configured. Headline-only synthesis "
            "must not be presented as verified facts."
        )
