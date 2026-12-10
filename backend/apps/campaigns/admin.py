from django.contrib import admin

from .models import (
    ActiveFaultLease,
    CampaignEvent,
    CampaignReport,
    CampaignRunner,
    CampaignTestItem,
    ExecutionAttempt,
    TestingCampaign,
)

admin.site.register(TestingCampaign)
admin.site.register(CampaignTestItem)
admin.site.register(CampaignRunner)
admin.site.register(ExecutionAttempt)
admin.site.register(ActiveFaultLease)
admin.site.register(CampaignEvent)
admin.site.register(CampaignReport)
