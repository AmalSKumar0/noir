from django.contrib import admin

from .models import (
    AdaptiveDecisionRecord,
    AdaptivePolicy,
    AdaptiveSimulationResult,
    AnomalyBaseline,
    AnomalyEvent,
    ModelDriftReport,
    ModelPromotionEvent,
    RegisteredModel,
    ShadowPredictionRecord,
)

admin.site.register(RegisteredModel)
admin.site.register(ModelPromotionEvent)
admin.site.register(ShadowPredictionRecord)
admin.site.register(ModelDriftReport)
admin.site.register(AdaptivePolicy)
admin.site.register(AdaptiveDecisionRecord)
admin.site.register(AdaptiveSimulationResult)
admin.site.register(AnomalyBaseline)
admin.site.register(AnomalyEvent)
