from django.contrib import admin

from .models import BriefFact, DailyBrief, MarketFact, MarketSource


@admin.register(MarketSource)
class MarketSourceAdmin(admin.ModelAdmin):
    list_display = ("name", "domain", "provider", "source_type")
    search_fields = ("name", "domain")


@admin.register(MarketFact)
class MarketFactAdmin(admin.ModelAdmin):
    list_display = ("id", "category", "status", "evidence_basis", "observed_at", "expires_at")
    list_filter = ("category", "status", "evidence_basis")
    readonly_fields = ("fingerprint", "source_url_hash", "observed_at", "created_at")


class BriefFactInline(admin.TabularInline):
    model = BriefFact
    extra = 0


@admin.register(DailyBrief)
class DailyBriefAdmin(admin.ModelAdmin):
    list_display = ("briefing_date", "status", "source_count", "fact_count", "expires_at")
    list_filter = ("status",)
    inlines = (BriefFactInline,)
